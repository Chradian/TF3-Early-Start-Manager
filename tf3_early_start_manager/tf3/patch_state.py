from __future__ import annotations

import binascii
import ctypes
import hashlib
import json
import logging
import re
import shutil
import sys
import time
import zipfile
from ctypes import wintypes
from pathlib import Path

LOGGER = logging.getLogger("tf3_early_start_manager")

GUI_TARGET_RESOURCE = "gui/menu/new_game_react_util.tl"
GUI_VANILLA_BYTES = b"local YearParams = {1900, 2020, 10}"
GUI_PATCHED_BYTES = b"local YearParams = {1800, 2020, 10}"
GUI_LEGACY_1850_BYTES = b"local YearParams = {1850, 2020, 10}"
GUI_DEFAULT_INDEX_VANILLA = b"yearScriptParam.defaultIndex = 1"
GUI_DEFAULT_INDEX_PATCHED = b"yearScriptParam.defaultIndex = 6"
GUI_MIGRATION_MARKER = b'tf3EarlyStart1800IndexMigrated'
CALENDAR_RESOURCE = "gui/game_bar/game_bar_widgets.tl"
CALENDAR_VANILLA_MIN = b"min = 1900.0,"
CALENDAR_PATCHED_MIN = b"min = 1800.0,"
CALENDAR_CONTEXT = b"CalendarEditorDateControl"

def calendar_resource_state(archive_path: Path) -> str:
    """Fail closed on unknown calendar resources; never edit or guess a date."""
    try:
        with zipfile.ZipFile(archive_path) as archive:
            data = archive.read(CALENDAR_RESOURCE)
    except (OSError, KeyError, zipfile.BadZipFile, RuntimeError):
        return "unknown"
    marker = data.find(CALENDAR_CONTEXT)
    if marker < 0:
        return "unknown"
    # Restrict inspection to the calendar recipe, not other numeric controls.
    region = data[marker:marker + 10000]
    vanilla = region.count(CALENDAR_VANILLA_MIN)
    patched = region.count(CALENDAR_PATCHED_MIN)
    if vanilla == 1 and patched == 0:
        return "vanilla"
    if patched == 1 and vanilla == 0:
        return "patched"
    return "unknown"

PATCH_STATE_FORMAT = 3

class PatchService:
    """Early Start gui.zip patch state, verification, backup and byte patching."""
    def __init__(self, host):
        self.host = host

    def __getattr__(self, name):
        return getattr(self.host, name)

    def tf3_executable(self) -> Path | None:
        if not self.installation:
            return None
        preferred = (
            "TransportFever3.exe", "Transport Fever 3.exe", "transportfever3.exe",
        )
        for name in preferred:
            candidate = self.installation.root / name
            if candidate.is_file():
                return candidate
        executables = sorted(self.installation.root.glob("*.exe"), key=lambda x: x.name.lower())
        game_candidates = [x for x in executables if "transport" in x.name.lower() and "fever" in x.name.lower()]
        return (game_candidates or executables or [None])[0]

    @staticmethod
    def windows_file_version(path: Path) -> dict[str, str]:
        if sys.platform != "win32" or not path.is_file():
            return {}
        try:
            size = ctypes.windll.version.GetFileVersionInfoSizeW(str(path), None)
            if not size:
                return {}
            buffer = ctypes.create_string_buffer(size)
            if not ctypes.windll.version.GetFileVersionInfoW(str(path), 0, size, buffer):
                return {}
            value = ctypes.c_void_p()
            length = wintypes.UINT()
            if not ctypes.windll.version.VerQueryValueW(buffer, "\\", ctypes.byref(value), ctypes.byref(length)):
                return {}
            fixed = ctypes.cast(value, ctypes.POINTER(ctypes.c_uint32))
            file_ms, file_ls = fixed[2], fixed[3]
            product_ms, product_ls = fixed[4], fixed[5]
            def dotted(ms: int, ls: int) -> str:
                return f"{ms >> 16}.{ms & 0xFFFF}.{ls >> 16}.{ls & 0xFFFF}"
            return {"fileVersion": dotted(file_ms, file_ls), "productVersion": dotted(product_ms, product_ls)}
        except (AttributeError, OSError, ValueError):
            return {}

    def tf3_build_info(self) -> dict[str, str]:
        """Read TF3 build metadata from the product metadata block in TransportFever3.exe."""
        if self._tf3_build_info_cache is not None:
            return dict(self._tf3_build_info_cache)
        executable = self.tf3_executable()
        if executable is None or not executable.is_file():
            return {}
        # FIX10: TF3 native SDL build identifier is in SDL2.dll on Build 40464.
        # Scan only the DLL beside the selected game EXE, never system DLLs.
        dll = executable.parent / "SDL2.dll"
        sdl_pattern = re.compile(
            rb"SDL-tf3-(release|testing|development)-(\d{5,8})-\d+-g([0-9a-fA-F]{7,40})(?![0-9a-fA-F])",
            re.IGNORECASE,
        )
        if dll.is_file():
            try:
                dll_bytes = dll.read_bytes()
                found = {(m.group(1).decode("ascii").lower(),
                          m.group(2).decode("ascii"), m.group(3).decode("ascii").lower())
                         for m in sdl_pattern.finditer(dll_bytes)}
                if len(found) == 1:
                    kind, build, commit = found.pop()
                    # Reject contradictory native identifiers in the EXE.
                    try:
                        exe_ids = {(m.group(1).decode("ascii").lower(), m.group(2).decode("ascii"))
                                   for m in sdl_pattern.finditer(executable.read_bytes())}
                    except OSError:
                        exe_ids = set()
                    if exe_ids and exe_ids != {(kind, build)}:
                        LOGGER.error("TF3_BUILD conflicting EXE and SDL2.dll identifiers")
                        return {}
                    result = {"build": build, "buildType": kind, "commit": commit,
                              "identifier": f"SDL-tf3-{kind}-{build}-0-g{commit}",
                              "source": "SDL2.dll/native-identifier"}
                    LOGGER.info("TF3_BUILD detected build=%s type=%s source=%s", build, kind, result["source"])
                    self._tf3_build_info_cache = dict(result)
                    return result
                if len(found) > 1:
                    LOGGER.error("TF3_BUILD conflicting SDL2.dll native identifiers")
                    return {}
            except OSError as exc:
                LOGGER.warning("TF3_BUILD cannot read SDL2.dll: %s", exc)

        try:
            data = executable.read_bytes()
        except OSError:
            return {}

        def result_from_match(match: re.Match[bytes], source: str) -> dict[str, str]:
            build = match.group(1).decode("ascii", errors="ignore")
            result = {
                "build": build,
                "buildType": "release" if b"release" in data.lower() else "",
                "commit": "",
                "identifier": f"transportfever3/64-bit/{build}",
                "source": source,
            }
            LOGGER.info(
                "TF3_BUILD detected build=%s source=%s identifier=%s",
                result["build"], result["source"], result["identifier"],
            )
            self._tf3_build_info_cache = dict(result)
            return result

        # Confirmed by byte probe on TF3 build 40444:
        # transportfever3\0 64-bit\0\0 40444\0
        strict = re.compile(
            rb"transportfever3\x00+64-bit\x00+(\d{4,8})\x00",
            re.IGNORECASE,
        )
        match = strict.search(data)
        if match:
            return result_from_match(match, "product-metadata")

        # Tolerant fallback for small layout changes while keeping strong anchors.
        relaxed = re.compile(
            rb"transportfever3.{0,32}?64-bit.{0,16}?(\d{4,8})\x00",
            re.IGNORECASE | re.DOTALL,
        )
        match = relaxed.search(data)
        if match:
            return result_from_match(match, "product-metadata-relaxed")

        # Last-resort structural fallback: the confirmed product metadata block
        # can contain a few padding bytes between '64-bit' and the build string.
        product_offset = data.lower().find(b"transportfever3")
        if product_offset >= 0:
            window = data[product_offset:product_offset + 256]
            build_match = re.search(rb"(?<!\d)(\d{4,8})\x00", window)
            if build_match:
                candidate = int(build_match.group(1))
                if 10000 <= candidate <= 99999999:
                    return result_from_match(build_match, "product-metadata-window")

        # Historical v0.9.27 SDL build identifier, with bounded separators.
        # Require TF3 and a build type; never infer from a bare number.
        sdl = re.compile(
            rb"(?:SDL[\x00\s_-]{0,8})?tf3[\x00\s_-]{1,8}"
            rb"(release|testing|development)[\x00\s_-]{1,8}"
            rb"(\d{5,8})[\x00\s_-]{1,8}\d+[\x00\s_-]{0,8}g([0-9a-fA-F]{7,40})",
            re.IGNORECASE,
        )
        match = sdl.search(data)
        if match:
            build = match.group(2).decode("ascii")
            kind = match.group(1).decode("ascii").lower()
            commit = match.group(3).decode("ascii")
            result = {"build": build, "buildType": kind, "commit": commit,
                      "identifier": f"SDL-tf3-{kind}-{build}-0-g{commit}",
                      "source": "sdl-native"}
            LOGGER.info("TF3_BUILD detected build=%s type=%s source=sdl-native", build, kind)
            self._tf3_build_info_cache = dict(result)
            return result

        # Fallback to Windows PE version information when the embedded product
        # metadata layout changes. Never infer a build from an arbitrary number.
        versions = self.windows_file_version(executable)
        candidates = set()
        for value in versions.values():
            parts = re.findall(r"(?<!\d)\d{5,8}(?!\d)", value)
            candidates.update(part for part in parts if part in {"40444", "40464"})
        if len(candidates) == 1:
            build = candidates.pop()
            result = {"build": build, "buildType": "", "commit": "",
                      "identifier": f"transportfever3/64-bit/{build}",
                      "source": "windows-version-resource"}
            LOGGER.info("TF3_BUILD detected build=%s source=%s", build, result["source"])
            self._tf3_build_info_cache = dict(result)
            return result
        LOGGER.warning(
            "TF3_BUILD product metadata not found in %s size=%d",
            executable, len(data),
        )
        return {}

    def tf3_build_version(self) -> str:
        return self.tf3_build_info().get("build", "")

    def tf3_executable_fingerprint(self) -> dict:
        if self._tf3_executable_fingerprint_cache is not None:
            return dict(self._tf3_executable_fingerprint_cache)
        executable = self.tf3_executable()
        if executable is None:
            return {"path": "", "exists": False}
        stat = executable.stat()
        result = {
            "path": str(executable), "name": executable.name, "exists": True,
            "sha256": self.sha256_file(executable), "size": stat.st_size,
            "mtimeNs": stat.st_mtime_ns,
        }
        result.update(self.windows_file_version(executable))
        build_info = self.tf3_build_info()
        if build_info:
            result["buildInfo"] = build_info
            result["build"] = build_info.get("build", "")
            result["buildType"] = build_info.get("buildType", "")
            result["commit"] = build_info.get("commit", "")
        self._tf3_executable_fingerprint_cache = dict(result)
        return result

    @staticmethod
    def executable_changed(stored: dict, current: dict) -> bool:
        if not stored or not current.get("exists"):
            return False
        return stored.get("sha256") != current.get("sha256")

    @staticmethod
    def sha256_file(path: Path) -> str:
        digest = hashlib.sha256()
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()

    def patch_state_path(self) -> Path:
        assert self.installation
        return self.installation.root / ".tf3_early_start_patch_state.json"

    def load_patch_state(self) -> dict:
        if not self.installation:
            return {}
        path = self.patch_state_path()
        try:
            data = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
        except (OSError, json.JSONDecodeError, UnicodeError):
            return {}
        if not isinstance(data, dict):
            return {}
        if data and data.get("format") == 2:
            data["format"] = PATCH_STATE_FORMAT
            data["currentGeneration"] = max(1, int(data.get("currentGeneration", 1)))
            data["history"] = list(data.get("history", []))
            data["migratedFromFormat"] = 2
        if not data:
            return {}
        data.setdefault("currentGeneration", 0)
        data.setdefault("history", [])
        return data

    @staticmethod
    def patch_state_snapshot(state: dict, reason: str) -> dict:
        keys = (
            "currentGeneration", "managerVersion", "targetYear", "guiTargetResource",
            "originalSha256", "backupSha256", "patchedSha256", "tf3Executable",
            "tf3Build", "installedAtUnix", "revalidatedAtUnix",
        )
        snapshot = {key: state.get(key) for key in keys if key in state}
        snapshot["archivedAtUnix"] = int(time.time())
        snapshot["reason"] = reason
        return snapshot

    def save_patch_state(self, state: dict) -> None:
        state = dict(state)
        state["format"] = PATCH_STATE_FORMAT
        history = state.get("history", [])
        state["history"] = history[-20:] if isinstance(history, list) else []
        path = self.patch_state_path()
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps(state, indent=2), encoding="utf-8")
        temporary.replace(path)
        self.invalidate_health_cache("patch-state-written")

    def archive_patch_generation(self, state: dict, reason: str) -> list[dict]:
        history = list(state.get("history", [])) if isinstance(state.get("history"), list) else []
        if state.get("currentGeneration", 0):
            history.append(self.patch_state_snapshot(state, reason))
        return history[-20:]

    def patch_health(self) -> tuple[str, str]:
        if self._patch_health_cache is not None:
            return self._patch_health_cache
        result = self._compute_patch_health()
        self._patch_health_cache = result
        return result

    def _compute_patch_health(self) -> tuple[str, str]:
        if not self.installation or not self.installation.gui_zip.is_file():
            return "unavailable", "TF3 installation is unavailable."
        state = self.load_patch_state()
        current_gui_hash = self.sha256_file(self.installation.gui_zip)
        gui_state = self.gui_state()
        current_exe = self.tf3_executable_fingerprint()
        if not state:
            if gui_state == "patched":
                return "legacy", "Patch is installed, but no TF3 executable/gui.zip baseline exists yet. Reinstall once to establish verification."
            if gui_state == "vanilla":
                return "vanilla", "Vanilla TF3 start-year configuration is installed."
            return "changed", "TF3 gui.zip has an unknown state."
        if state.get("format") != PATCH_STATE_FORMAT:
            return "legacy", "Patch state format is unsupported. If the recorded patch and backup match, Revert can safely restore it. Otherwise verify the selected TF3 installation and inspect its gui.zip; unknown patches cannot be overwritten."
        exe_changed = self.executable_changed(state.get("tf3Executable", {}), current_exe)
        if current_gui_hash == state.get("patchedSha256") and gui_state == "patched":
            calendar = calendar_resource_state(self.installation.gui_zip)
            if calendar == "unknown":
                return "changed", "Calendar resource is unknown; automatic patching blocked."
            if calendar == "vanilla":
                return "legacy", "Trusted v1.1.1 patch detected. Install patch to upgrade calendar to 1800."
            if exe_changed:
                return "exe_changed_patch_intact", "TF3 executable changed, but the recorded patched gui.zip is still intact. Revalidate to register the new game version."
            return "verified", "TF3 executable and patched gui.zip match the recorded fingerprints."
        if current_gui_hash == state.get("originalSha256") and gui_state == "vanilla":
            if exe_changed:
                return "update_vanilla", "TF3 executable changed and gui.zip is Vanilla. The Early Start 1800 patch must be rebuilt for the current game version."
            return "vanilla", "TF3 is using the recorded original gui.zip. The Early Start 1800 patch is not installed."
        if gui_state == "legacy_1850":
            self.diagnose_legacy_1850()
            return "legacy", "Existing 1850 patch detected. Revert the trusted 1850 patch first, then install the 1800 patch."
        if gui_state == "vanilla":
            return "update_vanilla", "A new Vanilla gui.zip was detected. The previous backup is stale and will be replaced when the Early Start 1800 patch is installed."
        return "changed", "TF3 gui.zip changed to an unknown state. Automatic backup replacement is blocked."

    def diagnose_legacy_1850(self) -> dict:
        from .legacy_verification import verify_legacy, log_diagnostics
        from .recovery_policy import Evidence, decide
        state = self.load_patch_state()
        current = self.tf3_executable_fingerprint()
        result = verify_legacy(self.installation.gui_zip, self.gui_backup(),
                               state, current.get("sha256"))
        stored = state.get("tf3Executable")
        stored_sha = stored.get("sha256") if isinstance(stored, dict) else None
        decision = decide(Evidence(gui_state="legacy_1850",
            backup_present=result["backup_present"],
            backup_is_vanilla=result["backup_verified"],
            legacy_transformation_verified=result["patch_verified"],
            state_exe_sha=stored_sha, current_exe_sha=current.get("sha256")))
        LOGGER.info("RECOVERY_POLICY action=%s reason=%s",decision.action.value,decision.reason)
        log_diagnostics(result,build=self.tf3_build_version() or "unknown",
                        state_format=state.get("format"))
        return result

    def restore_trusted_gui_backup(self) -> None:
        """Restore only a cryptographically matched, same-build vanilla backup.

        This deliberately accepts older state formats only when all fingerprints
        are present and agree. It never guesses a baseline for unknown patches.
        """
        if not self.installation or not self.installation.gui_zip.is_file():
            raise RuntimeError("TF3 gui.zip is missing; select the correct installation.")
        state = self.load_patch_state()
        backup = self.gui_backup()
        current = self.tf3_executable_fingerprint()
        stored = state.get("tf3Executable")
        if not isinstance(stored, dict) or not stored.get("sha256") or not current.get("sha256"):
            self.diagnose_legacy_1850()
            raise RuntimeError("Cannot verify TF3 executable identity; refusing to restore a backup.")
        if self.executable_changed(stored, current):
            raise RuntimeError("TF3 executable changed; refusing to restore an old gui.zip backup.")
        if self.gui_state() not in ("patched", "legacy_1850") or not state.get("patchedSha256") or (
            self.sha256_file(self.installation.gui_zip) != state["patchedSha256"]
        ):
            raise RuntimeError("Current gui.zip is not the recorded patch. No backup was restored.")
        if not backup.is_file() or not state.get("backupSha256") or not state.get("originalSha256"):
            raise RuntimeError("Trusted vanilla backup or its fingerprints are missing.")
        # Never restore an archive with a missing or unrecognized calendar recipe.
        # This also prevents accidental use of a backup from an incompatible TF3 build.
        if calendar_resource_state(self.installation.gui_zip) == "unknown":
            raise RuntimeError("Current gui.zip calendar resource is unknown; refusing restore.")
        if calendar_resource_state(backup) != "vanilla":
            raise RuntimeError("Trusted backup must contain the original calendar resource.")
        backup_hash = self.sha256_file(backup)
        if backup_hash != state["backupSha256"] or backup_hash != state["originalSha256"]:
            raise RuntimeError("Vanilla backup hash does not match recorded original; refusing restore.")
        try:
            with zipfile.ZipFile(backup) as archive:
                content = archive.read(GUI_TARGET_RESOURCE)
        except (OSError, KeyError, zipfile.BadZipFile) as exc:
            raise RuntimeError("Vanilla backup is not a readable TF3 gui.zip.") from exc
        if GUI_VANILLA_BYTES not in content or GUI_PATCHED_BYTES in content or GUI_LEGACY_1850_BYTES in content:
            raise RuntimeError("Backup does not contain the expected vanilla year configuration.")
        # Atomic replacement on the same filesystem; preserve the original backup.
        import os
        import tempfile
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(prefix=".gui-restore-", suffix=".zip",
                                             dir=self.installation.gui_zip.parent, delete=False) as handle:
                temporary = Path(handle.name)
                with backup.open("rb") as source:
                    shutil.copyfileobj(source, handle)
            if self.sha256_file(temporary) != backup_hash:
                raise RuntimeError("Backup changed during copying; restore aborted.")
            os.replace(temporary, self.installation.gui_zip)
        finally:
            if temporary is not None and temporary.exists():
                temporary.unlink()
        self.invalidate_health_cache("trusted-backup-restored")

    def gui_backup(self) -> Path:
        assert self.installation
        return self.installation.gui_zip.with_name("gui.zip.earlystart_backup")

    def gui_state(self) -> str:
        if not self.installation:
            return "unknown"
        try:
            with zipfile.ZipFile(self.installation.gui_zip) as z:
                data = z.read(GUI_TARGET_RESOURCE)
        except (OSError, KeyError, zipfile.BadZipFile):
            return "unknown"
        if GUI_PATCHED_BYTES in data and GUI_DEFAULT_INDEX_PATCHED in data:
            return "patched"
        if GUI_LEGACY_1850_BYTES in data:
            return "legacy_1850"
        if GUI_VANILLA_BYTES in data:
            return "vanilla"
        return "unknown"

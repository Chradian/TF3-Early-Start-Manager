from __future__ import annotations

import binascii
import hashlib
import logging
import os
import shutil
import tempfile
import time
import zipfile
from pathlib import Path

from tf3_early_start_manager.version import APP_VERSION

TARGET_YEAR = 1800

LOGGER = logging.getLogger("tf3_early_start_manager")

GUI_TARGET_RESOURCE = "gui/menu/new_game_react_util.tl"
GUI_VANILLA_BYTES = b"local YearParams = {1900, 2020, 10}"
GUI_PATCHED_BYTES = b"local YearParams = {1800, 2020, 10}"
GUI_LEGACY_1850_BYTES = b"local YearParams = {1850, 2020, 10}"
GUI_DEFAULT_INDEX_VANILLA = b"yearScriptParam.defaultIndex = 1"
GUI_DEFAULT_INDEX_PATCHED = b"yearScriptParam.defaultIndex = 6"
PATCH_STATE_FORMAT = 3

class PatchService:
    """1850 gui.zip patch state, verification, backup and byte patching."""
    def __init__(self, host):
        self.host = host

    def __getattr__(self, name):
        return getattr(self.host, name)

    @staticmethod
    def find_central(raw: bytearray, name: str) -> int:
        encoded = name.encode()
        pos = 0
        while True:
            pos = raw.find(b"PK\x01\x02", pos)
            if pos < 0:
                raise RuntimeError("Central directory entry not found")
            length = int.from_bytes(raw[pos + 28:pos + 30], "little")
            if bytes(raw[pos + 46:pos + 46 + length]) == encoded:
                return pos
            pos += 4

    def _upgrade_calendar_from_111(self, state: dict, current_hash: str) -> None:
        """Upgrade a trusted 1.1.1 archive, retaining its original vanilla backup."""
        from .patch_state import (
            CALENDAR_CONTEXT,
            CALENDAR_PATCHED_MIN,
            CALENDAR_RESOURCE,
            CALENDAR_VANILLA_MIN,
            calendar_resource_state,
        )
        archive_path = self.installation.gui_zip
        backup = self.gui_backup()
        if (not state.get("patchedSha256") or current_hash != state["patchedSha256"]
                or not state.get("backupSha256")
                or not state.get("originalSha256")
                or not backup.is_file()
                or self.sha256_file(backup) != state["backupSha256"]
                or state["backupSha256"] != state["originalSha256"]
                or calendar_resource_state(backup) != "vanilla"
                or calendar_resource_state(archive_path) != "vanilla"):
            raise RuntimeError("Untrusted v1.1.1 patch or backup; calendar upgrade blocked.")
        recorded_exe = state.get("tf3Executable")
        current_exe = self.tf3_executable_fingerprint()
        if (not isinstance(recorded_exe, dict) or not recorded_exe.get("sha256")
                or not current_exe.get("sha256")
                or self.executable_changed(recorded_exe, current_exe)):
            raise RuntimeError("TF3 executable baseline changed; calendar upgrade blocked.")
        with zipfile.ZipFile(archive_path) as z:
            info = z.getinfo(CALENDAR_RESOURCE)
            old = z.read(CALENDAR_RESOURCE)
        if info.compress_type != zipfile.ZIP_STORED:
            raise RuntimeError("Calendar resource must be stored uncompressed.")
        marker = old.find(CALENDAR_CONTEXT)
        if marker < 0:
            raise RuntimeError("Calendar editor recipe missing.")
        region = old[marker:marker + 10000]
        if region.count(CALENDAR_VANILLA_MIN) != 1 or CALENDAR_PATCHED_MIN in region:
            raise RuntimeError("Calendar minimum is not uniquely identifiable.")
        offset = marker + region.index(CALENDAR_VANILLA_MIN)
        new = old[:offset] + CALENDAR_PATCHED_MIN + old[offset + len(CALENDAR_VANILLA_MIN):]
        if len(new) != len(old):
            raise RuntimeError("Calendar replacement changed resource size.")
        raw = bytearray(archive_path.read_bytes())
        local = info.header_offset
        if raw[local:local + 4] != b"PK\x03\x04":
            raise RuntimeError("Calendar local ZIP header invalid.")
        name_len = int.from_bytes(raw[local + 26:local + 28], "little")
        extra_len = int.from_bytes(raw[local + 28:local + 30], "little")
        start = local + 30 + name_len + extra_len
        end = start + info.compress_size
        if (raw[local + 30:local + 30 + name_len] != CALENDAR_RESOURCE.encode()
                or bytes(raw[start:end]) != old):
            raise RuntimeError("Calendar ZIP payload does not match directory.")
        central = self.find_central(raw, CALENDAR_RESOURCE)
        if raw[central:central + 4] != b"PK\x01\x02":
            raise RuntimeError("Calendar central ZIP header invalid.")
        crc = binascii.crc32(new) & 0xFFFFFFFF
        raw[start:end] = new
        raw[local + 14:local + 18] = crc.to_bytes(4, "little")
        raw[central + 16:central + 20] = crc.to_bytes(4, "little")
        upgraded_hash = hashlib.sha256(raw).hexdigest()
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(prefix=".tf3-calendar-upgrade-", suffix=".zip",
                                             dir=archive_path.parent, delete=False) as stream:
                temporary = Path(stream.name)
                stream.write(raw)
            with zipfile.ZipFile(temporary) as check:
                if check.read(CALENDAR_RESOURCE) != new or check.getinfo(CALENDAR_RESOURCE).CRC != crc:
                    raise RuntimeError("Calendar upgrade ZIP verification failed.")
            if calendar_resource_state(temporary) != "patched":
                raise RuntimeError("Calendar upgrade verification failed.")
            if self.sha256_file(archive_path) != current_hash:
                raise RuntimeError("gui.zip changed during calendar upgrade.")
            upgraded_state = dict(state)
            upgraded_state.update(patchedSha256=upgraded_hash, managerVersion=APP_VERSION,
                                  calendarPatchVersion=1, upgradedFrom="1.1.1",
                                  revalidatedAtUnix=int(time.time()))
            # Validate state serializability before changing game files.
            import json
            json.dumps(upgraded_state)
            os.replace(temporary, archive_path)
            temporary = None
            try:
                self.save_patch_state(upgraded_state)
            except Exception:
                # The previous archive is deterministically recoverable by undoing
                # this single same-length byte edit; do not touch the vanilla backup.
                if self.sha256_file(archive_path) == upgraded_hash:
                    rollback = archive_path.with_name(".tf3-calendar-rollback.tmp")
                    try:
                        with rollback.open("wb") as stream:
                            stream.write(self._reverse_calendar_bytes(raw, start, end, old, local, central, info.CRC))
                        if self.sha256_file(rollback) != current_hash:
                            raise RuntimeError("Calendar rollback verification failed.")
                        os.replace(rollback, archive_path)
                    finally:
                        if rollback.exists():
                            rollback.unlink()
                raise
            self.invalidate_health_cache("calendar-upgrade-completed")
        finally:
            if temporary is not None and temporary.exists():
                temporary.unlink()

    @staticmethod
    def _reverse_calendar_bytes(raw: bytearray, start: int, end: int, old: bytes,
                                local: int, central: int, original_crc: int) -> bytes:
        restored = bytearray(raw)
        restored[start:end] = old
        restored[local + 14:local + 18] = original_crc.to_bytes(4, "little")
        restored[central + 16:central + 20] = original_crc.to_bytes(4, "little")
        return bytes(restored)

    def install_calendar_callback_diagnostic(self) -> None:
        """Opt-in, fail-closed, same-size UG ZIP byte patch. Never repack gui.zip."""
        import json

        from .patch_state import CALENDAR_RESOURCE, calendar_resource_state

        archive_path = self.installation.gui_zip
        state = self.load_patch_state()
        current_hash = self.sha256_file(archive_path)
        backup = self.gui_backup()
        exe = self.tf3_executable_fingerprint()
        if (current_hash != state.get("patchedSha256")
                or not state.get("backupSha256") or not state.get("originalSha256")
                or not backup.is_file()
                or self.sha256_file(backup) != state["backupSha256"]
                or state["backupSha256"] != state["originalSha256"]
                or calendar_resource_state(backup) != "vanilla"
                or calendar_resource_state(archive_path) != "patched"
                or self.executable_changed(state.get("tf3Executable", {}), exe)):
            raise RuntimeError("Diagnostic requires an intact trusted 1.1.2 patch and backup.")
        if state.get("calendarDiagnostic") == "callback-v3-compact-byte":
            return

        with zipfile.ZipFile(archive_path) as archive:
            info = archive.getinfo(CALENDAR_RESOURCE)
            old = archive.read(CALENDAR_RESOURCE)
        if info.compress_type != zipfile.ZIP_STORED or info.file_size != info.compress_size:
            raise RuntimeError("Diagnostic requires a STORED calendar resource.")
        if b"CALENDAR_DIAG" in old:
            raise RuntimeError("Unexpected existing diagnostic: refusing patch.")
        original = (b"local makeCmd = function(newState : GameBarWidgets.DateState) : Command<GameSetDateCommandData>, nil\n"
                    b"\t\tlocal date = api.type.Date.new(newState.year, newState.month, newState.day)\n"
                    b"\t\treturn api.cmd.makeGameSetDateCmd(date)\n\tend")
        # Callback signature comes from engine_react_util.useStepState in Build 40444.
        # Observe only: do not alter the command or read engine state in callback.
        replacement = (b"local makeCmd = function(newState : GameBarWidgets.DateState) : Command<GameSetDateCommandData>, (function(GameSetDateCommandData, boolean, {{Engine.Entity, Engine.Revision}}))\n"
                       b"\t\tlocal date = api.type.Date.new(newState.year, newState.month, newState.day)\n"
                       b"\t\tlog.message(\"YR=\" .. tostring(newState.year))\n"
                       b"\t\tlocal cb = function(_ : GameSetDateCommandData, ok : boolean, _e : {{Engine.Entity, Engine.Revision}})\n"
                       b"\t\t\tlog.message(\"OK=\" .. tostring(ok))\n"
                       b"\t\tend\n"
                       b"\t\treturn api.cmd.makeGameSetDateCmd(date), cb\n\tend")
        start = old.find(b"local CalendarEditorDateControl = react.RegisterRecipe(")
        end = old.find(b"local CalendarEditor = react.RegisterRecipe(", start)
        if start < 0 or end <= start or old[start:end].count(original) != 1:
            raise RuntimeError("Calendar callback recipe differs from verified baseline.")
        region = old[start:end]
        changed = region.replace(original, replacement, 1)
        surplus = len(changed) - len(region)
        if surplus <= 0:
            raise RuntimeError("Unexpected diagnostic length; refusing patch.")
        # Reclaim only indentation tabs, preserving every newline, token and
        # executable statement. Never touch the diagnostic's newly added code.
        # Refuse if this specific recipe cannot accommodate the callback.
        before, after = region.split(original, 1)
        def trim_indent(data: bytes, remaining: int) -> tuple[bytes, int]:
            lines = data.splitlines(keepends=True)
            result = []
            for line in lines:
                prefix = len(line) - len(line.lstrip(b"\t"))
                # Leave one indentation tab where present for readability.
                take = min(remaining, max(0, prefix - 1))
                result.append(line[take:])
                remaining -= take
            return b"".join(result), remaining
        before, remaining = trim_indent(before, surplus)
        after, remaining = trim_indent(after, remaining)
        if remaining:
            raise RuntimeError("Not enough harmless indentation in calendar recipe; no changes made.")
        new_region = before + replacement + after
        if len(new_region) != len(region):
            raise RuntimeError("Calendar recipe size invariant failed.")
        new = old[:start] + new_region + old[end:]
        if len(new) != len(old) or new[:start] != old[:start] or new[end:] != old[end:]:
            raise RuntimeError("Calendar resource byte boundary invariant failed.")

        original_archive = archive_path.read_bytes()
        raw = bytearray(original_archive)
        original_size = len(raw)
        local = info.header_offset
        if raw[local:local + 4] != b"PK\x03\x04":
            raise RuntimeError("Invalid local ZIP header.")
        name_len = int.from_bytes(raw[local + 26:local + 28], "little")
        extra_len = int.from_bytes(raw[local + 28:local + 30], "little")
        payload_start = local + 30 + name_len + extra_len
        payload_end = payload_start + info.compress_size
        if (bytes(raw[local + 30:local + 30 + name_len]) != CALENDAR_RESOURCE.encode()
                or bytes(raw[payload_start:payload_end]) != old):
            raise RuntimeError("ZIP local payload mismatch.")
        central = self.find_central(raw, CALENDAR_RESOURCE)
        if raw[central:central + 4] != b"PK\x01\x02":
            raise RuntimeError("Invalid central ZIP header.")
        crc = binascii.crc32(new) & 0xffffffff
        raw[payload_start:payload_end] = new
        raw[local + 14:local + 18] = crc.to_bytes(4, "little")
        raw[central + 16:central + 20] = crc.to_bytes(4, "little")
        if len(raw) != original_size:
            raise RuntimeError("ZIP size invariant failed.")
        if (int.from_bytes(raw[local + 14:local + 18], "little") != crc
                or int.from_bytes(raw[central + 16:central + 20], "little") != crc
                or bytes(raw[payload_start:payload_end]) != new):
            raise RuntimeError("Diagnostic CRC/payload invariant failed.")
        new_hash = hashlib.sha256(raw).hexdigest()
        new_state = dict(state)
        new_state.update(patchedSha256=new_hash, calendarDiagnostic="callback-v3-compact-byte",
                         managerVersion=APP_VERSION, revalidatedAtUnix=int(time.time()))
        json.dumps(new_state)
        staged = None
        try:
            with tempfile.NamedTemporaryFile(dir=archive_path.parent, prefix=".tf3-diag-byte-",
                                             suffix=".zip", delete=False) as stream:
                staged = Path(stream.name)
                stream.write(raw)
            with zipfile.ZipFile(staged) as check:
                checked_info = check.getinfo(CALENDAR_RESOURCE)
                if (check.read(CALENDAR_RESOURCE) != new or checked_info.CRC != crc
                        or checked_info.header_offset != info.header_offset):
                    raise RuntimeError("Diagnostic staged ZIP validation failed.")
            if self.sha256_file(staged) != new_hash or self.sha256_file(archive_path) != current_hash:
                raise RuntimeError("Diagnostic SHA-256 or concurrent modification check failed.")
            os.replace(staged, archive_path)
            staged = None
            try:
                self.save_patch_state(new_state)
            except Exception:
                # Restore the exact prior bytes, not the vanilla backup.
                if self.sha256_file(archive_path) == new_hash:
                    rollback = None
                    try:
                        with tempfile.NamedTemporaryFile(dir=archive_path.parent, prefix=".tf3-diag-rollback-",
                                                         suffix=".zip", delete=False) as stream:
                            rollback = Path(stream.name)
                            stream.write(original_archive)
                        os.replace(rollback, archive_path)
                    finally:
                        if rollback is not None:
                            rollback.unlink(missing_ok=True)
                raise
            self.invalidate_health_cache("calendar-callback-diagnostic-installed")
        finally:
            if staged is not None:
                staged.unlink(missing_ok=True)

    def patch_gui(self) -> None:
        self.invalidate_health_cache("patch-gui-start")
        assert self.installation
        state = self.load_patch_state()
        current_exe = self.tf3_executable_fingerprint()
        current_gui_state = self.gui_state()
        current_gui_hash = self.sha256_file(self.installation.gui_zip)
        history = list(state.get("history", [])) if isinstance(state.get("history"), list) else []
        current_generation = int(state.get("currentGeneration", 0) or 0)
        if current_gui_state == "patched":
            from .patch_state import calendar_resource_state
            calendar_state = calendar_resource_state(self.installation.gui_zip)
            if calendar_state == "unknown":
                raise RuntimeError("Unknown calendar resource. Automatic upgrade is blocked.")
            if current_gui_hash == state.get("patchedSha256"):
                backup = self.gui_backup()
                expected_backup = state.get("backupSha256")
                if (not expected_backup or not backup.is_file()
                        or self.sha256_file(backup) != expected_backup
                        or self.sha256_file(backup) != state.get("originalSha256")
                        or calendar_resource_state(backup) != "vanilla"):
                    raise RuntimeError("Patched gui.zip is known, but its Vanilla backup is missing or does not match the recorded hash.")
                if calendar_state == "vanilla":
                    self._upgrade_calendar_from_111(state, current_gui_hash)
                    return
                if os.environ.get("TF3_CALENDAR_CALLBACK_DIAG") == "1":
                    self.install_calendar_callback_diagnostic()
                    return
                state["format"] = PATCH_STATE_FORMAT
                state["tf3Executable"] = current_exe
                state["tf3Build"] = current_exe.get("build") or self.tf3_build_version() or None
                state["tf3BuildInfo"] = current_exe.get("buildInfo", {})
                state["managerVersion"] = APP_VERSION
                state["revalidatedAtUnix"] = int(time.time())
                state["history"] = history
                state["currentGeneration"] = max(1, current_generation)
                state.pop("migratedFromFormat", None)
                self.save_patch_state(state)
                return
            raise RuntimeError("Patched gui.zip has no matching trusted baseline. Revert or verify the installation before continuing.")
        if current_gui_state == "legacy_1850":
            from .legacy_verification import log_diagnostics, verify_legacy
            from .recovery_policy import Action, Evidence, decide
            backup = self.gui_backup()
            verified = verify_legacy(self.installation.gui_zip, backup, state, current_exe.get("sha256"))
            log_diagnostics(verified, manager_version=APP_VERSION,
                            build=str(self.tf3_build_version() or "unknown"),
                            state_format=state.get("format"))
            stored = state.get("tf3Executable")
            stored_sha = stored.get("sha256") if isinstance(stored, dict) else None
            decision = decide(Evidence(
                gui_state="legacy_1850", backup_present=backup.is_file(),
                backup_is_vanilla=verified["backup_verified"],
                legacy_transformation_verified=verified["patch_verified"],
                state_exe_sha=stored_sha, current_exe_sha=current_exe.get("sha256"),
            ))
            LOGGER.info("RECOVERY_POLICY action=%s reason=%s", decision.action.value, decision.reason)
            if decision.action != Action.UPGRADE_LEGACY:
                raise RuntimeError(
                    "Legacy 1850 patch upgrade unsafe: " + decision.reason
                    + ". Keep the backup. Verify game files through Steam, then install "
                      "the Early Start patch again from the verified Vanilla gui.zip."
                )
            # Never overwrite the old patch without preserving its exact bytes.
            original_hash = self.sha256_file(backup)
            old_hash = current_gui_hash
            saved = None
            try:
                with tempfile.NamedTemporaryFile(prefix=".tf3-legacy-preserved-", suffix=".zip",
                                                 dir=self.installation.gui_zip.parent, delete=False) as stream:
                    saved = Path(stream.name)
                shutil.copy2(self.installation.gui_zip, saved)
                if self.sha256_file(saved) != old_hash or self.sha256_file(self.installation.gui_zip) != old_hash:
                    raise RuntimeError("Legacy archive changed while preparing upgrade")
                with tempfile.NamedTemporaryFile(prefix=".tf3-vanilla-stage-", suffix=".zip",
                                                 dir=self.installation.gui_zip.parent, delete=False) as stream:
                    staged = Path(stream.name)
                try:
                    shutil.copy2(backup, staged)
                    if self.sha256_file(staged) != original_hash:
                        raise RuntimeError("Vanilla backup changed while preparing upgrade")
                    os.replace(staged, self.installation.gui_zip)
                finally:
                    if staged.exists():
                        staged.unlink()
                self.invalidate_health_cache("legacy-upgrade-staged")
                try:
                    self.patch_gui()
                except Exception:
                    if self.sha256_file(self.installation.gui_zip) == original_hash:
                        os.replace(saved, self.installation.gui_zip)
                        saved = None
                    self.invalidate_health_cache("legacy-upgrade-failed")
                    raise
                LOGGER.info("UPGRADE legacy 1850 -> 1800 completed")
                return
            finally:
                if saved is not None and saved.exists():
                    saved.unlink()
        if current_gui_state != "vanilla":
            raise RuntimeError("Unknown gui.zip state. Automatic patching is blocked.")
        original_hash = current_gui_hash
        new_generation_required = (
            current_generation == 0
            or state.get("originalSha256") != original_hash
            or self.executable_changed(state.get("tf3Executable", {}), current_exe)
        )
        if new_generation_required and current_generation:
            history = self.archive_patch_generation(state, "TF3 installation or Vanilla gui.zip changed")
        next_generation = current_generation + 1 if new_generation_required else max(1, current_generation)
        backup = self.gui_backup()
        backup_is_current = (
            backup.is_file()
            and self.sha256_file(backup) == original_hash
            and state.get("format") == PATCH_STATE_FORMAT
            and state.get("originalSha256") == original_hash
            and not self.executable_changed(state.get("tf3Executable", {}), current_exe)
        )
        if not backup_is_current:
            staged_backup = backup.with_name(".gui-backup-stage.tmp")
            try:
                shutil.copy2(self.installation.gui_zip, staged_backup)
                if self.sha256_file(staged_backup) != original_hash:
                    raise RuntimeError("Staged Vanilla backup verification failed")
                os.replace(staged_backup, backup)
            finally:
                if staged_backup.exists():
                    staged_backup.unlink()
        backup_hash = self.sha256_file(backup)
        with zipfile.ZipFile(self.installation.gui_zip) as z:
            info = z.getinfo(GUI_TARGET_RESOURCE)
            old = z.read(GUI_TARGET_RESOURCE)
        if info.compress_type != zipfile.ZIP_STORED:
            raise RuntimeError("GUI target is compressed")
        if old.count(GUI_VANILLA_BYTES) != 1 or old.count(GUI_DEFAULT_INDEX_VANILLA) != 1:
            raise RuntimeError("Expected unique vanilla year range and default index not found")
        new = old.replace(GUI_VANILLA_BYTES, GUI_PATCHED_BYTES, 1)
        new = new.replace(GUI_DEFAULT_INDEX_VANILLA, GUI_DEFAULT_INDEX_PATCHED, 1)
        if len(new) != len(old):
            raise RuntimeError("Byte patch must not change the target resource size")

        # Preserve the entire TF3 archive, including its non-standard gui/ root entry.
        # Only target payload and the two CRC32 fields are changed.
        raw = bytearray(self.installation.gui_zip.read_bytes())
        local = info.header_offset
        if raw[local:local + 4] != b"PK\x03\x04":
            raise RuntimeError("Target local ZIP header is invalid")
        name_len = int.from_bytes(raw[local + 26:local + 28], "little")
        extra_len = int.from_bytes(raw[local + 28:local + 30], "little")
        data_start = local + 30 + name_len + extra_len
        data_end = data_start + info.compress_size
        if raw[local + 30:local + 30 + name_len] != GUI_TARGET_RESOURCE.encode():
            raise RuntimeError("Target local ZIP header name mismatch")
        if bytes(raw[data_start:data_end]) != old:
            raise RuntimeError("Target payload differs from ZIP directory; refusing patch")
        central = self.find_central(raw, GUI_TARGET_RESOURCE)
        if raw[central:central + 4] != b"PK\x01\x02":
            raise RuntimeError("Target central ZIP header is invalid")
        new_crc = binascii.crc32(new) & 0xFFFFFFFF
        raw[data_start:data_end] = new
        raw[local + 14:local + 18] = new_crc.to_bytes(4, "little")
        raw[central + 16:central + 20] = new_crc.to_bytes(4, "little")

        temporary = None
        try:
            with tempfile.NamedTemporaryFile(prefix=".tf3-1800-", suffix=".zip",
                                             dir=self.installation.gui_zip.parent, delete=False) as stream:
                temporary = Path(stream.name)
                stream.write(raw)
            with zipfile.ZipFile(temporary) as check:
                checked = check.read(GUI_TARGET_RESOURCE)
                if checked != new or check.getinfo(GUI_TARGET_RESOURCE).CRC != new_crc:
                    raise RuntimeError("Patched target resource CRC/content validation failed")
            # No testzip(): TF3's unmodified archive has a nonstandard gui/ root entry.
            if self.sha256_file(self.installation.gui_zip) != original_hash:
                raise RuntimeError("gui.zip changed during patch; refusing replacement")
            # Preflight state serialization before modifying the game archive.
            import json
            state_to_commit = {
                "format": PATCH_STATE_FORMAT,
                "currentGeneration": next_generation,
                "history": history,
                "managerVersion": APP_VERSION,
                "targetYear": TARGET_YEAR,
                "guiTargetResource": GUI_TARGET_RESOURCE,
                "originalSha256": original_hash,
                "backupSha256": backup_hash,
                "patchedSha256": hashlib.sha256(raw).hexdigest(),
                "tf3Executable": current_exe,
                "tf3Build": current_exe.get("build") or self.tf3_build_version() or None,
                "tf3BuildInfo": current_exe.get("buildInfo", {}),
                "installedAtUnix": int(time.time()),
            }
            json.dumps(state_to_commit)
            os.replace(temporary, self.installation.gui_zip)
            try:
                self.save_patch_state(state_to_commit)
            except Exception:
                # The original backup is already validated. Restore it only if
                # the current file is exactly the patch we just wrote.
                if self.sha256_file(self.installation.gui_zip) == state_to_commit["patchedSha256"]:
                    rollback = self.installation.gui_zip.with_name(".gui-patch-rollback.tmp")
                    try:
                        shutil.copy2(backup, rollback)
                        if self.sha256_file(rollback) != original_hash:
                            raise RuntimeError("Rollback backup hash mismatch")
                        os.replace(rollback, self.installation.gui_zip)
                    finally:
                        if rollback.exists():
                            rollback.unlink()
                raise
        finally:
            if temporary is not None and temporary.exists():
                temporary.unlink()
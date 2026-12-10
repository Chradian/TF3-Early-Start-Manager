from __future__ import annotations

import binascii
import hashlib
import os
import tempfile
import logging
import shutil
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
            if current_gui_hash == state.get("patchedSha256"):
                backup = self.gui_backup()
                expected_backup = state.get("backupSha256")
                if not backup.is_file() or (expected_backup and self.sha256_file(backup) != expected_backup):
                    raise RuntimeError("Patched gui.zip is known, but its Vanilla backup is missing or does not match the recorded hash.")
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
            from .legacy_verification import verify_legacy, log_diagnostics
            from .recovery_policy import Evidence, Action, decide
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


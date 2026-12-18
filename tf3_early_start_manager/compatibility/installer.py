from __future__ import annotations
from tf3_early_start_manager.version import APP_VERSION

import hashlib
import json
import logging
import os
import shutil
import tempfile
from pathlib import Path

from tf3_early_start_manager.models import Resource

LOGGER = logging.getLogger("tf3_early_start_manager")
COMPATIBILITY_MOD_ID = "tf3_early_start_compatibility"


def _inventory(folder: Path) -> dict[str, str]:
    result = {}
    for path in folder.rglob("*"):
        if path.is_symlink():
            raise RuntimeError(f"Symlink not allowed in compatibility mod: {path}")
        if path.is_file():
            digest = hashlib.sha256()
            with path.open("rb") as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(block)
            result[path.relative_to(folder).as_posix()] = digest.hexdigest()
    return result


def _validate(folder: Path) -> dict[str, str]:
    if not folder.is_dir() or folder.is_symlink():
        raise RuntimeError(f"Invalid compatibility mod directory: {folder}")
    files = _inventory(folder)
    for required in ("mod.json", "overrides.json", "content/mod.script.lua"):
        if required not in files:
            raise RuntimeError(f"Generated compatibility mod missing {required}")
    mod = json.loads((folder / "mod.json").read_text(encoding="utf-8-sig"))
    manifest = json.loads((folder / "overrides.json").read_text(encoding="utf-8-sig"))
    if not isinstance(mod, dict) or mod.get("modId") != COMPATIBILITY_MOD_ID:
        raise RuntimeError("Generated compatibility mod has wrong modId")
    if not isinstance(manifest, dict):
        raise RuntimeError("Invalid overrides manifest")
    obsolete = [name for name in files if name.startswith("content/warehouses/wh_era_a_") and name.endswith(".module.lua")]
    if obsolete:
        raise RuntimeError(f"Obsolete warehouse modules in generated mod: {obsolete}")
    return files


class CompatibilityInstaller:
    def __init__(self, host):
        self.host = host

    def __getattr__(self, name):
        return getattr(self.host, name)

    def install_generated_mod(self, generated: Path) -> None:
        generated = Path(generated)
        expected = _validate(generated)
        mods = self.userdata_mods_dir()
        mods.mkdir(parents=True, exist_ok=True)
        target = mods / COMPATIBILITY_MOD_ID
        backup = mods / (COMPATIBILITY_MOD_ID + ".update_backup")
        # Do not overwrite a previous recovery copy or an existing staging folder.
        if backup.exists() or backup.is_symlink():
            raise RuntimeError(f"Recovery backup already exists; resolve manually: {backup}")
        if target.is_symlink():
            raise RuntimeError(f"Refusing to replace symlinked mod: {target}")
        if target.exists() and not target.is_dir():
            raise RuntimeError(f"Mod target is not a directory: {target}")
        # A unique staging name prevents accidental removal of other attempts.
        staged = Path(tempfile.mkdtemp(prefix=COMPATIBILITY_MOD_ID + ".stage_", dir=mods))
        moved_original = False
        promoted = False
        try:
            shutil.copytree(generated, staged, dirs_exist_ok=True)
            if _validate(staged) != expected:
                raise RuntimeError("Staging content differs from generated mod")
            if target.exists():
                target.rename(backup)
                moved_original = True
            try:
                staged.rename(target)
                promoted = True
                if _validate(target) != expected:
                    raise RuntimeError("Installed content verification failed")
            except Exception:
                # Remove only the new installation; restore the untouched original.
                if promoted and target.exists():
                    shutil.rmtree(target)
                if moved_original:
                    backup.rename(target)
                raise
            if moved_original:
                try:
                    shutil.rmtree(backup)
                except OSError:
                    LOGGER.warning("Previous compatibility mod backup retained: %s", backup)
            LOGGER.info("Compatibility mod installed and verified: %s (%d files)", target, len(expected))
        finally:
            if staged.exists():
                shutil.rmtree(staged)

    def installed_manifest(self) -> dict:
        try:
            path = self.userdata_mods_dir() / COMPATIBILITY_MOD_ID / "overrides.json"
            return json.loads(path.read_text()) if path.is_file() else {}
        except (OSError, RuntimeError, json.JSONDecodeError):
            return {}

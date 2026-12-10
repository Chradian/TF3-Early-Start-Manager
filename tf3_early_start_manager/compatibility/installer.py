from __future__ import annotations
from tf3_early_start_manager.version import APP_VERSION

import json
import logging
import os
import re
import shutil
import tempfile
import time
from collections.abc import Iterable
from pathlib import Path

from tf3_early_start_manager.models import Resource

LOGGER = logging.getLogger("tf3_early_start_manager")
COMPATIBILITY_MOD_ID = "tf3_early_start_compatibility"

class CompatibilityInstaller:
    def __init__(self, host):
        self.host = host
    def __getattr__(self, name):
        return getattr(self.host, name)

    def install_generated_mod(self, generated: Path) -> None:
        mods = self.userdata_mods_dir()
        mods.mkdir(parents=True, exist_ok=True)
        target = mods / COMPATIBILITY_MOD_ID
        backup = target.with_name(target.name + ".update_backup")
        staged = target.with_name(target.name + ".update_staging")
        if staged.exists():
            shutil.rmtree(staged)
        shutil.copytree(generated, staged)
        for required in ("mod.json", "overrides.json"):
            if not (staged / required).is_file():
                shutil.rmtree(staged)
                raise RuntimeError(f"Generated compatibility mod missing {required}")
        if backup.exists():
            # A previous failed rollback may have left the only good copy here.
            shutil.rmtree(staged)
            raise RuntimeError(f"Previous compatibility backup exists: {backup}")
        moved_original = False
        try:
            if target.exists():
                target.rename(backup)
                moved_original = True
            try:
                staged.rename(target)
            except OSError:
                if moved_original and backup.exists() and not target.exists():
                    backup.rename(target)
                raise
        except Exception:
            # Never delete a preserved backup when rollback is incomplete.
            raise
        finally:
            if staged.exists():
                shutil.rmtree(staged)
        if moved_original and backup.exists():
            try:
                shutil.rmtree(backup)
            except OSError:
                LOGGER.warning("Previous compatibility mod backup retained: %s", backup)

    def installed_manifest(self) -> dict:
        try:
            path = self.userdata_mods_dir() / COMPATIBILITY_MOD_ID / "overrides.json"
            return json.loads(path.read_text()) if path.is_file() else {}
        except (OSError, RuntimeError, json.JSONDecodeError):
            return {}

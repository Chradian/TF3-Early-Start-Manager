"""Safe recovery policy for TF3 Early Start Manager 1.1.1.

Pure decision logic: no game file mutation, no global fixed-hash requirement.
"""
from __future__ import annotations
from dataclasses import dataclass
from enum import Enum

class Action(str, Enum):
    PATCH_VANILLA = 'patch_vanilla'
    REVALIDATE = 'revalidate'
    UPGRADE_LEGACY = 'upgrade_legacy'
    VERIFY_GAME_FILES = 'verify_game_files'
    BLOCK = 'block'

@dataclass(frozen=True)
class Evidence:
    gui_state: str
    backup_present: bool
    backup_is_vanilla: bool
    legacy_transformation_verified: bool
    state_exe_sha: str | None
    current_exe_sha: str | None
    trusted_baseline_verified: bool = False
    game_files_verified_vanilla: bool = False

@dataclass(frozen=True)
class Decision:
    action: Action
    reason: str


def decide(e: Evidence) -> Decision:
    if e.gui_state == 'vanilla':
        # A new baseline can be established from the currently verified vanilla
        # archive; the previous backup must not be restored over it.
        return Decision(Action.PATCH_VANILLA, 'vanilla_gui_create_fresh_baseline')
    if e.gui_state == 'patched_1800':
        return Decision(Action.REVALIDATE, 'already_1800_verify_recorded_hash')
    if e.gui_state != 'legacy_1850':
        return Decision(Action.VERIFY_GAME_FILES, 'unknown_gui_verify_distribution_files')
    if not e.backup_present or not e.backup_is_vanilla or not e.legacy_transformation_verified:
        return Decision(Action.VERIFY_GAME_FILES, 'legacy_backup_or_transformation_untrusted')
    if e.state_exe_sha and e.current_exe_sha:
        if e.state_exe_sha.lower() != e.current_exe_sha.lower():
            return Decision(Action.VERIFY_GAME_FILES, 'executable_changed')
        return Decision(Action.UPGRADE_LEGACY, 'legacy_patch_and_executable_verified')
    if e.trusted_baseline_verified and e.current_exe_sha:
        return Decision(Action.UPGRADE_LEGACY, 'independently_verified_baseline')
    return Decision(Action.VERIFY_GAME_FILES, 'missing_exe_fingerprint_requires_vanilla_reset')

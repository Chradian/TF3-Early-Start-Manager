"""One-time, guarded TF3 new-game year index migration after installing 1800 patch."""
from __future__ import annotations

import os
import re
import tempfile
from pathlib import Path

_INDEX = re.compile(rb'(?m)^([ \t]*startYearIndex[ \t]*=[ \t]*)(\d+)([ \t]*,?[ \t]*(?:--[^\r\n]*)?)$')


def migrate_start_year_index(game_root: Path) -> str:
    """Set the initial Early Start selection to 1850 exactly once."""

    DEFAULT_START_YEAR_INDEX = 6

    steam = game_root.resolve().parents[2]

    candidates = sorted(
        (steam / "userdata").glob("*/3493540/local/settings.lua")
    )

    if len(candidates) != 1:
        return (
            "Settings migration skipped: "
            f"expected one Steam settings.lua, found {len(candidates)}"
        )

    path = candidates[0]

    backup = path.with_name(
        "settings.lua.pre_1800_patch_backup"
    )

    # Never overwrite an existing migration backup.
    # This also prevents repeated changes to the user's selection.
    repair_marker = path.with_name("settings.lua.early_start_1850_repair_v111")
    repair_existing = backup.exists() and not repair_marker.exists()
    if backup.exists() and not repair_existing:
        return "Settings migration already performed; selection preserved"

    old = path.read_bytes()

    start = re.search(
        rb"\bnewGameState\s*=\s*\{",
        old
    )

    if start is None:
        return "Settings migration skipped: newGameState not found"

    # newGameState can contain nested tables. Find the matching closing brace
    # instead of stopping at the first nested closing brace.
    depth = 1
    end = None
    for pos in range(start.end(), len(old)):
        if old[pos:pos + 1] == b"{":
            depth += 1
        elif old[pos:pos + 1] == b"}":
            depth -= 1
            if depth == 0:
                end = pos
                break
    if end is None:
        return "Settings migration skipped: incomplete newGameState"
    section = old[start.end():end]
    matches = list(_INDEX.finditer(section))
    if len(matches) != 1:
        return "Settings migration skipped: missing or ambiguous startYearIndex"

    match = matches[0]

    old_index = int(match.group(2))

    if not 1 <= old_index <= 23:
        return f"Settings migration skipped: invalid index {old_index}"
    if repair_existing and old_index != 1:
        return "Existing selection preserved; no default-year repair needed"
    if old_index == DEFAULT_START_YEAR_INDEX:
        return "Settings already selects 1850; no migration necessary"

    new_section = (
        section[:match.start(2)]
        + str(DEFAULT_START_YEAR_INDEX).encode()
        + section[match.end(2):]
    )

    updated = (
        old[:start.end()]
        + new_section
        + old[end:]
    )

    # Abort if TF3 changed the settings during inspection.
    if path.read_bytes() != old:
        return "Settings migration skipped: settings changed during inspection"

    # Create a backup without overwriting an existing file.
    if not backup.exists():
        with backup.open("xb") as stream:
            stream.write(old)
    else:
        # Preserve the current settings independently of the original migration.
        repair_backup = path.with_name("settings.lua.before_1850_repair_v111")
        if repair_backup.exists():
            return "Settings repair skipped: prior repair backup exists"
        with repair_backup.open("xb") as stream:
            stream.write(old)

    temporary = None

    try:
        with tempfile.NamedTemporaryFile(
            dir=path.parent,
            prefix=".settings-1800-",
            suffix=".tmp",
            delete=False
        ) as stream:

            temporary = Path(stream.name)
            stream.write(updated)

        if path.read_bytes() != old:
            return "Settings migration skipped: settings changed before replacement"

        os.replace(temporary, path)
        if repair_existing:
            repair_marker.write_text("1850 default initialized once\n", encoding="ascii")

        return (
            f"Settings startYearIndex initialized: "
            f"{old_index} -> {DEFAULT_START_YEAR_INDEX} (1850)"
        )

    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()

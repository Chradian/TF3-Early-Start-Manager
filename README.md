# TF3 Early Start Manager 1.0.0

Stable source release of TF3 Early Start Manager for Transport Fever 3.

## Requirements

- Windows
- Python 3.11+ recommended
- PySide6 6.x
- Transport Fever 3

Install dependencies:

```powershell
pip install -r requirements.txt
```

Start:

```powershell
python .\main.py
```

## Core features

- Steam, Epic, GOG and Custom TF3 installation discovery
- guarded 1850 start-year patch with backup/revert state
- Vanilla, Mod.IO and Local content scanning with persistent cache
- localized Resource Browser, filtering, previews and timeline overrides
- TF3 Early Start Compatibility Mod generation/update
- 24 mandatory Easy-1850 baseline overrides: 10 vehicles, 9 constructions, 5 warehouses
- 9 UI languages with English content fallback

1.0.0 is a version promotion of the user-tested 0.9.73 RC source. No functional or architectural changes are introduced by this release promotion.

## PyInstaller onedir

The source is packaging-aware. In a frozen Windows build, writable runtime data (`cache`, `logs`, `generated_compatibility_mod`) is stored beside the executable, while bundled read-only resources such as `languages` are loaded from PyInstaller's internal resource directory.

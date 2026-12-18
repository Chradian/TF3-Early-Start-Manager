# TF3 Early Start Manager v1.1.2
### Early Start 1800 | Transport Fever 3 Build 40464 Compatibility Update

Version 1.1.2 brings improved compatibility with **Transport Fever 3 Build 40464**, extending support for historical vehicles, infrastructure, depots, harbors, and warehouses.

This release builds on the stable v1.1.1 foundation and includes important improvements to patch verification, compatibility management, and installation safety.

## 🚂 What's New

### Early Start from 1800
- Start new Transport Fever 3 games as early as **1800**.
- Extended start-year selection.
- Automatic game installation and build detection.
- Improved compatibility with TF3 Build 40464.

### Historical Vehicles & Infrastructure
- Updated Era A vehicle compatibility.
- Early availability for historical vehicles.
- Updated railway stations and depots.
- Support for Era A infrastructure and level crossings.
- Bus and tram depots available from 1800.

### ⚓ Harbors
- Small and large harbors available from 1800.
- Seven harbor extension modules updated using `loadModule`.
- Improved compatibility with historical infrastructure availability.

### 🏭 Warehouses
- Warehouses available from 1800.
- Five warehouse extension modules updated using `loadModule`.
- Fixed missing warehouse extensions.
- Removed duplicate warehouse extension resources.

## 🛠️ Improvements & Fixes

- **FIX10:** Improved game build detection using `SDL2.dll`.
- **FIX12:** Removed duplicate warehouse module copies.
- **FIX13:** Added safer Compatibility Mod installation with backup and rollback.
- **FIX17:** Updated seven harbor extension modules.
- **FIX18:** Corrected build verification.
- **FIX19:** Updated five warehouse extension modules.

These improvements preserve the established Early Start functionality while adapting the manager to changes introduced in TF3 Build 40464.

## 🛡️ Safety & Recovery

- Game resource verification before patching.
- Backup and restoration of modified GUI resources.
- Compatibility Mod installation with rollback protection.
- Improved detection of game updates and compatibility changes.
- No modification of the Transport Fever 3 executable.

## ⚠️ Known Limitation: Map Editor

The Map Editor calendar does not yet reliably support setting dates before 1900.

Although the graphical year selector can be extended to 1800, the game engine does not consistently apply these dates through the existing command system.

**Full Map Editor support for 1800 is planned for v1.1.3.**

This limitation does not affect the established new-game Early Start functionality.

## 💻 Compatibility

- **Operating System:** Windows 10/11 x64
- **Game:** Transport Fever 3
- **Reference Build:** 40464
- **Tested Platform:** Steam
- **Application Version:** 1.1.2

Other storefronts and platforms require additional testing.

## 📦 Installation

1. Download the Windows ZIP attached to this release.
2. Extract the complete archive to a folder of your choice.
3. Launch the TF3 Early Start Manager executable.
4. Let the manager detect your Transport Fever 3 installation.
5. Install or verify the Early Start patch.
6. Generate or update the Early Start Compatibility Mod.
7. Start Transport Fever 3.

**Important:** Do not run the application directly from inside the ZIP archive. Keep the executable and its `_internal` directory together.

After a Transport Fever 3 update, always verify patch compatibility before continuing an Early Start game.

---

### 🔜 Next: v1.1.3

Development will focus on enabling the Map Editor to set calendar years before 1900, including 1800, while preserving all working v1.1.2 features.

**Thank you for supporting TF3 Early Start Manager!**

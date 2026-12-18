# TF3 Early Start Manager

**Start Transport Fever 3 in 1800 and manage Early Start compatibility without manually editing game files.**

TF3 Early Start Manager is a portable Windows application for starting Transport Fever 3 earlier than its standard starting period.

It manages the required game-resource patch, generates a separate Early Start Compatibility Mod, and provides resource inspection and diagnostics.

Changes to game resources are guarded by verification, backup, and restore mechanisms.

- **Current version:** 1.1.2
- **Target game build:** Transport Fever 3 Build 40464
- **Platform:** Windows 10/11 x64
- **Tested with:** Transport Fever 3 on Steam
- **License:** GNU GPL v3.0
- **Next development target:** v1.1.3, Map Editor calendar support before 1900

[English](#english) | [Deutsch](#deutsch)

---

# English

## Features in v1.1.2

### Early Start from 1800

- Extend new-game start-year selection down to **1800**.
- Automatic Transport Fever 3 installation detection.
- Game build detection and verification via `SDL2.dll`.
- Support for Transport Fever 3 Build 40464.
- Safe Early Start GUI patch with backup and restore.
- Automatic Early Start Compatibility Mod generation and updates.
- Compatibility diagnostics and patch-state verification.

### Compatibility with TF3 Build 40464

Version 1.1.2 includes compatibility updates for the revised game resources introduced with Build 40464.

**Historical vehicles**
- Early Era A vehicle availability.
- Historical vehicle introduction dates.
- Compatibility overrides for early transportation.

**Stations and infrastructure**
- Early railway stations.
- Era A infrastructure.
- Railway depots.
- Level crossings.
- Bus depots available from 1800.
- Tram depots available from 1800.

**Harbors**
- Small harbors available from 1800.
- Large harbors available from 1800.
- Seven harbor extension modules adjusted through `loadModule`.

**Warehouses**
- Warehouses available from 1800.
- Five warehouse extension modules adjusted through `loadModule`.
- Prevention of duplicate warehouse extension resources.

These changes are based on the v1.1.2 source and the project's reported in-game tests.

Not every feature, game distribution, or combination of mods has been independently validated.

### Resource Browser

Advanced Mode includes a Resource Browser for inspecting discovered Transport Fever 3 content.

Supported content sources:

- Transport Fever 3 Vanilla resources
- Mod.io mods
- Locally installed mods

Features include:

- Resource classification and filtering.
- Resource previews.
- Historical availability information.
- Timeline overrides.
- Persistent scan cache.
- Compatibility diagnostics.

### Easy Mode and Advanced Mode

**Easy Mode**

Designed for normal Early Start use:

- TF3 installation status.
- Game build verification.
- Early Start patch status.
- Compatibility Mod status.
- Compatibility warnings.
- Game launching.

**Advanced Mode**

Provides additional functionality:

- Resource Browser.
- Detailed resource inspection.
- Availability adjustments.
- Compatibility management.
- Diagnostic tools.

### Additional Features

- Portable Windows application.
- Multi-language user interface.
- English language fallback.
- Integrated logging.
- Persistent resource cache.
- Backup and recovery mechanisms.
- Compatibility Mod installation with guarded replacement and rollback.

---

## Download

Download the latest packaged Windows version from the repository's Releases section:

[GitHub Releases](https://github.com/Chradian/TF3-Early-Start-Manager/releases)

### Installation

1. Download the **v1.1.2 Windows ZIP** when available in Releases.
2. Extract the complete ZIP archive to a folder of your choice.
3. Start the TF3 Early Start Manager executable.
4. Let the manager detect your Transport Fever 3 installation.
5. Check the detected game build and compatibility status.
6. Install the Early Start patch and generate or update the Compatibility Mod as needed.
7. Start Transport Fever 3 through the manager or your game platform.

**Important:** Do not run the executable directly from inside the ZIP archive.

Keep the executable together with its `_internal` directory.

The packaged Windows version does not require a separate Python installation.

---

## What the Manager Changes

TF3 Early Start Manager modifies selected game GUI resources to enable earlier starting dates.

It also generates a separate Early Start Compatibility Mod containing availability overrides for historical vehicles and infrastructure.

The manager is designed to keep these modifications manageable and reversible.

### Safety Mechanisms

- Verification of original game resources.
- Game build verification.
- Backup before modifying game resources.
- Patch-state validation.
- Restoration of original game resources.
- Compatibility Mod installation with backup and rollback.
- Detection of game updates that may invalidate existing patches.

The manager does **not** modify `tf3.exe`.

### Important

A Transport Fever 3 update may replace or modify resources used by the Early Start patch.

After a game update:

1. Open TF3 Early Start Manager.
2. Check the reported game build.
3. Verify the Early Start patch status.
4. Update the Compatibility Mod if required.

Keeping independent backups of important savegames is strongly recommended.

---

## Compatibility

### Documented Reference Configuration

| Platform / Store | Status |
|---|---|
| Windows 10/11 x64 | Supported |
| Steam | Tested |
| Transport Fever 3 Build 40464 | v1.1.2 reference build |
| New-game Early Start 1800 | Tested |
| Portable Windows application | Supported |

### Additional Testing Wanted

| Platform / Store | Status |
|---|---|
| Epic Games Store | Testing wanted |
| GOG | Testing wanted |
| Linux | No packaged release |
| macOS | No packaged release |

Installation detection for additional storefronts is implemented, but v1.1.2 has primarily been validated with the Steam version.

---

## Known Limitation: Map Editor Calendar

**Starting a new game in 1800 and setting the Map Editor calendar to 1800 are separate features.**

Version 1.1.2 includes experimental work related to the Map Editor calendar.

The graphical year selector can be extended below 1900.

However, the game engine does not reliably apply years before 1900 through the current date-command path.

Therefore, **Map Editor calendar support before 1900 is not a completed feature in v1.1.2.**

### Planned for v1.1.3

The next development version will investigate the complete date-setting process:

- `CalendarEditorDateControl`
- `CalendarEditor`
- `engine_react_util.useStepState()`
- `api.type.Date.new()`
- `api.cmd.makeGameSetDateCmd()`

The objective is to enable the Map Editor to set the actual game calendar to 1800 or other supported years before 1900.

Development will focus on a narrowly scoped fix while preserving existing v1.1.2 functionality.

Direct modification of the game executable or savegames is not planned.

---

## Build from Source

### Requirements

- Windows
- Python 3.11+ recommended
- PySide6
- Transport Fever 3

Install dependencies:

```powershell
python -m pip install -r requirements.txt
```

Start the application:

```powershell
python .\main.py
```

### Windows Packaging

The project includes:

- `requirements-build.txt`
- `build_release.ps1`
- `TF3 Early Start Manager.spec`

The application uses PyInstaller for portable Windows builds.

In a packaged build, writable runtime data is stored beside the executable:

- `cache`
- `logs`
- `generated_compatibility_mod`

Bundled read-only resources are loaded from the packaged resource directory.

---

## A Note to Modders

TF3 Early Start Manager is intended to encourage historically accurate content for the early railway era.

Modders are encouraged to use real introduction and retirement years, including dates before 1900.

Moving historical vehicles to 1900 simply to fit the default game timeline should not be necessary when appropriate Early Start compatibility is available.

New content and ports of suitable Transport Fever and Transport Fever 2 mods are welcome, including:

- Early locomotives.
- Historical passenger coaches.
- Horse-drawn vehicles.
- Early railway stations.
- Depots and infrastructure.
- Historical transport buildings.

Where practical, vehicle specifications should reflect the real-world prototype.

This includes:

- Availability dates.
- Power.
- Weight.
- Tractive effort.
- Maximum speed.

The goal is to make the railway era before 1900 a richer part of Transport Fever 3.

---

## Reporting Issues

Please create a GitHub Issue and include:

- TF3 Early Start Manager version.
- Transport Fever 3 build number.
- Store or platform.
- Windows version.
- Expected behavior.
- Actual behavior.
- Steps to reproduce the issue.
- Relevant diagnostic log excerpts.

Remove personal information and sensitive local paths from logs before uploading them.

[Report an Issue](https://github.com/Chradian/TF3-Early-Start-Manager/issues)

---

# Deutsch

## TF3 Early Start Manager

**Transport Fever 3 bereits im Jahr 1800 starten und historische Fahrzeuge sowie Infrastruktur automatisch verfügbar machen.**

TF3 Early Start Manager ist eine portable Windows-Anwendung, mit der Transport Fever 3 deutlich früher als im regulären Startzeitraum begonnen werden kann.

Der Manager übernimmt die notwendigen Anpassungen an den Spielressourcen und erstellt einen separaten Early Start Compatibility Mod.

Zusätzlich bietet er einen Ressourcenbrowser, Diagnosefunktionen sowie Backup- und Wiederherstellungsmechanismen.

### Aktuelle Version

- **Version:** 1.1.2
- **Unterstützter Referenz-Build:** Transport Fever 3 Build 40464
- **Plattform:** Windows 10/11 x64
- **Getestet mit:** Steam-Version von Transport Fever 3
- **Lizenz:** GNU GPL v3.0
- **Nächstes Entwicklungsziel:** v1.1.3, Karteneditor ab 1800

---

## Funktionen in v1.1.2

### Spielstart ab 1800

- Erweiterung der Startjahrauswahl für neue Spiele bis **1800**.
- Automatische Erkennung der Transport-Fever-3-Installation.
- Build-Erkennung und Verifizierung über `SDL2.dll`.
- Unterstützung für Transport Fever 3 Build 40464.
- Abgesicherter GUI-Patch mit Backup und Wiederherstellung.
- Automatische Erstellung und Aktualisierung des Early Start Compatibility Mods.
- Diagnosefunktionen und Überprüfung des Patch-Zustands.

### Kompatibilität mit TF3 Build 40464

Version 1.1.2 berücksichtigt die geänderten Spielressourcen aus Build 40464.

**Historische Fahrzeuge**
- Frühere Verfügbarkeit von Era-A-Fahrzeugen.
- Historische Einführungsjahre.
- Kompatibilitätsanpassungen für frühe Transportmittel.

**Bahnhöfe und Infrastruktur**
- Frühe Bahnhöfe.
- Era-A-Infrastruktur.
- Eisenbahndepots.
- Bahnübergänge.
- Busdepots ab 1800.
- Tramdepots ab 1800.

**Häfen**
- Kleine Häfen ab 1800.
- Große Häfen ab 1800.
- Sieben über `loadModule` angepasste Hafen-Erweiterungsmodule.

**Warehouses**
- Warehouses ab 1800.
- Fünf über `loadModule` angepasste Erweiterungsmodule.
- Vermeidung doppelter Warehouse-Erweiterungsressourcen.

Die Angaben beruhen auf dem v1.1.2-Quellstand und den dokumentierten Ingame-Tests.

Nicht jede Funktion, Vertriebsplattform oder Mod-Kombination wurde unabhängig getestet.

---

## Ressourcenbrowser

Im Advanced Mode steht ein Ressourcenbrowser zur Verfügung.

Unterstützte Quellen:

- Vanilla-Ressourcen von Transport Fever 3.
- Mod.io-Mods.
- Lokal installierte Mods.

Funktionen:

- Ressourcenklassifizierung.
- Filtermöglichkeiten.
- Vorschaubilder.
- Historische Verfügbarkeitszeiträume.
- Timeline-Overrides.
- Persistenter Scan-Cache.
- Kompatibilitätsdiagnose.

---

## Easy Mode und Advanced Mode

### Easy Mode

Für die reguläre Nutzung:

- Status der TF3-Installation.
- Überprüfung des Spiel-Builds.
- Status des Early-Start-Patches.
- Status des Compatibility Mods.
- Kompatibilitätswarnungen.
- Spielstart.

### Advanced Mode

Für erweiterte Funktionen:

- Ressourcenbrowser.
- Detaillierte Ressourcenanalyse.
- Anpassung von Verfügbarkeitszeiträumen.
- Kompatibilitätsverwaltung.
- Diagnosewerkzeuge.

---

## Download und Installation

Die aktuelle Windows-Version kann über die GitHub-Releases heruntergeladen werden:

[GitHub Releases](https://github.com/Chradian/TF3-Early-Start-Manager/releases)

### Installation

1. Das **Windows-ZIP für v1.1.2** herunterladen, sobald es unter Releases verfügbar ist.
2. Das ZIP vollständig in einen Ordner entpacken.
3. Die TF3 Early Start Manager EXE starten.
4. Die TF3-Installation automatisch erkennen lassen.
5. Den erkannten Build und Kompatibilitätsstatus prüfen.
6. Den Early-Start-Patch installieren und bei Bedarf den Compatibility Mod erstellen oder aktualisieren.
7. Transport Fever 3 über den Manager oder die Spieleplattform starten.

**Wichtig:** Die Anwendung nicht direkt aus dem ZIP-Archiv starten.

Die EXE und der Ordner `_internal` müssen zusammenbleiben.

Für die fertige Windows-Version ist keine separate Python-Installation erforderlich.

---

## Sicherheit und Wiederherstellung

Der Manager verändert ausgewählte GUI-Ressourcen des Spiels und erstellt einen separaten Compatibility Mod.

Die Änderungen werden durch verschiedene Sicherheitsmechanismen abgesichert.

### Sicherheitsfunktionen

- Überprüfung der Originalressourcen.
- Build-Verifizierung.
- Backup vor Änderungen.
- Validierung des Patch-Zustands.
- Wiederherstellung der Originalressourcen.
- Abgesicherte Compatibility-Mod-Installation.
- Rollback bei Installationsfehlern.
- Erkennung relevanter Änderungen nach Spielupdates.

Die Datei `tf3.exe` wird nicht verändert.

### Wichtig bei TF3-Updates

Ein Update von Transport Fever 3 kann bereits gepatchte Ressourcen ersetzen oder verändern.

Nach einem Spielupdate:

1. TF3 Early Start Manager öffnen.
2. Den erkannten Spiel-Build prüfen.
3. Den Early-Start-Patch überprüfen.
4. Bei Bedarf den Compatibility Mod aktualisieren.

Wichtige Spielstände sollten zusätzlich unabhängig gesichert werden.

---

## Kompatibilität

### Dokumentierter Referenzstand

| Plattform / Store | Status |
|---|---|
| Windows 10/11 x64 | Unterstützt |
| Steam | Getestet |
| Transport Fever 3 Build 40464 | Referenz-Build für v1.1.2 |
| Neues Spiel ab 1800 | Getestet |
| Portable Windows-Anwendung | Unterstützt |

### Weitere Tests erwünscht

| Plattform / Store | Status |
|---|---|
| Epic Games Store | Tests erwünscht |
| GOG | Tests erwünscht |
| Linux | Keine fertige Version |
| macOS | Keine fertige Version |

Die Installationserkennung für weitere Vertriebsplattformen ist implementiert.

Die bisherigen Tests für v1.1.2 konzentrieren sich auf die Steam-Version.

---

## Bekannte Einschränkung: Karteneditor

**Ein neues Spiel im Jahr 1800 zu starten ist nicht dasselbe wie das Kalenderjahr im Karteneditor auf 1800 zu setzen.**

Version 1.1.2 enthält experimentelle Entwicklungen für den Karteneditor.

Die grafische Jahresauswahl kann auf Jahre vor 1900 erweitert werden.

Allerdings übernimmt die Spiel-Engine diese Jahreswerte über den bisherigen Datums-Command nicht zuverlässig.

Deshalb ist **die Kalenderfunktion des Karteneditors für Jahre vor 1900 in v1.1.2 noch nicht fertiggestellt.**

### Geplant für v1.1.3

In der nächsten Entwicklungsversion soll der vollständige Ablauf der Datumsänderung untersucht werden:

- `CalendarEditorDateControl`
- `CalendarEditor`
- `engine_react_util.useStepState()`
- `api.type.Date.new()`
- `api.cmd.makeGameSetDateCmd()`

Ziel ist es, im Karteneditor das tatsächliche Kalenderjahr auf 1800 oder andere unterstützte Jahre vor 1900 setzen zu können.

Dabei sollen alle funktionierenden Features aus v1.1.2 erhalten bleiben.

Direkte Änderungen an der Spiel-EXE oder Manipulationen von Spielständen sind nicht vorgesehen.

---

## Aus dem Quellcode starten

### Voraussetzungen

- Windows
- Python 3.11+ empfohlen
- PySide6
- Transport Fever 3

Abhängigkeiten installieren:

```powershell
python -m pip install -r requirements.txt
```

Anwendung starten:

```powershell
python .\main.py
```

### Windows-Build

Das Projekt enthält:

- `requirements-build.txt`
- `build_release.ps1`
- `TF3 Early Start Manager.spec`

Für die portable Windows-Version wird PyInstaller verwendet.

Beschreibbare Laufzeitdaten werden neben der EXE gespeichert:

- `cache`
- `logs`
- `generated_compatibility_mod`

Mitgelieferte schreibgeschützte Ressourcen werden aus dem Anwendungspaket geladen.

---

## Hinweis für Modder

TF3 Early Start Manager soll die Entwicklung historisch korrekter Inhalte für die frühe Eisenbahnepoche unterstützen.

Modder werden ermutigt, reale Einführungs- und Ausmusterungsjahre zu verwenden, auch wenn diese deutlich vor 1900 liegen.

Historische Fahrzeuge sollten nicht künstlich auf 1900 verschoben werden müssen, nur um in die reguläre TF3-Zeitleiste zu passen.

Besonders willkommen sind:

- Frühe Dampflokomotiven.
- Historische Personenwagen.
- Pferdegezogene Fahrzeuge.
- Frühe Bahnhöfe.
- Historische Depots.
- Infrastruktur aus der frühen Eisenbahnepoche.

Soweit möglich, sollten auch technische Fahrzeugdaten dem historischen Vorbild entsprechen.

Dazu gehören:

- Verfügbarkeitsjahre.
- Leistung.
- Gewicht.
- Zugkraft.
- Höchstgeschwindigkeit.

Das Ziel ist eine vielfältigere und historisch glaubwürdigere Eisenbahnepoche vor 1900 in Transport Fever 3.

---

## Fehler melden

Fehler und Kompatibilitätsprobleme können über GitHub Issues gemeldet werden.

Bitte folgende Informationen angeben:

- Version des TF3 Early Start Managers.
- Transport-Fever-3-Build.
- Store beziehungsweise Plattform.
- Windows-Version.
- Erwartetes Verhalten.
- Tatsächliches Verhalten.
- Schritte zur Reproduktion.
- Relevante Log-Auszüge.

Persönliche Informationen und sensible lokale Pfade sollten vor dem Hochladen entfernt werden.

[Fehler auf GitHub melden](https://github.com/Chradian/TF3-Early-Start-Manager/issues)

---

## License / Lizenz

This project is licensed under the GNU General Public License v3.0.

Dieses Projekt steht unter der GNU General Public License v3.0.

TF3 Early Start Manager is an independent community project and is not affiliated with the developers or publishers of Transport Fever 3.

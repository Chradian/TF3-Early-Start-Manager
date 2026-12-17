# TF3 Early Start Manager - ! not compatible with latest build: new version is in development !

**Start Transport Fever 3 in 1800 and manage Early Start compatibility without manually editing game files.**

TF3 Early Start Manager is a community-made Windows tool for players who want to explore the early railway era. It manages the new-game start-year patch, generates a separate Compatibility Mod, scans game resources and provides backup and recovery safeguards.

**Current public release:** v1.1.1  
**Validated TF3 build:** 40444 (Steam)  
**Platform:** Windows 10/11 x64  
**License:** GNU GPL v3.0

[English](#english) | [Deutsch](#deutsch) | [Changelog](CHANGELOG.md) | [Releases](https://github.com/Chradian/TF3-Early-Start-Manager/releases) | [Issues](https://github.com/Chradian/TF3-Early-Start-Manager/issues)

---

# English

## Features

- **Start a new Transport Fever 3 game in 1800**, instead of the original starting period.
- **Easy Mode** for straightforward patch installation, status checks and launching the game.
- **Advanced Mode** with resource scanning, a Resource Browser and detailed diagnostics.
- Automatic detection of TF3 installations, with additional store support available for community testing.
- Guarded start-year GUI patch with backups, verification, recovery and restore functionality.
- Automatic generation and installation of the **Early Start Compatibility Mod**.
- Early-era availability adjustments for selected vehicles, depots, stations, warehouses, railway crossings and other infrastructure.
- In-game compatibility notifications for mismatched or unverified TF3 builds.
- Native in-game Compatibility Mod details, cover image and German/English description.
- Multilingual manager interface, logging and persistent resource cache.
- Portable Windows release, with no separate Python installation required.

## Download and installation

1. Open the [Releases page](https://github.com/Chradian/TF3-Early-Start-Manager/releases) and download the **v1.1.1 Windows x64 ZIP**.
2. Extract the **entire** ZIP into a folder of your choice. Do not launch the EXE from inside the archive.
3. Keep `TF3 Early Start Manager.exe` and its `_internal` folder together.
4. Start the manager and select or confirm your TF3 installation.
5. Scan game content if requested, then install the Early Start patch and generate/install the Compatibility Mod.
6. Make sure the generated Compatibility Mod is enabled for the intended game or save.
7. Start TF3 normally or through the manager and select **1800** when creating a new game.

The manager stores writable runtime data such as caches and logs beside the application. The Windows release is portable and does not require a separate Python or PySide6 installation.

## What the manager changes

The solution consists of **two separate components**:

1. **Start-year patch:** Adjusts TF3's new-game year selection. The manager maintains backup, patch-state and restore safeguards.
2. **Compatibility Mod:** Adjusts the availability of required early-era resources at runtime. It is generated for the selected installation and must be enabled in-game.

Installing only the Compatibility Mod does **not** add 1800 to the new-game menu. Conversely, installing only the start-year patch does not guarantee that all early-era resources are available.

### After a TF3 update

TF3 updates can replace or change files used by Early Start. **Open the manager, check the patch and build status, and regenerate/reinstall the Compatibility Mod as appropriate.** Keep backups of important savegames. Do not force a patch onto an unknown or unverified game installation.

**Build compatibility:** v1.1.1 is validated against **TF3 build 40444**. A detected build is not automatically a supported build. Other or preview builds are not declared compatible simply because the manager can identify them. The generated mod includes an in-game warning for a build mismatch or an unverified build state. This warning is not a guarantee that every unsupported build can start successfully.

## Compatibility and community testing

| Environment | Status |
| --- | --- |
| Windows 10/11 x64 | Supported platform |
| Steam, TF3 build 40444 | Validated baseline |
| Epic Games Store | Community testing welcome |
| GOG | Community testing welcome |
| Other TF3 builds, including previews | Not validated; review after official updates |
| Linux / macOS | No packaged release |

Please report reproducible problems in [GitHub Issues](https://github.com/Chradian/TF3-Early-Start-Manager/issues). Include the manager version, TF3 build, storefront, steps to reproduce, expected versus actual result, and relevant log excerpts. **Remove personal paths and other sensitive information** before sharing logs.

## Resource Browser and modes

**Easy Mode** focuses on installation status, patching, Compatibility Mod setup and launching TF3. **Advanced Mode** provides scanning and inspection of vanilla resources, Mod.io content and locally installed mods, plus detailed diagnostics and timeline controls. The normal Early Start workflow does not require manual editing of resource files.

## A note to modders

The project aims to encourage historically plausible content for the early railway era. Where possible, use real introduction and retirement years instead of moving early vehicles to 1900 just to fit the default game timeline. Suitable locomotives, coaches, horse-drawn transport, depots, stations and infrastructure can enrich gameplay before 1900. Vehicle properties should reflect the historical prototype where practical.

## Building from source

The repository contains Python source code, language resources, assets, a PyInstaller spec and `build_release.ps1` for Windows release packaging. Install the dependencies listed in `requirements.txt` and `requirements-build.txt` in a suitable Python environment. Use the PowerShell build script for the packaged Windows version. The script checks that the application icon and Mod Browser cover are included.

Run available automated regression tests from the project root with:

```powershell
python -m unittest discover -s tests -v
```

Automated checks complement, but do not replace, real Windows and TF3 in-game testing.

## Release history

See [CHANGELOG.md](CHANGELOG.md) for the changes in **v1.1.1** and the original **v1.0.0** release. Intermediate development/test builds are not listed as public releases.

---

# Deutsch

## Funktionen

- **Neue Spiele in Transport Fever 3 bereits 1800 starten**, statt erst im regulären Startzeitraum.
- **Easy Mode** für Patch-Installation, Statusprüfung und Spielstart.
- **Advanced Mode** mit Ressourcen-Scan, Resource Browser und detaillierter Diagnose.
- Automatische Erkennung von TF3-Installationen; weitere Stores können von der Community getestet werden.
- Abgesicherter Startjahr-Patch mit Backup, Verifizierung, Recovery und Wiederherstellung.
- Automatische Erstellung und Installation des **Early Start Compatibility Mods**.
- Frühere Verfügbarkeit ausgewählter Fahrzeuge, Depots, Stationen, Lagerhäuser, Bahnübergänge und weiterer Infrastruktur.
- Ingame-Benachrichtigungen bei abweichenden oder nicht verifizierten TF3-Builds.
- Native Mod-Detailansicht mit Cover und deutsch-englischer Beschreibung.
- Mehrsprachige Oberfläche, Logging und persistenter Ressourcen-Cache.
- Portable Windows-Version ohne separate Python-Installation.

## Download und Installation

1. Auf der [Releases-Seite](https://github.com/Chradian/TF3-Early-Start-Manager/releases) das **Windows-x64-ZIP für v1.1.1** herunterladen.
2. Das ZIP **vollständig** in einen beliebigen Ordner entpacken. Die EXE nicht direkt aus dem Archiv starten.
3. `TF3 Early Start Manager.exe` und den Ordner `_internal` zusammenlassen.
4. Den Manager starten und die TF3-Installation bestätigen oder auswählen.
5. Falls erforderlich, die Spielinhalte scannen. Danach den Early-Start-Patch und den Compatibility Mod installieren bzw. generieren.
6. Sicherstellen, dass der generierte Compatibility Mod für das gewünschte Spiel bzw. den Spielstand aktiviert ist.
7. TF3 normal oder über den Manager starten und bei einem neuen Spiel **1800** auswählen.

Der Manager legt beschreibbare Laufzeitdaten wie Cache und Logs neben der Anwendung ab. Die portable Windows-Version benötigt keine separate Installation von Python oder PySide6.

## Was der Manager verändert

Die Lösung besteht aus **zwei getrennten Komponenten**:

1. **Startjahr-Patch:** Passt die Jahresauswahl beim Erstellen neuer Spiele an. Der Manager sichert den Zustand und bietet Backup- und Wiederherstellungsfunktionen.
2. **Compatibility Mod:** Passt die Verfügbarkeit notwendiger Ressourcen für die frühe Epoche zur Laufzeit an. Er wird für die ausgewählte Installation generiert und muss im Spiel aktiviert sein.

Der Compatibility Mod allein fügt **1800 nicht zur Startjahrauswahl** hinzu. Umgekehrt garantiert der Startjahr-Patch allein nicht die Verfügbarkeit aller frühen Ressourcen.

### Nach einem TF3-Update

Updates können Dateien verändern oder ersetzen, die der Early Start Manager verwendet. **Deshalb den Manager öffnen, Patch- und Build-Status prüfen und den Compatibility Mod bei Bedarf neu generieren/installieren.** Wichtige Spielstände sollten zusätzlich gesichert werden. Unbekannte oder nicht verifizierte Installationen dürfen nicht durch erzwungenes Patchen überschrieben werden.

**Build-Kompatibilität:** v1.1.1 ist gegen **TF3-Build 40444** verifiziert. Ein erkannter Build ist nicht automatisch ein unterstützter Build. Andere oder Preview-Builds gelten nicht allein deshalb als kompatibel, weil sie erkannt werden. Der generierte Mod kann bei Build-Abweichungen oder fehlender Verifizierung eine Ingame-Warnung anzeigen. Diese Warnung garantiert nicht, dass jeder nicht unterstützte Build erfolgreich startet.

## Kompatibilität und Community-Tests

| Umgebung | Status |
| --- | --- |
| Windows 10/11 x64 | Unterstützte Plattform |
| Steam, TF3-Build 40444 | Verifizierte Basis |
| Epic Games Store | Community-Tests erwünscht |
| GOG | Community-Tests erwünscht |
| Andere TF3-Builds, einschließlich Previews | Nicht verifiziert; Prüfung nach offiziellen Updates |
| Linux / macOS | Kein fertiges Release-Paket |

Reproduzierbare Fehler bitte über [GitHub Issues](https://github.com/Chradian/TF3-Early-Start-Manager/issues) melden. Hilfreich sind Manager-Version, TF3-Build, Store, Schritte zur Reproduktion, erwartetes und tatsächliches Verhalten sowie relevante Logauszüge. **Persönliche Pfade und sensible Informationen vor dem Teilen entfernen.**

## Resource Browser und Modi

Der **Easy Mode** konzentriert sich auf Installationsstatus, Patchen, Compatibility Mod und Spielstart. Der **Advanced Mode** bietet Scans und Einsicht in Vanilla-Ressourcen, Mod.io-Inhalte und lokale Mods sowie detaillierte Diagnosen und Zeitleisten-Anpassungen. Für den normalen Early-Start-Betrieb ist keine manuelle Bearbeitung von Ressourcendateien nötig.

## Hinweis für Modder

Das Projekt soll historisch plausiblen Content für die frühe Eisenbahnepoche fördern. Nach Möglichkeit sollten echte Einführungs- und Ausmusterungsjahre verwendet werden, statt Fahrzeuge nur wegen des Standardzeitraums pauschal auf 1900 zu verschieben. Passende Lokomotiven, Wagen, Pferdefuhrwerke, Depots, Stationen und Infrastruktur bereichern die Zeit vor 1900. Technische Fahrzeugdaten sollten sich, soweit praktikabel, am historischen Vorbild orientieren.

## Aus dem Sourcecode bauen

Das Repository enthält Python-Quellcode, Sprachdateien, Assets, eine PyInstaller-Spec und `build_release.ps1` für Windows-Release-Builds. Die Abhängigkeiten stehen in `requirements.txt` und `requirements-build.txt`. Für das fertige Windows-Paket dient das PowerShell-Build-Skript. Es prüft unter anderem, ob das Anwendungsicon und das Mod-Browser-Cover eingebunden sind.

Vorhandene Regressionstests können im Projektverzeichnis so gestartet werden:

```powershell
python -m unittest discover -s tests -v
```

Automatisierte Tests ergänzen die tatsächlichen Windows- und TF3-Ingame-Tests, ersetzen sie aber nicht.

## Versionshistorie

Die Änderungen von **v1.1.1** und der ursprünglichen **v1.0.0** stehen in der [CHANGELOG.md](CHANGELOG.md). Zwischenstände aus der Entwicklung werden nicht als öffentliche Releases aufgeführt.

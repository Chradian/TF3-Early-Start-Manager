# Changelog / Änderungsprotokoll

All notable changes to TF3 Early Start Manager are documented here. Only public releases are listed; intermediate test builds such as 1.1.0 are omitted.

Alle wesentlichen Änderungen am TF3 Early Start Manager werden hier dokumentiert. Aufgeführt sind nur öffentliche Releases; Zwischenversionen wie 1.1.0 werden ausgelassen.

---

## English

### [1.1.1] - Early Start 1800, compatibility and stability

#### Added
- Extended the new-game starting year to **1800** (previously 1850).
- Expanded early-era compatibility adjustments for vehicles, depots, stations, warehouses and infrastructure, including railway crossings.
- Added an in-game compatibility notification for mismatched or unverified TF3 builds.
- Separated the **detected TF3 build** from the **validated supported build**. The currently validated baseline is **40444**; newer or preview builds are not automatically considered supported.
- Added native in-game Compatibility Mod details, cover artwork and bilingual German/English description.
- Added automated regression checks for key compatibility, installation, recovery and cache scenarios.
- Updated the application icon and branding.

#### Fixed and improved
- Improved patch-state validation, backup/recovery handling and upgrades from older Early Start installations.
- Improved mandatory resource handling and compatibility-mod generation for an 1800 start.
- Improved resource scanning, cache checks, localization fallback and diagnostic logging.
- Added release-build checks to ensure the Mod Browser cover is packaged.

#### Compatibility notes
- **Validated TF3 build:** 40444. Other builds may trigger an in-game warning until separately verified.
- After a TF3 update, verify the installation and regenerate the Compatibility Mod using the manager.
- The Compatibility Mod must be enabled for Early Start games; the manager's start-year patch is a separate component.

### [1.0.0] - Initial public release

- Enabled starting Transport Fever 3 in **1850**.
- Introduced Easy Mode and Advanced Mode with a Resource Browser.
- Added automatic TF3 installation detection and Compatibility Mod generation.
- Added guarded GUI patching, backup, verification and restore functionality.
- Added a multilingual interface, logging and portable Windows distribution.

---

## Deutsch

### [1.1.1] - Frühstart ab 1800, Kompatibilität und Stabilität

#### Neu
- Frühestes Startjahr für neue Spiele auf **1800** erweitert (zuvor 1850).
- Anpassungen für frühe Fahrzeuge, Depots, Stationen, Lagerhäuser und Infrastruktur einschließlich Bahnübergängen erweitert.
- Ingame-Benachrichtigung bei abweichenden oder nicht verifizierten TF3-Builds ergänzt.
- **Erkannten TF3-Build** und **verifizierten unterstützten Build** getrennt. Aktuell ist **40444** die geprüfte Basis; neuere oder Preview-Builds gelten nicht automatisch als unterstützt.
- Native Mod-Detailansicht mit Cover und zweisprachiger Beschreibung (Deutsch/Englisch) ergänzt.
- Automatisierte Regressionstests für wichtige Kompatibilitäts-, Installations-, Recovery- und Cache-Fälle ergänzt.
- Anwendungsicon und Branding überarbeitet.

#### Fehlerbehebungen und Verbesserungen
- Patch-State-Prüfung, Backup-/Recovery-Verhalten und Upgrades älterer Early-Start-Installationen verbessert.
- Behandlung verpflichtender Ressourcen und Generierung des Compatibility Mods für den Start ab 1800 verbessert.
- Ressourcen-Scan, Cache-Prüfungen, Lokalisierungs-Fallback und Diagnose-Logging verbessert.
- Release-Build-Prüfungen für das Mod-Browser-Cover ergänzt.

#### Kompatibilitätshinweise
- **Verifizierter TF3-Build:** 40444. Andere Builds können bis zu einer gesonderten Prüfung eine Ingame-Warnung auslösen.
- Nach einem TF3-Update die Installation überprüfen und den Compatibility Mod mit dem Manager neu generieren.
- Für Early-Start-Spielstände muss der Compatibility Mod aktiviert sein. Der Startjahr-Patch des Managers ist eine separate Komponente.

### [1.0.0] - Erste öffentliche Version

- Spielstart in Transport Fever 3 ab **1850** ermöglicht.
- Easy Mode und Advanced Mode mit Resource Browser eingeführt.
- Automatische TF3-Installationserkennung und Generierung des Compatibility Mods ergänzt.
- Abgesichertes GUI-Patching mit Backup, Verifizierung und Wiederherstellung eingeführt.
- Mehrsprachige Oberfläche, Logging und portable Windows-Version bereitgestellt.

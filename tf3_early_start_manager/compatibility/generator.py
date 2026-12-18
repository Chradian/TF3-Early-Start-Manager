from __future__ import annotations
from tf3_early_start_manager.version import APP_VERSION
from tf3_early_start_manager.paths import RESOURCE_ROOT

import json
import logging
import os
import re
import shutil
import tempfile
import time
import zipfile
from collections.abc import Iterable
from pathlib import Path

from tf3_early_start_manager.models import Resource

LOGGER = logging.getLogger("tf3_early_start_manager")
LOGGER = logging.getLogger("tf3_early_start_manager")
TARGET_YEAR = 1800
SUPPORTED_TF3_BUILDS = frozenset({"40444", "40464"})  # Explicitly validated stable TF3 release(s).
COMPATIBILITY_MOD_ID = "tf3_early_start_compatibility"
WAREHOUSE_ERA_A_OVERRIDES = {
    "warehouse_era_a_bulk.metacon.tl": "BULK",
    "warehouse_era_a_flatbed.metacon.tl": "FLATBED",
    "warehouse_era_a_goods.metacon.tl": "GOODS",
    "warehouse_era_a_liquid.metacon.tl": "LIQUID",
    "warehouse_era_a_universal.metacon.tl": "UNIVERSAL",
}
WAREHOUSE_OVERRIDE_IDS = {
    f"::/warehouses/{filename}": TARGET_YEAR
    for filename in WAREHOUSE_ERA_A_OVERRIDES
}

class CompatibilityGenerator:
    def __init__(self, host, app_root: Path):
        self.host = host
        self.app_root = Path(app_root)
    def __getattr__(self, name):
        return getattr(self.host, name)

    def generate_compatibility_mod(self, resources: Iterable[Resource]) -> Path:
        resources = list(resources)
        if not resources and not WAREHOUSE_ERA_A_OVERRIDES:
            raise RuntimeError("No supported runtime overrides are configured.")
        output = self.app_root / "generated_compatibility_mod"
        if output.exists():
            shutil.rmtree(output)
        (output / "content").mkdir(parents=True)
        (output / "_metadata").mkdir()
        warehouse_dir = output / "content" / "warehouses"
        warehouse_dir.mkdir(parents=True)

        # Warehouse MetaConstructions inherit the compatibility-mod namespace.
        # Use the current Vanilla script as a bridge, but make every resource path
        # returned by it explicit so models, ground textures, sounds and the final
        # construction continue to resolve from Vanilla.
        assert self.installation
        warehouse_zip = self.installation.content / "warehouses.zip"
        try:
            with zipfile.ZipFile(warehouse_zip) as archive:
                warehouse_script = self.scanner.decode(archive.read("warehouses/warehouse.script.lua"))
        except (OSError, KeyError, zipfile.BadZipFile) as exc:
            raise RuntimeError(f"Could not read Vanilla warehouse.script.lua: {exc}") from exc
        if not warehouse_script:
            raise RuntimeError("Vanilla warehouse.script.lua is empty or unreadable.")

        replacements = (
            ('"warehouse.con"', '"::/warehouses/warehouse.con"'),
            ("'warehouse.con'", "'::/warehouses/warehouse.con'"),
            ('"entrance/', '"::/warehouses/entrance/'),
            ("'entrance/", "'::/warehouses/entrance/"),
            ('"sound/', '"::/warehouses/sound/'),
            ("'sound/", "'::/warehouses/sound/"),
            ('"icons/', '"::/warehouses/icons/'),
            ("'icons/", "'::/warehouses/icons/"),
            ('"wh_', '"::/warehouses/wh_'),
            ("'wh_", "'::/warehouses/wh_"),
            ('"/industries/', '"::/industries/'),
            ("'/industries/", "'::/industries/"),
        )
        for old, new in replacements:
            warehouse_script = warehouse_script.replace(old, new)

        # warehouse.script.lua executes inside the compatibility-mod namespace.
        # Rewrite Vanilla root imports so TF3 does not search content/scripts in
        # tf3_early_start_compatibility.
        warehouse_script = warehouse_script.replace(
            'require "/scripts/', 'require "::/scripts/'
        ).replace(
            "require '/scripts/", "require '::/scripts/"
        ).replace(
            'require("/scripts/', 'require("::/scripts/'
        ).replace(
            "require('/scripts/", "require('::/scripts/"
        )
        # warehouse.script.lua also imports entrance helpers relative to itself.
        warehouse_script = warehouse_script.replace(
            'require "entrance/', 'require "::/warehouses/entrance/'
        ).replace(
            "require 'entrance/", "require '::/warehouses/entrance/"
        ).replace(
            'require("entrance/', 'require("::/warehouses/entrance/'
        ).replace(
            "require('entrance/", "require('::/warehouses/entrance/"
        )

        unresolved = (
            'require "/scripts/', "require '/scripts/",
            'require("/scripts/', "require('/scripts/",
            'require "entrance/', "require 'entrance/",
            'require("entrance/', "require('entrance/",
        )
        remaining = [token for token in unresolved if token in warehouse_script]
        if remaining:
            raise RuntimeError(
                "Warehouse script still contains unresolved Vanilla imports: "
                + ", ".join(remaining)
            )

        # Validate only references that are literal in warehouse.script.lua.
        # wh_* and sound/* paths are assembled dynamically at runtime and therefore
        # cannot be validated by checking for a static rewritten marker here.
        if "::/warehouses/warehouse.con" not in warehouse_script:
            raise RuntimeError(
                "Expected namespace-safe Warehouse construction reference was not generated."
            )
        (warehouse_dir / "warehouse.script.lua").write_text(warehouse_script, encoding="utf-8")
        LOGGER.info("WAREHOUSE_OVERRIDE generated namespace-safe warehouse.script.lua bridge")

        for filename, cargo_type in WAREHOUSE_ERA_A_OVERRIDES.items():
            lower = cargo_type.lower()
            warehouse_source = (
                f"-- Generated by TF3 Early Start Manager {APP_VERSION}\n"
                "-- Era A warehouse template: vanilla logic, availability starts at 1800.\n"
                'local warehouse = ug_require "::/warehouses/warehouse.tl"\n'
                f'local template = warehouse.makeTemplate("{cargo_type}", {TARGET_YEAR}, warehouse.eraBStart)\n'
                "-- makeTemplate() uses paths relative to the loading resource. This file\n"
                "-- lives in the compatibility mod, so point them back to vanilla.\n"
                'template.createTemplateScript.fileName = "warehouse.script@createTemplateFn"\n'
                f'template.createTemplateScript.params.initialModule = "::/warehouses/wh_era_a_{lower}.module"\n'
                f'template.description.icon = "::/warehouses/icons/wh_{lower}_era_a.tga"\n'
                f'template.description.previewIcon = "::/warehouses/icons/wh_{lower}_preview_era_a.tga"\n'
                "return template\n"
            )
            (warehouse_dir / filename).write_text(warehouse_source, encoding="utf-8")
            LOGGER.info("WAREHOUSE_OVERRIDE generated %s %s->eraBStart", filename, TARGET_YEAR)

        # Harbor availability lives in Era-A MetaConstruction resources, not
        # in harbor_modular.con.lua. Overlay only the two Era-A templates.
        # Do not change the shared harbor_modular.tl era constants: Era B/C
        # and the other harbor resources must retain their original dates.
        harbor_dir = output / "content" / "stations" / "water"
        harbor_dir.mkdir(parents=True, exist_ok=True)
        harbor_templates = (
            ("harbor_modular_era_a_small.metacon.tl", "makeSmallTemplate"),
            ("harbor_modular_era_a_large.metacon.tl", "makeLargeTemplate"),
        )
        water_zip = self.installation.content / "stations" / "water.zip"
        try:
            with zipfile.ZipFile(water_zip) as archive:
                for filename, function in harbor_templates:
                    original = self.scanner.decode(archive.read(f"water/{filename}"))
                    expected = f"harbor_modular.{function}(harbor_modular.eraAStart, harbor_modular.eraBStart)"
                    replacement = f"harbor_modular.{function}({TARGET_YEAR}, harbor_modular.eraBStart)"
                    if not original or original.count(expected) != 1:
                        raise RuntimeError(f"Unexpected Vanilla harbor template: {filename}")
                    # The copied metacon lives in the compatibility namespace.
                    # Relative script/icon references would resolve there and
                    # fail; point them explicitly at the Vanilla resources.
                    modified = original.replace(expected, replacement)
                    modified = modified.replace(
                        f"return harbor_modular.{function}({TARGET_YEAR}, harbor_modular.eraBStart)",
                        f"local template = harbor_modular.{function}({TARGET_YEAR}, harbor_modular.eraBStart)\n"
                        # The template's createTemplateScript is local to our
                        # mod; its module references must be rebased below.
                        'template.createTemplateScript.fileName = "harbor_modular.script@createTemplateFn"\n'
                        'template.description.icon = "::/stations/water/" .. template.description.icon\n'
                        'template.description.previewIcon = "::/stations/water/" .. template.description.previewIcon\n'
                        # The terminal-selection icons are parameter values,
                        # not description icons; they also need Vanilla paths.
                        'for _, param in ipairs(template.params or {}) do\n'
                        '    for i, icon in ipairs(param.values or {}) do\n'
                        '        if type(icon) == "string" and string.sub(icon, -4) == ".tga" then\n'
                        '            param.values[i] = "::/stations/water/" .. icon\n'
                        '        end\n'
                        '    end\n'
                        'end\n'
                        'return template'
                    )
                    if 'template.createTemplateScript.fileName = "harbor_modular.script@' not in modified:
                        raise RuntimeError(f"Harbor resource rebasing failed: {filename}")
                    (harbor_dir / filename).write_text(modified, encoding="utf-8")
                    LOGGER.info("HARBOR_OVERRIDE generated %s %s->%s", filename, 1900, TARGET_YEAR)
                # Copy the Vanilla template script into the compatibility mod
                # and rebase every module ID to Vanilla. Otherwise TF3 looks
                # up pedestrian_entrance.module inside our mod namespace.
                script_name = "harbor_modular.script.lua"
                script = self.scanner.decode(archive.read(f"water/{script_name}"))
                if not script:
                    raise RuntimeError("Vanilla harbor script is empty or undecodable")
                module_pattern = re.compile(r'"([A-Za-z0-9_./-]+\.module)"')
                modules = set(module_pattern.findall(script))
                if "pedestrian_entrance.module" not in modules:
                    raise RuntimeError("Vanilla harbor script layout changed")
                script = module_pattern.sub(
                    lambda match: '"::/stations/water/' + match.group(1) + '"',
                    script,
                )
                # Same namespace-safe import strategy as the working warehouse
                # bridge. The copied script executes in our mod namespace;
                # absolute Vanilla imports prevent /scripts/vec3.tl lookups
                # inside tf3_early_start_compatibility.
                for quote in ('"', "'"):
                    for prefix in (
                        f"require {quote}/scripts/",
                        f"require({quote}/scripts/",
                    ):
                        script = script.replace(
                            prefix, prefix.replace("/scripts/", "::/scripts/")
                        )
                import_pattern = re.compile(
                    r"require\s*\(?\s*['\"](/scripts/[^'\"]+)['\"]"
                )
                unresolved_imports = import_pattern.findall(script)
                if unresolved_imports:
                    raise RuntimeError(
                        "Harbor script still has unresolved Vanilla imports: "
                        + ", ".join(sorted(set(unresolved_imports)))
                    )
                for required in (
                    '"::/scripts/vec3.tl"',
                    '"::/scripts/vec2.tl"',
                    '"::/scripts/mat4.tl"',
                    '"::/scripts/construction/modulesutil.lua"',
                    '"::/stations/water/pedestrian_entrance.module"',
                ):
                    if required not in script:
                        raise RuntimeError(
                            f"Expected Vanilla harbor dependency missing: {required}"
                        )
                # A copied script resolves relative constructionFileName in
                # this mod's namespace. The main construction is Vanilla.
                original_construction = 'constructionFileName = "harbor_modular.con"'
                vanilla_construction = 'constructionFileName = "::/stations/water/harbor_modular.con"'
                if script.count(original_construction) != 1:
                    raise RuntimeError("Unexpected harbor construction reference layout")
                script = script.replace(original_construction, vanilla_construction)
                (harbor_dir / script_name).write_text(script, encoding="utf-8")
                LOGGER.info("HARBOR_SCRIPT rebased_modules=%d", len(modules))
        except (OSError, KeyError, zipfile.BadZipFile) as exc:
            raise RuntimeError(f"Could not read Vanilla Era-A harbor templates: {exc}") from exc

        # Era-A crossings are required for 1800 map generation. They are not
        # represented by the vehicle/construction scanner, so register directly.
        grouped: dict[str, dict[str, tuple[int, int]]] = {}
        for r in resources:
            assert r.modifier
            grouped.setdefault(r.modifier, {})[r.runtime_resource_id] = (r.new_year_from, r.new_year_to)

        # Build 40464: the analyzer may retain vanilla 1900 as the target year
        # for newly split Era-A depot resources. Force only these two exact IDs.
        depot_targets = (
            "::/depots/road/road_depot_era_a/road_depot.con.lua",
            "::/depots/road/tram_depot_era_a/tram_depot.con.lua",
        )
        construction_overrides = grouped.setdefault("loadConstruction", {})
        for rid in depot_targets:
            if rid not in construction_overrides:
                raise RuntimeError(f"Required Era-A depot override missing: {rid}")
            construction_overrides[rid] = (TARGET_YEAR, construction_overrides[rid][1])

        # Preserve the original 1925 end date for each Era-A crossing.
        # The runtime callback also matches the resource filename suffix because
        # TF3 can supply different namespace prefixes for vanilla resources.
        crossing_names = ("era_a_eu", "era_a_ru", "era_a_us")
        crossing_suffixes = tuple(f"{name}/{name}.rcr.lua" for name in crossing_names)
        grouped.setdefault("loadRailroadCrossing", {}).update({
            f"::/railroad_crossing/{suffix}": (TARGET_YEAR, 1925)
            for suffix in crossing_suffixes
        })
        # FIX17: patch seven confirmed vanilla harbor modules in place.
        # No module copies; preserve yearTo=0 and all script references.
        harbor_module_names = (
            "small_pier",
            "medium_pier",
            "pedestrian_entrance",
            "passenger_dock_25_25",
            "passenger_dock_50_12",
            "passenger_dock_100_25",
            "passenger_dock_100_50",
        )
        grouped.setdefault("loadModule", {}).update({
            f"::/stations/water/{module}.module.lua": (TARGET_YEAR, 0)
            for module in harbor_module_names
        })
        # FIX19: modify existing Vanilla Era-A warehouse modules in place.
        # Do not copy module resources into the compatibility namespace.
        warehouse_module_names = tuple(
            f"wh_era_a_{cargo.lower()}" for cargo in WAREHOUSE_ERA_A_OVERRIDES.values()
        )
        grouped.setdefault("loadModule", {}).update({
            f"::/warehouses/{module}.module.lua": (TARGET_YEAR, 1940)
            for module in warehouse_module_names
        })
        # Eleven vanilla Era-A character models (three drivers, eight people).
        # Their metadata availability is 1850..1935; only extend the start year.
        character_names = (
            "era_a_driver_rail", "era_a_driver_road", "era_a_driver_water",
            *(f"era_a_man_{n:02d}" for n in range(1, 5)),
            *(f"era_a_wom_{n:02d}" for n in range(1, 5)),
        )
        character_suffixes = tuple(f"{name}/{name}.mdl" for name in character_names)
        grouped.setdefault("loadModel", {}).update({
            f"::/characters/{suffix}": (TARGET_YEAR, 1935)
            for suffix in character_suffixes
        })
        # Required AI traffic pool for an 1800 start. Keep the six coach
        # runtime IDs and all other resource overrides unchanged.
        required_coaches = tuple(f"coach_{n:02d}" for n in range(1, 7))
        model_overrides = grouped.setdefault("loadModel", {})
        for coach in required_coaches:
            rid = f"::/vehicle/car/{coach}/{coach}.mdl"
            if rid not in model_overrides:
                raise RuntimeError(f"Required AI traffic override missing: {rid}")
            _old_from, old_to = model_overrides[rid]
            model_overrides[rid] = (TARGET_YEAR, old_to)
        patch_state = self.load_patch_state()
        patch_generation = int(patch_state.get("currentGeneration", 0) or 0)
        build_info = self.tf3_build_info()
        detected_tf3_build = str(build_info.get("build") or "").strip()
        if not detected_tf3_build:
            detected_tf3_build = str(patch_state.get("tf3Build") or "").strip()
        # A detected build is not automatically supported, even after regenerating.
        # This tested compatibility profile targets TF3 Build 40464.
        # Patch-state can still report 40444 after a game update; runtime health
        # continues to compare the actual running build against 40464.
        supported_tf3_build = "40464"
        assert supported_tf3_build in SUPPORTED_TF3_BUILDS
        expected_tf3_build = supported_tf3_build
        # Only an independently detected build from the installed executable
        # may establish verification. Patch-state can be stale after a TF3 update.
        generated_build_verified = (
            str(build_info.get("build") or "").strip() == supported_tf3_build
        )
        LOGGER.info(
            "COMPAT_BUILD detected=%s supported=%s verified=%s source=%s",
            detected_tf3_build or "unknown", supported_tf3_build,
            generated_build_verified,
            "exe" if build_info.get("build") else "patch-state",
        )
        compatibility_format = 16
        lines = [
            f"-- Generated by TF3 Early Start Manager {APP_VERSION}",
            f'local MANAGER_VERSION = "{APP_VERSION}"',
            f"local PATCH_GENERATION = {patch_generation}",
            f"local COMPATIBILITY_FORMAT = {compatibility_format}",
        ]
        if expected_tf3_build:
            lines.append(f'local EXPECTED_TF3_BUILD = "{expected_tf3_build}"')
        else:
            lines.append("local EXPECTED_TF3_BUILD = nil")
        lines.append("local overrides = {")
        for modifier, values in sorted(grouped.items()):
            lines.append(f'    ["{modifier}"] = {{')
            for rid, years in sorted(values.items()):
                lines.append(f'        ["{rid}"] = {{ from = {years[0]}, to = {years[1]} }},')
            lines.append("    },")
        lines += [
            "}",
            "",
            'local function depotDiagnostic(fileName, data, years, phase)',
            '    local name = tostring(fileName)',
            "    if not (string.find(name, 'road_depot', 1, true) or string.find(name, 'tram_depot', 1, true)) then return end",
            '    local templates = data and data.constructionTemplates',
            '    local entries = {}',
            "    if type(templates) == 'table' then",
            '        for index, template in ipairs(templates) do',
            '            local availability = template and template.availability',
            "            entries[#entries + 1] = tostring(index) .. ':' .. tostring(availability and availability.yearFrom) .. '-' .. tostring(availability and availability.yearTo)",
            '        end',
            '    end',
            '    local availability = data and (data.availability or (data.metadata and data.metadata.availability))',
            "    local target = years and (tostring(years.from) .. '-' .. tostring(years.to)) or 'NO_MATCH'",
            "    log.message('TF3 Early Start DEPOT_DIAG phase=' .. phase .. ' file=' .. name .. ' target=' .. target .. ' templates=' .. tostring(type(templates) == 'table' and #templates or 'none') .. ' templateYears=[' .. table.concat(entries, ',') .. '] availability=' .. tostring(availability and availability.yearFrom) .. '-' .. tostring(availability and availability.yearTo))",
            'end',
            "",
            "local function makeModifier(modifierName)",
            "    return function(fileName, data)",
            "        local years = overrides[modifierName][fileName]",
            "        if years == nil and modifierName == 'loadRailroadCrossing' then",
            "            local name = tostring(fileName)",
            "            for resourceId, candidate in pairs(overrides[modifierName]) do",
            "                local suffix = string.gsub(resourceId, '^::/railroad_crossing/', '')",
            "                if string.sub(name, -#suffix) == suffix then years = candidate; break end",
            "            end",
            "        end",
            "        if years == nil and modifierName == 'loadModule' then",
            "            local name = tostring(fileName)",
            "            for resourceId, candidate in pairs(overrides[modifierName]) do",
            "                local suffix = string.gsub(resourceId, '^::/stations/water/', '')",
            "                if string.sub(name, -#suffix) == suffix then years = candidate; break end",
            "            end",
            "        end",
            "        if years == nil and modifierName == 'loadModule' then",
            "            local name = tostring(fileName)",
            "            for resourceId, candidate in pairs(overrides[modifierName]) do",
            "                if string.find(resourceId, '^::/warehouses/') then",
            "                    local suffix = string.gsub(resourceId, '^::/warehouses/', '')",
            "                    if string.sub(name, -#suffix) == suffix then years = candidate; break end",
            "                end",
            "            end",
            "        end",
            "        if years == nil and modifierName == 'loadModel' then",
            "            local name = tostring(fileName)",
            "            for resourceId, candidate in pairs(overrides[modifierName]) do",
            "                local suffix = string.gsub(resourceId, '^::/characters/', '')",
            "                if string.sub(name, -#suffix) == suffix then years = candidate; break end",
            "            end",
            "        end",
            "        if modifierName == 'loadConstruction' then depotDiagnostic(fileName, data, years, 'before') end",
            "        if years == nil then return data end",
            "        local year = years.from",
            "        local yearTo = years.to",
            "        if modifierName == 'loadModule' then",
            "            local warehouseModule = yearTo == 1940",
            "            local expectedFrom = warehouseModule and 1850 or 1900",
            "            local expectedTo = warehouseModule and 1940 or 0",
            "            if data.availability == nil or data.availability.yearFrom ~= expectedFrom or data.availability.yearTo ~= expectedTo then",
            "                log.warning('TF3 Early Start: unexpected harbor module availability: ' .. tostring(fileName))", 
            "                return data",
            "            end",
            "            data.availability.yearFrom = year",
            "            log.message('TF3 Early Start: ' .. (warehouseModule and 'warehouse' or 'harbor') .. ' module ' .. tostring(fileName) .. ' ' .. tostring(expectedFrom) .. ' -> ' .. tostring(year))", 
            "        elseif modifierName == 'loadRailroadCrossing' then",
            "            if data.availability == nil or data.availability.yearFrom ~= 1850 then",
            '                log.warning("TF3 Early Start: unexpected crossing availability: " .. tostring(fileName))',
            "                return data",
            "            end",
            "            data.availability.yearFrom = year",
            '            log.message("TF3 Early Start: railroad crossing " .. tostring(fileName) .. " 1850 -> " .. tostring(year))',
            "        elseif modifierName == 'loadModel' then",
            "            local metadata = data.metadata",
            "            local availability = metadata and metadata.availability",
            "            if metadata == nil or availability == nil then return data end",
            "            if metadata.person ~= nil then",
            "                if availability.yearFrom ~= 1850 or availability.yearTo ~= 1935 then",
            '                    log.warning("TF3 Early Start: unexpected Era-A character availability: " .. tostring(fileName))',
            "                    return data",
            "                end",
            "                availability.yearFrom = year",
            '                log.message("TF3 Early Start: character " .. tostring(fileName) .. " 1850 -> " .. tostring(year))',
            "            else",
            "                local old = availability.yearFrom",
            "                availability.yearFrom = year",
            "                availability.yearTo = yearTo",
            '                log.message("TF3 Early Start: loadModel " .. tostring(fileName) .. " " .. tostring(old) .. " -> " .. tostring(year))',
            "            end",
            "        elseif modifierName == 'loadConstruction' and data.constructionTemplates ~= nil then",
            "            local changed = 0",
            "            for _, template in ipairs(data.constructionTemplates) do",
            "                if template.availability ~= nil and template.availability.yearFrom == 1900 then",
            "                    template.availability.yearFrom = year",
            "                    changed = changed + 1",
            "                end",
            "            end",
            '            log.message("TF3 Early Start: loadConstruction " .. tostring(fileName) .. " Era-A templates 1900 -> " .. tostring(year) .. " (" .. tostring(changed) .. " changed)")',
            "        elseif data.availability ~= nil then",
            "            local old = data.availability.yearFrom",
            "            data.availability.yearFrom = year",
            "            data.availability.yearTo = yearTo",
            '            log.message("TF3 Early Start: " .. modifierName .. " " .. tostring(fileName) .. " availability -> " .. tostring(year) .. "-" .. tostring(yearTo))',
            "        elseif data.metadata ~= nil and data.metadata.availability ~= nil then",
            "            local old = data.metadata.availability.yearFrom",
            "            data.metadata.availability.yearFrom = year",
            "            data.metadata.availability.yearTo = yearTo",
            '            log.message("TF3 Early Start: " .. modifierName .. " " .. tostring(fileName) .. " availability -> " .. tostring(year) .. "-" .. tostring(yearTo))',
            "        else",
            '            log.warning("TF3 Early Start: target has no availability: " .. tostring(fileName))',
            "        end",
            "        if modifierName == 'loadConstruction' then depotDiagnostic(fileName, data, years, 'after') end",
            "        return data",
            "    end",
            "end",
            "",
            "local function runFn(_config, _params)",
        ]
        for modifier in sorted(grouped):
            lines.append(f'    addModifier("{modifier}", makeModifier("{modifier}"))')
        lines += ["end", "", "function data()", "    return { runFn = runFn }", "end", ""]
        version_state = {
            "managerVersion": APP_VERSION,
            "patchGeneration": patch_generation,
            "compatibilityFormat": compatibility_format,
            "expectedTf3Build": expected_tf3_build,
            "detectedTf3Build": detected_tf3_build or None,
            "supportedTf3Builds": sorted(SUPPORTED_TF3_BUILDS),
            "generatedBuildVerified": generated_build_verified,
            "tf3BuildInfo": build_info,
            "tf3Executable": patch_state.get("tf3Executable", {}),
            "patchedGuiSha256": patch_state.get("patchedSha256", ""),
        }
        (output / "early_start_version.json").write_text(
            json.dumps(version_state, indent=2), encoding="utf-8"
        )
        warning_res = (
            'function data()\n'
            '    return { type = "notification", data = { guiType = "Caution", label = "TF3 Early Start Update Warning", initiallyIgnoredType = false } }\n'
            'end\n'
        )
        (output / "content" / "early_start_build_warning.res.lua").write_text(warning_res, encoding="utf-8")
        warning_script = (
            'local function useDataState(params, _simParams)\n'
            '    local unknown = params.status == "UNVERIFIED"\n'
            '    local message = unknown and "The Transport Fever 3 build could not be verified. Early Start may not work correctly. Close the game and verify the installation using TF3 Early Start Manager." or ("Transport Fever 3 changed from build " .. tostring(params.expectedBuild) .. " to build " .. tostring(params.runningBuild) .. ". Close the game and run TF3 Early Start Manager.")\n'
            '    return { title = unknown and "TF3 Early Start: Compatibility Not Verified" or "TF3 Early Start needs verification", description = message, icon = "::/game_mechanics/notifications/gui/icons/terminal_full.tga" }\n'
            'end\n'
            'function data()\n'
            '    return { useDataState = useDataState }\n'
            'end\n'
        )
        (output / "content" / "early_start_build_warning.script.lua").write_text(warning_script, encoding="utf-8")
        health_dir = output / "content" / "gui" / "early_start"
        health_dir.mkdir(parents=True, exist_ok=True)
        health_res = (
            'function data()\n'
            '    return {\n'
            '        type = "react-replacement-config",\n'
            '        data = {\n'
            '            filePath = "tf3_early_start_compatibility::/gui/early_start/build_health.script",\n'
            '            doReplaceFn = "doReplaceFn",\n'
            '            order = 1000,\n'
            '        },\n'
            '    }\n'
            'end\n'
        )
        (health_dir / "build_health.res.lua").write_text(health_res, encoding="utf-8")
        expected_lua = f'"{expected_tf3_build}"' if expected_tf3_build else "nil"
        health_lines = [
            f"local EXPECTED_TF3_BUILD = {expected_lua}",
            f'local MANAGER_VERSION = "{APP_VERSION}"',
            f"local PATCH_GENERATION = {patch_generation}",
            f"local GENERATED_BUILD_VERIFIED = {str(generated_build_verified).lower()}",
            "local executed = false",
            "",
            "local function showBuildWarning(expectedBuild, currentBuild, status)",
            "    log.warning('TF3 Early Start needs verification: expected build ' .. tostring(expectedBuild) .. ', running build ' .. tostring(currentBuild))",
            "    if api == nil or api.cmd == nil then return end",
            "    pcall(function()",
            "        api.cmd.sendCommand(api.cmd.makeScriptingSendEventCmd('', 'Notifications', 'add', {",
            "            type = resolve('tf3_early_start_compatibility::/early_start_build_warning.script'),",
            "            params = { expectedBuild = tostring(expectedBuild), runningBuild = tostring(currentBuild), status = status },",
            "            autoDismissDuration = 30000,",
            "        }))",
            "    end)",
            "end",
            "",
            "local function doReplaceFn(_replacementApi)",
            "    if executed then return end",
            "    executed = true",
            "    local currentBuild = nil",
            "    if type(getBuildVersion) == 'function' then",
            "        local ok, value = pcall(getBuildVersion)",
            "        if ok and value ~= nil then currentBuild = tostring(value) end",
            "    end",
            '    log.message("TF3 Early Start Health: manager=" .. MANAGER_VERSION .. " generation=" .. tostring(PATCH_GENERATION) .. " expectedBuild=" .. tostring(EXPECTED_TF3_BUILD) .. " runtimeBuild=" .. tostring(currentBuild))',
            "    local currentKnown = currentBuild ~= nil and currentBuild ~= ''",
            "    if currentKnown and tostring(EXPECTED_TF3_BUILD) ~= currentBuild then",
            "        showBuildWarning(EXPECTED_TF3_BUILD, currentBuild, 'MISMATCH')",
            "    elseif not GENERATED_BUILD_VERIFIED or not currentKnown then",
            "        showBuildWarning(EXPECTED_TF3_BUILD or 'Unknown', currentBuild or 'Unknown', 'UNVERIFIED')",
            "    end",
            "end",
            "",
            "function data()",
            "    return { doReplaceFn = doReplaceFn }",
            "end",
            "",
        ]
        (health_dir / "build_health.script.lua").write_text("\n".join(health_lines), encoding="utf-8")
        (output / "content" / "mod.script.lua").write_text("\n".join(lines), encoding="utf-8")

        mod_json = {"modId": COMPATIBILITY_MOD_ID, "revision": 1, "severityAdd": "Warning", "severityRemove": "Warning", "visible": True, "cosmetic": False, "runScript": {"fileName": f"{COMPATIBILITY_MOD_ID}::mod.script@runFn"}}
        (output / "mod.json").write_text(json.dumps(mod_json, indent=2), encoding="utf-8")
        # Native TF3 Mod Browser metadata. The preview is a bundled, pre-sized
        # asset so generation needs no image-processing dependency at runtime.
        metadata_dir = output / "_metadata"
        modinfo = {
            "name": "TF3 Early Start Compatibility",
            "summary": "Early Start (1800): vehicles, depots, stations and infrastructure availability.",
            "description": (
                "Generated by TF3 Early Start Manager. Enables availability adjustments "
                "for an earlier 1800 start. Regenerate after game updates."
            ),
            "localization": {
                "en": {
                    "name": "TF3 Early Start Compatibility",
                    "summary": "Early Start (1800): vehicles, depots, stations and infrastructure availability.",
                },
                "de": {
                    "name": "TF3 Early Start Compatibility",
                    "summary": "Frühstart ab 1800: Fahrzeuge, Depots, Stationen und Infrastruktur.",
                },
            },
            "authors": [{"name": "TF3 Early Start Manager", "role": "CREATOR"}],
            "tags": ["Script Mod"],
        }
        (metadata_dir / "modinfo.json").write_text(
            json.dumps(modinfo, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        # TF3 uses a single HTML detail description. Keep both languages
        # visible here rather than assuming HTML switches with game language.
        (metadata_dir / "description.html").write_text(
            """<h2>TF3 Early Start Compatibility</h2>
<h3>Deutsch</h3>
<p>Dieser Compatibility Mod wird automatisch vom TF3 Early Start Manager
(Version """ + APP_VERSION + """) für die ausgewählte Transport Fever 3-Installation erstellt.</p>
<h4>Funktionen</h4>
<ul>
<li>Erweitert die Verfügbarkeit ausgewählter früher Fahrzeuge für den Spielstart ab 1800.</li>
<li>Passt wichtige Depots, Stationen und Infrastruktur für die frühe Epoche an.</li>
<li>Ergänzt frühe Lagerhäuser und weitere Laufzeit-Anpassungen der Verfügbarkeit.</li>
<li>Warnt, wenn der laufende TF3-Build vom erwarteten Build abweicht.</li>
</ul>
<h4>Wichtige Hinweise</h4>
<p>Die Auswahl des Startjahrs 1800 wird separat durch den Early Start Manager
angepasst. Dieser Compatibility Mod allein fügt 1800 nicht zum Menü für neue Spiele hinzu.</p>
<p>Nach einem Update von Transport Fever 3 den Patch prüfen und den Compatibility Mod
mit dem Manager neu generieren und installieren. Für Early-Start-Spielstände muss der Mod aktiviert bleiben.</p>
<hr>
<h3>English</h3>
<p>This compatibility mod is automatically generated by TF3 Early Start Manager
(version """ + APP_VERSION + """) for the selected Transport Fever 3 installation.</p>
<h4>Features</h4>
<ul>
<li>Extends the availability of selected early vehicles for an 1800 start.</li>
<li>Adjusts essential depots, stations and infrastructure for the early era.</li>
<li>Provides early warehouse and additional runtime availability overrides.</li>
<li>Warns when the running TF3 build differs from the expected build.</li>
</ul>
<h4>Important</h4>
<p>The Early Start Manager patches the new-game start-year selection separately.
This compatibility mod alone does not add 1800 to the new-game menu.</p>
<p>After updating Transport Fever 3, verify the patch and regenerate and reinstall
this compatibility mod with the manager. Keep the mod enabled for early-start saves.</p>
""", encoding="utf-8"
        )
        cover = RESOURCE_ROOT / "assets" / "tf3_earlystart_mod_cover.png"
        if not cover.is_file():
            raise RuntimeError(f"Bundled Mod Browser cover is missing: {cover}")
        shutil.copyfile(cover, metadata_dir / "0.png")
        shutil.copyfile(cover, metadata_dir / "1.png")
        for resource in resources:
            if resource.resource_id in {
                f"::/vehicle/car/coach_{n:02d}/coach_{n:02d}.mdl" for n in range(1, 7)
            }:
                resource.new_year_from = TARGET_YEAR
        runtime_manifest = [{"resourceId": r.resource_id, "runtimeResourceId": r.runtime_resource_id, "sourceNamespace": r.source_namespace, "domain": r.domain, "category": r.category, "type": r.extension, "modifier": r.modifier, "originalYearFrom": r.year_from, "newYearFrom": r.new_year_from, "originalYearTo": r.year_to, "newYearTo": r.new_year_to, "locked": r.locked, "templateBased": r.template_based, "templateTimeline": [list(pair) for pair in r.template_timeline], "sourceType": r.source_type, "sourceName": r.source_name, "sourceId": r.source_id} for r in resources]
        warehouse_manifest = [
            {
                "resourceId": resource_id,
                "domain": "warehouses",
                "category": "Era A",
                "type": ".metacon.tl",
                "modifier": "resourceOverride",
                "originalYearFrom": 1900,
                "newYearFrom": year,
                "locked": True,
                "templateBased": True,
                "templateTimeline": [[1900, 1940]],
                "sourceType": "vanilla",
                "sourceName": "Vanilla",
                "sourceId": "",
            }
            for resource_id, year in sorted(WAREHOUSE_OVERRIDE_IDS.items())
        ]
        crossing_manifest = [
            {"resourceId": f"::/railroad_crossing/{suffix}",
             "domain": "infrastructure", "category": "Era A", "type": ".rcr.lua",
             "modifier": "loadRailroadCrossing", "originalYearFrom": 1850,
             "newYearFrom": TARGET_YEAR, "originalYearTo": 1925,
             "newYearTo": 1925, "locked": True, "sourceType": "vanilla"}
            for suffix in crossing_suffixes
        ]
        character_manifest = [
            {"resourceId": f"::/characters/{suffix}", "domain": "characters",
             "category": "Era A", "type": ".mdl", "modifier": "loadModel",
             "originalYearFrom": 1850, "newYearFrom": TARGET_YEAR,
             "originalYearTo": 1935, "newYearTo": 1935,
             "locked": True, "sourceType": "vanilla"}
            for suffix in character_suffixes
        ]
        harbor_manifest = [
            {
                "resourceId": f"::/stations/water/{filename}",
                "domain": "stations", "category": "Era A", "type": ".metacon.tl",
                "modifier": "resourceOverride", "originalYearFrom": 1900,
                "newYearFrom": TARGET_YEAR, "originalYearTo": 1950,
                "newYearTo": 1950, "locked": True, "sourceType": "vanilla",
            }
            for filename, _ in harbor_templates
        ]
        harbor_module_manifest = [
            {"resourceId": f"::/stations/water/{module}.module.lua",
             "domain": "stations", "category": "Era A", "type": ".module.lua",
             "modifier": "loadModule", "originalYearFrom": 1900,
             "newYearFrom": TARGET_YEAR, "originalYearTo": 0, "newYearTo": 0,
             "locked": True, "sourceType": "vanilla"}
            for module in harbor_module_names
        ]
        warehouse_module_manifest = [
            {"resourceId": f"::/warehouses/{module}.module.lua",
             "domain": "warehouses", "category": "Era A", "type": ".module.lua",
             "modifier": "loadModule", "originalYearFrom": 1850,
             "newYearFrom": TARGET_YEAR, "originalYearTo": 1940, "newYearTo": 1940,
             "locked": True, "sourceType": "vanilla"}
            for module in warehouse_module_names
        ]
        manifest = {
            "generatorVersion": APP_VERSION,
            "compatibilityFormat": compatibility_format,
            "patchGeneration": patch_generation,
            "runtimeHealthMode": "exe-build-vs-runtime-build",
            "runtimeVersionResource": "gui/early_start/build_health.script.lua",
            "visibleUpdateWarning": True,
            "expectedTf3Build": expected_tf3_build,
            "detectedTf3Build": detected_tf3_build or None,
            "supportedTf3Builds": sorted(SUPPORTED_TF3_BUILDS),
            "generatedBuildVerified": generated_build_verified,
            "targetStartYear": TARGET_YEAR,
            "overrides": runtime_manifest + warehouse_manifest + crossing_manifest + character_manifest + harbor_manifest + harbor_module_manifest + warehouse_module_manifest,
        }
        (output / "overrides.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        return output

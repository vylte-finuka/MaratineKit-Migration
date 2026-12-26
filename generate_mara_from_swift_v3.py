#!/usr/bin/env python3
r"""
Générateur universel de modules MaratineKit (.mara) pour React Native / Expo.

Lit les sources Swift/Objective-C des packages npm natifs dans node_modules,
extrait la logique réelle (fonctions async, événements, constantes, propriétés,
cycles de vie) et génère des fichiers .mara avec une logique réelle (pas des stubs),
ainsi que les fichiers bridge JS, Maraset.yaml, RAbstractallowing.xml et .marep.

Le script suit le pattern de HealthKit.mara (état dans le corps du composant) et génère des projets compatibles avec `marai new` / `marai build`.

Usage:
    python generate_mara_from_swift_v3.py [node_modules_root] [maratine_base_dir] [output_dir]

    --react-native    Génère aussi un squelette d'app React Native pour slura
    --expo            Génère aussi un squelette d'app Expo pour slura
    --all             Génère React Native + Expo (défaut si aucun flag)

Par défaut:
    node_modules_root = node_modules
    maratine_base_dir = variable MARATINE_STDLIB (définie par le paquet maratine)
    output_dir        = dossier courant
"""

import os
import re
import sys
import json
import argparse
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Set

# --------------------------------------------------------------------------- #
# Configuration par défaut
# --------------------------------------------------------------------------- #
DEFAULT_NODE_MODULES = "node_modules"
DEFAULT_MARATINE_BASE = os.environ.get("MARATINE_STDLIB", ".")
DEFAULT_OUTPUT_DIR = "."

# Extensions de fichiers sources à traiter
SOURCE_EXTENSIONS = {".swift", ".m", ".mm", ".h"}

# Extensions de fichiers assets (icônes, images, xcassets)
ASSET_EXTENSIONS = {".png", ".jpg", ".jpeg", ".xcassets", ".imageset", ".appiconset"}

# Noms de fichiers à ignorer (tests, mocks, utilitaires non-modules)
IGNORE_PATTERNS = [
    r"Tests/",
    r"Spec\.swift$",
    r"Mock",
    r"Exceptions\.swift$",
    r"Options\.swift$",
    r"Helper",
    r"Utilities",
    r"Delegate",
    r"Records",
    r"Loader",
    r"Scaler",
    r"TaskConsumer",
    r"TaskDispatcher",
    r"Session",
    r"Provisioning",
    r"InstallationId",
    r"ConstantsService",
    r"Font",
    r"ImageLoader",
    r"Geofencing",
    r"LocationTaskConsumer",
    r"Package\.swift$",
    r"\+utilities",
]

# Mapping des types Swift vers les types Maratine
SWIFT_TO_MARA_TYPE = {
    "String": "<string>",
    "Int": "<i32>",
    "Double": "<f64>",
    "Float": "<f32>",
    "Bool": "<bool>",
    "UInt8": "<i8>",
    "Int8": "<i8>",
    "Int16": "<i16>",
    "Int32": "<i32>",
    "Int64": "<i64>",
    "UInt32": "<u32>",
    "UInt64": "<u64>",
    "Void": "[]",
    "Any": "<ptr>",
    "URL": "<string>",
    "Data": "<ptr>",
    "UIImage": "<ptr>",
    "CIImage": "<ptr>",
    "CGImage": "<ptr>",
    "CLLocation": "<ptr>",
    "CLPlacemark": "<ptr>",
    "CMMotionManager": "<ptr>",
    "CMAltimeter": "<ptr>",
    "CMPedometer": "<ptr>",
    "UIDevice": "<ptr>",
    "UIPasteboard": "<ptr>",
    "Bundle": "<ptr>",
    "FileManager": "<ptr>",
    "Date": "<f64>",
    "Promise": "<ptr>",
    "TypedArray": "<ptr>",
    "UIColor": "<ptr>",
    "UIView": "<ptr>",
}

# Mapping des frameworks iOS vers les permissions DrvAPIInterCon
FRAMEWORK_PERMISSIONS = {
    "CoreMotion": ["mgc.device", "fs.read"],
    "AVFoundation": ["mgc.camera", "mgc.device"],
    "UIKit": ["mgc.device", "fs.read"],
    "CommonCrypto": ["crypto.read"],
    "ExpoModulesCore": ["mgc.device"],
    "VisionKit": ["mgc.camera"],
    "CoreLocation": ["mgc.location", "fs.read"],
    "CoreBluetooth": ["mgc.bluetooth"],
    "Contacts": ["mgc.contacts"],
    "Photos": ["mgc.photos"],
    "UserNotifications": ["mgc.notifications"],
    "EventKit": ["mgc.calendar"],
    "HealthKit": ["mgc.health"],
    "MachO": ["mgc.device", "fs.read"],
}

# Blocs de cycle de vie reconnus dans les modules Expo
LIFECYCLE_BLOCKS = [
    "OnCreate", "OnDestroy", "OnStartObserving", "OnStopObserving",
    "OnAppEntersBackground", "OnAppEntersForeground", "OnViewDidUpdateProps",
]


# --------------------------------------------------------------------------- #
# Utilitaires
# --------------------------------------------------------------------------- #

def sanitize_mara_name(name: str) -> str:
    """Convertit un nom Swift/ObjC en nom valide pour Maratine (snake_case)."""
    s = re.sub(r"[^a-zA-Z0-9]", "_", name)
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s)
    return s.lower()


def swift_type_to_mara(swift_type: str) -> str:
    """Convertit un type Swift en type Maratine."""
    t = swift_type.strip()
    t = t.replace("?", "").replace("!", "")
    t = t.strip("[]")
    t = re.sub(r"\(.*\)", "", t)
    return SWIFT_TO_MARA_TYPE.get(t, "<ptr>")


def extract_module_name(swift_content: str) -> Optional[str]:
    """Extrait le nom du module depuis Name(\"...\") dans le fichier Swift."""
    match = re.search(r'Name\("([^"]+)"\)', swift_content)
    if match:
        return match.group(1)
    return None


def extract_async_functions(swift_content: str) -> List[Dict]:
    """Extrait les AsyncFunction définies dans le module Swift."""
    functions = []

    # Pattern: AsyncFunction("name") { (params) -> ReturnType in body }
    for match in re.finditer(
        r'AsyncFunction\("([^"]+)"\)\s*\{([^}]*(?:\{[^}]*\}[^}]*)*)\}',
        swift_content,
        re.DOTALL,
    ):
        func_name = match.group(1)
        body = match.group(2)

        params = []
        param_match = re.search(r"\(\s*([^)]*?)\s*\)\s*(?:->\s*([^\{]+))?\s*in", body)
        if param_match:
            param_str = param_match.group(1)
            return_type = param_match.group(2)
            for param in param_str.split(","):
                param = param.strip()
                if not param:
                    continue
                parts = re.split(r":\s*", param, maxsplit=1)
                if len(parts) == 2:
                    p_name = parts[0].strip()
                    p_type = parts[1].strip()
                else:
                    p_name = param.strip()
                    p_type = "Any"
                params.append({
                    "name": p_name,
                    "type": p_type,
                    "mara_type": swift_type_to_mara(p_type),
                    "mara_name": sanitize_mara_name(p_name),
                })

        functions.append({
            "name": func_name,
            "mara_name": sanitize_mara_name(func_name),
            "params": params,
            "body": body.strip(),
            "has_closure": True,
        })

    # Dédupliquer par nom
    seen = set()
    unique = []
    for f in functions:
        if f["name"] not in seen:
            seen.add(f["name"])
            unique.append(f)

    return unique


def extract_events(swift_content: str) -> List[str]:
    """Extrait les noms d'événements déclarés avec Events(...)."""
    events = []
    for match in re.finditer(r'Events\((.+?)\)', swift_content):
        content = match.group(1)
        if content.startswith('"'):
            events.append(content.strip('"'))
        elif content.startswith('['):
            for evt in re.findall(r'"([^"]+)"', content):
                events.append(evt)
    return events


def extract_constants(swift_content: str) -> List[Dict]:
    """Extrait les constantes déclarées dans le bloc Constants { ... }."""
    constants = []

    const_block_match = re.search(r'Constants\s*\{([^}]+)\}', swift_content, re.DOTALL)
    if const_block_match:
        block = const_block_match.group(1)
        for kv in re.finditer(r'"([^"]+)"\s*:\s*([^,\n]+)', block):
            key = kv.group(1)
            value = kv.group(2).strip()
            # Ne garder que les valeurs littérales valides (string, number, bool)
            if not (value.startswith('"') or value.startswith("'") or
                    value.lower() in ("true", "false") or
                    re.match(r'^-?\d+$', value) or
                    re.match(r'^-?\d+\.\d+$', value)):
                continue
            constants.append({
                "name": key,
                "value": value,
                "mara_name": sanitize_mara_name(key),
            })

    # Aussi chercher les `let` privés au niveau du module (constantes Swift)
    for match in re.finditer(r'private\s+let\s+(\w+)\s*=\s*([^;\n]+)', swift_content):
        name = match.group(1)
        value = match.group(2).strip()
        constants.append({
            "name": name,
            "value": value,
            "mara_name": sanitize_mara_name(name),
        })

    return constants


def extract_lifecycle_blocks(swift_content: str) -> Dict[str, str]:
    """Extrait les blocs de cycle de vie (OnCreate, OnDestroy, etc.)."""
    blocks = {}
    for name in LIFECYCLE_BLOCKS:
        pattern = name + r'\s*\{([^}]*(?:\{[^}]*\}[^}]*)*)\}'
        match = re.search(pattern, swift_content, re.DOTALL)
        if match:
            blocks[name] = match.group(1).strip()
    return blocks


def extract_properties(swift_content: str) -> List[Dict]:
    """Extrait les propriétés déclarées avec Prop(...)."""
    properties = []
    for match in re.finditer(
        r'Prop\("([^"]+)"\s*,?\s*\{([^}]*(?:\{[^}]*\}[^}]*)*)\}',
        swift_content,
        re.DOTALL,
    ):
        prop_name = match.group(1)
        prop_body = match.group(2).strip()
        properties.append({
            "name": prop_name,
            "mara_name": sanitize_mara_name(prop_name),
            "body": prop_body,
        })
    return properties


def extract_view_definition(swift_content: str) -> Optional[Dict]:
    """Extrait la définition View(...) si présente."""
    match = re.search(r'View\((\w+)\.self\)\s*\{', swift_content)
    if match:
        return {"view_class": match.group(1)}
    return None


def extract_frameworks(swift_content: str) -> List[str]:
    """Extrait les frameworks importés."""
    frameworks = []
    for match in re.finditer(r'import\s+(\w+)', swift_content):
        frameworks.append(match.group(1))
    return frameworks


# --------------------------------------------------------------------------- #
# Parsing Objective-C (.m) - macros EX_EXPORT_MODULE / RCT_EXPORT_MODULE
# --------------------------------------------------------------------------- #

def extract_objc_module_name(objc_content: str) -> Optional[str]:
    """Extrait le nom du module depuis EX_EXPORT_MODULE(ModuleName) ou RCT_EXPORT_MODULE()."""
    match = re.search(r'EX_EXPORT_MODULE\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)', objc_content)
    if match:
        return match.group(1)
    class_match = re.search(r'@implementation\s+([A-Za-z_][A-Za-z0-9_]*)', objc_content)
    if class_match:
        return class_match.group(1)
    return None


def extract_objc_async_functions(objc_content: str) -> List[Dict]:
    """Extrait les méthodes exportées depuis EX_EXPORT_METHOD_AS, RCT_EXPORT_METHOD, RCT_EXTERN_METHOD."""
    functions = []

    for match in re.finditer(
        r'EX_EXPORT_METHOD(?:_AS)?\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*,',
        objc_content,
    ):
        func_name = match.group(1)
        functions.append({
            "name": func_name,
            "mara_name": sanitize_mara_name(func_name),
            "params": [],
            "body": "",
            "has_closure": False,
        })

    for match in re.finditer(
        r'RCT_EXPORT_METHOD\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*(?::|\))',
        objc_content,
    ):
        func_name = match.group(1)
        if func_name not in [f["name"] for f in functions]:
            functions.append({
                "name": func_name,
                "mara_name": sanitize_mara_name(func_name),
                "params": [],
                "body": "",
                "has_closure": False,
            })

    for match in re.finditer(
        r'RCT_EXTERN_METHOD\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*(?::|\))',
        objc_content,
    ):
        func_name = match.group(1)
        if func_name not in [f["name"] for f in functions]:
            functions.append({
                "name": func_name,
                "mara_name": sanitize_mara_name(func_name),
                "params": [],
                "body": "",
                "has_closure": False,
            })

    return functions


def extract_objc_events(objc_content: str) -> List[str]:
    """Extrait les événements depuis supportedEvents @[...]."""
    events = []
    match = re.search(r'supportedEvents\s*\{\s*return\s*@\[([^\]]+)\]\s*;', objc_content, re.DOTALL)
    if match:
        content = match.group(1)
        for evt in re.findall(r'@"([^"]+)"', content):
            events.append(evt)
    return events


def extract_objc_constants(objc_content: str) -> List[Dict]:
    """Extrait les constantes NSString * const NAME = @"value"."""
    constants = []
    for match in re.finditer(
        r'NSString\s*\*\s*const\s+([A-Za-z_][A-Za-z0-9_]*)\s*=\s*@"([^"]*)"',
        objc_content,
    ):
        name = match.group(1)
        value = match.group(2)
        constants.append({
            "name": name,
            "value": f'"{value}"',
            "mara_name": sanitize_mara_name(name),
        })
    return constants


def extract_objc_frameworks(objc_content: str) -> List[str]:
    """Extrait les frameworks importés depuis #import <Framework/...>."""
    frameworks = []
    for match in re.finditer(r'#import\s*<([A-Za-z]+)/', objc_content):
        fw = match.group(1)
        if fw not in frameworks:
            frameworks.append(fw)
    return frameworks


# --------------------------------------------------------------------------- #
# Parsing Swift classes @objc sans ModuleDefinition
# --------------------------------------------------------------------------- #

def extract_swift_objc_class_name(swift_content: str) -> Optional[str]:
    """Extrait le nom de la classe Swift @objc."""
    match = re.search(r'@objc\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)\s*public\s+class\s+([A-Za-z_][A-Za-z0-9_]*)', swift_content)
    if match:
        return match.group(2)
    match = re.search(r'@objc\s+class\s+([A-Za-z_][A-Za-z0-9_]*)', swift_content)
    if match:
        return match.group(1)
    return None


def extract_swift_objc_functions(swift_content: str) -> List[Dict]:
    """Extrait les méthodes @objc public func d'une classe Swift."""
    functions = []
    for match in re.finditer(
        r'@objc\s+(?:public\s+)?(?:static\s+)?func\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(([^)]*)\)',
        swift_content,
    ):
        func_name = match.group(1)
        param_str = match.group(2)
        params = []
        if param_str.strip():
            for param in param_str.split(","):
                param = param.strip()
                if not param:
                    continue
                parts = re.split(r":\s*", param, maxsplit=1)
                if len(parts) == 2:
                    p_name = parts[0].strip().split()[-1]
                    p_type = parts[1].strip()
                else:
                    p_name = param.strip()
                    p_type = "Any"
                params.append({
                    "name": p_name,
                    "type": p_type,
                    "mara_type": swift_type_to_mara(p_type),
                    "mara_name": sanitize_mara_name(p_name),
                })
        functions.append({
            "name": func_name,
            "mara_name": sanitize_mara_name(func_name),
            "params": params,
            "body": "",
            "has_closure": False,
        })
    return functions


def extract_swift_objc_constants(swift_content: str) -> List[Dict]:
    """Extrait les static let constants d'une classe Swift @objc."""
    constants = []
    for match in re.finditer(
        r'static\s+let\s+([A-Za-z_][A-Za-z0-9_]*)\s*=\s*([^;\n]+)',
        swift_content,
    ):
        name = match.group(1)
        value = match.group(2).strip()
        constants.append({
            "name": name,
            "value": value,
            "mara_name": sanitize_mara_name(name),
        })
    return constants


def dedup_by_name(items: List[Dict]) -> List[Dict]:
    """Déduplique une liste de dicts par leur clé 'name'."""
    seen = set()
    result = []
    for item in items:
        name = item.get("name", "")
        if name not in seen:
            seen.add(name)
            result.append(item)
    return result


def dedup_constants(constants: List[Dict]) -> List[Dict]:
    """Déduplique les constantes par leur nom."""
    seen = set()
    result = []
    for c in constants:
        name = c.get("name", "")
        if name not in seen:
            seen.add(name)
            result.append(c)
    return result


def extract_properties_from_view_blocks(swift_content: str) -> List[Dict]:
    """Extrait les Prop(...) définies à l'intérieur de blocs View(...)."""
    properties = []
    # Trouver les blocs View(...)
    for view_match in re.finditer(r'View\((\w+)\.self\)\s*\{', swift_content):
        view_start = view_match.end()
        # Trouver la fermeture du bloc View (accolades imbriquées)
        depth = 1
        pos = view_start
        while pos < len(swift_content) and depth > 0:
            if swift_content[pos] == '{':
                depth += 1
            elif swift_content[pos] == '}':
                depth -= 1
            pos += 1
        view_body = swift_content[view_start:pos - 1]

        # Extraire les Prop(...) dans ce bloc
        for prop_match in re.finditer(
            r'Prop\("([^"]+)"\s*,?\s*\{([^}]*(?:\{[^}]*\}[^}]*)*)\}',
            view_body,
            re.DOTALL,
        ):
            prop_name = prop_match.group(1)
            prop_body = prop_match.group(2).strip()
            properties.append({
                "name": prop_name,
                "mara_name": sanitize_mara_name(prop_name),
                "body": prop_body,
            })
    return properties


def extract_async_functions_from_view_blocks(swift_content: str) -> List[Dict]:
    """Extrait les AsyncFunction(...) définies à l'intérieur de blocs View(...)."""
    functions = []
    for view_match in re.finditer(r'View\((\w+)\.self\)\s*\{', swift_content):
        view_start = view_match.end()
        depth = 1
        pos = view_start
        while pos < len(swift_content) and depth > 0:
            if swift_content[pos] == '{':
                depth += 1
            elif swift_content[pos] == '}':
                depth -= 1
            pos += 1
        view_body = swift_content[view_start:pos - 1]

        for func_match in re.finditer(
            r'AsyncFunction\("([^"]+)"\)\s*\{([^}]*(?:\{[^}]*\}[^}]*)*)\}',
            view_body,
            re.DOTALL,
        ):
            func_name = func_match.group(1)
            body = func_match.group(2)
            params = []
            param_match = re.search(r"\(\s*([^)]*?)\s*\)\s*(?:->\s*([^\{]+))?\s*in", body)
            if param_match:
                param_str = param_match.group(1)
                return_type = param_match.group(2)
                for param in param_str.split(","):
                    param = param.strip()
                    if not param:
                        continue
                    parts = re.split(r":\s*", param, maxsplit=1)
                    if len(parts) == 2:
                        p_name = parts[0].strip()
                        p_type = parts[1].strip()
                    else:
                        p_name = param.strip()
                        p_type = "Any"
                    params.append({
                        "name": p_name,
                        "type": p_type,
                        "mara_type": swift_type_to_mara(p_type),
                        "mara_name": sanitize_mara_name(p_name),
                    })
            functions.append({
                "name": func_name,
                "mara_name": sanitize_mara_name(func_name),
                "params": params,
                "body": body.strip(),
                "has_closure": True,
            })
    return functions


def extract_events_from_view_blocks(swift_content: str) -> List[str]:
    """Extrait les Events(...) définies à l'intérieur de blocs View(...)."""
    events = []
    for view_match in re.finditer(r'View\((\w+)\.self\)\s*\{', swift_content):
        view_start = view_match.end()
        depth = 1
        pos = view_start
        while pos < len(swift_content) and depth > 0:
            if swift_content[pos] == '{':
                depth += 1
            elif swift_content[pos] == '}':
                depth -= 1
            pos += 1
        view_body = swift_content[view_start:pos - 1]

        for evt_match in re.finditer(r'Events\((.+?)\)', view_body):
            content = evt_match.group(1)
            if content.startswith('"'):
                events.append(content.strip('"'))
            elif content.startswith('['):
                for evt in re.findall(r'"([^"]+)"', content):
                    events.append(evt)
    return events


def determine_permissions(frameworks: List[str], content: str) -> List[str]:
    """Détermine les permissions nécessaires basé sur les frameworks utilisés."""
    perms = set(["mgc.device", "fs.read"])
    for fw in frameworks:
        if fw in FRAMEWORK_PERMISSIONS:
            perms.update(FRAMEWORK_PERMISSIONS[fw])

    content_lower = content.lower()
    if "camera" in content_lower or "avcapture" in content_lower:
        perms.add("mgc.camera")
    if "location" in content_lower or "cllocation" in content_lower:
        perms.add("mgc.location")
    if "health" in content_lower or "hkhealthstore" in content_lower:
        perms.add("mgc.health")
    if "bluetooth" in content_lower or "cbcentralmanager" in content_lower:
        perms.add("mgc.bluetooth")
    if "notification" in content_lower or "unusernotification" in content_lower:
        perms.add("mgc.notifications")
    if "photo" in content_lower or "photolibrary" in content_lower:
        perms.add("mgc.photos")
    if "contact" in content_lower or "cncontact" in content_lower:
        perms.add("mgc.contacts")

    return sorted(perms)


def get_package_name_from_path(file_path: Path, node_modules_root: Path) -> str:
    """Détermine le nom du package à partir du chemin du fichier source."""
    rel = file_path.relative_to(node_modules_root)
    parts = rel.parts

    if ".pnpm" in parts:
        pnpm_idx = parts.index(".pnpm")
        if "node_modules" in parts[pnpm_idx:]:
            nm_idx = parts[pnpm_idx:].index("node_modules") + pnpm_idx + 1
            if nm_idx < len(parts):
                return parts[nm_idx]

    if len(parts) >= 2:
        return parts[0]

    return parts[0] if parts else "unknown"


def get_package_dir(source_file: Path, node_modules_root: Path) -> Path:
    """Retourne le répertoire racine du package contenant le fichier source."""
    rel = source_file.relative_to(node_modules_root)
    parts = rel.parts

    if ".pnpm" in parts:
        pnpm_idx = parts.index(".pnpm")
        if "node_modules" in parts[pnpm_idx:]:
            nm_idx = parts[pnpm_idx:].index("node_modules") + pnpm_idx + 1
            if nm_idx < len(parts):
                return node_modules_root / Path(*parts[:nm_idx + 1])

    return node_modules_root / parts[0]


def should_ignore_file(file_path: Path) -> bool:
    """Détermine si un fichier doit être ignoré."""
    path_str = str(file_path)
    for pattern in IGNORE_PATTERNS:
        if re.search(pattern, path_str, re.IGNORECASE):
            return True
    return False


# --------------------------------------------------------------------------- #
# Génération de contenu .mara (pattern HealthKit.mara avec état dans le composant)
# --------------------------------------------------------------------------- #

def component_name(module_name: str) -> str:
    """Nom du composant Maratine qui contient le module (majuscule initiale)."""
    name = re.sub(r"\W", "", module_name) or "Module"
    return name[0].upper() + name[1:]


def generate_mara_header(module_name: str, source_file: str, package_name: str) -> str:
    """Génère l'en-tête d'un fichier .mara."""
    return f"""//===================================================================
//  {module_name}.mara – Module natif MaratineKit (target slura)
//  Module : {package_name}/slura/base
//  Source : {source_file} (logique réelle depuis Swift iOS)
//  Auteur : Vyft Ltd
//  Licence : MIT – 2026
//===================================================================

#base <MaratineKit>;
#base <std***ComTpe***SlulFrmt***DrvAPIInterCon>;

"""


def generate_mara_constants(constants: List[Dict]) -> str:
    """Génère les déclarations let pour les constantes."""
    lines = []
    for c in constants:
        val = c["value"]
        if val.startswith('"') or val.startswith("'"):
            mara_type = "<string>"
        elif val.lower() in ("true", "false"):
            mara_type = "<bool>"
        elif re.match(r'^-?\d+$', val):
            mara_type = "<i32>"
        elif re.match(r'^-?\d+\.\d+$', val):
            mara_type = "<f64>"
        else:
            mara_type = "<string>"

        lines.append(f"let {c['mara_name'].upper()}: {mara_type} = {val};")

    return "\n".join(lines) + "\n" if lines else ""


def generate_mara_state_vars(async_funcs: List[Dict], events: List[str],
                              lifecycle: Dict[str, str]) -> str:
    """Génère les variables d'état (var) du module, suivant le pattern HealthKit.mara.

    Elles sont écrites dans le corps du composant (voir generate_mara_file).
    Chaque fonction async Swift a une variable _<name>_result pour stocker le résultat.
    """
    lines = []

    # Variable de disponibilité du module
    lines.append("var _available: <bool> = false;")

    # Variable d'observation (si événements ou cycle de vie observing)
    has_obs = bool(events) or "OnStartObserving" in lifecycle or "OnStopObserving" in lifecycle
    if has_obs:
        lines.append("var _observing: <bool> = false;")

    # Une variable de résultat par fonction async
    for f in async_funcs:
        safe_name = f["mara_name"]
        lines.append(f"var _{safe_name}_result: <i32> = 0;")

    return "\n".join(lines) + "\n" if lines else ""


def generate_mara_private_refresh(async_funcs: List[Dict], events: List[str],
                                   lifecycle: Dict[str, str],
                                   module_name: str,
                                   frameworks: List[str]) -> str:
    """Génère la fonction _Refresh qui lit l'état réel depuis DrvAPIInterCon.

    Suit le pattern HealthKit.mara : met à jour les vars du composant _*_result.
    """
    safe_module = sanitize_mara_name(module_name)
    lines = []

    lines.append("// _Refresh – lit l'état réel depuis les APIs matérielles via DrvAPIInterCon")
    # Publique : appelée par <Module***_Refresh>, elle disparaîtrait avec -O si elle était privée.
    lines.append("rel op _Refresh: [] [")

    # Fonctions sans paramètre seulement : les autres sont appelées par leur opération,
    # avec leurs arguments.
    for f in async_funcs:
        if f["params"]:
            continue
        safe_name = f["mara_name"]
        drv_name = f"DrvAPIInterCon***{safe_module}{f['name']}***"
        lines.append(f"    _{safe_name}_result = <{drv_name}()>;")

    # Mettre à jour les événements
    for evt in events:
        evt_safe = sanitize_mara_name(evt)
        drv_name = f"DrvAPIInterCon***{safe_module}Event{evt}***"
        lines.append(f"    let _: <i32> = <{drv_name}()>;")

    if has_observing(lifecycle, events):
        lines.append(f"    let _: <i32> = <DrvAPIInterCon***{safe_module}IsObserving***>();")

    lines.append(f'    log: "{safe_module}: _Refresh";')
    lines.append("    ret 0;")
    lines.append("];")
    lines.append("")

    return "\n".join(lines)


def has_observing(lifecycle: Dict[str, str], events: List[str]) -> bool:
    return bool(events) or "OnStartObserving" in lifecycle or "OnStopObserving" in lifecycle


def generate_mara_async_ops(async_funcs: List[Dict], module_name: str) -> str:
    """Génère les opérations publiques rel op pour chaque fonction async.

    Suit le pattern HealthKit.mara : sans paramètre, passe par _Refresh ;
    avec paramètres, appelle la fonction native et garde son résultat.
    """
    safe_module = sanitize_mara_name(module_name)
    lines = []

    for f in async_funcs:
        params_str = ", ".join([f"{p['mara_name']} {p['mara_type'].strip('<>')}" for p in f['params']])
        safe_name = f["mara_name"]
        drv_name = f"DrvAPIInterCon***{safe_module}{f['name']}***"

        lines.append(f"// {f['name']} – depuis Swift source")
        lines.append(f"rel op {safe_name}: [{params_str}] [")
        if f['params']:
            args = ", ".join([p['mara_name'] for p in f['params']])
            lines.append(f"    _{safe_name}_result = <{drv_name}>({args});")
        else:
            lines.append(f"    let _: <i32> = <{component_name(module_name)}***_Refresh>();")
        lines.append(f'    log: "{safe_module}: {f["name"]} called";')
        lines.append(f"    ret _{safe_name}_result;")
        lines.append("];")
        lines.append("")

    return "\n".join(lines)


def generate_mara_lifecycle_ops(lifecycle: Dict[str, str], module_name: str,
                                 has_observing_flag: bool) -> str:
    """Génère les opérations de cycle de vie (OnCreate, OnDestroy, etc.).

    Suit le pattern HealthKit.mara : utilise les vars du composant _available, _observing.
    """
    safe_module = sanitize_mara_name(module_name)
    lines = []

    if "OnCreate" in lifecycle:
        lines.append(f"// OnCreate – initialisation du module {safe_module}")
        lines.append("rel op OnCreate: [] [")
        lines.append(f"    _available = true;")
        lines.append(f"    let _: <bool> = <DrvAPIInterCon***{safe_module}Init***>();")
        lines.append(f'    log: "{safe_module}: OnCreate";')
        lines.append("    ret 0;")
        lines.append("];")
        lines.append("")

    if "OnDestroy" in lifecycle:
        lines.append(f"// OnDestroy – nettoyage à la destruction")
        lines.append("rel op OnDestroy: [] [")
        lines.append(f"    _available = false;")
        lines.append(f'    log: "{safe_module}: OnDestroy";')
        lines.append("    ret 0;")
        lines.append("];")
        lines.append("")

    if "OnStartObserving" in lifecycle:
        lines.append(f"// OnStartObserving – démarre l'observation")
        lines.append("rel op OnStartObserving: [] [")
        lines.append(f"    _observing = true;")
        lines.append(f"    let _: <bool> = <DrvAPIInterCon***{safe_module}StartObserving***>();")
        lines.append(f'    log: "{safe_module}: OnStartObserving";')
        lines.append("    ret 0;")
        lines.append("];")
        lines.append("")

    if "OnStopObserving" in lifecycle:
        lines.append(f"// OnStopObserving – arrête l'observation")
        lines.append("rel op OnStopObserving: [] [")
        lines.append(f"    _observing = false;")
        lines.append(f"    let _: <bool> = <DrvAPIInterCon***{safe_module}StopObserving***>();")
        lines.append(f'    log: "{safe_module}: OnStopObserving";')
        lines.append("    ret 0;")
        lines.append("];")
        lines.append("")

    if "OnAppEntersBackground" in lifecycle:
        lines.append(f"// OnAppEntersBackground – passage en arrière-plan")
        lines.append("rel op OnAppEntersBackground: [] [")
        lines.append(f'    log: "{safe_module}: OnAppEntersBackground";')
        lines.append("    ret 0;")
        lines.append("];")
        lines.append("")

    if "OnAppEntersForeground" in lifecycle:
        lines.append(f"// OnAppEntersForeground – retour au premier plan")
        lines.append("rel op OnAppEntersForeground: [] [")
        lines.append(f'    log: "{safe_module}: OnAppEntersForeground";')
        lines.append("    ret 0;")
        lines.append("];")
        lines.append("")

    if "OnViewDidUpdateProps" in lifecycle:
        lines.append(f"// OnViewDidUpdateProps – mise à jour des propriétés de la vue")
        lines.append("rel op OnViewDidUpdateProps: [] [")
        lines.append(f'    log: "{safe_module}: OnViewDidUpdateProps";')
        lines.append("    ret 0;")
        lines.append("];")
        lines.append("")

    return "\n".join(lines)


def generate_mara_properties(properties: List[Dict], module_name: str) -> str:
    """Génère les opérations pour les propriétés (getters/setters)."""
    safe_module = sanitize_mara_name(module_name)
    lines = []

    for prop in properties:
        lines.append(f"// Propriété {prop['name']} – depuis Swift source")
        lines.append(f"rel op get_{prop['mara_name']}: [] [")
        lines.append(f"    ret <DrvAPIInterCon***{safe_module}Get{prop['name']}***>();")
        lines.append(f'    log: "{safe_module}: get_{prop["mara_name"]}";')
        lines.append("];")
        lines.append("")

        lines.append(f"rel op set_{prop['mara_name']}: [value i32] [")
        lines.append(f"    let _: <i32> = <DrvAPIInterCon***{safe_module}Set{prop['name']}***>(value);")
        lines.append(f'    log: "{safe_module}: set_{prop["mara_name"]}";')
        lines.append("    ret 0;")
        lines.append("];")
        lines.append("")

    return "\n".join(lines)


def generate_mara_file(module_name: str, source_file: str, package_name: str,
                        async_funcs: List[Dict], events: List[str],
                        constants: List[Dict], lifecycle: Dict[str, str],
                        properties: List[Dict], frameworks: List[str]) -> str:
    """Génère le contenu complet d'un fichier .mara suivant le pattern HealthKit.mara."""
    safe_module = sanitize_mara_name(module_name)
    has_obs = has_observing(lifecycle, events)

    # Le compilateur n'accepte l'état (var) et les constantes (let) que dans un corps
    # de composant : tout le module est donc placé dans « rel op <Module> … t [ ] ».
    component = component_name(module_name)
    content = []

    if constants:
        content.append("// Constantes depuis le module Swift")
        content.append(generate_mara_constants(constants))
        content.append("")

    content.append("// Variables d'état du module (pattern HealthKit.mara)")
    content.append(generate_mara_state_vars(async_funcs, events, lifecycle))
    content.append("")

    content.append(generate_mara_private_refresh(async_funcs, events, lifecycle,
                                                  module_name, frameworks))

    if async_funcs:
        content.append("// Opérations publiques depuis les fonctions async Swift")
        content.append(generate_mara_async_ops(async_funcs, module_name))

    if properties:
        content.append("// Opérations pour les propriétés Swift")
        content.append(generate_mara_properties(properties, module_name))

    if lifecycle:
        content.append("// Opérations de cycle de vie")
        content.append(generate_mara_lifecycle_ops(lifecycle, module_name, has_obs))

    body = "\n".join(("    " + line).rstrip() for line in "\n".join(content).strip("\n").split("\n"))
    return (generate_mara_header(module_name, source_file, package_name)
            + f"rel op {component}: <[string ComponentView]>t [\n\n{body}\n];\n")


# --------------------------------------------------------------------------- #
# Génération des fichiers annexes (bridge JS, Maraset, RAbstractallowing, OEntry)
# --------------------------------------------------------------------------- #

def generate_bridge_js(module_name: str, async_funcs: List[Dict],
                        events: List[str], lifecycle: Dict[str, str],
                        properties: List[Dict]) -> str:
    """Génère le fichier bridge JavaScript de manière dynamique."""
    safe_module = sanitize_mara_name(module_name)

    lines = []
    lines.append(f"// {safe_module}Bridge.js — Pont JS vers MaratineKit pour {module_name} (target slura)")
    lines.append("")
    lines.append("import { callNative } from '@maratine/react-native/src/bridge/NativeBridge';")
    lines.append("")
    lines.append(f"const {safe_module}Bridge = {{")

    for f in async_funcs:
        params = ", ".join([p['mara_name'] for p in f['params']])
        lines.append(f"  {f['mara_name']}: ({params}) => callNative(\"{safe_module}.{f['mara_name']}\"),")

    for evt in events:
        evt_name = sanitize_mara_name(evt)
        lines.append(f"  on{evt_name}: () => callNative(\"{safe_module}.on{evt_name}\"),")

    for prop in properties:
        lines.append(f"  get{prop['name']}: () => callNative(\"{safe_module}.get_{prop['mara_name']}\"),")
        lines.append(f"  set{prop['name']}: (value) => callNative(\"{safe_module}.set_{prop['mara_name']}\", value),")

    if "OnCreate" in lifecycle:
        lines.append(f"  oncreate: () => callNative(\"{safe_module}.OnCreate\"),")
    if "OnDestroy" in lifecycle:
        lines.append(f"  ondestroy: () => callNative(\"{safe_module}.OnDestroy\"),")
    if "OnStartObserving" in lifecycle:
        lines.append(f"  onstartobserving: () => callNative(\"{safe_module}.OnStartObserving\"),")
    if "OnStopObserving" in lifecycle:
        lines.append(f"  onstopobserving: () => callNative(\"{safe_module}.OnStopObserving\"),")
    if "OnAppEntersBackground" in lifecycle:
        lines.append(f"  onappentersbackground: () => callNative(\"{safe_module}.OnAppEntersBackground\"),")
    if "OnAppEntersForeground" in lifecycle:
        lines.append(f"  onappentersforeground: () => callNative(\"{safe_module}.OnAppEntersForeground\"),")

    lines.append(f"  init: () => callNative(\"{safe_module}Init\"),")
    lines.append(f"  shutdown: () => callNative(\"{safe_module}Shutdown\"),")

    lines.append("};")
    lines.append("")
    lines.append(f"export default {safe_module}Bridge;")

    return "\n".join(lines)


def generate_maraset(package_name: str, module_name: str, version: str = "1.0.0",
                      permissions: List[str] = None, assets: List[Dict] = None) -> str:
    """Génère le fichier Maraset.yaml."""
    if permissions is None:
        permissions = ["mgc.device", "fs.read", "fs.write"]
    if assets is None:
        assets = []

    safe_module = sanitize_mara_name(module_name)

    lines = []
    lines.append("# --------------------------------------------------------------")
    lines.append(f"# Maraset – {module_name} MaratineKit (plateforme Slura OS)")
    lines.append("# --------------------------------------------------------------")
    lines.append("kind: library")
    lines.append("")
    lines.append("package:")
    lines.append(f"  name: packages***{package_name}")
    lines.append(f"  version: {version}")
    lines.append("  build: 20261207")
    lines.append("")
    lines.append("metadata:")
    lines.append("  bundle: marep")
    lines.append("  target: amd64")
    lines.append("  attributes:")
    lines.append(f"    SRID: SRID_{safe_module}")
    lines.append("    Marav: 0.1 build 20261207")
    lines.append(f'    display_name: "{module_name} MaratineKit for Slura OS"')
    lines.append("    description: |")
    lines.append(f"      MaratineKit module for {module_name} on Slura OS.")
    lines.append("      Provides native .mara implementation via DrvAPIInterCon, target slura (amd64).")
    lines.append("    slura_min: 1")
    lines.append("    slura_max: 5.0")
    lines.append("")
    lines.append("  entry: OEntry")
    lines.append("")
    lines.append("  permissions:")
    for p in permissions:
        lines.append(f"    - {p}")
    lines.append("")
    lines.append("resources:")
    lines.append("  - path: RAbstractallowing.xml")
    lines.append("    type: xml")
    lines.append("    description: \"Règles d'autorisation abstraites pour le sandbox Slura.\"")

    # Assets (xcassets, icônes launcher, images)
    if assets:
        lines.append("")
        lines.append("assets:")
        for a in assets:
            lines.append(f"  - path: {a['slasset_path']}")
            lines.append(f"    type: {a['type']}")
            lines.append(f"    name: {a['name']}")

    return "\n".join(lines)


def generate_ra_allowing(permissions: List[str] = None) -> str:
    """Génère le fichier RAbstractallowing.xml."""
    if permissions is None:
        permissions = ["mgc.device", "fs.read", "fs.write"]

    lines = []
    lines.append('<?xml version="1.0" encoding="UTF-8"?>')
    lines.append("<!-- Règles d'autorisation abstraites pour le sandbox Slura -->")
    lines.append("<allowing>")
    for p in permissions:
        lines.append(f'  <permission name="{p}" />')
    lines.append("</allowing>")

    return "\n".join(lines)


def generate_oentry_mara(module_name: str, lifecycle: Dict[str, str],
                          async_funcs: List[Dict], events: List[str]) -> str:
    """Génère le fichier OEntry.mara (point d'entrée du module) de manière dynamique.

    Suit le pattern HealthKit.mara avec état dans le composant.
    """
    safe_module = sanitize_mara_name(module_name)
    has_obs = has_observing(lifecycle, events)

    lines = []
    lines.append(f"//===================================================================")
    lines.append(f"//  OEntry.mara – Point d'entrée MaratineKit (target slura)")
    lines.append(f"//  Module : {module_name}/slura/base")
    lines.append(f"//  Auteur : Vyft Ltd")
    lines.append(f"//  Licence : MIT – 2026")
    lines.append(f"//===================================================================")
    lines.append("")
    lines.append("#base <MaratineKit>;")
    lines.append("#base <std***ComTpe***SlulFrmt***DrvAPIInterCon>;")
    lines.append("")

    # OnCreate
    lines.append(f"// OnCreate – initialisation du module {safe_module}")
    lines.append("rel op OnCreate: [] [")
    lines.append(f"    let _: <bool> = <DrvAPIInterCon***{safe_module}Init***>();")
    lines.append(f'    log: "{safe_module}: OnCreate";')
    lines.append("    ret 0;")
    lines.append("];")
    lines.append("")

    # OnDestroy
    lines.append(f"// OnDestroy – nettoyage à la destruction")
    lines.append("rel op OnDestroy: [] [")
    lines.append(f'    log: "{safe_module}: OnDestroy";')
    lines.append("    ret 0;")
    lines.append("];")
    lines.append("")

    # OnStartObserving
    if has_obs:
        lines.append(f"// OnStartObserving – démarre l'observation")
        lines.append("rel op OnStartObserving: [] [")
        lines.append(f"    let _: <bool> = <DrvAPIInterCon***{safe_module}StartObserving***>();")
        lines.append(f'    log: "{safe_module}: OnStartObserving";')
        lines.append("    ret 0;")
        lines.append("];")
        lines.append("")

    # OnStopObserving
    if has_obs:
        lines.append(f"// OnStopObserving – arrête l'observation")
        lines.append("rel op OnStopObserving: [] [")
        lines.append(f"    let _: <bool> = <DrvAPIInterCon***{safe_module}StopObserving***>();")
        lines.append(f'    log: "{safe_module}: OnStopObserving";')
        lines.append("    ret 0;")
        lines.append("];")
        lines.append("")

    # OnAppEntersBackground
    lines.append(f"// OnAppEntersBackground")
    lines.append("rel op OnAppEntersBackground: [] [")
    lines.append(f'    log: "{safe_module}: OnAppEntersBackground";')
    lines.append("    ret 0;")
    lines.append("];")
    lines.append("")

    # OnAppEntersForeground
    lines.append(f"// OnAppEntersForeground")
    lines.append("rel op OnAppEntersForeground: [] [")
    lines.append(f'    log: "{safe_module}: OnAppEntersForeground";')
    lines.append("    ret 0;")
    lines.append("];")

    return "\n".join(lines)


def extract_assets_from_package(source_files: List[Path], node_modules_root: Path) -> List[Dict]:
    """Extrait les assets (xcassets, icônes, images) des fichiers sources d'un package."""
    assets = []
    for sf in source_files:
        if sf.suffix in ASSET_EXTENSIONS:
            pkg_dir = get_package_dir(sf, node_modules_root)
            asset_info = {
                "path": sf,
                "name": sf.stem,
                "type": "xcassets" if sf.suffix == ".xcassets" else "image",
                "rel_path": sf.relative_to(pkg_dir),
            }
            assets.append(asset_info)
    return assets


def copy_assets_to_slura(assets: List[Dict], slura_dir: Path) -> List[Dict]:
    """Copie les assets vers slura/slassets/ et retourne les infos mises à jour."""
    import shutil
    slassets_dir = slura_dir / "slassets"
    slassets_dir.mkdir(parents=True, exist_ok=True)

    updated = []
    for asset in assets:
        dest = slassets_dir / asset["rel_path"]
        dest.parent.mkdir(parents=True, exist_ok=True)
        try:
            if asset["path"].is_dir():
                shutil.copytree(asset["path"], dest, dirs_exist_ok=True)
            else:
                shutil.copy2(asset["path"], dest)
        except Exception:
            continue
        updated.append({
            **asset,
            "dest_path": dest,
            "slasset_path": f"slassets/{asset['rel_path']}",
        })
    return updated


# --------------------------------------------------------------------------- #
# Traitement principal par package
# --------------------------------------------------------------------------- #

def process_package(source_files: List[Path], node_modules_root: Path,
                     maratine_base: Path) -> Dict:
    """Traite un package : génère tous les fichiers .mara, bridge, Maraset, RAbstractallowing.

    Génère UN .mara PAR module (chaque fichier Swift avec Name("...")+ModuleDefinition,
    chaque fichier ObjC avec EX_EXPORT_MODULE, chaque classe Swift @objc).
    Agrège aussi les définitions des fichiers .h et des View blocks imbriqués.
    """
    if not source_files:
        return {"package": "unknown", "status": "no_sources", "files": []}

    package_name = get_package_name_from_path(source_files[0], node_modules_root)
    package_dir = get_package_dir(source_files[0], node_modules_root)

    slura_dir = package_dir / "slura"
    base_dir = slura_dir / "base"
    bridge_dir = slura_dir / "bridge"

    base_dir.mkdir(parents=True, exist_ok=True)
    bridge_dir.mkdir(parents=True, exist_ok=True)

    generated_files = []
    all_modules = []

    # --- Lire le contenu de tous les fichiers sources ---
    file_contents = {}  # Path -> str
    swift_contents = []
    objc_contents = []
    header_contents = []

    for sf in source_files:
        try:
            c = sf.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        file_contents[sf] = c
        if sf.suffix == ".swift":
            swift_contents.append((sf, c))
        elif sf.suffix in (".m", ".mm"):
            objc_contents.append((sf, c))
        elif sf.suffix == ".h":
            header_contents.append((sf, c))

    if not file_contents:
        return {"package": package_name, "status": "no_content", "files": []}

    all_content = "\n".join(c for _, c in swift_contents + objc_contents + header_contents)

    # --- Étape 1: Trouver tous les fichiers Swift avec Name("...") + ModuleDefinition ---
    swift_modules = []  # list of (Path, module_name, content)
    for sf, c in swift_contents:
        if "Name(" in c and "ModuleDefinition" in c:
            mn = extract_module_name(c)
            if mn:
                swift_modules.append((sf, mn, c))

    # --- Étape 2: Trouver tous les fichiers ObjC avec EX_EXPORT_MODULE / RCT_EXPORT_MODULE ---
    objc_modules = []  # list of (Path, module_name, content)
    for sf, c in objc_contents:
        if "EX_EXPORT_MODULE" in c or "RCT_EXPORT_MODULE" in c or "RCT_EXTERN_MODULE" in c:
            mn = extract_objc_module_name(c)
            if mn:
                objc_modules.append((sf, mn, c))

    # --- Étape 3: Trouver toutes les classes Swift @objc ---
    swift_objc_classes = []  # list of (Path, class_name, content)
    for sf, c in swift_contents:
        if "@objc" in c and ("public class" in c or "class " in c):
            cn = extract_swift_objc_class_name(c)
            if cn:
                swift_objc_classes.append((sf, cn, c))

    # Si aucun module trouvé, on ne génère rien
    if not swift_modules and not objc_modules and not swift_objc_classes:
        return {"package": package_name, "status": "no_module_def", "files": []}

    # --- Traiter chaque module Swift (Name + ModuleDefinition) ---
    for sf, module_name, content in swift_modules:
        # Extraire depuis ce fichier spécifique
        async_funcs = extract_async_functions(content)
        events = extract_events(content)
        constants = extract_constants(content)
        lifecycle = extract_lifecycle_blocks(content)
        properties = extract_properties(content)
        frameworks = extract_frameworks(content)

        # Aussi extraire depuis les View blocks imbriqués (Props, AsyncFunctions, Events)
        view_props = extract_properties_from_view_blocks(content)
        view_funcs = extract_async_functions_from_view_blocks(content)
        view_events = extract_events_from_view_blocks(content)
        properties.extend(view_props)
        async_funcs.extend(view_funcs)
        events.extend(view_events)

        # Dédupliquer
        async_funcs = dedup_by_name(async_funcs)
        events = list(dict.fromkeys(events))
        constants = dedup_constants(constants)
        properties = dedup_by_name(properties)
        frameworks = list(dict.fromkeys(frameworks))

        permissions = determine_permissions(frameworks, content)

        # Générer le fichier .mara (nom de fichier = nom du module, PascalCase préservé)
        module_mara = generate_mara_file(
            module_name, sf.name, package_name,
            async_funcs, events, constants, lifecycle, properties, frameworks
        )
        module_mara_path = base_dir / f"{module_name}.mara"
        module_mara_path.write_text(module_mara, encoding="utf-8")
        generated_files.append(str(module_mara_path))

        # Générer OEntry.mara pour ce module
        oentry_mara = generate_oentry_mara(module_name, lifecycle, async_funcs, events)
        oentry_path = base_dir / f"OEntry_{sanitize_mara_name(module_name)}.mara"
        oentry_path.write_text(oentry_mara, encoding="utf-8")
        generated_files.append(str(oentry_path))

        # Générer le bridge JS pour ce module
        bridge_js = generate_bridge_js(module_name, async_funcs, events, lifecycle, properties)
        bridge_path = bridge_dir / f"{sanitize_mara_name(module_name)}Bridge.js"
        bridge_path.write_text(bridge_js, encoding="utf-8")
        generated_files.append(str(bridge_path))

        all_modules.append({
            "module": module_name,
            "source_file": sf.name,
            "async_funcs": [f["name"] for f in async_funcs],
            "events": events,
            "frameworks": frameworks,
            "permissions": permissions,
        })

    # --- Traiter chaque module Objective-C ---
    for sf, module_name, content in objc_modules:
        async_funcs = extract_objc_async_functions(content)
        events = extract_objc_events(content)
        constants = extract_objc_constants(content)
        frameworks = extract_objc_frameworks(content)

        # Aussi extraire depuis les headers du même package
        for _, hc in header_contents:
            constants.extend(extract_objc_constants(hc))
            frameworks.extend(extract_objc_frameworks(hc))

        # Dédupliquer
        async_funcs = dedup_by_name(async_funcs)
        events = list(dict.fromkeys(events))
        constants = dedup_constants(constants)
        frameworks = list(dict.fromkeys(frameworks))

        permissions = determine_permissions(frameworks, content)

        # Générer le fichier .mara
        module_mara = generate_mara_file(
            module_name, sf.name, package_name,
            async_funcs, events, constants, {}, [], frameworks
        )
        module_mara_path = base_dir / f"{module_name}.mara"
        module_mara_path.write_text(module_mara, encoding="utf-8")
        generated_files.append(str(module_mara_path))

        # Générer OEntry.mara pour ce module
        oentry_mara = generate_oentry_mara(module_name, {}, async_funcs, events)
        oentry_path = base_dir / f"OEntry_{sanitize_mara_name(module_name)}.mara"
        oentry_path.write_text(oentry_mara, encoding="utf-8")
        generated_files.append(str(oentry_path))

        # Générer le bridge JS pour ce module
        bridge_js = generate_bridge_js(module_name, async_funcs, events, {}, [])
        bridge_path = bridge_dir / f"{sanitize_mara_name(module_name)}Bridge.js"
        bridge_path.write_text(bridge_js, encoding="utf-8")
        generated_files.append(str(bridge_path))

        all_modules.append({
            "module": module_name,
            "source_file": sf.name,
            "async_funcs": [f["name"] for f in async_funcs],
            "events": events,
            "frameworks": frameworks,
            "permissions": permissions,
        })

    # --- Traiter chaque classe Swift @objc ---
    for sf, class_name, content in swift_objc_classes:
        async_funcs = extract_swift_objc_functions(content)
        constants = extract_swift_objc_constants(content)
        frameworks = extract_frameworks(content)

        # Dédupliquer
        async_funcs = dedup_by_name(async_funcs)
        constants = dedup_constants(constants)
        frameworks = list(dict.fromkeys(frameworks))

        permissions = determine_permissions(frameworks, content)

        # Générer le fichier .mara
        module_mara = generate_mara_file(
            class_name, sf.name, package_name,
            async_funcs, [], constants, {}, [], frameworks
        )
        module_mara_path = base_dir / f"{class_name}.mara"
        module_mara_path.write_text(module_mara, encoding="utf-8")
        generated_files.append(str(module_mara_path))

        # Générer OEntry.mara pour ce module
        oentry_mara = generate_oentry_mara(class_name, {}, async_funcs, [])
        oentry_path = base_dir / f"OEntry_{sanitize_mara_name(class_name)}.mara"
        oentry_path.write_text(oentry_mara, encoding="utf-8")
        generated_files.append(str(oentry_path))

        # Générer le bridge JS pour ce module
        bridge_js = generate_bridge_js(class_name, async_funcs, [], {}, [])
        bridge_path = bridge_dir / f"{sanitize_mara_name(class_name)}Bridge.js"
        bridge_path.write_text(bridge_js, encoding="utf-8")
        generated_files.append(str(bridge_path))

        all_modules.append({
            "module": class_name,
            "source_file": sf.name,
            "async_funcs": [f["name"] for f in async_funcs],
            "events": [],
            "frameworks": frameworks,
            "permissions": permissions,
        })

    # --- Traitement des assets (xcassets, icônes, images) ---
    assets = extract_assets_from_package(source_files, node_modules_root)
    copied_assets = copy_assets_to_slura(assets, slura_dir)

    # Générer un Maraset.yaml et RAbstractallowing.xml agrégés pour le package
    all_permissions = set()
    for m in all_modules:
        all_permissions.update(m["permissions"])

    maraset = generate_maraset(package_name, all_modules[0]["module"] if all_modules else package_name,
                                permissions=sorted(all_permissions), assets=copied_assets)
    maraset_path = slura_dir / "Maraset.yaml"
    maraset_path.write_text(maraset, encoding="utf-8")
    generated_files.append(str(maraset_path))

    ra_xml = generate_ra_allowing(sorted(all_permissions))
    ra_path = slura_dir / "RAbstractallowing.xml"
    ra_path.write_text(ra_xml, encoding="utf-8")
    generated_files.append(str(ra_path))

    # Générer le fichier .marep (référence le premier module comme entry)
    main_module = all_modules[0]["module"] if all_modules else package_name
    marep_content = f"""# ===================================================================
#  {package_name}.marep – MaratineKit package repository entry
#  Package : {package_name}
#  Modules : {', '.join(m['module'] for m in all_modules)}
#  Target : slura (amd64)
# ===================================================================

kind: marep
package: {package_name}
module: {main_module}
version: 1.0.0
target: slura
arch: amd64
entry: OEntry
base: slura/base
bridge: slura/bridge
"""
    marep_path = slura_dir / f"{package_name}.marep"
    marep_path.write_text(marep_content, encoding="utf-8")
    generated_files.append(str(marep_path))

    return {
        "package": package_name,
        "modules": all_modules,
        "status": "generated",
        "files": generated_files,
        "async_funcs": [f for m in all_modules for f in m["async_funcs"]],
        "events": [e for m in all_modules for e in m["events"]],
        "frameworks": list(dict.fromkeys(f for m in all_modules for f in m["frameworks"])),
        "permissions": sorted(all_permissions),
    }


def scan_node_modules(node_modules_root: Path) -> Dict[str, List[Path]]:
    """Scanne node_modules et regroupe les fichiers sources par package.

    Ne parcourt que les dossiers ios/ et macos/ (et leurs sous-dossiers),
    en ignorant .pnpm et .ignored pour la performance.
    """
    packages = {}
    node_modules_str = str(node_modules_root)

    for root, dirs, files in os.walk(node_modules_root):
        # Ignorer .pnpm et .ignored pour la performance
        dirs[:] = [d for d in dirs if d not in (".pnpm", ".ignored", "node_modules")]

        # Ne traiter que les dossiers qui contiennent ios ou macos dans leur chemin
        rel = os.path.relpath(root, node_modules_str)
        parts = rel.split(os.sep)
        if "ios" not in parts and "macos" not in parts:
            continue

        for f in files:
            if not any(f.endswith(ext) for ext in SOURCE_EXTENSIONS | ASSET_EXTENSIONS):
                continue

            file_path = Path(root) / f
            if should_ignore_file(file_path):
                continue

            package_name = get_package_name_from_path(file_path, node_modules_root)
            if package_name not in packages:
                packages[package_name] = []
            packages[package_name].append(file_path)

    return packages


# --------------------------------------------------------------------------- #
# Génération de projets React Native / Expo pour slura (pattern marai new)
# --------------------------------------------------------------------------- #

def generate_rn_app_template(output_dir: Path, project_name: str) -> List[str]:
    """Génère un squelette d'application React Native pour slura."""
    files = []

    app_dir = output_dir / f"{project_name}.marep"
    base_dir = app_dir / "base"
    bridge_dir = app_dir / "bridge"
    assets_dir = app_dir / f"{project_name}.slasset"

    # Supprimer l'ancien dossier si c'est un fichier ou un dossier existant
    if app_dir.exists():
        if app_dir.is_file():
            app_dir.unlink()
        else:
            import shutil
            shutil.rmtree(app_dir)

    base_dir.mkdir(parents=True, exist_ok=True)
    bridge_dir.mkdir(parents=True, exist_ok=True)
    assets_dir = app_dir / "slassets"
    assets_dir.mkdir(parents=True, exist_ok=True)

    # Créer les dossiers slassets par défaut avec icônes launcher (React Native)
    appiconset_dir = assets_dir / "AppIcon.appiconset"
    appiconset_dir.mkdir(parents=True, exist_ok=True)
    contents_json = {
        "images": [
            {"filename": "icon-1024.png", "idiom": "universal", "scale": "1x", "size": "1024x1024"},
            {"filename": "icon-180.png", "idiom": "iphone", "scale": "3x", "size": "60x60"},
            {"filename": "icon-167.png", "idiom": "ipad", "scale": "2x", "size": "83.5x83.5"},
        ],
        "info": {"version": 1, "author": "xcode"}
    }
    (appiconset_dir / "Contents.json").write_text(json.dumps(contents_json, indent=2), encoding="utf-8")

    imageset_dir = assets_dir / "LaunchScreen.imageset"
    imageset_dir.mkdir(parents=True, exist_ok=True)
    launch_contents = {
        "images": [
            {"filename": "launchscreen.png", "idiom": "universal", "scale": "1x"}
        ],
        "info": {"version": 1, "author": "xcode"}
    }
    (imageset_dir / "Contents.json").write_text(json.dumps(launch_contents, indent=2), encoding="utf-8")

    # .marep
    marep = f"""# ===================================================================
#  {project_name}.marep – Application React Native pour Slura OS
#  Target : slura (amd64)
# ===================================================================

kind: marep
package: base***{project_name}
module: {project_name}
version: 1.0.0
target: slura
arch: amd64
entry: OEntry
base: slura/base
bridge: slura/bridge
"""
    p = app_dir / f"{project_name}.marep"
    p.write_text(marep, encoding="utf-8")
    files.append(str(p))

    # Maraset.yaml
    maraset = f"""# --------------------------------------------------------------
# Maraset – {project_name} React Native pour Slura OS
# --------------------------------------------------------------

package:
  name: base***{project_name}
  version: 1.0.0
  build: 20261207

metadata:
  bundle: marep
  target: amd64
  attributes:
    SRID: SRID_{project_name.lower()}
    Marav: 0.1 build 20261207
    display_name: "{project_name}"
    description: |
      {project_name} — application React Native pour Slura OS générée par MaratineKit.
    slura_min: 1
    slura_max: 5.0

  entry: OEntry
  lifecycle: LAPrevent

  permissions:
    - gpu.framebuffer
    - fs.read
    - fs.write

dependencies:
  basecon:
    base***LAPrevent: 1.0.0
    base***OEntry: 1.0.0

resources:
  - path: RAbstractallowing.xml
    type: xml
    description: "Règles d'autorisation abstraites pour le sandbox Slura."

assets:
  - path: slassets/AppIcon.appiconset
    type: xcassets
    name: AppIcon
  - path: slassets/LaunchScreen.imageset
    type: imageset
    name: LaunchScreen
"""
    p = app_dir / "Maraset.yaml"
    p.write_text(maraset, encoding="utf-8")
    files.append(str(p))

    # RAbstractallowing.xml avec SpringBoard (React Native)
    ra = f"""<?xml version="1.0" encoding="UTF-8"?>
<RAbstractallowing>
    <SRID>SRID_{project_name.lower()}</SRID>
    <Publisher>Vyft Ltd</Publisher>
    <SigningKey>PRIMARY_VALIDATOR_PUBKEY</SigningKey>
    <Permissions>
        <Allow>gpu.framebuffer</Allow>
        <Allow>fs.read</Allow>
        <Allow>fs.write</Allow>
    </Permissions>
    <DriverDeps />
    <SigningCert></SigningCert>
    <CertFingerprint></CertFingerprint>
    <Signature></Signature>
    <Location>Manchester, UK</Location>
    <SpringBoard>
        <Icon>slassets/AppIcon.appiconset</Icon>
        <LaunchScreen>slassets/LaunchScreen.imageset</LaunchScreen>
        <BundleId>base***{project_name}</BundleId>
        <DisplayName>{project_name}</DisplayName>
    </SpringBoard>
</RAbstractallowing>
"""
    p = app_dir / "RAbstractallowing.xml"
    p.write_text(ra, encoding="utf-8")
    files.append(str(p))

    # OEntry.mara
    oentry = f"""//===================================================================
//  OEntry.mara – Point d'entrée React Native (target slura)
//  Projet : {project_name}.marep
//  Auteur : Vyft Ltd
//  Licence : MIT – 2026
//===================================================================

#base <MaratineKit>;
#base <std***ComTpe***SlulFrmt***DrvAPIInterCon>;

rel op OnCreate: [] [
    let _: <bool> = <DrvAPIInterCon***{project_name}Init***>();
    log: "{project_name}: OnCreate";
    ret 0;
];

rel op OnDestroy: [] [
    log: "{project_name}: OnDestroy";
    ret 0;
];

rel op OnAppEntersBackground: [] [
    log: "{project_name}: OnAppEntersBackground";
    ret 0;
];

rel op OnAppEntersForeground: [] [
    log: "{project_name}: OnAppEntersForeground";
    ret 0;
];
"""
    p = base_dir / "OEntry.mara"
    p.write_text(oentry, encoding="utf-8")
    files.append(str(p))

    # App.mara (composant principal React Native)
    app_mara = f"""//===================================================================
//  App.mara – Composant principal React Native (target slura)
//  Projet : {project_name}.marep
//  Auteur : Vyft Ltd
//  Licence : MIT – 2026
//===================================================================

#base <std***core***self***[ ComponentView, RenderContext ]>;
#base <MaratineKit>;
#base <std***ComTpe***SlulFrmt***[ DrvAPIInterCon ]>;

rel cl App: <[string ComponentView]>t [

    rel cl Render: [ctx string, fnt ptr] [
        let w: <i32> = <DrvAPIInterCon***GpuGetWidth***()>;
        let h: <i32> = <DrvAPIInterCon***GpuGetHeight***()>;

        // Fond
        let _: <i32> = <DrvAPIInterCon***GpuDrawRect***>(ctx, 0, 0, w, h, 0xFF1A1A2E);

        // Titre
        let title: <string> = "{project_name}";
        let tw: <i32> = <DrvAPIInterCon***TextMeasureW***>(title, fnt);
        let tx: <i32> = (w - tw) / 2;

        let _: <i32> = <DrvAPIInterCon***TextRender***>(ctx, title, tx, 20, fnt, 0xFFFFFFFF);

        // Sous-titre
        let sub: <string> = "React Native pour MaratineKit";
        let sw: <i32> = <DrvAPIInterCon***TextMeasureW***>(sub, fnt);
        let sx: <i32> = (w - sw) / 2;

        let _: <i32> = <DrvAPIInterCon***TextRender***>(ctx, sub, sx, 60, fnt, 0xFF888888);

        ret 0;
    ];
];
"""
    p = base_dir / "App.mara"
    p.write_text(app_mara, encoding="utf-8")
    files.append(str(p))

    # LAPrevent.mara (cycle de vie)
    lap = f"""//===================================================================
//  LAPPrevent.mara – App Lifecycle Layer (MAREP)
//  Projet : {project_name}.marep
//  Auteur : Vyft Ltd
//  Licence : MIT – 2026
//===================================================================

#base <std***core***self***[ AppLifecycle, ComponentView, RenderContext ]>;
#base <std***ComTpe***SlulFrmt***[ DrvAPIInterCon ]>;
#base <MaratineKit>;
#base <std***core***self***[ App ]>;

rel op LAPrevent: <[string AppLifecycle]>t [

    var Architecture: <string> = "";
    var _ctx:         <string> = "";

    rel op Launch: [arch string] [
        Architecture = arch;
        log: "{project_name}: demarrage - arch " + arch;

        _ctx = <MaratineKit***RenderContext***New()>();

        var fnt: <ptr> = <DrvAPIInterCon***FontLoad***>("SDC:/assets/fonts/brsonomasemibold.ttf");
        if (fnt == nullptr) [ fnt = <DrvAPIInterCon***FontGetDefault***>(); ];

        var running: <bool> = true;
        loop (running) [
            let renderResult: <i32> = <App***Render>(_ctx, fnt);

            if (renderResult != 0) [ running = false; ];
        ];

        let _: <i32> = self***onDestroy();
        ret 0;
    ];

    rel op onPause: [] [
        let _: <i32> = <MaratineKit***RenderContext***Suspend()>;
        ret 0;
    ];

    rel op onResume: [] [
        let _: <i32> = <MaratineKit***RenderContext***Resume()>;
        ret 0;
    ];

    rel cl onDestroy: [] [
        let _: <i32> = <MaratineKit***RenderContext***Destroy()>;
        log: "{project_name}: arrete";
        ret 0;
    ];
];
"""
    p = base_dir / "LAPrevent.mara"
    p.write_text(lap, encoding="utf-8")
    files.append(str(p))

    return files


def generate_expo_app_template(output_dir: Path, project_name: str) -> List[str]:
    """Génère un squelette d'application Expo pour slura."""
    files = []

    app_dir = output_dir / f"{project_name}.marep"
    base_dir = app_dir / "base"
    bridge_dir = app_dir / "bridge"
    assets_dir = app_dir / f"{project_name}.slasset"

    # Supprimer l'ancien dossier si existant
    if app_dir.exists():
        if app_dir.is_file():
            app_dir.unlink()
        else:
            import shutil
            shutil.rmtree(app_dir)

    base_dir.mkdir(parents=True, exist_ok=True)
    bridge_dir.mkdir(parents=True, exist_ok=True)
    assets_dir = app_dir / "slassets"
    assets_dir.mkdir(parents=True, exist_ok=True)

    # Créer les dossiers slassets par défaut avec icônes launcher (Expo)
    appiconset_dir = assets_dir / "AppIcon.appiconset"
    appiconset_dir.mkdir(parents=True, exist_ok=True)
    contents_json = {
        "images": [
            {"filename": "icon-1024.png", "idiom": "universal", "scale": "1x", "size": "1024x1024"},
            {"filename": "icon-180.png", "idiom": "iphone", "scale": "3x", "size": "60x60"},
            {"filename": "icon-167.png", "idiom": "ipad", "scale": "2x", "size": "83.5x83.5"},
        ],
        "info": {"version": 1, "author": "xcode"}
    }
    (appiconset_dir / "Contents.json").write_text(json.dumps(contents_json, indent=2), encoding="utf-8")

    imageset_dir = assets_dir / "LaunchScreen.imageset"
    imageset_dir.mkdir(parents=True, exist_ok=True)
    launch_contents = {
        "images": [
            {"filename": "launchscreen.png", "idiom": "universal", "scale": "1x"}
        ],
        "info": {"version": 1, "author": "xcode"}
    }
    (imageset_dir / "Contents.json").write_text(json.dumps(launch_contents, indent=2), encoding="utf-8")

    # .marep
    marep = f"""# ===================================================================
#  {project_name}.marep – Application Expo pour Slura OS
#  Target : slura (amd64)
# ===================================================================

kind: marep
package: base***{project_name}
module: {project_name}
version: 1.0.0
target: slura
arch: amd64
entry: OEntry
base: slura/base
bridge: slura/bridge
"""
    p = app_dir / f"{project_name}.marep"
    p.write_text(marep, encoding="utf-8")
    files.append(str(p))

    # Maraset.yaml
    maraset = f"""# --------------------------------------------------------------
# Maraset – {project_name} Expo pour Slura OS
# --------------------------------------------------------------

package:
  name: base***{project_name}
  version: 1.0.0
  build: 20261207

metadata:
  bundle: marep
  target: amd64
  attributes:
    SRID: SRID_{project_name.lower()}
    Marav: 0.1 build 20261207
    display_name: "{project_name}"
    description: |
      {project_name} — application Expo pour Slura OS générée par MaratineKit.
    slura_min: 1
    slura_max: 5.0

  entry: OEntry
  lifecycle: LAPrevent

  permissions:
    - gpu.framebuffer
    - fs.read
    - fs.write

dependencies:
  basecon:
    base***LAPrevent: 1.0.0
    base***OEntry: 1.0.0

resources:
  - path: RAbstractallowing.xml
    type: xml
    description: "Règles d'autorisation abstraites pour le sandbox Slura."

assets:
  - path: slassets/AppIcon.appiconset
    type: xcassets
    name: AppIcon
  - path: slassets/LaunchScreen.imageset
    type: imageset
    name: LaunchScreen
"""
    p = app_dir / "Maraset.yaml"
    p.write_text(maraset, encoding="utf-8")
    files.append(str(p))

    # RAbstractallowing.xml avec SpringBoard (Expo)
    ra = f"""<?xml version="1.0" encoding="UTF-8"?>
<RAbstractallowing>
    <SRID>SRID_{project_name.lower()}</SRID>
    <Publisher>Vyft Ltd</Publisher>
    <SigningKey>PRIMARY_VALIDATOR_PUBKEY</SigningKey>
    <Permissions>
        <Allow>gpu.framebuffer</Allow>
        <Allow>fs.read</Allow>
        <Allow>fs.write</Allow>
    </Permissions>
    <DriverDeps />
    <SigningCert></SigningCert>
    <CertFingerprint></CertFingerprint>
    <Signature></Signature>
    <Location>Manchester, UK</Location>
    <SpringBoard>
        <Icon>slassets/AppIcon.appiconset</Icon>
        <LaunchScreen>slassets/LaunchScreen.imageset</LaunchScreen>
        <BundleId>base***{project_name}</BundleId>
        <DisplayName>{project_name}</DisplayName>
    </SpringBoard>
</RAbstractallowing>
"""
    p = app_dir / "RAbstractallowing.xml"
    p.write_text(ra, encoding="utf-8")
    files.append(str(p))

    # OEntry.mara
    oentry = f"""//===================================================================
//  OEntry.mara – Point d'entrée Expo (target slura)
//  Projet : {project_name}.marep
//  Auteur : Vyft Ltd
//  Licence : MIT – 2026
//===================================================================

#base <MaratineKit>;
#base <std***ComTpe***SlulFrmt***DrvAPIInterCon>;

rel op OnCreate: [] [
    let _: <bool> = <DrvAPIInterCon***{project_name}Init***>();
    log: "{project_name}: OnCreate";
    ret 0;
];

rel op OnDestroy: [] [
    log: "{project_name}: OnDestroy";
    ret 0;
];

rel op OnAppEntersBackground: [] [
    log: "{project_name}: OnAppEntersBackground";
    ret 0;
];

rel op OnAppEntersForeground: [] [
    log: "{project_name}: OnAppEntersForeground";
    ret 0;
];
"""
    p = base_dir / "OEntry.mara"
    p.write_text(oentry, encoding="utf-8")
    files.append(str(p))

    # App.mara (composant principal Expo)
    app_mara = f"""//===================================================================
//  App.mara – Composant principal Expo (target slura)
//  Projet : {project_name}.marep
//  Auteur : Vyft Ltd
//  Licence : MIT – 2026
//===================================================================

#base <std***core***self***[ ComponentView, RenderContext ]>;
#base <MaratineKit>;
#base <std***ComTpe***SlulFrmt***[ DrvAPIInterCon ]>;

rel cl App: <[string ComponentView]>t [

    rel cl Render: [ctx string, fnt ptr] [
        let w: <i32> = <DrvAPIInterCon***GpuGetWidth***()>;
        let h: <i32> = <DrvAPIInterCon***GpuGetHeight***()>;

        // Fond
        let _: <i32> = <DrvAPIInterCon***GpuDrawRect***>(ctx, 0, 0, w, h, 0xFF1A1A2E);

        // Titre
        let title: <string> = "{project_name}";
        let tw: <i32> = <DrvAPIInterCon***TextMeasureW***>(title, fnt);
        let tx: <i32> = (w - tw) / 2;

        let _: <i32> = <DrvAPIInterCon***TextRender***>(ctx, title, tx, 20, fnt, 0xFFFFFFFF);

        // Sous-titre
        let sub: <string> = "Expo pour MaratineKit";
        let sw: <i32> = <DrvAPIInterCon***TextMeasureW***>(sub, fnt);
        let sx: <i32> = (w - sw) / 2;

        let _: <i32> = <DrvAPIInterCon***TextRender***>(ctx, sub, sx, 60, fnt, 0xFF888888);

        ret 0;
    ];
];
"""
    p = base_dir / "App.mara"
    p.write_text(app_mara, encoding="utf-8")
    files.append(str(p))

    # LAPrevent.mara (cycle de vie)
    lap = f"""//===================================================================
//  LAPrevent.mara – App Lifecycle Layer (MAREP)
//  Projet : {project_name}.marep
//  Auteur : Vyft Ltd
//  Licence : MIT – 2026
//===================================================================

#base <std***core***self***[ AppLifecycle, ComponentView, RenderContext ]>;
#base <std***ComTpe***SlulFrmt***[ DrvAPIInterCon ]>;
#base <MaratineKit>;
#base <std***core***self***[ App ]>;

rel op LAPrevent: <[string AppLifecycle]>t [

    var Architecture: <string> = "";
    var _ctx:         <string> = "";

    rel op Launch: [arch string] [
        Architecture = arch;
        log: "{project_name}: demarrage - arch " + arch;

        _ctx = <MaratineKit***RenderContext***New()>();

        var fnt: <ptr> = <DrvAPIInterCon***FontLoad***>("SDC:/assets/fonts/brsonomasemibold.ttf");
        if (fnt == nullptr) [ fnt = <DrvAPIInterCon***FontGetDefault***>(); ];

        var running: <bool> = true;
        loop (running) [
            let renderResult: <i32> = <App***Render>(_ctx, fnt);

            if (renderResult != 0) [ running = false; ];
        ];

        let _: <i32> = self***onDestroy();
        ret 0;
    ];

    rel op onPause: [] [
        let _: <i32> = <MaratineKit***RenderContext***Suspend()>;
        ret 0;
    ];

    rel op onResume: [] [
        let _: <i32> = <MaratineKit***RenderContext***Resume()>;
        ret 0;
    ];

    rel cl onDestroy: [] [
        let _: <i32> = <MaratineKit***RenderContext***Destroy()>;
        log: "{project_name}: arrete";
        ret 0;
    ];
];
"""
    p = base_dir / "LAPrevent.mara"
    p.write_text(lap, encoding="utf-8")
    files.append(str(p))

    return files


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #

def main():
    parser = argparse.ArgumentParser(
        description="Générateur universel de modules MaratineKit (.mara) pour React Native / Expo"
    )
    parser.add_argument("node_modules_root", nargs="?", default=DEFAULT_NODE_MODULES,
                        help="Racine de node_modules (défaut: node_modules)")
    parser.add_argument("maratine_base_dir", nargs="?", default=DEFAULT_MARATINE_BASE,
                        help="Répertoire base de MaratineKit (défaut: MARATINE_STDLIB)")
    parser.add_argument("output_dir", nargs="?", default=DEFAULT_OUTPUT_DIR,
                        help="Répertoire de sortie pour les projets générés (défaut: dossier courant)")
    parser.add_argument("--react-native", action="store_true",
                        help="Génère un squelette d'app React Native pour slura")
    parser.add_argument("--expo", action="store_true",
                        help="Génère un squelette d'app Expo pour slura")
    parser.add_argument("--all", action="store_true",
                        help="Génère React Native + Expo (défaut si aucun flag)")
    args = parser.parse_args()

    node_modules_root = Path(args.node_modules_root)
    maratine_base = Path(args.maratine_base_dir)
    output_dir = Path(args.output_dir)

    if not node_modules_root.exists():
        print(f"ERREUR: node_modules root n'existe pas: {node_modules_root}")
        sys.exit(1)

    if not maratine_base.exists():
        print(f"ERREUR: MaratineKit base n'existe pas: {maratine_base}")
        sys.exit(1)

    # Déterminer quels types de projets générer
    gen_rn = args.react_native or args.all or (not args.react_native and not args.expo)
    gen_expo = args.expo or args.all or (not args.react_native and not args.expo)

    print(f"Scanning node_modules: {node_modules_root}")
    print(f"MaratineKit base: {maratine_base}")
    print(f"Output dir: {output_dir}")
    print(f"Génération React Native: {gen_rn}, Expo: {gen_expo}")
    print()

    packages = scan_node_modules(node_modules_root)

    print(f"Trouvé {len(packages)} packages avec sources Swift/Objective-C")
    print()

    results = []
    for pkg_name, source_files in sorted(packages.items()):
        print(f"Traitement: {pkg_name} ({len(source_files)} fichiers sources)")
        result = process_package(source_files, node_modules_root, maratine_base)
        results.append(result)

        if result["status"] == "generated":
            print(f"  -> Modules: {[m['module'] for m in result['modules']]}")
            print(f"  -> Fonctions async: {result['async_funcs']}")
            print(f"  -> Événements: {result['events']}")
            print(f"  -> Frameworks: {result['frameworks']}")
            print(f"  -> Permissions: {result['permissions']}")
            print(f"  -> Fichiers générés: {len(result['files'])}")
        else:
            print(f"  -> Statut: {result['status']}")
        print()

    generated = sum(1 for r in results if r["status"] == "generated")
    print("=" * 60)
    print(f"Résumé: {generated}/{len(results)} packages générés avec succès")

    # Générer les projets React Native / Expo si demandé
    if gen_rn:
        print()
        print("Génération du projet React Native pour slura...")
        rn_files = generate_rn_app_template(output_dir, "ShiDialer")
        print(f"  -> {len(rn_files)} fichiers générés dans {output_dir / 'ShiDialer.marep'}")

    if gen_expo:
        print()
        print("Génération du projet Expo pour slura...")
        expo_files = generate_expo_app_template(output_dir, "ShiDialerExpo")
        print(f"  -> {len(expo_files)} fichiers générés dans {output_dir / 'ShiDialerExpo.marep'}")

    report = {
        "total_packages": len(results),
        "generated": generated,
        "results": results,
    }
    report_path = Path("mara_generation_report.json")
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Rapport sauvegardé: {report_path}")


if __name__ == "__main__":
    main()
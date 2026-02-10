import argparse
import os
from typing import Any, Dict, List

import npc_tools


DEFAULT_NPCS_PATH = os.path.join(os.path.dirname(__file__), "data", "npcs.yaml")
DEFAULT_INDEX_PATH = os.path.join(os.path.dirname(__file__), "data", "npc_index.yaml")
ARCHETYPES = ("fighter", "civilian", "mage")


def load_yaml_or_empty(path: str, root_key: str) -> Dict[str, Any]:
    if not os.path.exists(path):
        return {root_key: []}
    data = npc_tools.load_yaml(path)
    if not isinstance(data, dict) or root_key not in data:
        return {root_key: []}
    return data


def load_yaml_list(path: str, root_key: str) -> List[Dict[str, Any]]:
    data = npc_tools.load_yaml(path)
    if not isinstance(data, dict):
        raise ValueError(f"Invalid YAML structure in {path}")
    items = data.get(root_key)
    if not isinstance(items, list):
        raise ValueError(f"Missing '{root_key}' list in {path}")
    return [item for item in items if isinstance(item, dict)]


def prompt(text: str, required: bool = True, default: str | None = None) -> str:
    while True:
        suffix = f" [{default}]" if default is not None else ""
        value = input(f"{text}{suffix}: ").strip()
        if not value and default is not None:
            return default
        if value or not required:
            return value


def prompt_int(text: str, required: bool = True, default: int | None = None) -> int:
    while True:
        value = prompt(text, required=required, default=str(default) if default is not None else None)
        if not value and not required:
            return 0
        try:
            return int(value)
        except ValueError:
            print("Please enter a valid integer.")


def prompt_bool(text: str, default: bool = False) -> bool:
    default_str = "y" if default else "n"
    value = prompt(text, required=False, default=default_str).lower()
    return value in ("y", "yes", "true", "1")


def clamp(value: int, minimum: int, maximum: int) -> int:
    return max(minimum, min(maximum, value))


def scale_level(level: int, minimum: int, maximum: int) -> int:
    if level <= 1:
        return minimum
    if level >= 100:
        return maximum
    ratio = (level - 1) / 99
    return int(round(minimum + (maximum - minimum) * ratio))


def chapter_from_level(level: int) -> int:
    return clamp((level - 1) // 20 + 1, 1, 6)


def archetype_defaults(archetype: str, level: int) -> Dict[str, Any]:
    archetype = archetype.lower()
    if archetype not in ARCHETYPES:
        archetype = "civilian"
    level = clamp(level, 1, 100)

    if archetype == "fighter":
        strength = scale_level(level, 60, 200)
        dexterity = scale_level(level, 30, 140)
        mana = scale_level(level, 0, 40)
        hitpoints = scale_level(level, 40, 200)
        if level >= 70:
            tactic = "FAI_HUMAN_MASTER"
        elif level >= 40:
            tactic = "FAI_HUMAN_STRONG"
        else:
            tactic = "FAI_HUMAN_NORMAL"
        fight_skills = scale_level(level, 25, 100)
    elif archetype == "mage":
        strength = scale_level(level, 10, 80)
        dexterity = scale_level(level, 10, 80)
        mana = scale_level(level, 80, 200)
        hitpoints = scale_level(level, 25, 140)
        if level >= 70:
            tactic = "FAI_HUMAN_STRONG"
        elif level >= 40:
            tactic = "FAI_HUMAN_NORMAL"
        else:
            tactic = "FAI_HUMAN_COWARD"
        fight_skills = scale_level(level, 10, 60)
    else:
        strength = scale_level(level, 10, 60)
        dexterity = scale_level(level, 10, 60)
        mana = scale_level(level, 0, 30)
        hitpoints = scale_level(level, 20, 120)
        tactic = "FAI_HUMAN_COWARD"
        fight_skills = scale_level(level, 5, 40)

    return {
        "chapter": chapter_from_level(level),
        "fight_tactic": tactic,
        "fight_skills": fight_skills,
        "stats": {
            "strength": clamp(strength, 0, 200),
            "dexterity": clamp(dexterity, 0, 200),
            "mana": clamp(mana, 0, 200),
            "hitpoints": clamp(hitpoints, 0, 200),
        },
    }


def archetype_visual_defaults(archetype: str) -> Dict[str, Any]:
    archetype = archetype.lower()
    if archetype == "fighter":
        return {
            "gender": "MALE",
            "head": "Hum_Head_Bald",
            "face": "Face_N_Normal01",
            "body": "BodyTex_N",
            "overlay": "Humans_Militia.mds",
            "fatness": 0,
        }
    if archetype == "mage":
        return {
            "gender": "MALE",
            "head": "Hum_Head_Bald",
            "face": "Face_N_Milten",
            "body": "BodyTex_N",
            "overlay": "Humans_Mage.mds",
            "fatness": 0,
        }
    return {
        "gender": "MALE",
        "head": "Hum_Head_Normal",
        "face": "Face_N_Normal05",
        "body": "BodyTex_N",
        "overlay": "Humans_Relaxed.mds",
        "fatness": 0,
    }


def archetype_routine_action(archetype: str) -> str:
    archetype = archetype.lower()
    if archetype == "mage":
        return "TA_Read_Bookstand"
    if archetype == "fighter":
        return "TA_Stand_Guarding"
    return "TA_Smalltalk"


def build_npc_from_minimal(entry: Dict[str, Any]) -> Dict[str, Any]:
    npc_id = entry.get("id")
    level = entry.get("level", 1)
    archetype = entry.get("archetype", "civilian")
    defaults = archetype_defaults(archetype, int(level))
    visuals = archetype_visual_defaults(archetype)
    if entry.get("armor"):
        visuals["armor"] = entry["armor"]

    npc: Dict[str, Any] = {
        "symbol": entry.get("symbol", f"NPC_{npc_id}"),
        "base": entry.get("base", "Npc_Default"),
        "name": entry.get("name", f"NPC {npc_id}"),
        "guild": entry.get("guild", "GIL_BAU"),
        "id": npc_id,
        "voice": entry.get("voice", 0),
        "flags": entry.get("flags", 0),
        "npctype": entry.get("npctype", "NPCTYPE_MAIN"),
        "fight_tactic": defaults["fight_tactic"],
        "attributes": {"chapter": defaults["chapter"]},
        "fight": {"skills": defaults["fight_skills"]},
        "stats": defaults["stats"],
        "inventory": {"ambient": True},
        "visuals": visuals,
        "level": level,
        "default_position": entry.get("default_position", ""),
    }

    equipped_item = entry.get("equipped_item")
    if equipped_item:
        npc["equipment"] = [equipped_item]

    routine_action = archetype_routine_action(archetype)
    waypoint = entry.get("default_position", "")
    if waypoint:
        routine_name = f"Rtn_Start_{npc_id}"
        npc["routine"] = {
            "func": routine_name,
            "tasks": [
                {"action": routine_action, "from": "08:00", "to": "23:00", "wp": waypoint},
                {"action": routine_action, "from": "23:00", "to": "08:00", "wp": waypoint},
            ],
        }

    for key in [
        "symbol",
        "base",
        "name",
        "guild",
        "id",
        "voice",
        "flags",
        "npctype",
        "fight_tactic",
        "attributes",
        "fight",
        "stats",
        "inventory",
        "visuals",
        "equipment",
        "routine",
        "routines",
    ]:
        if key in entry:
            npc[key] = entry[key]

    daily_routine = entry.get("daily_routine")
    if daily_routine:
        if "routine" in npc and isinstance(npc["routine"], dict):
            npc["routine"]["func"] = daily_routine
        elif "routines" in npc:
            for routine in npc["routines"]:
                if routine.get("func") == daily_routine:
                    npc["routine"] = routine
                    break

    return npc


def collect_routines() -> Dict[str, Any]:
    routines: List[Dict[str, Any]] = []
    daily_routine: Dict[str, Any] | None = None

    while prompt_bool("Add a routine?", default=False):
        func_name = prompt("Routine function name (e.g., Rtn_Start_900)")
        tasks: List[Dict[str, Any]] = []
        while prompt_bool("Add a task to this routine?", default=True):
            action = prompt("Action (e.g., TA_Stand_Guarding)")
            start_time = prompt("From time (HH:MM)")
            end_time = prompt("To time (HH:MM)")
            waypoint = prompt("Waypoint")
            tasks.append({"action": action, "from": start_time, "to": end_time, "wp": waypoint})
        routine = {"func": func_name, "tasks": tasks}
        routines.append(routine)
        if daily_routine is None:
            daily_routine = routine

    result: Dict[str, Any] = {}
    if daily_routine:
        result["routine"] = daily_routine
    if len(routines) > 1:
        result["routines"] = routines
    return result


def build_npc_definition(npc_id: int) -> Dict[str, Any]:
    archetype = prompt("Archetype (fighter/civilian/mage)", default="civilian")
    level = prompt_int("Level (1-100)", default=1)
    defaults = archetype_defaults(archetype, level)
    npc: Dict[str, Any] = {
        "symbol": prompt("NPC symbol (e.g., VLK_999_TestNPC)"),
        "base": prompt("Base instance", default="Npc_Default"),
        "name": prompt("NPC name"),
        "guild": prompt("Guild (e.g., GIL_BAU)"),
        "id": npc_id,
        "voice": prompt_int("Voice", required=False, default=0),
        "flags": prompt("Flags (e.g., 0 or NPC_FLAG_IMMORTAL)", default="0"),
        "npctype": prompt("NPCTYPE (e.g., NPCTYPE_MAIN)", default="NPCTYPE_MAIN"),
        "fight_tactic": prompt("Fight tactic (e.g., FAI_HUMAN_STRONG)", default=defaults["fight_tactic"]),
    }

    npc["attributes"] = {
        "chapter": prompt_int("Attribute chapter (1-6)", default=defaults["chapter"])
    }
    npc["fight"] = {"skills": prompt_int("Fight skills (0-100)", default=defaults["fight_skills"])}
    npc["stats"] = {
        "strength": prompt_int("Strength (0-200)", default=defaults["stats"]["strength"]),
        "dexterity": prompt_int("Dexterity (0-200)", default=defaults["stats"]["dexterity"]),
        "mana": prompt_int("Mana (0-200)", default=defaults["stats"]["mana"]),
        "hitpoints": prompt_int("Hitpoints (0-200)", default=defaults["stats"]["hitpoints"]),
    }

    equipment: List[str] = []
    while prompt_bool("Add equipped weapon?", default=False):
        equipment.append(prompt("Weapon instance (e.g., ItMw_1h_Bau_Mace)"))
    if equipment:
        npc["equipment"] = equipment

    if prompt_bool("Create ambient inventory?", default=True):
        npc["inventory"] = {"ambient": True}

    visuals: Dict[str, Any] = {
        "gender": prompt("Gender (MALE/FEMALE)", default="MALE"),
        "head": prompt("Head (e.g., Hum_Head_Bald)"),
        "face": prompt("Face (e.g., Face_N_Milten)"),
        "body": prompt("Body (e.g., BodyTex_N)"),
        "armor": prompt("Armor (e.g., ITAR_VLK_H)"),
    }
    fatness = prompt("Model fatness (optional)", required=False)
    if fatness:
        try:
            visuals["fatness"] = int(fatness) if fatness.isdigit() else float(fatness)
        except ValueError:
            pass
    overlay = prompt("Overlay mds (optional, e.g., Humans_Mage.mds)", required=False)
    if overlay:
        visuals["overlay"] = overlay
    npc["visuals"] = visuals

    npc.update(collect_routines())
    return npc


def build_index_entry(npc_id: int) -> Dict[str, Any]:
    return {
        "id": npc_id,
        "name": prompt("Index name (display name)"),
        "level": prompt_int("Level", required=False, default=0),
        "default_position": prompt("Default position waypoint"),
    }


def ensure_unique_ids(index_data: Dict[str, Any], npc_defs: List[Dict[str, Any]]) -> None:
    existing_ids = {entry.get("id") for entry in index_data["npcs"] if isinstance(entry, dict)}
    for npc in npc_defs:
        npc_id = npc.get("id")
        if npc_id in existing_ids:
            raise SystemExit(f"NPC id {npc_id} already exists in index.")
        existing_ids.add(npc_id)


def build_index_entries_from_yaml(npc_defs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    entries = []
    for npc in npc_defs:
        entries.append(
            {
                "id": npc.get("id"),
                "name": npc.get("name"),
                "level": npc.get("level", 0),
                "default_position": npc.get("default_position", ""),
            }
        )
    return entries


def main(argv: List[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Create a new NPC and update YAML files.")
    parser.add_argument("--npcs", default=DEFAULT_NPCS_PATH, help="NPC definitions YAML path")
    parser.add_argument("--index", default=DEFAULT_INDEX_PATH, help="NPC index YAML path")
    parser.add_argument("--input-yaml", help="Batch input YAML with npc_definitions list")
    parser.add_argument("--expanded-yaml", help="Write expanded NPC definitions YAML")
    args = parser.parse_args(argv)

    npcs_data = load_yaml_or_empty(args.npcs, "npcs")
    index_data = load_yaml_or_empty(args.index, "npcs")

    if args.input_yaml:
        npc_defs = load_yaml_list(args.input_yaml, "npc_definitions")
        normalized_defs: List[Dict[str, Any]] = []
        for npc_def in npc_defs:
            if npc_def.get("archetype") and "fight_tactic" not in npc_def:
                normalized_defs.append(build_npc_from_minimal(npc_def))
            else:
                normalized_defs.append(npc_def)
        ensure_unique_ids(index_data, normalized_defs)
        npcs_data["npcs"].extend(normalized_defs)
        index_data["npcs"].extend(build_index_entries_from_yaml(normalized_defs))
        expanded_path = args.expanded_yaml
        if not expanded_path:
            base, ext = os.path.splitext(args.input_yaml)
            expanded_path = f"{base}_expanded{ext or '.yaml'}"
        npc_tools.write_yaml(expanded_path, {"npcs": normalized_defs})
    else:
        existing_ids = {entry.get("id") for entry in index_data["npcs"] if isinstance(entry, dict)}
        npc_id = prompt_int("NPC id")
        if npc_id in existing_ids:
            raise SystemExit(f"NPC id {npc_id} already exists in {args.index}.")

        npc = build_npc_definition(npc_id)
        index_entry = build_index_entry(npc_id)

        npcs_data["npcs"].append(npc)
        index_data["npcs"].append(index_entry)

    os.makedirs(os.path.dirname(args.npcs), exist_ok=True)
    os.makedirs(os.path.dirname(args.index), exist_ok=True)
    npc_tools.write_yaml(args.npcs, npcs_data)
    npc_tools.write_yaml(args.index, index_data)

    print(f"Saved NPC to {args.npcs}")
    print(f"Saved index entry to {args.index}")


if __name__ == "__main__":
    main()

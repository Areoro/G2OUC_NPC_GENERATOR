import argparse
import os
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple


DEFAULT_GAME_CONTENT = r"E:\SteamLibrary\steamapps\common\Gothic II\_work\Data\Scripts\Content"
DEFAULT_NPC_DIR = os.path.join(DEFAULT_GAME_CONTENT, "Story", "NPC")
DEFAULT_OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "data")


@dataclass
class ParseContext:
    indent: int
    container: Any
    pending_key: Optional[str]


def strip_yaml_comment(line: str) -> str:
    in_single = False
    in_double = False
    for idx, ch in enumerate(line):
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double:
            return line[:idx]
    return line


def parse_scalar(value: str) -> Any:
    lowered = value.lower()
    if lowered in ("null", "none", "~"):
        return None
    if lowered in ("true", "false"):
        return lowered == "true"
    if re.fullmatch(r"[-+]?\d+", value):
        return int(value)
    if re.fullmatch(r"[-+]?\d+\.\d+", value):
        return float(value)
    if (value.startswith('"') and value.endswith('"')) or (value.startswith("'") and value.endswith("'")):
        quote = value[0]
        inner = value[1:-1]
        if quote == '"':
            inner = inner.replace(r"\\", "\\").replace(r"\"", "\"")
        else:
            inner = inner.replace("''", "'")
        return inner
    return value


def parse_simple_yaml(text: str) -> Any:
    root: Dict[str, Any] = {}
    stack: List[ParseContext] = [ParseContext(0, root, None)]
    lines = text.splitlines()

    for raw_line in lines:
        line = strip_yaml_comment(raw_line.rstrip())
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip(" "))
        if indent % 2 != 0:
            raise ValueError(f"Invalid indentation: {raw_line!r}")
        content = line.lstrip(" ")

        while indent < stack[-1].indent:
            ctx = stack.pop()
            if ctx.pending_key is not None and isinstance(ctx.container, dict):
                ctx.container[ctx.pending_key] = None

        if indent > stack[-1].indent:
            parent = stack[-1]
            if parent.pending_key is None:
                raise ValueError(f"Unexpected indentation: {raw_line!r}")
            if content.startswith("-"):
                new_container: Any = []
            else:
                new_container = {}
            if not isinstance(parent.container, dict):
                raise ValueError(f"Nested mapping not allowed here: {raw_line!r}")
            parent.container[parent.pending_key] = new_container
            parent.pending_key = None
            stack.append(ParseContext(indent, new_container, None))

        ctx = stack[-1]

        if content.startswith("-"):
            if not isinstance(ctx.container, list):
                raise ValueError(f"List item in non-list: {raw_line!r}")
            item_text = content[1:].lstrip(" ")
            if not item_text:
                new_item: Dict[str, Any] = {}
                ctx.container.append(new_item)
                stack.append(ParseContext(indent + 2, new_item, None))
                continue
            if ":" in item_text:
                key, value = item_text.split(":", 1)
                key = key.strip()
                value = value.strip()
                new_item = {}
                ctx.container.append(new_item)
                if value == "":
                    stack.append(ParseContext(indent + 2, new_item, key))
                else:
                    new_item[key] = parse_scalar(value)
                    stack.append(ParseContext(indent + 2, new_item, None))
                continue
            ctx.container.append(parse_scalar(item_text))
            continue

        if not isinstance(ctx.container, dict):
            raise ValueError(f"Mapping entry in non-dict: {raw_line!r}")
        if ":" not in content:
            raise ValueError(f"Invalid mapping entry: {raw_line!r}")
        key, value = content.split(":", 1)
        key = key.strip()
        value = value.strip()
        if value == "":
            ctx.pending_key = key
        else:
            ctx.container[key] = parse_scalar(value)

    while len(stack) > 1:
        ctx = stack.pop()
        if ctx.pending_key is not None and isinstance(ctx.container, dict):
            ctx.container[ctx.pending_key] = None

    return root


def load_yaml(path: str) -> Any:
    with open(path, "r", encoding="utf-8") as handle:
        text = handle.read()
    try:
        import yaml  # type: ignore

        return yaml.safe_load(text)
    except Exception:
        return parse_simple_yaml(text)


def is_plain_string(value: str) -> bool:
    if value == "":
        return False
    if value.lower() in ("null", "none", "true", "false"):
        return False
    if re.fullmatch(r"[-+]?\d+(\.\d+)?", value):
        return False
    return re.fullmatch(r"[A-Za-z0-9_./-]+", value) is not None


def format_scalar(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, str):
        if is_plain_string(value):
            return value
        escaped = value.replace("\\", "\\\\").replace('"', '\\"')
        return f"\"{escaped}\""
    return format_scalar(str(value))


def dump_yaml(data: Any, indent: int = 0) -> List[str]:
    lines: List[str] = []
    prefix = " " * indent
    if isinstance(data, dict):
        for key, value in data.items():
            if isinstance(value, (dict, list)):
                lines.append(f"{prefix}{key}:")
                lines.extend(dump_yaml(value, indent + 2))
            else:
                lines.append(f"{prefix}{key}: {format_scalar(value)}")
    elif isinstance(data, list):
        for item in data:
            if isinstance(item, (dict, list)):
                lines.append(f"{prefix}-")
                lines.extend(dump_yaml(item, indent + 2))
            else:
                lines.append(f"{prefix}- {format_scalar(item)}")
    else:
        lines.append(f"{prefix}{format_scalar(data)}")
    return lines


def write_yaml(path: str, data: Any) -> None:
    lines = dump_yaml(data)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")


def read_script_text(path: str) -> str:
    with open(path, "r", encoding="cp1252", errors="replace") as handle:
        return handle.read()


CONST_RE = re.compile(r"^\s*(?:const|CONST)\s+(?:int|string)\s+(\w+)\s*=\s*(.+?)\s*;", re.IGNORECASE)


def extract_constants(path: str, prefixes: Tuple[str, ...]) -> Dict[str, str]:
    constants: Dict[str, str] = {}
    for line in read_script_text(path).splitlines():
        match = CONST_RE.match(line)
        if not match:
            continue
        name, value = match.group(1), match.group(2).strip()
        if name.startswith(prefixes):
            constants[name] = value
    return constants


INSTANCE_RE = re.compile(r"instance\s+(\w+)\s*\(\s*(\w+)\s*\)", re.IGNORECASE)


def parse_npc_instance(text: str) -> Dict[str, Any]:
    data: Dict[str, Any] = {}
    instance_match = INSTANCE_RE.search(text)
    if instance_match:
        data["symbol"] = instance_match.group(1)
        data["base"] = instance_match.group(2)

    def match_value(pattern: str) -> Optional[str]:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1).strip()
        return None

    name = match_value(r'name\s*=\s*"([^"]*)"')
    if name is not None:
        data["name"] = name
    for key, pattern in [
        ("guild", r"guild\s*=\s*([A-Za-z0-9_]+)"),
        ("id", r"id\s*=\s*(\d+)"),
        ("voice", r"voice\s*=\s*(\d+)"),
        ("flags", r"flags\s*=\s*([A-Za-z0-9_|\s]+)"),
        ("npctype", r"npctype\s*=\s*([A-Za-z0-9_]+)"),
        ("fight_tactic", r"fight_tactic\s*=\s*([A-Za-z0-9_]+)"),
        ("daily_routine", r"daily_routine\s*=\s*([A-Za-z0-9_]+)"),
    ]:
        value = match_value(pattern)
        if value is not None:
            data[key] = value

    chapter = match_value(r"B_SetAttributesToChapter\s*\(\s*self\s*,\s*(\d+)\s*\)")
    if chapter is not None:
        data.setdefault("attributes", {})["chapter"] = int(chapter)

    fight_skills = match_value(r"B_SetFightSkills\s*\(\s*self\s*,\s*(\d+)\s*\)")
    if fight_skills is not None:
        data.setdefault("fight", {})["skills"] = int(fight_skills)

    equip_items = re.findall(r"EquipItem\s*\(\s*self\s*,\s*([A-Za-z0-9_]+)\s*\)", text, re.IGNORECASE)
    if equip_items:
        data["equipment"] = sorted(set(equip_items))

    if re.search(r"B_CreateAmbientInv\s*\(\s*self\s*\)", text, re.IGNORECASE):
        data.setdefault("inventory", {})["ambient"] = True

    visual_match = re.search(
        r'B_SetNpcVisual\s*\(\s*self\s*,\s*(MALE|FEMALE)\s*,\s*"([^"]+)"\s*,\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*\)',
        text,
        re.IGNORECASE,
    )
    if visual_match:
        visuals = data.setdefault("visuals", {})
        visuals["gender"] = visual_match.group(1)
        visuals["head"] = visual_match.group(2)
        visuals["face"] = visual_match.group(3)
        visuals["body"] = visual_match.group(4)
        visuals["armor"] = visual_match.group(5)

    fatness = match_value(r"Mdl_SetModelFatness\s*\(\s*self\s*,\s*([0-9.]+)\s*\)")
    if fatness is not None:
        data.setdefault("visuals", {})["fatness"] = float(fatness) if "." in fatness else int(fatness)

    overlay = match_value(r'Mdl_ApplyOverlayMds\s*\(\s*self\s*,\s*"([^"]+)"\s*\)')
    if overlay is not None:
        data.setdefault("visuals", {})["overlay"] = overlay

    return data


def parse_routines(text: str) -> Dict[str, List[Dict[str, Any]]]:
    routines: Dict[str, List[Dict[str, Any]]] = {}
    for match in re.finditer(r"FUNC\s+VOID\s+(\w+)\s*\(\s*\)\s*\{(.*?)\};", text, re.IGNORECASE | re.DOTALL):
        name = match.group(1)
        body = match.group(2)
        tasks: List[Dict[str, Any]] = []
        for task_match in re.finditer(r"\b(TA_[A-Za-z0-9_]+)\s*\(([^;]+)\);", body):
            action = task_match.group(1)
            args = [arg.strip() for arg in task_match.group(2).split(",")]
            tasks.append({"action": action, "args": args})
        if tasks:
            routines[name] = tasks
    return routines


def build_options(npc_dir: str, output_path: str, game_content_dir: str) -> None:
    constants_path = os.path.join(game_content_dir, "_intern", "Constants.d")
    ai_constants_path = os.path.join(game_content_dir, "AI", "AI_Intern", "AI_Constants.d")

    options: Dict[str, Any] = {
        "constants": {
            "guilds": extract_constants(constants_path, ("GIL_",)),
            "npc_flags": extract_constants(constants_path, ("NPC_FLAG_",)),
            "fight_modes": extract_constants(constants_path, ("FMODE_",)),
            "walk_modes": extract_constants(constants_path, ("NPC_RUN", "NPC_WALK", "NPC_SNEAK")),
            "fight_tactics": extract_constants(ai_constants_path, ("FAI_",)),
            "npc_types": extract_constants(ai_constants_path, ("NPCTYPE_",)),
            "genders": extract_constants(ai_constants_path, ("MALE", "FEMALE")),
        },
        "visuals": {
            "heads": [],
            "faces": [],
            "bodies": [],
            "armors": [],
            "overlays": [],
        },
        "equipment": {
            "weapons": [],
        },
        "routines": {
            "actions": [],
        },
        "bases": [],
    }

    heads, faces, bodies, armors, overlays = set(), set(), set(), set(), set()
    weapons, bases, actions = set(), set(), set()

    for root, _, files in os.walk(npc_dir):
        for filename in files:
            if not filename.lower().endswith(".d"):
                continue
            path = os.path.join(root, filename)
            text = read_script_text(path)
            npc = parse_npc_instance(text)
            if "base" in npc:
                bases.add(npc["base"])
            visuals = npc.get("visuals", {})
            if visuals.get("head"):
                heads.add(visuals["head"])
            if visuals.get("face"):
                faces.add(visuals["face"])
            if visuals.get("body"):
                bodies.add(visuals["body"])
            if visuals.get("armor"):
                armors.add(visuals["armor"])
            if visuals.get("overlay"):
                overlays.add(visuals["overlay"])
            for item in npc.get("equipment", []):
                weapons.add(item)

            for task_list in parse_routines(text).values():
                for task in task_list:
                    actions.add(task["action"])

    options["visuals"]["heads"] = sorted(heads)
    options["visuals"]["faces"] = sorted(faces)
    options["visuals"]["bodies"] = sorted(bodies)
    options["visuals"]["armors"] = sorted(armors)
    options["visuals"]["overlays"] = sorted(overlays)
    options["equipment"]["weapons"] = sorted(weapons)
    options["routines"]["actions"] = sorted(actions)
    options["bases"] = sorted(bases)

    write_yaml(output_path, options)


def build_npc_summary(npc_dir: str, output_path: str) -> None:
    summary: Dict[str, Any] = {"npcs": []}
    for root, _, files in os.walk(npc_dir):
        for filename in sorted(files):
            if not filename.lower().endswith(".d"):
                continue
            path = os.path.join(root, filename)
            rel_path = os.path.relpath(path, npc_dir)
            text = read_script_text(path)
            npc = parse_npc_instance(text)
            if not npc:
                continue
            npc["source_file"] = rel_path.replace("\\", "/")
            routines = parse_routines(text)
            routine_name = npc.get("daily_routine")
            if routine_name and routine_name in routines:
                npc.setdefault("routine", {})["func"] = routine_name
                npc["routine"]["tasks"] = routines[routine_name]
            if routines:
                npc["routines"] = [{"func": name, "tasks": tasks} for name, tasks in routines.items()]
            summary["npcs"].append(npc)
    write_yaml(output_path, summary)


def build_routines(npc_dir: str, output_path: str, actions_path: str) -> None:
    routines: Dict[str, Any] = {"routines": []}
    seen: Dict[str, List[Dict[str, Any]]] = {}
    action_set: set[str] = set()
    for root, _, files in os.walk(npc_dir):
        for filename in files:
            if not filename.lower().endswith(".d"):
                continue
            path = os.path.join(root, filename)
            text = read_script_text(path)
            for name, tasks in parse_routines(text).items():
                if name not in seen:
                    seen[name] = tasks
                for task in tasks:
                    action = task.get("action")
                    if action:
                        action_set.add(action)
    signature_map: Dict[Tuple[str, ...], Dict[str, Any]] = {}
    for name in sorted(seen.keys()):
        tasks = seen[name]
        signature = tuple(task.get("action", "") for task in tasks)
        if signature not in signature_map:
            signature_map[signature] = {"func": name, "tasks": tasks}
        else:
            signature_map[signature].setdefault("aliases", []).append(name)
    for signature in sorted(signature_map.keys()):
        routines["routines"].append(signature_map[signature])
    write_yaml(output_path, routines)
    write_yaml(actions_path, {"actions": sorted(action_set)})


def describe_action(action: str) -> str:
    descriptions = {
        "TA_Sleep": "Sleep at the waypoint during the time window.",
        "TA_Sit_Throne": "Sit on a throne at the waypoint during the time window.",
        "TA_Sit_Bench": "Sit on a bench at the waypoint during the time window.",
        "TA_Sit_Chair": "Sit on a chair at the waypoint during the time window.",
        "TA_Sit_Campfire": "Sit at a campfire at the waypoint during the time window.",
        "TA_Stand_Guarding": "Stand guard at the waypoint during the time window.",
        "TA_Stand_ArmsCrossed": "Stand with arms crossed at the waypoint during the time window.",
        "TA_Stand_WP": "Stand idle at the waypoint during the time window.",
        "TA_Smalltalk": "Perform smalltalk/idle chat at the waypoint during the time window.",
        "TA_Read_Bookstand": "Read at a bookstand waypoint during the time window.",
        "TA_Cook_Stove": "Cook at the stove waypoint during the time window.",
        "TA_Sit_Throne": "Sit on a throne at the waypoint during the time window.",
        "TA_Circle": "Circle around a waypoint during the time window.",
        "TA_RunToWP": "Run to the waypoint and stay on task during the time window.",
        "TA_FleeToWP": "Flee to the waypoint during the time window.",
        "TA_Guide_Player": "Guide the player at the waypoint during the time window.",
        "TA_Stand_Eating": "Stand and eat at the waypoint during the time window.",
        "TA_Stand_ArmsCrossed": "Stand with arms crossed at the waypoint during the time window.",
    }
    if action in descriptions:
        return descriptions[action]
    if action.startswith("TA_Stand_"):
        return "Stand in the specified pose at the waypoint during the time window."
    if action.startswith("TA_Sit_"):
        return "Sit and idle at the waypoint during the time window."
    if action.startswith("TA_"):
        return "Perform the specified routine action at the waypoint during the time window."
    return "Perform the specified routine action."


def build_routine_action_docs(actions_path: str, output_path: str) -> None:
    data = load_yaml(actions_path)
    actions = data.get("actions") if isinstance(data, dict) else None
    if not actions:
        write_yaml(output_path, {"actions": []})
        return
    docs = []
    for action in actions:
        docs.append(
            {
                "action": action,
                "inputs": [
                    {"name": "from", "type": "time", "example": "08:00"},
                    {"name": "to", "type": "time", "example": "23:00"},
                    {"name": "wp", "type": "waypoint", "example": "NW_CITY_SOME_WP"},
                ],
                "description": describe_action(action),
            }
        )
    write_yaml(output_path, {"actions": docs})


def parse_time(value: str) -> Tuple[int, int]:
    if ":" in value:
        hour_str, minute_str = value.split(":", 1)
        return int(hour_str), int(minute_str)
    return int(value), 0


def render_routine_tasks(tasks: List[Dict[str, Any]]) -> List[str]:
    lines: List[str] = []
    for task in tasks:
        action = task["action"]
        if "args" in task:
            args = ", ".join(task["args"])
            lines.append(f"\t{action}\t\t\t({args});")
            continue
        start = task.get("from")
        end = task.get("to")
        waypoint = task.get("wp")
        if start is None or end is None or waypoint is None:
            raise ValueError(f"Routine task missing from/to/wp: {task}")
        start_h, start_m = parse_time(str(start))
        end_h, end_m = parse_time(str(end))
        lines.append(
            f"\t{action}\t\t\t({start_h:02d},{start_m:02d},{end_h:02d},{end_m:02d},\"{waypoint}\");"
        )
    return lines


def generate_npc_file(npc: Dict[str, Any]) -> str:
    symbol = npc["symbol"]
    base = npc.get("base", "Npc_Default")
    lines: List[str] = [f"instance {symbol} ({base})", "{", "\t// ------ NSC ------"]

    if "name" in npc:
        lines.append(f"\tname \t\t= \"{npc['name']}\";")
    if "guild" in npc:
        lines.append(f"\tguild \t\t= {npc['guild']};")
    if "id" in npc:
        lines.append(f"\tid \t\t\t= {npc['id']};")
    if "voice" in npc:
        lines.append(f"\tvoice \t\t= {npc['voice']};")
    if "flags" in npc:
        lines.append(f"\tflags       = {npc['flags']};")
    if "npctype" in npc:
        lines.append(f"\tnpctype\t\t= {npc['npctype']};")

    attributes = npc.get("attributes", {})
    if "chapter" in attributes:
        lines.extend(
            [
                "",
                "\t// ------ Attribute ------",
                f"\tB_SetAttributesToChapter (self, {attributes['chapter']});",
            ]
        )

    fight = npc.get("fight", {})
    if npc.get("fight_tactic"):
        lines.extend(
            [
                "",
                "\t// ------ Kampf-Taktik ------",
                f"\tfight_tactic\t\t= {npc['fight_tactic']};",
            ]
        )
    if "skills" in fight:
        lines.extend(
            [
                "",
                "\t// ------ Kampf-Talente ------",
                f"\tB_SetFightSkills (self, {fight['skills']});",
            ]
        )

    equipment = npc.get("equipment", [])
    if equipment:
        lines.extend(["", "\t// ------ Equippte Waffen ------"])
        for item in equipment:
            lines.append(f"\tEquipItem\t\t\t(self, {item});")

    inventory = npc.get("inventory", {})
    if inventory.get("ambient"):
        lines.extend(["", "\t// ------ Inventory ------", "\tB_CreateAmbientInv \t(self);"])

    visuals = npc.get("visuals", {})
    if visuals:
        lines.extend(["", "\t// ------ visuals ------"])
        gender = visuals.get("gender")
        head = visuals.get("head")
        face = visuals.get("face")
        body = visuals.get("body")
        armor = visuals.get("armor")
        if all([gender, head, face, body, armor]):
            lines.append(
                f"\tB_SetNpcVisual \t\t(self, {gender}, \"{head}\", {face}, {body}, {armor});"
            )
        if "fatness" in visuals:
            lines.append(f"\tMdl_SetModelFatness\t(self, {visuals['fatness']});")
        if "overlay" in visuals:
            lines.append(f"\tMdl_ApplyOverlayMds\t(self, \"{visuals['overlay']}\");")

    lines.extend(
        [
            "",
            "\t// ------ NSC-relevante Talente vergeben ------",
            "\tB_GiveNpcTalents (self);",
        ]
    )

    routine = npc.get("routine")
    if routine and routine.get("func"):
        lines.extend(["", "\t// ------ TA anmelden ------", f"\tdaily_routine \t\t= {routine['func']};"])

    lines.append("};")

    routines_to_emit: List[Dict[str, Any]] = []
    if routine and routine.get("func"):
        routines_to_emit.append(routine)
    for extra in npc.get("routines", []):
        if not extra.get("func"):
            continue
        if routine and extra.get("func") == routine.get("func"):
            continue
        routines_to_emit.append(extra)

    for routine_def in routines_to_emit:
        lines.extend(["", f"FUNC VOID {routine_def['func']} ()", "{"])
        tasks = routine_def.get("tasks", [])
        lines.extend(render_routine_tasks(tasks))
        lines.append("};")

    return "\n".join(lines) + "\n"


def generate_npcs(input_path: str, output_dir: str) -> None:
    data = load_yaml(input_path)
    if not data or "npcs" not in data:
        raise ValueError("Input YAML must contain a top-level 'npcs' list.")
    os.makedirs(output_dir, exist_ok=True)
    for npc in data["npcs"]:
        if "symbol" not in npc:
            raise ValueError(f"Missing 'symbol' in NPC: {npc}")
        output_path = os.path.join(output_dir, f"{npc['symbol']}.d")
        content = generate_npc_file(npc)
        with open(output_path, "w", encoding="cp1252", errors="replace") as handle:
            handle.write(content)


def build_data(npc_dir: str, output_dir: str, game_content_dir: str) -> None:
    os.makedirs(output_dir, exist_ok=True)
    build_options(npc_dir, os.path.join(output_dir, "options.yaml"), game_content_dir)
    build_npc_summary(npc_dir, os.path.join(output_dir, "npcs_summary.yaml"))
    build_routines(
        npc_dir,
        os.path.join(output_dir, "routines.yaml"),
        os.path.join(output_dir, "routine_actions.yaml"),
    )
    build_routine_action_docs(
        os.path.join(output_dir, "routine_actions.yaml"),
        os.path.join(output_dir, "routine_actions_docs.yaml"),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Gothic II NPC YAML tools")
    subparsers = parser.add_subparsers(dest="command", required=True)

    build_parser = subparsers.add_parser("build-data", help="Build options and NPC summary YAML files")
    build_parser.add_argument("--npc-dir", default=DEFAULT_NPC_DIR)
    build_parser.add_argument("--output-dir", default=DEFAULT_OUTPUT_DIR)
    build_parser.add_argument("--game-content", default=DEFAULT_GAME_CONTENT)

    gen_parser = subparsers.add_parser("generate", help="Generate NPC .d files from YAML input")
    gen_parser.add_argument("--input", required=True, help="YAML file with NPC definitions")
    gen_parser.add_argument("--output-dir", default=os.path.join(os.path.dirname(__file__), "generated_npcs"))

    args = parser.parse_args()

    if args.command == "build-data":
        build_data(args.npc_dir, args.output_dir, args.game_content)
    elif args.command == "generate":
        generate_npcs(args.input, args.output_dir)


if __name__ == "__main__":
    main()

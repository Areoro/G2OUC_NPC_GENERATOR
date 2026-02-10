import os
import tempfile

import npc_tools


GAME_NPC_DIR = r"E:\SteamLibrary\steamapps\common\Gothic II\_work\Data\Scripts\Content\Story\NPC"
NPC_FILES = [
    "BAU_900_Onar.d",
    "NONE_100_Xardas.d",
    "PC_Mage_NW.d",
    "PC_Thief_NW.d",
]


def build_npc_from_file(path: str) -> dict:
    text = npc_tools.read_script_text(path)
    npc = npc_tools.parse_npc_instance(text)
    routines = npc_tools.parse_routines(text)
    routine_name = npc.get("daily_routine")
    if routine_name and routine_name in routines:
        npc.setdefault("routine", {})["func"] = routine_name
        npc["routine"]["tasks"] = routines[routine_name]
    if routines:
        npc["routines"] = [{"func": name, "tasks": tasks} for name, tasks in routines.items()]
    return npc


def main() -> None:
    npcs = []
    for filename in NPC_FILES:
        path = os.path.join(GAME_NPC_DIR, filename)
        npcs.append(build_npc_from_file(path))

    output_dir = os.path.join(os.path.dirname(__file__), "../generated_npcs")
    os.makedirs(output_dir, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmpdir:
        input_path = os.path.join(tmpdir, "input.yaml")
        npc_tools.write_yaml(input_path, {"npcs": npcs})
        npc_tools.generate_npcs(input_path, output_dir)


if __name__ == "__main__":
    main()

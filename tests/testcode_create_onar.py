import os
import tempfile

import npc_tools


GAME_NPC_PATH = r"E:\SteamLibrary\steamapps\common\Gothic II\_work\Data\Scripts\Content\Story\NPC\BAU_900_Onar.d"


def main() -> None:
    text = npc_tools.read_script_text(GAME_NPC_PATH)
    npc = npc_tools.parse_npc_instance(text)
    routines = npc_tools.parse_routines(text)
    routine_name = npc.get("daily_routine")
    if routine_name and routine_name in routines:
        npc.setdefault("routine", {})["func"] = routine_name
        npc["routine"]["tasks"] = routines[routine_name]
    if routines:
        npc["routines"] = [{"func": name, "tasks": tasks} for name, tasks in routines.items()]

    output_dir = os.path.join(os.path.dirname(__file__), "../generated_npcs")
    os.makedirs(output_dir, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmpdir:
        input_path = os.path.join(tmpdir, "input.yaml")
        npc_tools.write_yaml(input_path, {"npcs": [npc]})
        npc_tools.generate_npcs(input_path, output_dir)


if __name__ == "__main__":
    main()

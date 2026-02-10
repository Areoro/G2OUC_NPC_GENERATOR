import os
import tempfile

import npc_creator
import npc_tools


def main() -> None:
    base_dir = os.path.dirname(__file__)
    input_yaml = os.path.join(base_dir, "../data", "example_minimal_override.yaml")
    output_dir = os.path.join(base_dir, "../generated_npcs")
    os.makedirs(output_dir, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmpdir:
        npcs_path = os.path.join(tmpdir, "npcs.yaml")
        index_path = os.path.join(tmpdir, "npc_index.yaml")
        expanded_path = os.path.join(tmpdir, "expanded.yaml")
        npc_creator.main(
            argv=[
                "--input-yaml",
                input_yaml,
                "--npcs",
                npcs_path,
                "--index",
                index_path,
                "--expanded-yaml",
                expanded_path,
            ]
        )
        npc_tools.generate_npcs(npcs_path, output_dir)


if __name__ == "__main__":
    main()

import os
import sys
import textwrap
from unittest.mock import patch
import tempfile
import unittest

PROJECT_ROOT = os.path.dirname(os.path.dirname(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import npc_tools


class TestYamlParsing(unittest.TestCase):
    def test_parse_simple_yaml_scalars_and_collections(self):
        text = textwrap.dedent(
            """
        name: "Onar"
        id: 900
        active: true
        ratio: 1.5
        notes: null
        tags:
          - GIL_BAU
          - NPC_FLAG_IMMORTAL
        visuals:
          gender: MALE
          head: Hum_Head_FatBald
        """
        )
        result = npc_tools.parse_simple_yaml(text)
        self.assertEqual(result["name"], "Onar")
        self.assertEqual(result["id"], 900)
        self.assertTrue(result["active"])
        self.assertEqual(result["ratio"], 1.5)
        self.assertIsNone(result["notes"])
        self.assertEqual(result["tags"], ["GIL_BAU", "NPC_FLAG_IMMORTAL"])
        self.assertEqual(result["visuals"]["gender"], "MALE")
        self.assertEqual(result["visuals"]["head"], "Hum_Head_FatBald")

    def test_dump_yaml_round_trip(self):
        data = {
            "name": "Thekla",
            "id": 913,
            "flags": "NPC_FLAG_IMMORTAL",
            "list": [1, "foo", "bar"],
            "nested": {"a": 1, "b": "B"},
        }
        lines = npc_tools.dump_yaml(data)
        reparsed = npc_tools.parse_simple_yaml("\n".join(lines))
        self.assertEqual(reparsed, data)


class TestNpcParsing(unittest.TestCase):
    def test_parse_npc_instance(self):
        text = textwrap.dedent(
            """
        instance BAU_900_Onar (Npc_Default)
        {
            name        = "Onar";
            guild       = GIL_BAU;
            id          = 900;
            voice       = 14;
            flags       = NPC_FLAG_IMMORTAL;
            npctype     = NPCTYPE_MAIN;

            B_SetAttributesToChapter (self, 4);

            fight_tactic        = FAI_HUMAN_STRONG;

            EquipItem           (self, ItMw_1h_Bau_Mace);
            EquipItem           (self, ItMw_1h_Bau_Mace);

            B_CreateAmbientInv  (self);

            B_SetNpcVisual      (self, MALE, "Hum_Head_FatBald", Face_N_OldBald_Jeremiah, BodyTex_N, ITAR_Vlk_H);
            Mdl_SetModelFatness (self, 2);
            Mdl_ApplyOverlayMds (self, "Humans_Arrogance.mds");

            B_GiveNpcTalents (self);
            B_SetFightSkills (self, 70);

            daily_routine = Rtn_Start_900;
        };
        """
        )
        npc = npc_tools.parse_npc_instance(text)
        self.assertEqual(npc["symbol"], "BAU_900_Onar")
        self.assertEqual(npc["base"], "Npc_Default")
        self.assertEqual(npc["name"], "Onar")
        self.assertEqual(npc["guild"], "GIL_BAU")
        self.assertEqual(npc["id"], "900")
        self.assertEqual(npc["voice"], "14")
        self.assertEqual(npc["flags"], "NPC_FLAG_IMMORTAL")
        self.assertEqual(npc["npctype"], "NPCTYPE_MAIN")
        self.assertEqual(npc["fight_tactic"], "FAI_HUMAN_STRONG")
        self.assertEqual(npc["attributes"]["chapter"], 4)
        self.assertEqual(npc["fight"]["skills"], 70)
        self.assertEqual(npc["equipment"], ["ItMw_1h_Bau_Mace"])
        self.assertTrue(npc["inventory"]["ambient"])
        self.assertEqual(npc["visuals"]["gender"], "MALE")
        self.assertEqual(npc["visuals"]["head"], "Hum_Head_FatBald")
        self.assertEqual(npc["visuals"]["face"], "Face_N_OldBald_Jeremiah")
        self.assertEqual(npc["visuals"]["body"], "BodyTex_N")
        self.assertEqual(npc["visuals"]["armor"], "ITAR_Vlk_H")
        self.assertEqual(npc["visuals"]["fatness"], 2)
        self.assertEqual(npc["visuals"]["overlay"], "Humans_Arrogance.mds")
        self.assertEqual(npc["daily_routine"], "Rtn_Start_900")

    def test_parse_routines(self):
        text = textwrap.dedent(
            """
        FUNC VOID Rtn_Start_900 ()
        {
            TA_Sit_Throne    (09,00,21,00,"NW_BIGFARM_HOUSE_ONAR_SIT");
            TA_Sleep         (21,00,09,00,"NW_BIGFARM_HOUSE_UP1_04");
        };
        """
        )
        routines = npc_tools.parse_routines(text)
        self.assertIn("Rtn_Start_900", routines)
        self.assertEqual(routines["Rtn_Start_900"][0]["action"], "TA_Sit_Throne")
        self.assertEqual(routines["Rtn_Start_900"][0]["args"][0], "09")
        self.assertEqual(routines["Rtn_Start_900"][1]["action"], "TA_Sleep")


class TestNpcGeneration(unittest.TestCase):
    def test_render_routine_tasks_from_fields(self):
        tasks = [
            {"action": "TA_Sit_Throne", "from": "09:00", "to": "21:00", "wp": "NW_BIGFARM_HOUSE_ONAR_SIT"},
            {"action": "TA_Sleep", "from": "21:00", "to": "09:00", "wp": "NW_BIGFARM_HOUSE_UP1_04"},
        ]
        lines = npc_tools.render_routine_tasks(tasks)
        self.assertIn("TA_Sit_Throne", lines[0])
        self.assertIn("\"NW_BIGFARM_HOUSE_ONAR_SIT\"", lines[0])
        self.assertIn("TA_Sleep", lines[1])

    def test_generate_npc_file(self):
        npc = {
            "symbol": "BAU_900_Onar",
            "base": "Npc_Default",
            "name": "Onar",
            "guild": "GIL_BAU",
            "id": 900,
            "voice": 14,
            "flags": "NPC_FLAG_IMMORTAL",
            "npctype": "NPCTYPE_MAIN",
            "fight_tactic": "FAI_HUMAN_STRONG",
            "attributes": {"chapter": 4},
            "fight": {"skills": 70},
            "equipment": ["ItMw_1h_Bau_Mace"],
            "inventory": {"ambient": True},
            "visuals": {
                "gender": "MALE",
                "head": "Hum_Head_FatBald",
                "face": "Face_N_OldBald_Jeremiah",
                "body": "BodyTex_N",
                "armor": "ITAR_Vlk_H",
                "fatness": 2,
                "overlay": "Humans_Arrogance.mds",
            },
            "routine": {
                "func": "Rtn_Start_900",
                "tasks": [
                    {"action": "TA_Sit_Throne", "from": "09:00", "to": "21:00", "wp": "NW_BIGFARM_HOUSE_ONAR_SIT"},
                ],
            },
        }
        content = npc_tools.generate_npc_file(npc)
        self.assertIn("instance BAU_900_Onar (Npc_Default)", content)
        self.assertIn("name \t\t= \"Onar\";", content)
        self.assertIn("guild \t\t= GIL_BAU;", content)
        self.assertIn("B_SetAttributesToChapter (self, 4);", content)
        self.assertIn("B_SetFightSkills (self, 70);", content)
        self.assertIn("B_SetNpcVisual", content)
        self.assertIn("daily_routine \t\t= Rtn_Start_900;", content)
        self.assertIn("FUNC VOID Rtn_Start_900", content)

    def test_generate_npcs_writes_files(self):
        yaml_text = textwrap.dedent(
            """
        npcs:
          - symbol: TEST_1
            name: "Test"
            guild: GIL_BAU
            id: 1
            routine:
              func: Rtn_Test
              tasks:
                - action: TA_Sleep
                  from: "21:00"
                  to: "09:00"
                  wp: "TEST_WP"
        """
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            input_path = os.path.join(tmpdir, "input.yaml")
            output_dir = os.path.join(tmpdir, "out")
            with open(input_path, "w", encoding="utf-8") as handle:
                handle.write(yaml_text)
            npc_tools.generate_npcs(input_path, output_dir)
            out_path = os.path.join(output_dir, "TEST_1.d")
            self.assertTrue(os.path.exists(out_path))

    def test_generate_four_npcs(self):
        yaml_text = textwrap.dedent(
            """
        npcs:
          - symbol: TEST_A
            name: "Test A"
            guild: GIL_BAU
            id: 101
          - symbol: TEST_B
            name: "Test B"
            guild: GIL_BAU
            id: 102
          - symbol: TEST_C
            name: "Test C"
            guild: GIL_BAU
            id: 103
          - symbol: TEST_D
            name: "Test D"
            guild: GIL_BAU
            id: 104
        """
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            input_path = os.path.join(tmpdir, "input.yaml")
            output_dir = os.path.join(tmpdir, "out")
            with open(input_path, "w", encoding="utf-8") as handle:
                handle.write(yaml_text)
            npc_tools.generate_npcs(input_path, output_dir)
            for symbol in ["TEST_A", "TEST_B", "TEST_C", "TEST_D"]:
                out_path = os.path.join(output_dir, f"{symbol}.d")
                self.assertTrue(os.path.exists(out_path))


class TestNpcCreator(unittest.TestCase):
    def test_creates_npc_and_index(self):
        import npc_creator

        inputs = iter(
            [
                "999",  # NPC id
                "fighter",  # archetype
                "10",  # level
                "TEST_999",  # symbol
                "Npc_Default",  # base
                "Test NPC",  # name
                "GIL_BAU",  # guild
                "14",  # voice
                "0",  # flags
                "NPCTYPE_MAIN",  # npctype
                "FAI_HUMAN_STRONG",  # fight tactic
                "2",  # attribute chapter
                "30",  # fight skills
                "60",  # strength
                "30",  # dexterity
                "10",  # mana
                "50",  # hitpoints
                "n",  # add equipped weapon
                "y",  # ambient inventory
                "MALE",  # gender
                "Hum_Head_Bald",  # head
                "Face_N_Milten",  # face
                "BodyTex_N",  # body
                "ITAR_KDF_L",  # armor
                "",  # fatness
                "Humans_Mage.mds",  # overlay
                "n",  # add routine?
                "Test NPC",  # index name
                "10",  # level
                "NW_TEST_WP",  # default position
            ]
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            npcs_path = os.path.join(tmpdir, "npcs.yaml")
            index_path = os.path.join(tmpdir, "npc_index.yaml")
            with patch("builtins.input", lambda _: next(inputs)):
                npc_creator.main(argv=["--npcs", npcs_path, "--index", index_path])

            npcs_data = npc_tools.load_yaml(npcs_path)
            index_data = npc_tools.load_yaml(index_path)
            self.assertEqual(len(npcs_data["npcs"]), 1)
            self.assertEqual(npcs_data["npcs"][0]["id"], 999)
            self.assertEqual(index_data["npcs"][0]["id"], 999)
            self.assertEqual(index_data["npcs"][0]["default_position"], "NW_TEST_WP")

    def test_archetype_defaults_scale(self):
        import npc_creator

        low = npc_creator.archetype_defaults("fighter", 1)
        high = npc_creator.archetype_defaults("fighter", 100)
        self.assertLessEqual(low["stats"]["strength"], high["stats"]["strength"])
        self.assertLessEqual(low["fight_skills"], high["fight_skills"])
        self.assertEqual(low["chapter"], 1)
        self.assertEqual(high["chapter"], 6)

        mage_low = npc_creator.archetype_defaults("mage", 1)
        mage_high = npc_creator.archetype_defaults("mage", 100)
        self.assertLessEqual(mage_low["stats"]["mana"], mage_high["stats"]["mana"])
        self.assertIn(mage_high["fight_tactic"], ["FAI_HUMAN_STRONG", "FAI_HUMAN_MASTER", "FAI_HUMAN_NORMAL"])

    def test_batch_input_yaml(self):
        import npc_creator

        yaml_text = textwrap.dedent(
            """
        npc_definitions:
          - symbol: TEST_201
            name: "Test 201"
            guild: GIL_BAU
            id: 201
            level: 5
            archetype: civilian
            equipped_item: ItMw_1h_Bau_Mace
            armor: ITAR_BAU_M
            default_position: "NW_TEST_201"
          - symbol: TEST_202
            name: "Test 202"
            guild: GIL_BAU
            id: 202
            level: 6
            archetype: fighter
            equipped_item: ItMw_1H_SLD_Sword
            armor: ITAR_MIL_M
            default_position: "NW_TEST_202"
        """
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            input_path = os.path.join(tmpdir, "input.yaml")
            npcs_path = os.path.join(tmpdir, "npcs.yaml")
            index_path = os.path.join(tmpdir, "index.yaml")
            with open(input_path, "w", encoding="utf-8") as handle:
                handle.write(yaml_text)
            npc_creator.main(argv=["--input-yaml", input_path, "--npcs", npcs_path, "--index", index_path])

            npcs_data = npc_tools.load_yaml(npcs_path)
            index_data = npc_tools.load_yaml(index_path)
            self.assertEqual(len(npcs_data["npcs"]), 2)
            self.assertEqual(len(index_data["npcs"]), 2)
            self.assertEqual(index_data["npcs"][0]["id"], 201)


if __name__ == "__main__":
    unittest.main()

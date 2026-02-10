instance TEST_402 (Npc_Default)
{
	// ------ NSC ------
	name 		= "Test Civilian Override";
	guild 		= GIL_BAU;
	id 			= 402;
	voice 		= 0;
	flags       = 0;
	npctype		= NPCTYPE_MAIN;

	// ------ Attribute ------
	B_SetAttributesToChapter (self, 1);

	// ------ Kampf-Taktik ------
	fight_tactic		= FAI_HUMAN_COWARD;

	// ------ Kampf-Talente ------
	B_SetFightSkills (self, 8);

	// ------ Equippte Waffen ------
	EquipItem			(self, ItMw_1h_Bau_Mace);

	// ------ Inventory ------
	B_CreateAmbientInv 	(self);

	// ------ visuals ------
	B_SetNpcVisual 		(self, MALE, "Hum_Head_Normal", Face_N_Normal05, BodyTex_N, ITAR_BAU_M);
	Mdl_SetModelFatness	(self, 0);
	Mdl_ApplyOverlayMds	(self, "Humans_Relaxed.mds");

	// ------ NSC-relevante Talente vergeben ------
	B_GiveNpcTalents (self);

	// ------ TA anmelden ------
	daily_routine 		= Rtn_Custom_402;
};

FUNC VOID Rtn_Custom_402 ()
{
	TA_Sit_Bench			(10,00,18,00,"NW_TEST_WP_12");
};

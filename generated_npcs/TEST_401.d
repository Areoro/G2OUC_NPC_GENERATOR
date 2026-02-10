instance TEST_401 (Npc_Default)
{
	// ------ NSC ------
	name 		= "Test Fighter Override";
	guild 		= GIL_BAU;
	id 			= 401;
	voice 		= 0;
	flags       = 0;
	npctype		= NPCTYPE_MAIN;

	// ------ Attribute ------
	B_SetAttributesToChapter (self, 2);

	// ------ Kampf-Taktik ------
	fight_tactic		= FAI_HUMAN_NORMAL;

	// ------ Kampf-Talente ------
	B_SetFightSkills (self, 43);

	// ------ Equippte Waffen ------
	EquipItem			(self, ItMw_1H_SLD_Sword);

	// ------ Inventory ------
	B_CreateAmbientInv 	(self);

	// ------ visuals ------
	B_SetNpcVisual 		(self, MALE, "Hum_Head_Bald", Face_N_Normal01, BodyTex_N, ITAR_MIL_M);
	Mdl_SetModelFatness	(self, 0);
	Mdl_ApplyOverlayMds	(self, "Humans_Militia.mds");

	// ------ NSC-relevante Talente vergeben ------
	B_GiveNpcTalents (self);

	// ------ TA anmelden ------
	daily_routine 		= Rtn_Start_401;
};

FUNC VOID Rtn_Start_401 ()
{
	TA_Stand_Guarding			(08,00,23,00,"NW_TEST_WP_11");
	TA_Stand_Guarding			(23,00,08,00,"NW_TEST_WP_11");
};

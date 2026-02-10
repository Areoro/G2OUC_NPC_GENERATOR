instance TEST_403 (Npc_Default)
{
	// ------ NSC ------
	name 		= "Test Mage Override";
	guild 		= GIL_KDF;
	id 			= 403;
	voice 		= 0;
	flags       = 0;
	npctype		= NPCTYPE_MAIN;

	// ------ Attribute ------
	B_SetAttributesToChapter (self, 3);

	// ------ Kampf-Taktik ------
	fight_tactic		= FAI_HUMAN_NORMAL;

	// ------ Kampf-Talente ------
	B_SetFightSkills (self, 35);

	// ------ Equippte Waffen ------
	EquipItem			(self, ItRw_Spell_Mana);

	// ------ Inventory ------
	B_CreateAmbientInv 	(self);

	// ------ visuals ------
	B_SetNpcVisual 		(self, MALE, "Hum_Head_Bald", Face_N_Milten, BodyTex_N, ITAR_KDF_L);
	Mdl_SetModelFatness	(self, 0);
	Mdl_ApplyOverlayMds	(self, "Humans_Mage.mds");

	// ------ NSC-relevante Talente vergeben ------
	B_GiveNpcTalents (self);

	// ------ TA anmelden ------
	daily_routine 		= Rtn_Custom_403;
};

FUNC VOID Rtn_Custom_403 ()
{
	TA_Read_Bookstand			(08,00,23,00,"NW_TEST_WP_13");
	TA_Read_Bookstand			(23,00,08,00,"NW_TEST_WP_13");
};

FUNC VOID Rtn_Custom_403_Night ()
{
	TA_Stand_Guarding			(22,00,08,00,"NW_TEST_WP_13");
};

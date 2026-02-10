instance BAU_900_Onar (Npc_Default)
{
	// ------ NSC ------
	name 		= "Onar";
	guild 		= GIL_BAU;
	id 			= 900;
	voice 		= 14;
	flags       = NPC_FLAG_IMMORTAL;
	npctype		= NPCTYPE_MAIN;

	// ------ Attribute ------
	B_SetAttributesToChapter (self, 4);

	// ------ Kampf-Taktik ------
	fight_tactic		= FAI_HUMAN_STRONG;

	// ------ Kampf-Talente ------
	B_SetFightSkills (self, 70);

	// ------ Equippte Waffen ------
	EquipItem			(self, ItMw_1h_Bau_Mace);

	// ------ Inventory ------
	B_CreateAmbientInv 	(self);

	// ------ visuals ------
	B_SetNpcVisual 		(self, MALE, "Hum_Head_FatBald", Face_N_OldBald_Jeremiah, BodyTex_N, ITAR_Vlk_H);
	Mdl_SetModelFatness	(self, 2);
	Mdl_ApplyOverlayMds	(self, "Humans_Arrogance.mds");

	// ------ NSC-relevante Talente vergeben ------
	B_GiveNpcTalents (self);

	// ------ TA anmelden ------
	daily_routine 		= Rtn_Start_900;
};

FUNC VOID Rtn_Start_900 ()
{
	TA_Sit_Throne			(09, 00, 21, 00, "NW_BIGFARM_HOUSE_ONAR_SIT");
	TA_Sleep			(21, 00, 09, 00, "NW_BIGFARM_HOUSE_UP1_04");
};

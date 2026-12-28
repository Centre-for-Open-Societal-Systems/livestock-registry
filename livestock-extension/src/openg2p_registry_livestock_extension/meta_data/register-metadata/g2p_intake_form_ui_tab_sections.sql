-- g2p_intake_form_ui_tab_sections: the definitions as they are.
-- Edit the rows here. Every seed run upserts them, so an edit reaches existing
-- databases; removing a row also needs a data migration.
INSERT INTO "public"."g2p_intake_form_ui_tab_sections" ("tab_section_id","tab_id","section_id","section_order") VALUES
('0ebdc221-187d-5df6-9dc3-c6f4c4ee160e__livestock_farmer_lookup','0ebdc221-187d-5df6-9dc3-c6f4c4ee160e','livestock_farmer_lookup',1),
('intake_tab_section_4','0ebdc221-187d-5df6-9dc3-c6f4c4ee160e','livestock_survey_personnel_section_02',2),
('intake_tab_section_5','0ebdc221-187d-5df6-9dc3-c6f4c4ee160e','livestock_livestock_location_section_03',3),
('intake_tab_section_6','0ebdc221-187d-5df6-9dc3-c6f4c4ee160e','livestock_animal_details_section_01',4),
('intake_tab_section_7','0ebdc221-187d-5df6-9dc3-c6f4c4ee160e','livestock_health_event_details_section_01',5),
('intake_tab_section_8','0ebdc221-187d-5df6-9dc3-c6f4c4ee160e','livestock_vaccination_details_section_01',6),
('intake_tab_section_9','0ebdc221-187d-5df6-9dc3-c6f4c4ee160e','livestock_vital_event_details_section_01',7),
('intake_tab_section_10','0ebdc221-187d-5df6-9dc3-c6f4c4ee160e','livestock_breeding_details_section_01',8),
('farmer_registry_search_response_tab_identity','farmer_registry_search_response_tab','livestock_farmer_identity_section_01',10),
('farmer_registry_search_response_tab_location','farmer_registry_search_response_tab','livestock_farmer_location_section_02',20)
ON CONFLICT ("tab_section_id") DO UPDATE SET "tab_id" = EXCLUDED."tab_id", "section_id" = EXCLUDED."section_id", "section_order" = EXCLUDED."section_order";

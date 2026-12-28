-- g2p_register_ui_tab_sections: the definitions as they are.
-- Edit the rows here. Every seed run upserts them, so an edit reaches existing
-- databases; removing a row also needs a data migration.
INSERT INTO "public"."g2p_register_ui_tab_sections" ("tab_section_id","register_id","tab_id","section_id","section_order") VALUES
('31696471-cf4c-5c5a-a17c-26941411f557','997676d3-7008-59f9-b23e-613ad79bbb08','livestock_animal_tab','livestock_animal_details_section_01',10),
('9c220135-0705-50e5-9acd-d0941de979ee','997676d3-7008-59f9-b23e-613ad79bbb08','livestock_animal_tab','livestock_retagging_details_section_01',20),
('690af941-c5bf-5687-a08b-c59f5e69a81e','997676d3-7008-59f9-b23e-613ad79bbb08','livestock_health_event_tab','livestock_health_event_details_section_01',10),
('7a4aa1c3-511b-54e4-a81e-562fc7ba0454','997676d3-7008-59f9-b23e-613ad79bbb08','livestock_health_event_tab','livestock_vaccination_details_section_01',20),
('0083d17f-86f0-5b7b-a14b-b98c8d58035f','997676d3-7008-59f9-b23e-613ad79bbb08','livestock_import_batch_tab','livestock_audit_log_details_section_01',20),
('bb65522f-0459-56a1-9852-0546b3922cdc','997676d3-7008-59f9-b23e-613ad79bbb08','livestock_livestock_tab','livestock_record_header',5),
('b925c124-853b-5f2f-aca0-ade3e7c37803','997676d3-7008-59f9-b23e-613ad79bbb08','livestock_livestock_tab','livestock_livestock_record_section_01',10),
('eee8d83e-72bb-59b5-a1ec-aa3e711a92fe','997676d3-7008-59f9-b23e-613ad79bbb08','livestock_livestock_tab','livestock_survey_personnel_section_02',20),
('db5fffc7-463d-5191-a1ad-5247e0e62b23','997676d3-7008-59f9-b23e-613ad79bbb08','livestock_livestock_tab','livestock_livestock_location_section_03',30),
('92418b0b-585f-59ca-acb1-75135fd8a9fa','997676d3-7008-59f9-b23e-613ad79bbb08','livestock_vital_event_tab','livestock_vital_event_details_section_01',10),
('67638503-557e-59f9-a983-7e2d6bfb9909','997676d3-7008-59f9-b23e-613ad79bbb08','livestock_vital_event_tab','livestock_breeding_details_section_01',20),
('cabe2922-d5fb-526c-b2f3-f34d1d44057d','f9c6a359-9563-5a43-b0fe-6c7e452037a3','livestock_farmer_tab','livestock_farmer_record_header',5),
('b370d3d0-4a65-557d-afaa-19e2a940fc45','f9c6a359-9563-5a43-b0fe-6c7e452037a3','livestock_farmer_tab','livestock_farmer_identity_section_01',10),
('b6cd413f-1078-59ed-a55b-178e01fa749a','f9c6a359-9563-5a43-b0fe-6c7e452037a3','livestock_farmer_tab','livestock_farmer_location_section_02',20),
('f625d7da-ce6d-52c5-9e89-307a6e57f000','f9c6a359-9563-5a43-b0fe-6c7e452037a3','livestock_farmer_livestock_records_tab','livestock_farmer_livestock_records_section_01',10)
ON CONFLICT ("tab_section_id") DO UPDATE SET "register_id" = EXCLUDED."register_id", "tab_id" = EXCLUDED."tab_id", "section_id" = EXCLUDED."section_id", "section_order" = EXCLUDED."section_order";

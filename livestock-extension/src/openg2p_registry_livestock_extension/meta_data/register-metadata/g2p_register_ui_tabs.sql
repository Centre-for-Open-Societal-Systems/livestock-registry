-- g2p_register_ui_tabs: the definitions as they are.
-- Edit the rows here. Every seed run upserts them, so an edit reaches existing
-- databases; removing a row also needs a data migration.
INSERT INTO "public"."g2p_register_ui_tabs" ("tab_id","register_id","tab_label","tab_order","is_active") VALUES
('livestock_animal_tab','997676d3-7008-59f9-b23e-613ad79bbb08','livestock_animal_tab',10,TRUE),
('livestock_health_event_tab','997676d3-7008-59f9-b23e-613ad79bbb08','livestock_health_event_tab',20,TRUE),
('livestock_import_batch_tab','997676d3-7008-59f9-b23e-613ad79bbb08','livestock_import_batch_tab',40,TRUE),
('livestock_livestock_tab','997676d3-7008-59f9-b23e-613ad79bbb08','livestock_livestock_tab',0,TRUE),
('livestock_vital_event_tab','997676d3-7008-59f9-b23e-613ad79bbb08','livestock_vital_event_tab',30,TRUE),
('livestock_farmer_tab','f9c6a359-9563-5a43-b0fe-6c7e452037a3','livestock_farmer_tab',10,TRUE),
('livestock_farmer_livestock_records_tab','f9c6a359-9563-5a43-b0fe-6c7e452037a3','livestock_farmer_livestock_records_tab',20,TRUE)
ON CONFLICT ("tab_id") DO UPDATE SET "register_id" = EXCLUDED."register_id", "tab_label" = EXCLUDED."tab_label", "tab_order" = EXCLUDED."tab_order", "is_active" = EXCLUDED."is_active";

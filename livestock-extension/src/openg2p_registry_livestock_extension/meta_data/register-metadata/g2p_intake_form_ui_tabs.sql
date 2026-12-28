-- g2p_intake_form_ui_tabs: the definitions as they are.
-- Edit the rows here. Every seed run upserts them, so an edit reaches existing
-- databases; removing a row also needs a data migration.
INSERT INTO "public"."g2p_intake_form_ui_tabs" ("tab_id","form_id","tab_label","tab_order") VALUES
('0ebdc221-187d-5df6-9dc3-c6f4c4ee160e','e92e8be1-207f-518e-99c2-8bc21cc1f112','livestock_intake_tab',10),
('farmer_registry_search_response_tab','farmer_registry_search_response_form','Farmer',10)
ON CONFLICT ("tab_id") DO UPDATE SET "form_id" = EXCLUDED."form_id", "tab_label" = EXCLUDED."tab_label", "tab_order" = EXCLUDED."tab_order";

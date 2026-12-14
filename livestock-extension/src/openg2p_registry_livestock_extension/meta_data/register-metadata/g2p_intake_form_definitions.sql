-- g2p_intake_form_definitions: the definitions as they are.
-- Edit the rows here. Every seed run upserts them, so an edit reaches existing
-- databases; removing a row also needs a data migration.
INSERT INTO "public"."g2p_intake_form_definitions" ("form_id","register_id","form_mnemonic","form_description","number_of_verifications","used_only_in_ingestion_pipeline") VALUES
('e92e8be1-207f-518e-99c2-8bc21cc1f112','997676d3-7008-59f9-b23e-613ad79bbb08','Livestock Intake','Livestock intake',0,FALSE),
('farmer_registry_search_response_form','f9c6a359-9563-5a43-b0fe-6c7e452037a3','Farmer from Farmer Registry','A Farmer the Farmer Registry answered a search for, added here for approval',1,TRUE)
ON CONFLICT ("form_id") DO UPDATE SET "register_id" = EXCLUDED."register_id", "form_mnemonic" = EXCLUDED."form_mnemonic", "form_description" = EXCLUDED."form_description", "number_of_verifications" = EXCLUDED."number_of_verifications", "used_only_in_ingestion_pipeline" = EXCLUDED."used_only_in_ingestion_pipeline";

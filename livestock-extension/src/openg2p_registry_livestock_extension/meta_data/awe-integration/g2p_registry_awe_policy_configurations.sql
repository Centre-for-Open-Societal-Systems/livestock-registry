-- g2p_registry_awe_policy_configurations: the definitions as they are.
-- The register-level intake_form row is the fallback for a form with no row of its own,
-- so an intake form added later still starts an approval.
-- Edit the rows here. Every seed run upserts them, so an edit reaches existing
-- databases; removing a row also needs a data migration.
INSERT INTO "public"."g2p_registry_awe_policy_configurations" ("awe_policy_config_id","policy_scope","register_id","intake_form_id","section_id","policy_type","policy_key","context_field_names") VALUES
('506574e4-701d-5e8e-84db-545698ef007a','INTAKE_FORM','997676d3-7008-59f9-b23e-613ad79bbb08','e92e8be1-207f-518e-99c2-8bc21cc1f112',NULL,'registry.intake_form','registry.intake_form.livestock.default',NULL),
('c3fd39f4-7dbc-5358-8d84-edd8ba780125','REGISTER','997676d3-7008-59f9-b23e-613ad79bbb08',NULL,NULL,'registry.change_request','registry.change_request.livestock.default',NULL),
('18eedc19-cb83-50d1-bc34-c1b03ee51815','REGISTER','f9c6a359-9563-5a43-b0fe-6c7e452037a3',NULL,NULL,'registry.change_request','registry.change_request.livestock-farmer.default',NULL),
('73702a91-5187-5245-a684-a6b40f228ba1','INTAKE_FORM','f9c6a359-9563-5a43-b0fe-6c7e452037a3','farmer_registry_search_response_form',NULL,'registry.intake_form','registry.intake_form.livestock-farmer.auto-approve',NULL),
('867b73ed-bc54-506c-938a-a26102f50106','SECTION','f9c6a359-9563-5a43-b0fe-6c7e452037a3',NULL,'livestock_farmer_identity_section_01','registry.change_request','registry.change_request.livestock-farmer.verified-update-skips-review','["change_type", "source"]'),
('d2a1f6c4-3b7e-5c19-9a84-6f0e2b7d51c3','SECTION','f9c6a359-9563-5a43-b0fe-6c7e452037a3',NULL,'livestock_farmer_record_header','registry.change_request','registry.change_request.livestock-farmer.verified-update-skips-review','["change_type", "source"]'),
('4b947efd-bd71-5e57-aae1-903d184e6dd6','REGISTER','997676d3-7008-59f9-b23e-613ad79bbb08',NULL,NULL,'registry.intake_form','registry.intake_form.livestock.default',NULL)
ON CONFLICT ("awe_policy_config_id") DO UPDATE SET "policy_scope" = EXCLUDED."policy_scope", "register_id" = EXCLUDED."register_id", "intake_form_id" = EXCLUDED."intake_form_id", "section_id" = EXCLUDED."section_id", "policy_type" = EXCLUDED."policy_type", "policy_key" = EXCLUDED."policy_key", "context_field_names" = EXCLUDED."context_field_names";

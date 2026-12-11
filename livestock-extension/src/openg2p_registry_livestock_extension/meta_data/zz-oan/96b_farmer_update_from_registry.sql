-- A Farmer the Farmer registry reports about that is already in this registry: a change request.
--
-- The answer to Livestock's asynchronous search (and a change notice carrying the same farmer_reference block)
-- reaches the pipeline as in 96a_farmer_from_registry_search.sql. When a Farmer row with that Farmer ID
-- exists the platform classifies it as UPDATE and raises one Farmer change request, for the one section
-- whose pattern matches (the platform raises one request per message), from the same template (that
-- section's part of livestock_farmer_search_response_intake.j2). The identity section is the one kept in step.
-- Approval follows the binding below: an UPDATE signed by the Farmer Registry skips the two officer stages
-- (awe_meta_data/70_farmer_from_registry_auto_approve.sql); a staff edit of the same section does not. To
-- change the levels, edit that policy's stages or point the binding at another policy; nothing in code
-- decides it.
-- Ids are fixed uuid5 values (URL namespace https://oan.invalid/seed/livestock/<id of the Crop seed it mirrors>).

INSERT INTO public.incoming_model_semantic_patterns ("semantic_pattern_id","data_model_id","register_id","intake_form_id","section_id","pattern_for_register","pattern_for_intake_form","pattern_for_section","key_path_for_business_payload","raw_payload_enricher_class") VALUES
('85ae3029-a174-5a4d-a713-0705356efedb','99386104-beb0-5629-b486-4afd80c09ed2','f9c6a359-9563-5a43-b0fe-6c7e452037a3',NULL,'livestock_farmer_identity_section_01','$.body.header.action=>^on-search$','$.body.header.action=>^NEVER_CLASSIFY$','$.body.header.action=>^on-search$','$.body.message.search_response[0].data.reg_records[0]','G2PPassThroughEnricherService')
ON CONFLICT ("semantic_pattern_id") DO UPDATE SET "pattern_for_register" = EXCLUDED."pattern_for_register", "pattern_for_section" = EXCLUDED."pattern_for_section", "key_path_for_business_payload" = EXCLUDED."key_path_for_business_payload", "raw_payload_enricher_class" = EXCLUDED."raw_payload_enricher_class";

-- One binding per scope: when the identity section already has one (a deployment may have bound it), point it
-- at the verified-update policy; otherwise add it. Two bindings for one scope make every change request fail.
UPDATE "public"."g2p_registry_awe_policy_configurations"
   SET "policy_key" = 'registry.change_request.livestock-farmer.verified-update-skips-review',
       "context_field_names" = '["change_type", "source"]'
 WHERE "policy_scope" = 'SECTION' AND "register_id" = 'f9c6a359-9563-5a43-b0fe-6c7e452037a3'
   AND "section_id" = 'livestock_farmer_identity_section_01' AND "policy_type" = 'registry.change_request';

INSERT INTO "public"."g2p_registry_awe_policy_configurations" ("awe_policy_config_id","policy_scope","register_id","intake_form_id","section_id","policy_type","policy_key","context_field_names")
SELECT '867b73ed-bc54-506c-938a-a26102f50106','SECTION','f9c6a359-9563-5a43-b0fe-6c7e452037a3',NULL,'livestock_farmer_identity_section_01','registry.change_request','registry.change_request.livestock-farmer.verified-update-skips-review','["change_type", "source"]'
 WHERE NOT EXISTS (SELECT 1 FROM "public"."g2p_registry_awe_policy_configurations"
                    WHERE "policy_scope" = 'SECTION' AND "register_id" = 'f9c6a359-9563-5a43-b0fe-6c7e452037a3'
                      AND "section_id" = 'livestock_farmer_identity_section_01' AND "policy_type" = 'registry.change_request')
ON CONFLICT ("awe_policy_config_id") DO NOTHING;

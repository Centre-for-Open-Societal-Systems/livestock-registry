-- Farmer from a Farmer Registry search answer.
--
-- On Submit, Livestock sends the Farmer Registry a signed asynchronous DCI search (POST /dci/async/search).
-- The registry answers on the PARTNER WebSub topic farmer-registry.search-response.livestock.v1; the
-- connector's WebSub receiver hands the answer to the platform's ingestion pipeline, which
--   classifies it with the semantic pattern below (no Farmer row yet: ADD),
--   passes it through the enricher untouched,
--   renders livestock_farmer_search_response_intake.j2 into the Farmer sections of this intake form, and
--   finalizes a Farmer intake that goes through the form's approval.
-- Approving it adds the Farmer to this registry's Farmer register, the master of every Livestock record.
-- Ids are fixed uuid5 values (URL namespace https://oan.invalid/seed/livestock/<id of the Crop seed it mirrors>).

INSERT INTO "public"."g2p_registry_documents" ("document_id","document_store_id","bucket","source_filename","created_by","created_at") VALUES
('livestock_farmer_search_response_intake_document','livestock_farmer_search_response_intake.j2','templates','livestock_farmer_search_response_intake.j2','seeder','2026-12-10 00:00:00')
ON CONFLICT ("document_id") DO UPDATE SET "document_store_id" = EXCLUDED."document_store_id", "source_filename" = EXCLUDED."source_filename";

INSERT INTO "public"."g2p_intake_form_definitions" ("form_id","register_id","form_mnemonic","form_description","number_of_verifications","used_only_in_ingestion_pipeline") VALUES
('farmer_registry_search_response_form','f9c6a359-9563-5a43-b0fe-6c7e452037a3','Farmer from Farmer Registry','A Farmer the Farmer Registry answered a search for, added here for approval',1,TRUE)
ON CONFLICT ("form_id") DO UPDATE SET "register_id" = EXCLUDED."register_id", "form_mnemonic" = EXCLUDED."form_mnemonic", "form_description" = EXCLUDED."form_description", "number_of_verifications" = EXCLUDED."number_of_verifications", "used_only_in_ingestion_pipeline" = EXCLUDED."used_only_in_ingestion_pipeline";

INSERT INTO "public"."g2p_intake_form_ui_tabs" ("tab_id","form_id","tab_label","tab_order") VALUES
('farmer_registry_search_response_tab','farmer_registry_search_response_form','Farmer',10)
ON CONFLICT ("tab_id") DO UPDATE SET "form_id" = EXCLUDED."form_id", "tab_label" = EXCLUDED."tab_label", "tab_order" = EXCLUDED."tab_order";

INSERT INTO "public"."g2p_intake_form_ui_tab_sections" ("tab_section_id","tab_id","section_id","section_order") VALUES
('farmer_registry_search_response_tab_identity','farmer_registry_search_response_tab','livestock_farmer_identity_section_01',10),
('farmer_registry_search_response_tab_location','farmer_registry_search_response_tab','livestock_farmer_location_section_02',20)
ON CONFLICT ("tab_section_id") DO UPDATE SET "tab_id" = EXCLUDED."tab_id", "section_id" = EXCLUDED."section_id", "section_order" = EXCLUDED."section_order";

INSERT INTO public.data_models ("data_model_id","data_model_mnemonic","pattern_for_data_model","response_template_document_id","is_active") VALUES
('99386104-beb0-5629-b486-4afd80c09ed2','FARMER_REGISTRY_SEARCH_RESPONSE_V1','$.body.header.action=>^on-search$','livestock_farmer_changed_v1_response_document',TRUE)
ON CONFLICT ("data_model_id") DO UPDATE SET "pattern_for_data_model" = EXCLUDED."pattern_for_data_model", "is_active" = EXCLUDED."is_active";

INSERT INTO public.incoming_model_key_paths ("key_path_id","data_model_id","key_path_for_message_id","key_path_for_sender","key_path_for_signature","key_path_for_signature_payload","is_list","key_path_for_list_elements") VALUES
('5fac8518-89b8-5b5d-9f5a-0a516724a03b','99386104-beb0-5629-b486-4afd80c09ed2','$.body.header.message_id','$.body.header.sender_id','$.body.signature','$.body[''header'',''message'']',FALSE,'')
ON CONFLICT ("key_path_id") DO NOTHING;

INSERT INTO public.incoming_model_register_semantic_patterns ("register_semantic_pattern_id","data_model_id","register_id","pattern_for_register","key_path_for_record_identifier") VALUES
('23eb9767-c043-5482-a69d-e56e8efdc6d5','99386104-beb0-5629-b486-4afd80c09ed2','f9c6a359-9563-5a43-b0fe-6c7e452037a3','$.body.header.action=>^on-search$','$.body.message.search_response[0].data.reg_records[0].farmer_reference.farmer_id')
ON CONFLICT ("register_semantic_pattern_id") DO UPDATE SET "pattern_for_register" = EXCLUDED."pattern_for_register", "key_path_for_record_identifier" = EXCLUDED."key_path_for_record_identifier";

INSERT INTO public.incoming_model_semantic_patterns ("semantic_pattern_id","data_model_id","register_id","intake_form_id","section_id","pattern_for_register","pattern_for_intake_form","pattern_for_section","key_path_for_business_payload","raw_payload_enricher_class") VALUES
('7ac0497a-fbcf-52f5-8824-1307bb98dba3','99386104-beb0-5629-b486-4afd80c09ed2','f9c6a359-9563-5a43-b0fe-6c7e452037a3','farmer_registry_search_response_form',NULL,'$.body.header.action=>^on-search$','$.body.header.action=>^on-search$','$.body.header.action=>^NEVER_CLASSIFY$','$.body.message.search_response[0].data.reg_records[0]','G2PPassThroughEnricherService')
ON CONFLICT ("semantic_pattern_id") DO UPDATE SET "pattern_for_register" = EXCLUDED."pattern_for_register", "pattern_for_intake_form" = EXCLUDED."pattern_for_intake_form", "key_path_for_business_payload" = EXCLUDED."key_path_for_business_payload", "raw_payload_enricher_class" = EXCLUDED."raw_payload_enricher_class";

INSERT INTO public.incoming_templates ("template_id","register_id","data_model_id","template_document_id","jsonld_expansion_required","created_at") VALUES
('be809c51-7a8d-5493-89f2-23f2867faa60','f9c6a359-9563-5a43-b0fe-6c7e452037a3','99386104-beb0-5629-b486-4afd80c09ed2','livestock_farmer_search_response_intake_document',FALSE,'2026-12-10 00:00:00')
ON CONFLICT ("template_id") DO NOTHING;

-- The intake is approved by the workflow engine without review (awe_meta_data/60_farmer_from_registry_auto_approve.sql).
INSERT INTO "public"."g2p_registry_awe_policy_configurations" ("awe_policy_config_id","policy_scope","register_id","intake_form_id","section_id","policy_type","policy_key") VALUES
('73702a91-5187-5245-a684-a6b40f228ba1','INTAKE_FORM','f9c6a359-9563-5a43-b0fe-6c7e452037a3','farmer_registry_search_response_form',NULL,'registry.intake_form','registry.intake_form.livestock-farmer.auto-approve')
ON CONFLICT ("awe_policy_config_id") DO UPDATE SET "policy_key" = EXCLUDED."policy_key";

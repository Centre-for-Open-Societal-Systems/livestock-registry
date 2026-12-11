-- A Farmer the Farmer Registry reports with its profile on the notice topic farmer-registry.farmer-profile.v1.
--
-- The notice (farmer-registry: farmer_registry_farmer_profile_v1.j2) carries the farmer_reference block the DCI
-- answer carries, so it goes through the same two paths as the answer to Livestock's asynchronous search
-- (96a_farmer_from_registry_search.sql and 96b_farmer_update_from_registry.sql), with the same template, the
-- same intake form and the same approval bindings: a Farmer not in this registry becomes an intake (ADD), a
-- known one a change request for the identity section (UPDATE). Only the message shape differs: the Livestock
-- connector wraps the notice in its own signed envelope, so the notice is at $.body.message.payload and the
-- signature is the connector's (the receiver in ci/connector/definitions.*.yaml signs it).
-- The record is identified by farmer_reference.farmer_id, the same field the template renders, so the record
-- targeted and the data written cannot name different farmers.
-- Ids are fixed uuid5 values (URL namespace https://oan.invalid/seed/livestock/<id of the Crop seed it mirrors>).

INSERT INTO public.data_models ("data_model_id","data_model_mnemonic","pattern_for_data_model","response_template_document_id","is_active") VALUES
('fd7ec2e3-6bd8-530e-98f8-f804dfdf7f1d','FARMER_REGISTRY_FARMER_PROFILE_V1','$.body.message.payload.event_type=>^farmer-registry[.]farmer-profile[.]v1$',NULL,TRUE)
ON CONFLICT ("data_model_id") DO UPDATE SET "pattern_for_data_model" = EXCLUDED."pattern_for_data_model", "is_active" = EXCLUDED."is_active";

INSERT INTO public.incoming_model_key_paths ("key_path_id","data_model_id","key_path_for_message_id","key_path_for_sender","key_path_for_signature","key_path_for_signature_payload","is_list","key_path_for_list_elements") VALUES
('3ca7f683-8421-5e70-9ef0-0f7fed89e122','fd7ec2e3-6bd8-530e-98f8-f804dfdf7f1d','$.body.header.message_id','$.body.header.sender_id','$.body.header.signature','$.body.message.payload',FALSE,'')
ON CONFLICT ("key_path_id") DO NOTHING;

INSERT INTO public.incoming_model_register_semantic_patterns ("register_semantic_pattern_id","data_model_id","register_id","pattern_for_register","key_path_for_record_identifier") VALUES
('16a52fe9-56e9-53da-8fc6-55d4ae1fb2eb','fd7ec2e3-6bd8-530e-98f8-f804dfdf7f1d','f9c6a359-9563-5a43-b0fe-6c7e452037a3','$.body.message.payload.event_type=>^farmer-registry[.]farmer-profile[.]v1$','$.body.message.payload.farmer_reference.farmer_id')
ON CONFLICT ("register_semantic_pattern_id") DO UPDATE SET "pattern_for_register" = EXCLUDED."pattern_for_register", "key_path_for_record_identifier" = EXCLUDED."key_path_for_record_identifier";

INSERT INTO public.incoming_model_semantic_patterns ("semantic_pattern_id","data_model_id","register_id","intake_form_id","section_id","pattern_for_register","pattern_for_intake_form","pattern_for_section","key_path_for_business_payload","raw_payload_enricher_class") VALUES
('882b2224-e6dc-5d58-bafc-2fd8b5f90781','fd7ec2e3-6bd8-530e-98f8-f804dfdf7f1d','f9c6a359-9563-5a43-b0fe-6c7e452037a3','farmer_registry_search_response_form',NULL,'$.body.message.payload.event_type=>^farmer-registry[.]farmer-profile[.]v1$','$.body.message.payload.event_type=>^farmer-registry[.]farmer-profile[.]v1$','$.body.message.payload.event_type=>^NEVER_CLASSIFY$','$.body.message.payload','G2PPassThroughEnricherService'),
('4b038ee6-0b0a-52d7-81fb-6dfab10ee74c','fd7ec2e3-6bd8-530e-98f8-f804dfdf7f1d','f9c6a359-9563-5a43-b0fe-6c7e452037a3',NULL,'livestock_farmer_identity_section_01','$.body.message.payload.event_type=>^farmer-registry[.]farmer-profile[.]v1$','$.body.message.payload.event_type=>^NEVER_CLASSIFY$','$.body.message.payload.event_type=>^farmer-registry[.]farmer-profile[.]v1$','$.body.message.payload','G2PPassThroughEnricherService')
ON CONFLICT ("semantic_pattern_id") DO UPDATE SET "pattern_for_register" = EXCLUDED."pattern_for_register", "pattern_for_intake_form" = EXCLUDED."pattern_for_intake_form", "pattern_for_section" = EXCLUDED."pattern_for_section", "key_path_for_business_payload" = EXCLUDED."key_path_for_business_payload", "raw_payload_enricher_class" = EXCLUDED."raw_payload_enricher_class";

INSERT INTO public.incoming_templates ("template_id","register_id","data_model_id","template_document_id","jsonld_expansion_required","created_at") VALUES
('7942c469-5e82-5430-b34e-97967f8a4856','f9c6a359-9563-5a43-b0fe-6c7e452037a3','fd7ec2e3-6bd8-530e-98f8-f804dfdf7f1d','livestock_farmer_search_response_intake_document',FALSE,'2026-12-10 00:00:00')
ON CONFLICT ("template_id") DO NOTHING;

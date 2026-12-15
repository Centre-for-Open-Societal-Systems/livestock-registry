-- incoming_model_register_semantic_patterns: the definitions as they are.
-- Edit the rows here. Every seed run upserts them, so an edit reaches existing
-- databases; removing a row also needs a data migration.
INSERT INTO "public"."incoming_model_register_semantic_patterns" ("register_semantic_pattern_id","data_model_id","register_id","pattern_for_register","key_path_for_record_identifier") VALUES
('16a52fe9-56e9-53da-8fc6-55d4ae1fb2eb','fd7ec2e3-6bd8-530e-98f8-f804dfdf7f1d','f9c6a359-9563-5a43-b0fe-6c7e452037a3','$.body.message.payload.event_type=>^farmer-registry[.]farmer-profile[.]v1$','$.body.message.payload.farmer_reference.farmer_id'),
('23eb9767-c043-5482-a69d-e56e8efdc6d5','99386104-beb0-5629-b486-4afd80c09ed2','f9c6a359-9563-5a43-b0fe-6c7e452037a3','$.body.header.action=>^on-search$','$.body.message.search_response[0].data.reg_records[0].farmer_reference.farmer_id')
ON CONFLICT ("register_semantic_pattern_id") DO UPDATE SET "data_model_id" = EXCLUDED."data_model_id", "register_id" = EXCLUDED."register_id", "pattern_for_register" = EXCLUDED."pattern_for_register", "key_path_for_record_identifier" = EXCLUDED."key_path_for_record_identifier";

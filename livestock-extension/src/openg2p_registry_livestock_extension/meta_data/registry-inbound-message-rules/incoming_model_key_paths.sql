-- incoming_model_key_paths: the definitions as they are.
-- Edit the rows here. Every seed run upserts them, so an edit reaches existing
-- databases; removing a row also needs a data migration.
INSERT INTO "public"."incoming_model_key_paths" ("key_path_id","data_model_id","key_path_for_message_id","key_path_for_sender","key_path_for_signature","key_path_for_signature_payload","is_list","key_path_for_list_elements") VALUES
('3ca7f683-8421-5e70-9ef0-0f7fed89e122','fd7ec2e3-6bd8-530e-98f8-f804dfdf7f1d','$.body.message.payload.event_id','$.body.header.sender_id','$.body.header.signature','$.body.message.payload',FALSE,''),
('4a5d9a8e-ffef-466a-9d00-d8bd39b0337c','c331ba96-ac35-4014-9d13-4ef327f6b79b','$.body.header.message_id','$.body.header.sender_id','$.body.signature','$.body[''header'',''message'']',FALSE,''),
('5fac8518-89b8-5b5d-9f5a-0a516724a03b','99386104-beb0-5629-b486-4afd80c09ed2','$.body.header.message_id','$.body.header.sender_id','$.body.signature','$.body[''header'',''message'']',FALSE,''),
('file_import_to_livestock_intake_key_path','file_import_to_livestock_intake','$.headers.message_id','$.headers.sender_id','$.headers.signature','$.body',FALSE,''),
('odk_to_livestock_intake_key_path','odk_to_livestock_intake','$.body.header.message_id','$.body.header.sender_id','$.body.header.signature','$.body[''header'',''message'']',FALSE,'')
ON CONFLICT ("key_path_id") DO UPDATE SET "data_model_id" = EXCLUDED."data_model_id", "key_path_for_message_id" = EXCLUDED."key_path_for_message_id", "key_path_for_sender" = EXCLUDED."key_path_for_sender", "key_path_for_signature" = EXCLUDED."key_path_for_signature", "key_path_for_signature_payload" = EXCLUDED."key_path_for_signature_payload", "is_list" = EXCLUDED."is_list", "key_path_for_list_elements" = EXCLUDED."key_path_for_list_elements";

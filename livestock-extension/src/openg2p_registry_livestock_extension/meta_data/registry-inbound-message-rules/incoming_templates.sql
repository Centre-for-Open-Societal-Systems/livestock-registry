-- incoming_templates: the definitions as they are.
-- Edit the rows here. Every seed run upserts them, so an edit reaches existing
-- databases; removing a row also needs a data migration.
INSERT INTO "public"."incoming_templates" ("template_id","register_id","data_model_id","template_document_id","jsonld_expansion_required","created_at") VALUES
('IN-TMPL-1','997676d3-7008-59f9-b23e-613ad79bbb08','c331ba96-ac35-4014-9d13-4ef327f6b79b','3b7c1d20-5c0e-4c1b-9f2e-8a1c6d5e4f30',FALSE,now()),
('file_import_to_livestock_intake_template','997676d3-7008-59f9-b23e-613ad79bbb08','file_import_to_livestock_intake','file_import_to_livestock_intake_document',FALSE,now()),
('odk_to_livestock_intake_template','997676d3-7008-59f9-b23e-613ad79bbb08','odk_to_livestock_intake','odk_to_livestock_intake_document',FALSE,now()),
('7942c469-5e82-5430-b34e-97967f8a4856','f9c6a359-9563-5a43-b0fe-6c7e452037a3','fd7ec2e3-6bd8-530e-98f8-f804dfdf7f1d','livestock_farmer_search_response_intake_document',FALSE,now()),
('be809c51-7a8d-5493-89f2-23f2867faa60','f9c6a359-9563-5a43-b0fe-6c7e452037a3','99386104-beb0-5629-b486-4afd80c09ed2','livestock_farmer_search_response_intake_document',FALSE,now())
ON CONFLICT ("template_id") DO UPDATE SET "register_id" = EXCLUDED."register_id", "data_model_id" = EXCLUDED."data_model_id", "template_document_id" = EXCLUDED."template_document_id", "jsonld_expansion_required" = EXCLUDED."jsonld_expansion_required";

-- Rows earlier releases seeded that the seed no longer has. The seed upserts and never deletes,
-- so a database that lived through those releases drops them here.

DELETE FROM g2p_intake_form_ui_tab_sections WHERE tab_section_id = 'intake_tab_section_1';

-- Then the configuration, children first, by explicit id or explicit model.
DELETE FROM "public"."incoming_templates" WHERE "template_id" = 'IN-TMPL-ODK-1';

DELETE FROM "public"."g2p_registry_documents"
 WHERE ("document_id" = '8d92ac11-b93b-4a13-9f06-3f4ed20399cc'
        OR ("bucket" = 'templates' AND "document_store_id" = 'ls_odk_transform.j2'))
   AND NOT EXISTS (SELECT 1 FROM "public"."incoming_templates" t
                    WHERE t."template_document_id" = "g2p_registry_documents"."document_id");

DELETE FROM "public"."incoming_model_semantic_patterns"
 WHERE "semantic_pattern_id" IN ('SP-ODK-LIVESTOCK-1','9e8d7c6b-5a4f-4e3d-9c2b-1a0f9e8d7c6b');

DELETE FROM "public"."incoming_model_key_paths"
 WHERE "key_path_id" IN ('my_key_path','7b8c9d0e-1f2a-4b3c-8d4e-5f6a7b8c9d0e')
    OR "data_model_id" IN ('MY_DATA_MODEL','d2c7a1e4-5f60-4b8a-9c3d-1e2f3a4b5c6d');

DELETE FROM "public"."data_models"
 WHERE "data_model_id" IN ('MY_DATA_MODEL','d2c7a1e4-5f60-4b8a-9c3d-1e2f3a4b5c6d');

-- Guard: fail the seed if any trace of a retired model survives.
DO $$
DECLARE
    leftovers integer;
BEGIN
    SELECT (SELECT count(*) FROM "public"."data_models"
             WHERE "data_model_mnemonic" IN ('LIVESTOCK_ODK_MODEL','MY_DATA_MODEL')
                OR "data_model_id" IN ('d2c7a1e4-5f60-4b8a-9c3d-1e2f3a4b5c6d','MY_DATA_MODEL'))
         + (SELECT count(*) FROM "public"."incoming_raw_data"
             WHERE "data_model_id" IN ('d2c7a1e4-5f60-4b8a-9c3d-1e2f3a4b5c6d','MY_DATA_MODEL','LIVESTOCK_ODK_MODEL'))
         + (SELECT count(*) FROM "public"."incoming_classified_data"
             WHERE "data_model_id" IN ('d2c7a1e4-5f60-4b8a-9c3d-1e2f3a4b5c6d','MY_DATA_MODEL','LIVESTOCK_ODK_MODEL'))
      INTO leftovers;
    IF leftovers <> 0 THEN
        RAISE EXCEPTION 'Retired livestock ODK data model (LIVESTOCK_ODK_MODEL / MY_DATA_MODEL) still referenced by % rows', leftovers;
    END IF;
END
$$;

-- Retire the custom ImportBatch child register of Livestock.
--
-- It mirrored an Odoo model, nothing ever wrote to it, and bulk import now runs
-- on the platform's own import queue (docs/file-import.md), so the register,
-- its section and its tab binding are no longer seeded. A seed upsert never
-- deletes, so databases that already hold the rows lose them here.
--
-- Configuration only, children first, by explicit id; never NOT IN. The data
-- tables g2p_register_import_batches, g2p_register_history_import_batches and
-- g2p_intake_form_import_batches are not dropped: they can hold rows on a
-- database nobody has inspected, and an empty orphan table costs nothing. A
-- later release can drop them once they are shown to be empty everywhere.
--
-- The "Imports & audit" tab keeps its id and now holds the audit log only, so
-- its display text becomes "Audit". Idempotent: every statement matches fixed ids and
-- does nothing once they are gone.

DELETE FROM "public"."g2p_register_ui_tab_sections"
 WHERE "tab_section_id" = '84721b63-f862-5ca7-aba5-fee321f2564b'
   AND "section_id" = 'livestock_import_batch_details_section_01';

DELETE FROM "public"."g2p_register_sections"
 WHERE "section_id" = 'livestock_import_batch_details_section_01'
   AND "section_register_id" = '0fd11be9-83d7-5d2e-9dea-e0653add7059';

DELETE FROM "public"."g2p_register_schemas"
 WHERE "register_id" = '0fd11be9-83d7-5d2e-9dea-e0653add7059';

DELETE FROM "public"."g2p_register_definitions"
 WHERE "register_id" = '0fd11be9-83d7-5d2e-9dea-e0653add7059'
   AND "register_mnemonic" = 'ImportBatch';

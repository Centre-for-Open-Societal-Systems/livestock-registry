-- Farmer rows of this registry carry the Farmer Registry's functional id (FR-...), so the
-- registry must not generate functional ids for the Farmer register. The definitions seed
-- is an insert with ON CONFLICT DO NOTHING, so an existing database keeps its old value
-- unless it is updated here. Idempotent: a second run changes nothing.
UPDATE "public"."g2p_register_definitions"
   SET "functional_id_generation_required" = FALSE
 WHERE "register_id" = 'f9c6a359-9563-5a43-b0fe-6c7e452037a3'
   AND "functional_id_generation_required" IS DISTINCT FROM FALSE;

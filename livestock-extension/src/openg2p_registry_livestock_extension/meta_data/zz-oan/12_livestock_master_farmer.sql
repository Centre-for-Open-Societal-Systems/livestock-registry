-- Livestock is a child register of Farmer.
--
-- Each Livestock record belongs to one farmer (farmer_uuid). Setting the
-- master tells the platform about that link: Configuration -> Registers shows
-- Master Register "Farmer", a Livestock record loads its Farmer record with it
-- (search, DCI answers, exports), and a Farmer record loads its Livestock.
-- The platform follows link_internal_record_id, which the Livestock record gets
-- from farmer_uuid once its Farmer is approved (farmer_reference/projection.py);
-- docker/db-seed/migrations/0014_livestock_link_to_farmer.sql fills it for
-- existing records.
--
-- g2p_register_definitions.sql seeds the same value, but its insert skips rows
-- that already exist, so databases seeded before this change need this update.
-- Idempotent: fixed ids, and a second run finds nothing to change.

UPDATE "public"."g2p_register_definitions"
   SET "master_register_id" = 'f9c6a359-9563-5a43-b0fe-6c7e452037a3'
 WHERE "register_id" = '997676d3-7008-59f9-b23e-613ad79bbb08'
   AND "register_mnemonic" = 'Livestock'
   AND "master_register_id" IS DISTINCT FROM 'f9c6a359-9563-5a43-b0fe-6c7e452037a3'
   AND EXISTS (SELECT 1 FROM "public"."g2p_register_definitions"
                WHERE "register_id" = 'f9c6a359-9563-5a43-b0fe-6c7e452037a3'
                  AND "register_mnemonic" = 'Farmer');

-- Livestock is a child register of Farmer.
--
-- Each Livestock record belongs to one farmer, named by farmer_id and checked against
-- the Farmer Registry at Submit (farmer_reference/validate.py). Setting the master
-- tells the platform about the parent link: Configuration -> Registers shows Master
-- Register "Farmer". link_internal_record_id is filled at ingest only when this
-- registry also holds that farmer (g2p_register_domain_service_livestock.py).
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

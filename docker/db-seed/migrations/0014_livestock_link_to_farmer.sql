-- Livestock records point at their farmer through link_internal_record_id.
--
-- Livestock is now a child register of Farmer (meta_data/zz-oan/
-- 12_livestock_master_farmer.sql), and the platform links a child record to
-- its parent through link_internal_record_id. Records approved before this
-- change carry their farmer only in farmer_uuid, so copy it across.
--
-- Only live register rows, and only where the Farmer record exists; new
-- records get the link when their Farmer is approved
-- (farmer_reference/projection.py). Intake rows and history rows are left
-- alone. Idempotent: a second run finds nothing to change.

UPDATE "public"."g2p_register_livestocks" l
   SET link_internal_record_id = l.farmer_uuid
  FROM "public"."g2p_register_farmers" f
 WHERE f.internal_record_id = l.farmer_uuid
   AND l.link_internal_record_id IS DISTINCT FROM l.farmer_uuid;

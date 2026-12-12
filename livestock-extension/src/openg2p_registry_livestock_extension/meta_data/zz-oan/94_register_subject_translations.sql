-- Display text for register names.
--
-- The staff portal translates each register's register_subject ("Farmers",
-- "Livestock records") as a message key, for example on the home page cards
-- and the register picker. No language had those keys, so the portal logged
-- MISSING_MESSAGE for every register on every page load and fell back to the
-- key itself. Each subject becomes its own key, with the subject as its text.
--
-- Built from g2p_register_definitions, so it runs after the files that set
-- register_subject (30_label_casing.sql, 90_display_text.sql) and before
-- 98_ethiopian_dates.sql, which must stay last. A language that already has a
-- key keeps its own text, as in 50_tab_label_keys.sql. Idempotent: a second run changes nothing.

UPDATE "public"."registry_languages"
   SET "domain_translation" = (
         COALESCE((SELECT jsonb_object_agg(s.subject, s.subject)
                     FROM (SELECT DISTINCT btrim("register_subject") AS subject
                             FROM "public"."g2p_register_definitions"
                            WHERE NULLIF(btrim("register_subject"), '') IS NOT NULL
                              -- next-intl reads a dot as nesting; such a key could not match.
                              AND "register_subject" NOT LIKE '%.%') s),
                  '{}'::jsonb)
         || COALESCE("domain_translation"::jsonb, '{}'::jsonb))::json
 WHERE "language_id" IS NOT NULL;

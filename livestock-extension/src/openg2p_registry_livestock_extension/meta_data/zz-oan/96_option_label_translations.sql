-- Display text for fixed dropdown options and register list pages.
--
-- The staff portal translates two more things as message keys, and no language
-- had them, so it logged MISSING_MESSAGE on every page that showed them:
--
-- * every label of a fixed (static) dropdown option in a section, such as the
--   Audit Log's Action values (Create, Update, Delete, Import, Sync, set by
--   30_label_casing.sql) and Yes / No, Male / Female / Other. The portal fell
--   back to the label itself, so only the console showed it.
-- * the register's URL name on its list page (/register/livestock): the page
--   title showed the raw key, "livestock". It now reads as the register's
--   subject, "Livestock records", like the home page.
--
-- Built from g2p_register_sections and g2p_register_definitions, so it runs
-- after the files that rewrite labels and subjects (30_label_casing.sql,
-- 90_display_text.sql) and before 98_ethiopian_dates.sql, which must stay last.
-- A key a language already has, in its own core or domain translations, keeps
-- its text, so no translation is overwritten. Keys with a dot are left out:
-- next-intl reads a dot as nesting, so such a key could never match.
-- Idempotent: a second run changes nothing.

UPDATE "public"."registry_languages" l
   SET "domain_translation" = (
         COALESCE((SELECT jsonb_object_agg(k.key, k.text)
                     FROM (SELECT DISTINCT ON (key) key, text
                             FROM (SELECT btrim(o.label) AS key, btrim(o.label) AS text
                                     FROM (SELECT jsonb_path_query(
                                                    s."section_ui_schema"::jsonb,
                                                    'lax $.**."widget-data-source" ? (@.type == "static").options[*].label'
                                                  ) #>> '{}' AS label
                                             FROM "public"."g2p_register_sections" s
                                            WHERE s."section_ui_schema" IS NOT NULL) o
                                   UNION ALL
                                   SELECT lower(btrim(d."register_mnemonic")), btrim(d."register_subject")
                                     FROM "public"."g2p_register_definitions" d
                                    WHERE NULLIF(btrim(d."register_subject"), '') IS NOT NULL) c
                            WHERE NULLIF(key, '') IS NOT NULL
                              AND key NOT LIKE '%.%'
                              AND NOT (COALESCE(l."core_translation"::jsonb, '{}'::jsonb) ? key)
                            ORDER BY key, text) k),
                  '{}'::jsonb)
         || COALESCE(l."domain_translation"::jsonb, '{}'::jsonb))::json
 WHERE l."language_id" IS NOT NULL;

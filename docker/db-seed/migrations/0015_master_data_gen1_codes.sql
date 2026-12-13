-- Master Data codes renamed to the Gen1 codes (openg2p-data PR #94, ETH-OAN
-- pack; scripts/packs/sources/gen1_alignment/crosswalk.csv). The lists this
-- registry stores that are affected:
--
--   GENDER, MARITAL_STATUS, EDUCATION_LEVEL, LANGUAGE, FARMING_TYPE,
--   SOURCE_OF_INCOME   the farmer's details Livestock keeps: the farmer
--                      (farmers.*) and the copy on the Livestock record
--                      (livestocks.farmer_*). MALE -> Male, MARRIED -> married,
--                      BASIC -> basic, CROP -> crop_farming, ... Animal sex is
--                      the separate LIVESTOCK_SEX list (SEX_MALE ...) and is not
--                      touched, nor is livestock_system (MIXED there is not a
--                      farming type).
--   LIVESTOCK_DISEASE  LIVESTOCK_DISEASE_* -> the Gen1 code: health events and
--                      vital events, disease_type.
--
-- The moves are the Farmer registry's (farmer-registry register_domain/
-- codelists.py RENAMED), so a code copied from the Farmer registry and one
-- entered here are the same code. Covers the register, its history, the intake
-- drafts and the change requests not yet applied, as 0013_animal_sex_codes.sql
-- does; a table without the column is skipped. Only an old code is ever
-- rewritten, so a re-run changes nothing.

CREATE TEMP TABLE gen1_codes (list_id text, old_code text, new_code text, PRIMARY KEY (list_id, old_code)) ON COMMIT DROP;
INSERT INTO gen1_codes (list_id, old_code, new_code) VALUES
  ('GENDER', 'MALE', 'Male'),
  ('GENDER', 'FEMALE', 'Female'),
  ('MARITAL_STATUS', 'SINGLE', 'single'),
  ('MARITAL_STATUS', 'MARRIED', 'married'),
  ('MARITAL_STATUS', 'DIVORCED', 'divorced'),
  ('MARITAL_STATUS', 'WIDOWED', 'widowed'),
  ('EDUCATION_LEVEL', 'ILLITERATE', 'illiterate'),
  ('EDUCATION_LEVEL', 'CAN_READ_AND_WRITE', 'read_write'),
  ('EDUCATION_LEVEL', 'BASIC', 'basic'),
  ('EDUCATION_LEVEL', 'INTERMEDIARY', 'intermediary'),
  ('EDUCATION_LEVEL', 'HIGHER_EDUCATION', 'higher_education'),
  ('LANGUAGE', 'AMHARIC', 'Amharic'),
  ('LANGUAGE', 'AFAAN_OROMO', 'Afaan Oromoo'),
  ('LANGUAGE', 'TIGRINYA', 'Tigrinya'),
  ('LANGUAGE', 'SIDAAMU_AFOO', 'Sidamo'),
  ('LANGUAGE', 'AFAR', 'Afar'),
  ('LANGUAGE', 'SOMALI', 'Somali'),
  ('LANGUAGE', 'GURAGIGNA', 'Gurage'),
  ('LANGUAGE', 'WOLAYTTA', 'Wolaytta'),
  ('LANGUAGE', 'HADIYYISA', 'Hadiyya'),
  ('LANGUAGE', 'GEDEO', 'Gedeo'),
  ('LANGUAGE', 'GAMO', 'Gamo'),
  ('LANGUAGE', 'SILTE', 'Silte'),
  ('LANGUAGE', 'KAFI_NOONOO', 'Kafa'),
  ('LANGUAGE', 'OTHER', 'Other'),
  ('FARMING_TYPE', 'CROP', 'crop_farming'),
  ('FARMING_TYPE', 'LIVESTOCK', 'livestock_farming'),
  ('FARMING_TYPE', 'MIXED', 'mixed_farming'),
  ('SOURCE_OF_INCOME', 'SOI_CROP_PRODUCTION', 'crop'),
  ('SOURCE_OF_INCOME', 'SOI_LIVESTOCK_PRODUCTION', 'livestock'),
  ('SOURCE_OF_INCOME', 'SOI_GOVERNMENT_NGO_SUPPORT', 'gov_ngo'),
  ('SOURCE_OF_INCOME', 'SOI_OTHERS', 'other'),
  ('LIVESTOCK_DISEASE', 'LIVESTOCK_DISEASE_FMD', 'fmd'),
  ('LIVESTOCK_DISEASE', 'LIVESTOCK_DISEASE_CBPP', 'cbpp'),
  ('LIVESTOCK_DISEASE', 'LIVESTOCK_DISEASE_LSD', 'lsd'),
  ('LIVESTOCK_DISEASE', 'LIVESTOCK_DISEASE_ANTHRAX', 'anthrax'),
  ('LIVESTOCK_DISEASE', 'LIVESTOCK_DISEASE_BLACKLEG', 'blackleg'),
  ('LIVESTOCK_DISEASE', 'LIVESTOCK_DISEASE_BOVINE_TB', 'bovine_tuberculosis'),
  ('LIVESTOCK_DISEASE', 'LIVESTOCK_DISEASE_MASTITIS', 'mastitis'),
  ('LIVESTOCK_DISEASE', 'LIVESTOCK_DISEASE_INTERNAL_PARASITES', 'endoparasitosis'),
  ('LIVESTOCK_DISEASE', 'LIVESTOCK_DISEASE_EXTERNAL_PARASITES', 'ectoparasitosis'),
  ('LIVESTOCK_DISEASE', 'LIVESTOCK_DISEASE_PPR', 'ppr'),
  ('LIVESTOCK_DISEASE', 'LIVESTOCK_DISEASE_SHEEP_GOAT_POX', 'sgp'),
  ('LIVESTOCK_DISEASE', 'LIVESTOCK_DISEASE_CCPP', 'ccpp'),
  ('LIVESTOCK_DISEASE', 'LIVESTOCK_DISEASE_FOOT_ROT', 'foot_rot'),
  ('LIVESTOCK_DISEASE', 'LIVESTOCK_DISEASE_BRUCELLOSIS', 'brucellosis'),
  ('LIVESTOCK_DISEASE', 'LIVESTOCK_DISEASE_TRYPANOSOMIASIS', 'trypanosomiasis'),
  ('LIVESTOCK_DISEASE', 'LIVESTOCK_DISEASE_CAMEL_POX', 'camel_pox'),
  ('LIVESTOCK_DISEASE', 'LIVESTOCK_DISEASE_AFRICAN_HORSE_SICKNESS', 'african_horse_sickness');

-- Register (without its g2p_register_ prefix), column, list. A json column
-- holds a list of codes (or, written before it was a list, one code).
CREATE TEMP TABLE gen1_columns (register text, column_name text, list_id text) ON COMMIT DROP;
INSERT INTO gen1_columns VALUES
  ('farmers', 'gender', 'GENDER'),
  ('farmers', 'marital_status', 'MARITAL_STATUS'),
  ('farmers', 'education_level', 'EDUCATION_LEVEL'),
  ('farmers', 'language_spoken', 'LANGUAGE'),
  ('farmers', 'farming_type', 'FARMING_TYPE'),
  ('farmers', 'source_of_income', 'SOURCE_OF_INCOME'),
  ('farmers', 'income_sources', 'SOURCE_OF_INCOME'),
  ('livestocks', 'farmer_gender', 'GENDER'),
  ('livestocks', 'farmer_marital_status', 'MARITAL_STATUS'),
  ('livestocks', 'farmer_education_level', 'EDUCATION_LEVEL'),
  ('livestocks', 'farmer_language_spoken', 'LANGUAGE'),
  ('health_events', 'disease_type', 'LIVESTOCK_DISEASE'),
  ('vital_events', 'disease_type', 'LIVESTOCK_DISEASE');

-- The new code for a stored value, or NULL when there is nothing to move.
-- Gender was stored in any letter case (Male, MALE, male); every other code
-- exactly as the list had it.
CREATE FUNCTION pg_temp.gen1_code(list text, val text) RETURNS text LANGUAGE sql STABLE AS $$
  SELECT c.new_code FROM gen1_codes c
  WHERE c.list_id = list
    AND c.old_code = CASE WHEN list = 'GENDER' THEN UPPER(TRIM(val)) ELSE TRIM(val) END
    AND c.new_code IS DISTINCT FROM val
$$;

-- A text value can hold several codes joined by commas: each is moved on its own and
-- the value is joined again. NULL when no code in it moves.
CREATE FUNCTION pg_temp.gen1_codes(list text, val text) RETURNS text LANGUAGE sql STABLE AS $$
  SELECT CASE WHEN EXISTS (SELECT 1 FROM unnest(string_to_array(val, ',')) AS e(code)
                            WHERE pg_temp.gen1_code(list, e.code) IS NOT NULL)
         THEN (SELECT string_agg(COALESCE(pg_temp.gen1_code(list, a.code), btrim(a.code)), ',' ORDER BY a.n)
                 FROM unnest(string_to_array(val, ',')) WITH ORDINALITY AS a(code, n))
         END
$$;

DO $$
DECLARE r record;
BEGIN
  FOR r IN
    SELECT c.table_name, c.column_name, c.data_type, g.list_id
    FROM gen1_columns g
    JOIN information_schema.columns c
      ON c.table_schema = current_schema() AND c.column_name = g.column_name
     AND c.table_name IN ('g2p_register_' || g.register, 'g2p_register_history_' || g.register,
                          'g2p_intake_form_' || g.register)
  LOOP
    IF r.data_type IN ('json', 'jsonb') THEN
      EXECUTE format(
        'UPDATE %1$I t SET %2$I = (SELECT jsonb_agg(COALESCE(pg_temp.gen1_code(%3$L, a.e), a.e) ORDER BY a.o)
                                  FROM jsonb_array_elements_text(t.%2$I::jsonb) WITH ORDINALITY AS a(e, o))::%4$s
         WHERE jsonb_typeof(t.%2$I::jsonb) = ''array''
           AND EXISTS (SELECT 1 FROM jsonb_array_elements_text(t.%2$I::jsonb) x(e)
                       WHERE pg_temp.gen1_code(%3$L, x.e) IS NOT NULL)',
        r.table_name, r.column_name, r.list_id, r.data_type);
      -- A list column written before it was a list holds one code as a JSON string.
      EXECUTE format(
        'UPDATE %1$I t SET %2$I = to_jsonb(pg_temp.gen1_codes(%3$L, t.%2$I::jsonb #>> ''{}''))::%4$s
         WHERE jsonb_typeof(t.%2$I::jsonb) = ''string''
           AND pg_temp.gen1_codes(%3$L, t.%2$I::jsonb #>> ''{}'') IS NOT NULL',
        r.table_name, r.column_name, r.list_id, r.data_type);
    ELSE
      EXECUTE format('UPDATE %1$I t SET %2$I = pg_temp.gen1_codes(%3$L, t.%2$I) WHERE pg_temp.gen1_codes(%3$L, t.%2$I) IS NOT NULL',
                     r.table_name, r.column_name, r.list_id);
    END IF;
  END LOOP;
END $$;

-- Change request rows (a JSON array of records), only for the registers whose
-- fields hold these lists: Farmer (f9c6a359...), Livestock (997676d3...),
-- HealthEvent (a40e4a02...) and VitalEvent (76811bf6...). The Animal
-- register's gender is animal sex and is left alone.
CREATE TEMP TABLE gen1_fields (register_id text, field text, list_id text) ON COMMIT DROP;
INSERT INTO gen1_fields VALUES
  ('f9c6a359-9563-5a43-b0fe-6c7e452037a3', 'gender', 'GENDER'),
  ('f9c6a359-9563-5a43-b0fe-6c7e452037a3', 'marital_status', 'MARITAL_STATUS'),
  ('f9c6a359-9563-5a43-b0fe-6c7e452037a3', 'education_level', 'EDUCATION_LEVEL'),
  ('f9c6a359-9563-5a43-b0fe-6c7e452037a3', 'language_spoken', 'LANGUAGE'),
  ('f9c6a359-9563-5a43-b0fe-6c7e452037a3', 'farming_type', 'FARMING_TYPE'),
  ('f9c6a359-9563-5a43-b0fe-6c7e452037a3', 'source_of_income', 'SOURCE_OF_INCOME'),
  ('997676d3-7008-59f9-b23e-613ad79bbb08', 'farmer_gender', 'GENDER'),
  ('997676d3-7008-59f9-b23e-613ad79bbb08', 'farmer_marital_status', 'MARITAL_STATUS'),
  ('997676d3-7008-59f9-b23e-613ad79bbb08', 'farmer_education_level', 'EDUCATION_LEVEL'),
  ('997676d3-7008-59f9-b23e-613ad79bbb08', 'farmer_language_spoken', 'LANGUAGE'),
  ('a40e4a02-1b82-5b31-89df-71624bd96545', 'disease_type', 'LIVESTOCK_DISEASE'),
  ('76811bf6-07df-5ed4-9466-13b782f627fe', 'disease_type', 'LIVESTOCK_DISEASE');

UPDATE g2p_register_change_request_payloads AS p
SET change_payload = (
  SELECT json_agg(
    CASE WHEN jsonb_typeof(e) = 'object' THEN
      e || COALESCE((
        SELECT jsonb_object_agg(f.field, pg_temp.gen1_codes(f.list_id, e ->> f.field))
        FROM gen1_fields f
        WHERE f.register_id = r.section_register_id
          AND jsonb_typeof(e -> f.field) = 'string'
          AND pg_temp.gen1_codes(f.list_id, e ->> f.field) IS NOT NULL
      ), '{}'::jsonb)
    ELSE e END
    ORDER BY ord)
  FROM jsonb_array_elements(p.change_payload::jsonb) WITH ORDINALITY AS t(e, ord)
)
FROM g2p_register_change_requests AS r
WHERE r.change_request_id = p.change_request_id
  AND r.section_register_id IN (SELECT register_id FROM gen1_fields)
  AND json_typeof(p.change_payload) = 'array'
  AND EXISTS (
    SELECT 1 FROM jsonb_array_elements(p.change_payload::jsonb) x(e)
    JOIN gen1_fields f ON f.register_id = r.section_register_id
    WHERE jsonb_typeof(x.e) = 'object' AND jsonb_typeof(x.e -> f.field) = 'string'
      AND pg_temp.gen1_codes(f.list_id, x.e ->> f.field) IS NOT NULL);

DROP FUNCTION pg_temp.gen1_codes(text, text);
DROP FUNCTION pg_temp.gen1_code(text, text);

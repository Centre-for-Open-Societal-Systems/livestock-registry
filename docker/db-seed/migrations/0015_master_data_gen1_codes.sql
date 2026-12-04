-- Master Data codes renamed to the Gen1 codes (openg2p-data PR #94, ETH-OAN
-- pack; scripts/packs/sources/gen1_alignment/crosswalk.csv). Two lists this
-- registry stores are affected:
--
--   GENDER             MALE / FEMALE -> Male / Female: the farmer's gender
--                      (farmers.gender, and the copy on the Livestock record,
--                      livestocks.farmer_gender). Animal sex is the separate
--                      LIVESTOCK_SEX list (SEX_MALE ...) and is not touched.
--   LIVESTOCK_DISEASE  LIVESTOCK_DISEASE_* -> the Gen1 code, the same moves the
--                      Farmer registry makes (farmer-registry register_domain/
--                      codelists.py RENAMED["LIVESTOCK_DISEASE"]), so both
--                      registries hold one code per disease: health events and
--                      vital events, disease_type.
--
-- Covers the register, its history, the intake drafts and the change requests
-- not yet applied, as 0013_animal_sex_codes.sql does. Only an old code is ever
-- rewritten, so a re-run changes nothing.

CREATE TEMP TABLE gen1_codes (list_id text, old_code text, new_code text, PRIMARY KEY (list_id, old_code)) ON COMMIT DROP;
INSERT INTO gen1_codes (list_id, old_code, new_code) VALUES
  ('GENDER', 'MALE', 'Male'),
  ('GENDER', 'FEMALE', 'Female'),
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

-- Farmer gender: farmers.gender and livestocks.farmer_gender.
UPDATE g2p_register_farmers t SET gender = c.new_code FROM gen1_codes c
WHERE c.list_id = 'GENDER' AND UPPER(TRIM(t.gender)) = c.old_code;
UPDATE g2p_register_history_farmers t SET gender = c.new_code FROM gen1_codes c
WHERE c.list_id = 'GENDER' AND UPPER(TRIM(t.gender)) = c.old_code;
UPDATE g2p_intake_form_farmers t SET gender = c.new_code FROM gen1_codes c
WHERE c.list_id = 'GENDER' AND UPPER(TRIM(t.gender)) = c.old_code;

UPDATE g2p_register_livestocks t SET farmer_gender = c.new_code FROM gen1_codes c
WHERE c.list_id = 'GENDER' AND UPPER(TRIM(t.farmer_gender)) = c.old_code;
UPDATE g2p_register_history_livestocks t SET farmer_gender = c.new_code FROM gen1_codes c
WHERE c.list_id = 'GENDER' AND UPPER(TRIM(t.farmer_gender)) = c.old_code;
UPDATE g2p_intake_form_livestocks t SET farmer_gender = c.new_code FROM gen1_codes c
WHERE c.list_id = 'GENDER' AND UPPER(TRIM(t.farmer_gender)) = c.old_code;

-- Disease: health events and vital events, disease_type.
UPDATE g2p_register_health_events t SET disease_type = c.new_code FROM gen1_codes c
WHERE c.list_id = 'LIVESTOCK_DISEASE' AND TRIM(t.disease_type) = c.old_code;
UPDATE g2p_register_history_health_events t SET disease_type = c.new_code FROM gen1_codes c
WHERE c.list_id = 'LIVESTOCK_DISEASE' AND TRIM(t.disease_type) = c.old_code;
UPDATE g2p_intake_form_health_events t SET disease_type = c.new_code FROM gen1_codes c
WHERE c.list_id = 'LIVESTOCK_DISEASE' AND TRIM(t.disease_type) = c.old_code;

UPDATE g2p_register_vital_events t SET disease_type = c.new_code FROM gen1_codes c
WHERE c.list_id = 'LIVESTOCK_DISEASE' AND TRIM(t.disease_type) = c.old_code;
UPDATE g2p_register_history_vital_events t SET disease_type = c.new_code FROM gen1_codes c
WHERE c.list_id = 'LIVESTOCK_DISEASE' AND TRIM(t.disease_type) = c.old_code;
UPDATE g2p_intake_form_vital_events t SET disease_type = c.new_code FROM gen1_codes c
WHERE c.list_id = 'LIVESTOCK_DISEASE' AND TRIM(t.disease_type) = c.old_code;

-- Change request rows (a JSON array of records), only for the registers whose
-- field holds that list: gender on Farmer (f9c6a359...), farmer_gender on
-- Livestock (997676d3...), disease_type on HealthEvent (a40e4a02...) and
-- VitalEvent (76811bf6...). The Animal register's gender is animal sex and is
-- left alone.
CREATE TEMP TABLE gen1_fields (register_id text, field text, list_id text) ON COMMIT DROP;
INSERT INTO gen1_fields VALUES
  ('f9c6a359-9563-5a43-b0fe-6c7e452037a3', 'gender', 'GENDER'),
  ('997676d3-7008-59f9-b23e-613ad79bbb08', 'farmer_gender', 'GENDER'),
  ('a40e4a02-1b82-5b31-89df-71624bd96545', 'disease_type', 'LIVESTOCK_DISEASE'),
  ('76811bf6-07df-5ed4-9466-13b782f627fe', 'disease_type', 'LIVESTOCK_DISEASE');

UPDATE g2p_register_change_request_payloads AS p
SET change_payload = (
  SELECT json_agg(
    CASE WHEN jsonb_typeof(e) = 'object' THEN
      e || COALESCE((
        SELECT jsonb_object_agg(f.field, c.new_code)
        FROM gen1_fields f
        JOIN gen1_codes c ON c.list_id = f.list_id
         AND c.old_code = CASE WHEN f.list_id = 'GENDER' THEN UPPER(TRIM(e ->> f.field)) ELSE TRIM(e ->> f.field) END
        WHERE f.register_id = r.section_register_id
      ), '{}'::jsonb)
    ELSE e END
    ORDER BY ord)
  FROM jsonb_array_elements(p.change_payload::jsonb) WITH ORDINALITY AS t(e, ord)
)
FROM g2p_register_change_requests AS r
WHERE r.change_request_id = p.change_request_id
  AND r.section_register_id IN (SELECT register_id FROM gen1_fields)
  AND json_typeof(p.change_payload) = 'array'
  AND p.change_payload::text ~ '"(gender|farmer_gender|disease_type)" *: *" *(MALE|FEMALE|male|female|LIVESTOCK_DISEASE_[A-Z_]+) *"';

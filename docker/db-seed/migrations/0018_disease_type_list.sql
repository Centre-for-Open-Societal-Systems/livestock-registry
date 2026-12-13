-- Disease type on a health or vital event is a list of LIVESTOCK_DISEASE codes (an animal can have
-- several diseases in one event), so the mapped column is jsonb. A fresh install gets it from the models;
-- a database created before holds it as text (one code, or a comma separated list), converted once so
-- every value becomes a list of codes. Skipped for a table that is already jsonb or does not exist.
-- Idempotent; run once by apply-migrations.sh.

DO $disease_type_list$
DECLARE
  tbl text;
BEGIN
  FOREACH tbl IN ARRAY ARRAY[
      'g2p_register_health_events', 'g2p_register_history_health_events', 'g2p_intake_form_health_events',
      'g2p_register_vital_events', 'g2p_register_history_vital_events', 'g2p_intake_form_vital_events'] LOOP
    IF EXISTS (SELECT 1 FROM information_schema.columns
                WHERE table_schema = current_schema() AND table_name = tbl AND column_name = 'disease_type'
                  AND data_type IN ('character varying', 'text')) THEN
      EXECUTE format(
        'ALTER TABLE %I ALTER COLUMN disease_type TYPE jsonb USING CASE '
        'WHEN disease_type IS NULL OR btrim(disease_type) = '''' THEN NULL '
        'WHEN left(btrim(disease_type), 1) = ''['' THEN CAST(disease_type AS jsonb) '
        'ELSE to_jsonb(string_to_array(regexp_replace(btrim(disease_type), '' *, *'', '','', ''g''), '','')) END', tbl);
    END IF;
  END LOOP;
END
$disease_type_list$;

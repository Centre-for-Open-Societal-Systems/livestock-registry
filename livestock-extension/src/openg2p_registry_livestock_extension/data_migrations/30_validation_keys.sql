-- Screen rules stored under the old key names are renamed.

-- Saved section UI schemas: patternMessage / minDateMessage values, rule ids and the panel id.
DO $$
DECLARE target record;
BEGIN
  FOR target IN
    SELECT table_name, data_type FROM information_schema.columns
    WHERE table_schema = 'public' AND column_name = 'section_ui_schema' AND data_type IN ('json', 'jsonb')
  LOOP
    EXECUTE format(
      'UPDATE public.%I SET section_ui_schema = regexp_replace(regexp_replace(regexp_replace(regexp_replace('
      || 'section_ui_schema::text, ''coss_input_'', ''validation_'', ''g''), ''coss_field_'', ''validation_rule_'', ''g''), '
      || '''coss_code_choice'', ''validation_code_choice'', ''g''), ''coss_location_widgets'', ''location_widgets'', ''g'')::%s '
      || 'WHERE section_ui_schema::text ~ ''coss_(input_|field_|code_choice|location_widgets)''',
      target.table_name, target.data_type);
  END LOOP;
END $$;

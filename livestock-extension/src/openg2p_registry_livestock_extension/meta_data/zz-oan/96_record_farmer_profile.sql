-- The farmer's personal details, shown on their own "Farmer" tab on the
-- Livestock record (livestock_farmer_profile_tab): gender, date of birth,
-- primary phone, marital status, education, language and disability.
-- Previously this section was folded into livestock_livestock_tab ("Livestock
-- record"), which mixed Farmer data into a tab labelled as livestock-only; it
-- now gets its own tab, split the same way the Livestock record's "Farmer
-- Details" identity section is split below, so the "Livestock" tab only ever
-- shows livestock-specific sections.
--
-- farmer_reference/projection.py copies them from the approved Farmer into the
-- record's farmer_* columns when the record is written, and again onto every active
-- record of a Farmer when a change to that Farmer is approved here
-- (refresh_linked_records). A Farmer without a value never clears one. The section is
-- read-only: the farmer's details change in the Farmer Registry.
--
-- Idempotent: a tab upsert, a section upsert and two tab-section moves.

INSERT INTO "public"."g2p_register_ui_tabs" ("tab_id","register_id","tab_label","tab_order","is_active") VALUES
('livestock_farmer_profile_tab','997676d3-7008-59f9-b23e-613ad79bbb08','livestock_farmer_profile_tab',5,'TRUE')
ON CONFLICT ("tab_id") DO NOTHING;

INSERT INTO "public"."g2p_register_sections" ("register_id","section_id","section_register_id","is_core_section","section_mnemonic","section_description","documents_required","no_of_verifications_required","is_list","section_weightage","section_ui_schema","cr_auto_approve_for_bene_portal","cr_auto_approve_for_agent_portal","cr_auto_approve_for_staff_portal","cr_auto_approve_for_partner") VALUES
('997676d3-7008-59f9-b23e-613ad79bbb08','livestock_livestock_farmer_profile_section_04','997676d3-7008-59f9-b23e-613ad79bbb08','FALSE','ls_livestock_farmer_profile','Farmer personal details','FALSE',0,'FALSE',15,
'{"section-id": "livestock_livestock_farmer_profile_section_04", "section-title": "Farmer personal details", "section-editable": false, "panels": [{"panel-id": "hp_livestock_livestock_farmer_profile_section_04", "panel-orientation": "horizontal", "panels": [{"panel-id": "vp_livestock_livestock_farmer_profile_section_04_1", "panel-orientation": "vertical", "widgets": [{"widget": "select", "widget-id": "record_farmer_gender", "widget-type": "input", "widget-label": "Gender", "widget-readonly": true, "widget-required": false, "widget-data-path": "997676d3-7008-59f9-b23e-613ad79bbb08.farmer_gender", "widget-data-source": {"type": "static", "options": [{"label": "Male", "value": "MALE"}, {"label": "Female", "value": "FEMALE"}, {"label": "Other", "value": "OTHER"}]}}, {"widget": "date", "widget-id": "record_farmer_date_of_birth", "widget-type": "input", "widget-label": "Date of birth", "widget-readonly": true, "widget-required": false, "widget-data-path": "997676d3-7008-59f9-b23e-613ad79bbb08.farmer_date_of_birth", "widget-data-format": {"dateFormat": "DD/MM/YYYY"}}, {"widget": "display", "widget-id": "record_farmer_mobile_number", "widget-type": "display", "widget-label": "Primary phone number", "widget-readonly": true, "widget-required": false, "widget-data-path": "997676d3-7008-59f9-b23e-613ad79bbb08.farmer_mobile_number"}]}, {"panel-id": "vp_livestock_livestock_farmer_profile_section_04_2", "panel-orientation": "vertical", "widgets": [{"widget": "display", "widget-id": "record_farmer_marital_status", "widget-type": "display", "widget-label": "Marital status", "widget-readonly": true, "widget-required": false, "widget-data-path": "997676d3-7008-59f9-b23e-613ad79bbb08.farmer_marital_status"}, {"widget": "display", "widget-id": "record_farmer_education_level", "widget-type": "display", "widget-label": "Education level", "widget-readonly": true, "widget-required": false, "widget-data-path": "997676d3-7008-59f9-b23e-613ad79bbb08.farmer_education_level"}, {"widget": "display", "widget-id": "record_farmer_language_spoken", "widget-type": "display", "widget-label": "Language", "widget-readonly": true, "widget-required": false, "widget-data-path": "997676d3-7008-59f9-b23e-613ad79bbb08.farmer_language_spoken"}]}, {"panel-id": "vp_livestock_livestock_farmer_profile_section_04_3", "panel-orientation": "vertical", "widgets": [{"widget": "boolean", "widget-id": "record_farmer_disabled", "widget-type": "input", "widget-label": "Has a disability", "widget-readonly": true, "widget-required": false, "widget-data-path": "997676d3-7008-59f9-b23e-613ad79bbb08.farmer_disabled", "widget-data-format": {"allowUnset": true, "booleanControlType": "radio", "booleanRepresentation": "yes-no"}}, {"widget": "display", "widget-id": "record_farmer_disability_type", "widget-type": "display", "widget-label": "Disability type", "widget-readonly": true, "widget-required": false, "widget-data-path": "997676d3-7008-59f9-b23e-613ad79bbb08.farmer_disability_type"}]}]}]}'::jsonb,
'FALSE','FALSE','FALSE','FALSE')
ON CONFLICT ("section_id") DO UPDATE SET
  "section_ui_schema"   = EXCLUDED."section_ui_schema",
  "section_description" = EXCLUDED."section_description";

INSERT INTO "public"."g2p_register_ui_tab_sections" ("tab_section_id","register_id","tab_id","section_id","section_order") VALUES
('9223396a-0bd0-506a-9c70-91dd947bb467','997676d3-7008-59f9-b23e-613ad79bbb08','livestock_farmer_profile_tab','livestock_livestock_farmer_profile_section_04',10)
ON CONFLICT ("tab_section_id") DO UPDATE SET "tab_id" = EXCLUDED."tab_id", "section_order" = EXCLUDED."section_order";

-- livestock_livestock_record_section_01 ("Farmer Details": the farmer's profile
-- photo, Farmer ID, Fayda FAN ID and name) is Farmer identity data too, not
-- livestock data. It moves off livestock_livestock_tab onto the same Farmer tab,
-- ahead of the mirrored personal-details section above, so no farmer field is
-- left on the Livestock tab.
UPDATE "public"."g2p_register_ui_tab_sections"
SET "tab_id" = 'livestock_farmer_profile_tab', "section_order" = 5
WHERE "tab_section_id" = 'b925c124-853b-5f2f-aca0-ade3e7c37803';

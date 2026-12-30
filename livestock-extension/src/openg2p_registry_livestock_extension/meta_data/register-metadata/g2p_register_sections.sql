-- g2p_register_sections: the definitions as they are.
-- Edit the rows here. Every seed run upserts them, so an edit reaches existing
-- databases; removing a row also needs a data migration.
INSERT INTO "public"."g2p_register_sections" ("register_id","section_id","section_register_id","is_core_section","section_mnemonic","section_description","documents_required","no_of_verifications_required","is_list","section_weightage","section_ui_schema","cr_auto_approve_for_bene_portal","cr_auto_approve_for_agent_portal","cr_auto_approve_for_staff_portal","cr_auto_approve_for_partner") VALUES
('997676d3-7008-59f9-b23e-613ad79bbb08','livestock_record_header','997676d3-7008-59f9-b23e-613ad79bbb08',FALSE,'ls_record_header','Record status',FALSE,0,FALSE,0,'{
 "panels": [
  {
   "panels": [
    {
     "widgets": [
      {
       "widget": "header-section",
       "widget-id": "registry-header",
       "widget-type": "group",
       "widget-data-path": {
        "name": "997676d3-7008-59f9-b23e-613ad79bbb08.record_name",
        "status": "997676d3-7008-59f9-b23e-613ad79bbb08.record_status",
        "createdAt": "997676d3-7008-59f9-b23e-613ad79bbb08.created_at",
        "createdBy": "997676d3-7008-59f9-b23e-613ad79bbb08.created_by",
        "functionalId": "997676d3-7008-59f9-b23e-613ad79bbb08.functional_record_id",
        "statusReason": "997676d3-7008-59f9-b23e-613ad79bbb08.record_status_reason",
        "lastApprovedAt": "997676d3-7008-59f9-b23e-613ad79bbb08.last_approved_at",
        "lastApprovedBy": "997676d3-7008-59f9-b23e-613ad79bbb08.last_approved_by"
       },
       "widget-data-format": {"nameColor": "#ED7C22", "statusColors": {"ACTIVE": "#16A34A", "ARCHIVED": "#6B7280", "INACTIVE": "#D97706"}},
       "widget-field-config": {
        "status": {
         "data-source": {
          "type": "static",
          "options": [
           {"label": "Active", "value": "ACTIVE"},
           {"label": "Inactive", "value": "INACTIVE"},
           {"label": "Archived", "value": "ARCHIVED"}
          ]
         }
        }
       }
      }
     ],
     "panel-id": "livestock_record_header_inside_panel",
     "panel-orientation": "vertical"
    }
   ],
   "panel-id": "livestock_record_header_outside_panel",
   "panel-orientation": "horizontal"
  }
 ],
 "section-id": "livestock_record_header",
 "section-title": "",
 "section-editable": true
}',FALSE,FALSE,FALSE,FALSE),
('997676d3-7008-59f9-b23e-613ad79bbb08','livestock_animal_details_section_01','041a9f79-2142-548a-a15b-a4c76fc9f6f7',FALSE,'ls_animal_details','Livestock details',FALSE,0,TRUE,10,'{
 "panels": [
  {
   "panels": [
    {
     "widgets": [
      {
       "widget": "dialog-table",
       "widget-id": "ls_animal_details_table",
       "widget-type": "dialog-table",
       "widget-label": "Livestock details",
       "widget-readonly": false,
       "widget-required": true,
       "widget-data-path": "041a9f79-2142-548a-a15b-a4c76fc9f6f7.records",
       "widget-data-columns": [
        {
         "widget": "select",
         "column-key": "species",
         "widget-type": "input",
         "widget-label": "Species",
         "widget-readonly": false,
         "widget-required": true,
         "widget-data-path": "species",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {
           "page_size": 500,
           "attribute_id": "LIVESTOCK_SPECIES"
          },
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_id"
         },
         "widget-hide-values": [
          "EQUINES",
          "OTHER"
         ],
         "widget-copy-attributes": {
          "column": "species_rules",
          "attributes": [
           "requires_ear_tag",
           "is_flock_species"
          ]
         }
        },
        {
         "widget": "select",
         "column-key": "breed",
         "widget-type": "input",
         "widget-label": "Breed",
         "widget-readonly": false,
         "widget-required": true,
         "widget-data-path": "breed",
         "widget-filter-by": {
          "field": "species",
          "fallback": "unattributed",
          "attribute": "species"
         },
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {
           "page_size": 500,
           "attribute_id": "LIVESTOCK_BREED"
          },
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_id"
         }
        },
        {
         "widget": "text",
         "column-key": "ear_tag_id",
         "widget-type": "input",
         "widget-label": "Ear tag",
         "widget-readonly": false,
         "widget-required": false,
         "widget-data-placeholder": "e.g. ET0000000123",
         "widget-data-path": "ear_tag_id",
         "widget-data-options": {
          "actions": [
           {
            "action": "hide",
            "condition": {
             "field": "species_rules",
             "value": "requires_ear_tag=false",
             "operator": "contains"
            }
           },
           {
            "action": "require",
            "condition": {
             "field": "species_rules",
             "value": "requires_ear_tag=true",
             "operator": "contains"
            }
           }
          ]
         },
         "widget-data-validation": {
          "pattern": "^ET\\d{10}$",
          "patternMessage": "Enter ET followed by 10 digits, for example ET0000000013."
         }
        },
        {
         "widget": "text",
         "column-key": "secondary_identifier",
         "widget-type": "input",
         "widget-label": "Secondary identifier",
         "widget-readonly": false,
         "widget-required": false,
         "widget-data-path": "secondary_identifier",
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "species_rules",
             "value": "requires_ear_tag=false",
             "operator": "contains"
            }
           },
           {
            "action": "require",
            "condition": {
             "field": "species_rules",
             "value": "requires_ear_tag=false",
             "operator": "contains"
            }
           }
          ]
         },
         "widget-data-placeholder": "Flock, batch or hive ID, for example FLOCK-2026-01"
        },
        {
         "widget": "number",
         "column-key": "quantity",
         "widget-type": "input",
         "widget-label": "Number of animals (head count)",
         "widget-readonly": false,
         "widget-required": false,
         "widget-data-path": "quantity",
         "widget-data-format": {
          "textAlign": "right",
          "thousandSeparator": ","
         },
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "species_rules",
             "value": "is_flock_species=true",
             "operator": "contains"
            }
           },
           {
            "action": "require",
            "condition": {
             "field": "species_rules",
             "value": "is_flock_species=true",
             "operator": "contains"
            }
           }
          ]
         }
        },
        {
         "widget": "number",
         "column-key": "weight",
         "widget-type": "input",
         "widget-label": "Weight (kg)",
         "widget-readonly": false,
         "widget-data-path": "weight",
         "widget-data-format": {
          "textAlign": "right",
          "numericType": "decimal",
          "decimalPlaces": 3,
          "thousandSeparator": ","
         }
        },
        {
         "widget": "date",
         "column-key": "date_of_birth",
         "widget-type": "input",
         "widget-label": "Date of birth",
         "widget-readonly": false,
         "widget-required": false,
         "widget-data-path": "date_of_birth",
         "widget-data-format": {
          "calendar": "gregory",
          "dateFormat": "DD/MM/YYYY",
          "inputMethod": "picker",
          "dateConstraint": "past-only"
         },
         "widget-data-options": {
          "actions": [
           {
            "action": "require",
            "condition": {
             "field": "species_rules",
             "value": "is_flock_species=false",
             "operator": "contains"
            }
           }
          ],
          "minDate": "1900-01-01",
          "minDateMessage": "validation_date_of_birth_min",
          "maxDate": "today",
          "maxDateMessage": "validation_date_not_future"
         },
         "widget-data-placeholder": "DD/MM/YYYY"
        },
        {
         "widget": "oan-ethiopian-twin",
         "widget-type": "input",
         "widget-label": "ethiopian_date",
         "widget-readonly": true,
         "widget-required": false,
         "widget-gregorian-field": "date_of_birth",
         "widget-twin-save": false,
         "column-key": "date_of_birth_ec",
         "column-visible-in-table": false
        },
        {
         "widget": "oan-age",
         "column-key": "age",
         "widget-type": "input",
         "widget-label": "Age",
         "widget-readonly": true,
         "widget-data-path": "age",
         "widget-age-from-date": {
          "baseField": "date_of_birth"
         }
        },
        {
         "widget": "select",
         "column-key": "gender",
         "widget-type": "input",
         "widget-label": "Sex",
         "widget-readonly": false,
         "widget-required": true,
         "widget-data-path": "gender",
         "widget-options-by": {
          "list": "LIVESTOCK_SPECIES",
          "field": "species",
          "values": {
           "true": [
            "SEX_MALE",
            "SEX_FEMALE"
           ],
           "false": [
            "SEX_MALE",
            "SEX_FEMALE",
            "SEX_MIXED"
           ]
          },
          "default": [
           "SEX_MALE",
           "SEX_FEMALE"
          ],
          "attribute": "requires_ear_tag"
         },
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {
           "page_size": 500,
           "attribute_id": "LIVESTOCK_SEX"
          },
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "select",
         "column-key": "health_status",
         "widget-type": "input",
         "widget-label": "Health status",
         "widget-readonly": false,
         "widget-required": true,
         "widget-data-path": "health_status",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {
           "page_size": 500,
           "attribute_id": "LIVESTOCK_HEALTH_STATUS"
          },
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         },
         "widget-badge-colors": {
          "SICK": "yellow",
          "HEALTHY": "green",
          "DECEASED": "red",
          "QUARANTINED": "orange"
         }
        },
        {
         "widget": "select",
         "column-key": "vaccination_status",
         "widget-type": "input",
         "widget-label": "Vaccination status",
         "widget-readonly": true,
         "widget-required": false,
         "widget-data-path": "vaccination_status",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {
           "page_size": 500,
           "attribute_id": "LIVESTOCK_VACCINATION_STATUS"
          },
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         },
         "widget-data-default": "NONE"
        },
        {
         "widget": "date",
         "column-key": "registration_date",
         "widget-type": "input",
         "widget-label": "Registration date",
         "widget-readonly": false,
         "widget-required": true,
         "widget-data-path": "registration_date",
         "widget-data-format": {
          "calendar": "gregory",
          "dateFormat": "DD/MM/YYYY",
          "inputMethod": "picker",
          "dateConstraint": "past-only"
         },
         "widget-data-default": "today",
         "widget-data-options": {
          "minDate": "1900-01-01",
          "minDateField": "date_of_birth",
          "minDateMessage": "validation_registration_date_after_birth",
          "maxDate": "today",
          "maxDateMessage": "validation_date_not_future"
         },
         "widget-data-placeholder": "DD/MM/YYYY"
        },
        {
         "widget": "oan-ethiopian-twin",
         "widget-type": "input",
         "widget-label": "ethiopian_date",
         "widget-readonly": true,
         "widget-required": false,
         "widget-gregorian-field": "registration_date",
         "widget-twin-save": false,
         "column-key": "registration_date_ec",
         "column-visible-in-table": false
        },
        {
         "widget": "text",
         "column-key": "species_rules",
         "widget-type": "input",
         "widget-label": "Species rules",
         "widget-readonly": true,
         "widget-required": false,
         "widget-data-options": {
          "actions": [
           {
            "action": "hide",
            "condition": {
             "field": "species_rules",
             "value": "__shown_never__",
             "operator": "notEquals"
            }
           }
          ]
         },
         "column-visible-in-table": false
        }
       ],
       "widget-data-operations": {
        "add": true,
        "edit": true,
        "remove": true
       },
       "widget-data-dialog-title-add": "Add livestock details",
       "widget-data-dialog-title-edit": "Edit livestock details"
      }
     ],
     "panel-id": "vertical_panel_ls_animal_details_1",
     "panel-orientation": "vertical"
    }
   ],
   "panel-id": "horizontal_panel_ls_animal_details",
   "panel-orientation": "horizontal"
  }
 ],
 "section-id": "livestock_animal_details_section_01",
 "section-title": "Livestock details",
 "section-editable": true
}',FALSE,FALSE,FALSE,FALSE),
('997676d3-7008-59f9-b23e-613ad79bbb08','livestock_breeding_details_section_01','192c08b0-5403-5167-968a-2676d4af2879',FALSE,'ls_breeding_details','Breeding details',FALSE,0,TRUE,10,'{
 "panels": [
  {
   "panels": [
    {
     "widgets": [
      {
       "widget": "dialog-table",
       "widget-id": "ls_breeding_details_table",
       "widget-type": "dialog-table",
       "widget-label": "Breeding details",
       "widget-readonly": false,
       "widget-data-path": "192c08b0-5403-5167-968a-2676d4af2879.records",
       "widget-data-columns": [
        {
         "widget": "oan-animal-picker",
         "column-key": "ear_tag_id",
         "widget-type": "input",
         "widget-label": "Ear tag / secondary identifier",
         "widget-autofill": {
          "fields": {
           "age": "age",
           "species": "species"
          },
          "matchField": "ear_tag_id",
          "sourceWidgetId": "ls_animal_details_table",
          "sourceSectionId": "livestock_animal_details_section_01",
          "sourceRegisterId": "041a9f79-2142-548a-a15b-a4c76fc9f6f7",
          "subjectRegisterId": "997676d3-7008-59f9-b23e-613ad79bbb08"
         },
         "widget-readonly": false,
         "widget-required": false,
         "widget-data-placeholder": "e.g. ET0000000123",
         "widget-data-path": "ear_tag_id",
         "widget-placeholder": "ET followed by 10 digits, for example ET0000000123",
         "widget-data-options": {
          "actions": [
           {
            "action": "require",
            "condition": {
             "field": "ear_tag_id",
             "operator": "empty"
            }
           }
          ]
         },
         "widget-option-filter": [
          {
           "field": "health_status",
           "value": [
            "DECEASED"
           ],
           "operator": "notIn"
          },
          {
           "field": "gender",
           "value": [
            "SEX_FEMALE",
            "FEMALE"
           ],
           "operator": "in"
          }
         ]
        },
        {
         "widget": "select",
         "column-key": "species",
         "widget-type": "input",
         "widget-label": "Species",
         "widget-readonly": true,
         "widget-data-path": "species",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {
           "page_size": 500,
           "attribute_id": "LIVESTOCK_SPECIES"
          },
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_id"
         }
        },
        {
         "widget": "text",
         "column-key": "age",
         "widget-type": "input",
         "widget-label": "Age",
         "widget-readonly": true,
         "widget-data-path": "age"
        },
        {
         "widget": "select",
         "column-key": "event_type",
         "widget-type": "input",
         "widget-label": "Breeding type",
         "widget-readonly": false,
         "widget-required": false,
         "widget-data-path": "event_type",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {
           "page_size": 500,
           "attribute_id": "LIVESTOCK_BREEDING_METHOD"
          },
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         },
         "widget-data-options": {
          "actions": [
           {
            "action": "require",
            "condition": {
             "field": "event_type",
             "operator": "empty"
            }
           }
          ]
         }
        },
        {
         "widget": "date",
         "column-key": "breeding_date",
         "widget-type": "input",
         "widget-label": "Breeding date",
         "widget-readonly": false,
         "widget-data-path": "breeding_date",
         "widget-data-format": {
          "calendar": "gregory",
          "dateFormat": "DD/MM/YYYY",
          "inputMethod": "picker",
          "dateConstraint": "any"
         },
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "operator": "notEmpty"
            }
           }
          ],
          "minDate": "1900-01-01",
          "minDateMessage": "validation_breeding_date_min",
          "maxDate": "today",
          "maxDateMessage": "validation_date_not_future"
         },
         "widget-data-placeholder": "DD/MM/YYYY"
        },
        {
         "widget": "oan-ethiopian-twin",
         "widget-type": "input",
         "widget-label": "ethiopian_date",
         "widget-readonly": true,
         "widget-required": false,
         "widget-gregorian-field": "breeding_date",
         "widget-twin-save": false,
         "column-key": "breeding_date_ec",
         "column-visible-in-table": false,
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "operator": "notEmpty"
            }
           }
          ]
         }
        },
        {
         "widget": "text",
         "column-key": "sire_or_semen_id",
         "widget-type": "input",
         "widget-label": "Sire / semen source",
         "widget-readonly": false,
         "widget-data-path": "sire_or_semen_id",
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "operator": "notEmpty"
            }
           }
          ]
         }
        },
        {
         "widget": "select",
         "column-key": "location",
         "widget-type": "input",
         "widget-label": "Location",
         "widget-readonly": false,
         "widget-data-path": "location",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {
           "page_size": 500,
           "attribute_id": "LIVESTOCK_EVENT_LOCATION"
          },
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         },
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "operator": "notEmpty"
            }
           }
          ]
         }
        },
        {
         "widget": "text",
         "column-key": "location_details",
         "widget-type": "input",
         "widget-label": "Location details",
         "widget-readonly": false,
         "widget-data-path": "location_details",
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "operator": "notEmpty"
            }
           }
          ]
         }
        },
        {
         "widget": "text",
         "column-key": "ai_technician_name",
         "widget-type": "input",
         "widget-label": "AI technician",
         "widget-readonly": false,
         "widget-data-path": "ai_technician_name",
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "value": "AI",
             "operator": "equals"
            }
           },
           {
            "action": "require",
            "condition": {
             "field": "event_type",
             "value": "AI",
             "operator": "equals"
            }
           }
          ]
         },
         "widget-data-validation": {
          "pattern": "^(?=.{1,100}$)(?=.*[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0370-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u048a-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0620-\\u064a\\u066e-\\u066f\\u0671-\\u06d3\\u06d5\\u06e5-\\u06e6\\u06ee-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710\\u0712-\\u072f\\u074d-\\u07a5\\u07b1\\u07ca-\\u07ea\\u07f4-\\u07f5\\u07fa\\u0800-\\u0815\\u081a\\u0824\\u0828\\u0840-\\u0858\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u08a0-\\u08c9\\u0904-\\u0939\\u093d\\u0950\\u0958-\\u0961\\u0971-\\u0980\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bd\\u09ce\\u09dc-\\u09dd\\u09df-\\u09e1\\u09f0-\\u09f1\\u09fc\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a59-\\u0a5c\\u0a5e\\u0a72-\\u0a74\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abd\\u0ad0\\u0ae0-\\u0ae1\\u0af9\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3d\\u0b5c-\\u0b5d\\u0b5f-\\u0b61\\u0b71\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bd0\\u0c05-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3d\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c61\\u0c80\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbd\\u0cdd-\\u0cde\\u0ce0-\\u0ce1\\u0cf1-\\u0cf2\\u0d04-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d3a\\u0d3d\\u0d4e\\u0d54-\\u0d56\\u0d5f-\\u0d61\\u0d7a-\\u0d7f\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0e01-\\u0e30\\u0e32-\\u0e33\\u0e40-\\u0e46\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0eb0\\u0eb2-\\u0eb3\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0edc-\\u0edf\\u0f00\\u0f40-\\u0f47\\u0f49-\\u0f6c\\u0f88-\\u0f8c\\u1000-\\u102a\\u103f\\u1050-\\u1055\\u105a-\\u105d\\u1061\\u1065-\\u1066\\u106e-\\u1070\\u1075-\\u1081\\u108e\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1711\\u171f-\\u1731\\u1740-\\u1751\\u1760-\\u176c\\u176e-\\u1770\\u1780-\\u17b3\\u17d7\\u17dc\\u1820-\\u1878\\u1880-\\u1884\\u1887-\\u18a8\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a16\\u1a20-\\u1a54\\u1aa7\\u1b05-\\u1b33\\u1b45-\\u1b4c\\u1b83-\\u1ba0\\u1bae-\\u1baf\\u1bba-\\u1be5\\u1c00-\\u1c23\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1ce9-\\u1cec\\u1cee-\\u1cf3\\u1cf5-\\u1cf6\\u1cfa\\u1d00-\\u1dbf\\u1e00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cee\\u2cf2-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d80-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2e2f\\u3005-\\u3006\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua66e\\ua67f-\\ua69d\\ua6a0-\\ua6e5\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua801\\ua803-\\ua805\\ua807-\\ua80a\\ua80c-\\ua822\\ua840-\\ua873\\ua882-\\ua8b3\\ua8f2-\\ua8f7\\ua8fb\\ua8fd-\\ua8fe\\ua90a-\\ua925\\ua930-\\ua946\\ua960-\\ua97c\\ua984-\\ua9b2\\ua9cf\\ua9e0-\\ua9e4\\ua9e6-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa28\\uaa40-\\uaa42\\uaa44-\\uaa4b\\uaa60-\\uaa76\\uaa7a\\uaa7e-\\uaaaf\\uaab1\\uaab5-\\uaab6\\uaab9-\\uaabd\\uaac0\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaea\\uaaf2-\\uaaf4\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabe2\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d\\ufb1f-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc])[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0300-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u0483-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u0591-\\u05bd\\u05bf\\u05c1-\\u05c2\\u05c4-\\u05c5\\u05c7\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0610-\\u061a\\u0620-\\u065f\\u066e-\\u06d3\\u06d5-\\u06dc\\u06df-\\u06e8\\u06ea-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710-\\u074a\\u074d-\\u07b1\\u07ca-\\u07f5\\u07fa\\u07fd\\u0800-\\u082d\\u0840-\\u085b\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u0898-\\u08e1\\u08e3-\\u0963\\u0971-\\u0983\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bc-\\u09c4\\u09c7-\\u09c8\\u09cb-\\u09ce\\u09d7\\u09dc-\\u09dd\\u09df-\\u09e3\\u09f0-\\u09f1\\u09fc\\u09fe\\u0a01-\\u0a03\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a3c\\u0a3e-\\u0a42\\u0a47-\\u0a48\\u0a4b-\\u0a4d\\u0a51\\u0a59-\\u0a5c\\u0a5e\\u0a70-\\u0a75\\u0a81-\\u0a83\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abc-\\u0ac5\\u0ac7-\\u0ac9\\u0acb-\\u0acd\\u0ad0\\u0ae0-\\u0ae3\\u0af9-\\u0aff\\u0b01-\\u0b03\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3c-\\u0b44\\u0b47-\\u0b48\\u0b4b-\\u0b4d\\u0b55-\\u0b57\\u0b5c-\\u0b5d\\u0b5f-\\u0b63\\u0b71\\u0b82-\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bbe-\\u0bc2\\u0bc6-\\u0bc8\\u0bca-\\u0bcd\\u0bd0\\u0bd7\\u0c00-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3c-\\u0c44\\u0c46-\\u0c48\\u0c4a-\\u0c4d\\u0c55-\\u0c56\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c63\\u0c80-\\u0c83\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbc-\\u0cc4\\u0cc6-\\u0cc8\\u0cca-\\u0ccd\\u0cd5-\\u0cd6\\u0cdd-\\u0cde\\u0ce0-\\u0ce3\\u0cf1-\\u0cf3\\u0d00-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d44\\u0d46-\\u0d48\\u0d4a-\\u0d4e\\u0d54-\\u0d57\\u0d5f-\\u0d63\\u0d7a-\\u0d7f\\u0d81-\\u0d83\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0dca\\u0dcf-\\u0dd4\\u0dd6\\u0dd8-\\u0ddf\\u0df2-\\u0df3\\u0e01-\\u0e3a\\u0e40-\\u0e4e\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0ec8-\\u0ece\\u0edc-\\u0edf\\u0f00\\u0f18-\\u0f19\\u0f35\\u0f37\\u0f39\\u0f3e-\\u0f47\\u0f49-\\u0f6c\\u0f71-\\u0f84\\u0f86-\\u0f97\\u0f99-\\u0fbc\\u0fc6\\u1000-\\u103f\\u1050-\\u108f\\u109a-\\u109d\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u135d-\\u135f\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1715\\u171f-\\u1734\\u1740-\\u1753\\u1760-\\u176c\\u176e-\\u1770\\u1772-\\u1773\\u1780-\\u17d3\\u17d7\\u17dc-\\u17dd\\u180b-\\u180d\\u180f\\u1820-\\u1878\\u1880-\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1920-\\u192b\\u1930-\\u193b\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a1b\\u1a20-\\u1a5e\\u1a60-\\u1a7c\\u1a7f\\u1aa7\\u1ab0-\\u1ace\\u1b00-\\u1b4c\\u1b6b-\\u1b73\\u1b80-\\u1baf\\u1bba-\\u1bf3\\u1c00-\\u1c37\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1cd0-\\u1cd2\\u1cd4-\\u1cfa\\u1d00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u20d0-\\u20f0\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d7f-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2de0-\\u2dff\\u2e2f\\u3005-\\u3006\\u302a-\\u302f\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u3099-\\u309a\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua672\\ua674-\\ua67d\\ua67f-\\ua6e5\\ua6f0-\\ua6f1\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua827\\ua82c\\ua840-\\ua873\\ua880-\\ua8c5\\ua8e0-\\ua8f7\\ua8fb\\ua8fd-\\ua8ff\\ua90a-\\ua92d\\ua930-\\ua953\\ua960-\\ua97c\\ua980-\\ua9c0\\ua9cf\\ua9e0-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa36\\uaa40-\\uaa4d\\uaa60-\\uaa76\\uaa7a-\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaef\\uaaf2-\\uaaf6\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabea\\uabec-\\uabed\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe00-\\ufe0f\\ufe20-\\ufe2f\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc ''\\u2019\\-]+$",
          "patternMessage": "validation_ai_technician_name"
         }
        },
        {
         "widget": "text",
         "column-key": "ai_technique",
         "widget-type": "input",
         "widget-label": "Technique used",
         "widget-readonly": false,
         "widget-data-path": "ai_technique",
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "value": "AI",
             "operator": "equals"
            }
           }
          ]
         }
        },
        {
         "widget": "text",
         "column-key": "semen_batch_number",
         "widget-type": "input",
         "widget-label": "Semen batch number",
         "widget-readonly": false,
         "widget-data-path": "semen_batch_number",
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "value": "AI",
             "operator": "equals"
            }
           }
          ]
         }
        },
        {
         "widget": "oan-next-due-date",
         "column-key": "expected_calving_date",
         "widget-type": "input",
         "widget-label": "Expected calving date",
         "widget-readonly": false,
         "widget-data-path": "expected_calving_date",
         "widget-data-format": {
          "calendar": "gregory",
          "dateFormat": "DD/MM/YYYY",
          "inputMethod": "picker"
         },
         "widget-date-offset": {
          "daysKey": "gestation_days",
          "listCode": "LIVESTOCK_SPECIES",
          "baseField": "breeding_date",
          "optionsField": "species"
         },
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "operator": "notEmpty"
            }
           }
          ]
         },
         "widget-data-placeholder": "DD/MM/YYYY"
        },
        {
         "widget": "oan-ethiopian-twin",
         "widget-type": "input",
         "widget-label": "ethiopian_date",
         "widget-readonly": true,
         "widget-required": false,
         "widget-gregorian-field": "expected_calving_date",
         "widget-twin-save": false,
         "column-key": "expected_calving_date_ec",
         "column-visible-in-table": false,
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "operator": "notEmpty"
            }
           }
          ]
         }
        },
        {
         "widget": "select",
         "column-key": "pregnancy_confirmed",
         "widget-type": "input",
         "widget-label": "Pregnancy confirmed",
         "widget-readonly": false,
         "widget-data-path": "pregnancy_confirmed",
         "widget-data-source": {
          "type": "static",
          "options": [
           {
            "label": "Yes",
            "value": true
           },
           {
            "label": "No",
            "value": false
           }
          ]
         },
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "operator": "notEmpty"
            }
           },
           {
            "action": "require",
            "condition": {
             "field": "event_type",
             "operator": "notEmpty"
            }
           }
          ]
         }
        },
        {
         "widget": "date",
         "column-key": "pregnancy_confirmation_date",
         "widget-type": "input",
         "widget-label": "Pregnancy confirmation date",
         "widget-readonly": false,
         "widget-data-path": "pregnancy_confirmation_date",
         "widget-data-format": {
          "calendar": "gregory",
          "dateFormat": "DD/MM/YYYY",
          "inputMethod": "picker"
         },
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "pregnancy_confirmed",
             "value": true,
             "operator": "equals"
            }
           }
          ],
          "minDate": "1900-01-01",
          "minDateField": "breeding_date",
          "minDateMessage": "validation_pregnancy_confirmation_after_breeding",
          "maxDate": "today",
          "maxDateMessage": "validation_date_not_future"
         },
         "widget-data-placeholder": "DD/MM/YYYY"
        },
        {
         "widget": "oan-ethiopian-twin",
         "widget-type": "input",
         "widget-label": "ethiopian_date",
         "widget-readonly": true,
         "widget-required": false,
         "widget-gregorian-field": "pregnancy_confirmation_date",
         "widget-twin-save": false,
         "column-key": "pregnancy_confirmation_date_ec",
         "column-visible-in-table": false,
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "pregnancy_confirmed",
             "value": true,
             "operator": "equals"
            }
           }
          ]
         }
        },
        {
         "widget": "select",
         "column-key": "outcome",
         "widget-type": "input",
         "widget-label": "Outcome",
         "widget-readonly": false,
         "widget-data-path": "outcome",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {
           "page_size": 500,
           "attribute_id": "LIVESTOCK_BREEDING_OUTCOME"
          },
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         },
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "operator": "notEmpty"
            }
           }
          ]
         }
        },
        {
         "widget": "text",
         "column-key": "notes",
         "widget-type": "input",
         "widget-label": "Notes",
         "widget-readonly": false,
         "widget-data-path": "notes",
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "operator": "notEmpty"
            }
           }
          ]
         }
        }
       ],
       "widget-data-operations": {
        "add": true,
        "edit": true,
        "remove": true
       },
       "widget-data-dialog-title-add": "Add breeding details",
       "widget-data-dialog-title-edit": "Edit breeding details"
      }
     ],
     "panel-id": "vertical_panel_ls_breeding_details_1",
     "panel-orientation": "vertical"
    }
   ],
   "panel-id": "horizontal_panel_ls_breeding_details",
   "panel-orientation": "horizontal"
  }
 ],
 "section-id": "livestock_breeding_details_section_01",
 "section-title": "Breeding details",
 "section-editable": true,
 "section-required-for-submit": false
}',FALSE,FALSE,FALSE,FALSE),
('997676d3-7008-59f9-b23e-613ad79bbb08','livestock_farmer_lookup','997676d3-7008-59f9-b23e-613ad79bbb08',FALSE,'livestock_farmer_lookup','Farmer lookup',FALSE,0,FALSE,10,'{
 "panels": [
  {
   "panels": [
    {
     "widgets": [
      {
       "widget": "text",
       "widget-id": "farmer_id",
       "widget-type": "input",
       "widget-label": "Farmer ID",
       "widget-readonly": false,
       "widget-required": true,
       "widget-data-path": "997676d3-7008-59f9-b23e-613ad79bbb08.farmer_id",
       "widget-data-validation": {"pattern": "^\\s*FR-[0-9]{10}\\s*$", "patternMessage": "validation_farmer_id"},
       "widget-data-placeholder": "FR- followed by 10 digits"
      }
     ],
     "panel-id": "livestock_farmer_lookup_farmer_id",
     "panel-orientation": "vertical"
    },
    {
     "widgets": [
      {
       "widget": "text",
       "widget-id": "fayda_id",
       "widget-type": "input",
       "widget-label": "Fayda Alias Number (FAN or FIN)",
       "widget-readonly": false,
       "widget-required": false,
       "widget-data-path": "997676d3-7008-59f9-b23e-613ad79bbb08.fayda_id",
       "widget-data-validation": {"pattern": "^\\s*(?:[0-9]{12}|[0-9](?:\\s*[0-9]){15})?\\s*$", "patternMessage": "validation_fayda_id"},
       "widget-data-placeholder": "Optional: 16-digit FAN or 12-digit FIN"
      }
     ],
     "panel-id": "livestock_farmer_lookup_fayda_id",
     "panel-orientation": "vertical"
    }
   ],
   "panel-id": "livestock_farmer_lookup_fields",
   "panel-orientation": "horizontal"
  }
 ],
 "section-id": "livestock_farmer_lookup",
 "section-title": "Farmer lookup",
 "section-editable": true,
 "section-required-for-submit": true
}',FALSE,FALSE,FALSE,FALSE),
('997676d3-7008-59f9-b23e-613ad79bbb08','livestock_health_event_details_section_01','a40e4a02-1b82-5b31-89df-71624bd96545',FALSE,'ls_health_event_details','Health event details',FALSE,0,TRUE,10,'{
 "panels": [
  {
   "panels": [
    {
     "widgets": [
      {
       "widget": "dialog-table",
       "widget-id": "ls_health_event_details_table",
       "widget-type": "dialog-table",
       "widget-label": "Health event details",
       "widget-readonly": false,
       "widget-data-path": "a40e4a02-1b82-5b31-89df-71624bd96545.records",
       "widget-data-columns": [
        {
         "widget": "oan-animal-picker",
         "column-key": "ear_tag_id",
         "widget-type": "input",
         "widget-label": "Ear tag / secondary identifier",
         "widget-autofill": {
          "fields": {
           "age": "age",
           "species": "species"
          },
          "matchField": "ear_tag_id",
          "sourceWidgetId": "ls_animal_details_table",
          "sourceSectionId": "livestock_animal_details_section_01",
          "sourceRegisterId": "041a9f79-2142-548a-a15b-a4c76fc9f6f7",
          "subjectRegisterId": "997676d3-7008-59f9-b23e-613ad79bbb08"
         },
         "widget-readonly": false,
         "widget-required": false,
         "widget-data-placeholder": "e.g. ET0000000123",
         "widget-data-path": "ear_tag_id",
         "widget-placeholder": "ET followed by 10 digits, for example ET0000000123",
         "widget-data-options": {
          "actions": [
           {
            "action": "require",
            "condition": {
             "field": "ear_tag_id",
             "operator": "empty"
            }
           }
          ]
         },
         "widget-option-filter": [
          {
           "field": "health_status",
           "value": [
            "DECEASED"
           ],
           "operator": "notIn"
          }
         ]
        },
        {
         "widget": "select",
         "column-key": "species",
         "widget-type": "input",
         "widget-label": "Species",
         "widget-readonly": true,
         "widget-data-path": "species",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {
           "page_size": 500,
           "attribute_id": "LIVESTOCK_SPECIES"
          },
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_id"
         }
        },
        {
         "widget": "text",
         "column-key": "age",
         "widget-type": "input",
         "widget-label": "Age",
         "widget-readonly": true,
         "widget-data-path": "age"
        },
        {
         "widget": "select",
         "column-key": "event_type",
         "widget-type": "input",
         "widget-label": "Event type",
         "widget-readonly": false,
         "widget-required": false,
         "widget-data-path": "event_type",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {
           "page_size": 500,
           "attribute_id": "LIVESTOCK_HEALTH_EVENT_TYPE"
          },
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         },
         "widget-data-options": {
          "actions": [
           {
            "action": "require",
            "condition": {
             "field": "event_type",
             "operator": "empty"
            }
           }
          ]
         }
        },
        {
         "widget": "multi-select",
         "column-key": "disease_type",
         "widget-type": "input",
         "widget-label": "Disease",
         "widget-readonly": false,
         "widget-data-path": "disease_type",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {
           "page_size": 500,
           "attribute_id": "LIVESTOCK_DISEASE"
          },
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_id"
         },
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "value": "DISEASE",
             "operator": "equals"
            }
           },
           {
            "action": "require",
            "condition": {
             "field": "event_type",
             "value": "DISEASE",
             "operator": "equals"
            }
           }
          ]
         }
        },
        {
         "widget": "date",
         "column-key": "date_onset",
         "widget-type": "input",
         "widget-label": "Date of onset",
         "widget-readonly": false,
         "widget-data-path": "date_onset",
         "widget-data-format": {
          "calendar": "gregory",
          "dateFormat": "DD/MM/YYYY",
          "inputMethod": "picker",
          "dateConstraint": "any"
         },
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "value": "RECOVERY",
             "operator": "notEquals"
            }
           },
           {
            "action": "require",
            "condition": {
             "field": "event_type",
             "value": "RECOVERY",
             "operator": "notEquals"
            }
           }
          ],
          "minDate": "1900-01-01",
          "minDateMessage": "validation_date_onset_min",
          "maxDate": "today",
          "maxDateMessage": "validation_date_not_future"
         },
         "widget-data-placeholder": "DD/MM/YYYY"
        },
        {
         "widget": "oan-ethiopian-twin",
         "widget-type": "input",
         "widget-label": "ethiopian_date",
         "widget-readonly": true,
         "widget-required": false,
         "widget-gregorian-field": "date_onset",
         "widget-twin-save": false,
         "column-key": "date_onset_ec",
         "column-visible-in-table": false,
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "value": "RECOVERY",
             "operator": "notEquals"
            }
           }
          ]
         }
        },
        {
         "widget": "date",
         "column-key": "date_resolution",
         "widget-type": "input",
         "widget-label": "Date of resolution",
         "widget-readonly": false,
         "widget-data-path": "date_resolution",
         "widget-data-format": {
          "calendar": "gregory",
          "dateFormat": "DD/MM/YYYY",
          "inputMethod": "picker"
         },
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "value": "TREATMENT",
             "operator": "notEquals"
            }
           },
           {
            "action": "require",
            "condition": {
             "field": "event_type",
             "value": "RECOVERY",
             "operator": "equals"
            }
           }
          ],
          "minDate": "1900-01-01",
          "minDateField": "date_onset",
          "minDateMessage": "validation_date_resolution_after_onset",
          "maxDate": "today",
          "maxDateMessage": "validation_date_not_future"
         },
         "widget-data-placeholder": "DD/MM/YYYY"
        },
        {
         "widget": "oan-ethiopian-twin",
         "widget-type": "input",
         "widget-label": "ethiopian_date",
         "widget-readonly": true,
         "widget-required": false,
         "widget-gregorian-field": "date_resolution",
         "widget-twin-save": false,
         "column-key": "date_resolution_ec",
         "column-visible-in-table": false,
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "value": "TREATMENT",
             "operator": "notEquals"
            }
           }
          ]
         }
        },
        {
         "widget": "select",
         "column-key": "is_notifiable",
         "widget-type": "input",
         "widget-label": "Notifiable disease",
         "widget-readonly": false,
         "widget-data-path": "is_notifiable",
         "widget-data-source": {
          "type": "static",
          "options": [
           {
            "label": "Yes",
            "value": true
           },
           {
            "label": "No",
            "value": false
           }
          ]
         },
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "value": "DISEASE",
             "operator": "equals"
            }
           },
           {
            "action": "require",
            "condition": {
             "field": "event_type",
             "value": "DISEASE",
             "operator": "equals"
            }
           }
          ]
         }
        },
        {
         "widget": "text",
         "column-key": "treatment",
         "widget-type": "input",
         "widget-label": "Treatment administered",
         "widget-readonly": false,
         "widget-data-path": "treatment",
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "operator": "notEmpty"
            }
           }
          ]
         }
        },
        {
         "widget": "text",
         "column-key": "veterinarian_name",
         "widget-type": "input",
         "widget-label": "Veterinarian / officer",
         "widget-readonly": false,
         "widget-data-path": "veterinarian_name",
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "operator": "notEmpty"
            }
           }
          ]
         },
         "widget-data-validation": {
          "pattern": "^(?=.{1,100}$)(?=.*[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0370-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u048a-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0620-\\u064a\\u066e-\\u066f\\u0671-\\u06d3\\u06d5\\u06e5-\\u06e6\\u06ee-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710\\u0712-\\u072f\\u074d-\\u07a5\\u07b1\\u07ca-\\u07ea\\u07f4-\\u07f5\\u07fa\\u0800-\\u0815\\u081a\\u0824\\u0828\\u0840-\\u0858\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u08a0-\\u08c9\\u0904-\\u0939\\u093d\\u0950\\u0958-\\u0961\\u0971-\\u0980\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bd\\u09ce\\u09dc-\\u09dd\\u09df-\\u09e1\\u09f0-\\u09f1\\u09fc\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a59-\\u0a5c\\u0a5e\\u0a72-\\u0a74\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abd\\u0ad0\\u0ae0-\\u0ae1\\u0af9\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3d\\u0b5c-\\u0b5d\\u0b5f-\\u0b61\\u0b71\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bd0\\u0c05-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3d\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c61\\u0c80\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbd\\u0cdd-\\u0cde\\u0ce0-\\u0ce1\\u0cf1-\\u0cf2\\u0d04-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d3a\\u0d3d\\u0d4e\\u0d54-\\u0d56\\u0d5f-\\u0d61\\u0d7a-\\u0d7f\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0e01-\\u0e30\\u0e32-\\u0e33\\u0e40-\\u0e46\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0eb0\\u0eb2-\\u0eb3\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0edc-\\u0edf\\u0f00\\u0f40-\\u0f47\\u0f49-\\u0f6c\\u0f88-\\u0f8c\\u1000-\\u102a\\u103f\\u1050-\\u1055\\u105a-\\u105d\\u1061\\u1065-\\u1066\\u106e-\\u1070\\u1075-\\u1081\\u108e\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1711\\u171f-\\u1731\\u1740-\\u1751\\u1760-\\u176c\\u176e-\\u1770\\u1780-\\u17b3\\u17d7\\u17dc\\u1820-\\u1878\\u1880-\\u1884\\u1887-\\u18a8\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a16\\u1a20-\\u1a54\\u1aa7\\u1b05-\\u1b33\\u1b45-\\u1b4c\\u1b83-\\u1ba0\\u1bae-\\u1baf\\u1bba-\\u1be5\\u1c00-\\u1c23\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1ce9-\\u1cec\\u1cee-\\u1cf3\\u1cf5-\\u1cf6\\u1cfa\\u1d00-\\u1dbf\\u1e00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cee\\u2cf2-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d80-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2e2f\\u3005-\\u3006\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua66e\\ua67f-\\ua69d\\ua6a0-\\ua6e5\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua801\\ua803-\\ua805\\ua807-\\ua80a\\ua80c-\\ua822\\ua840-\\ua873\\ua882-\\ua8b3\\ua8f2-\\ua8f7\\ua8fb\\ua8fd-\\ua8fe\\ua90a-\\ua925\\ua930-\\ua946\\ua960-\\ua97c\\ua984-\\ua9b2\\ua9cf\\ua9e0-\\ua9e4\\ua9e6-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa28\\uaa40-\\uaa42\\uaa44-\\uaa4b\\uaa60-\\uaa76\\uaa7a\\uaa7e-\\uaaaf\\uaab1\\uaab5-\\uaab6\\uaab9-\\uaabd\\uaac0\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaea\\uaaf2-\\uaaf4\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabe2\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d\\ufb1f-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc])[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0300-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u0483-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u0591-\\u05bd\\u05bf\\u05c1-\\u05c2\\u05c4-\\u05c5\\u05c7\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0610-\\u061a\\u0620-\\u065f\\u066e-\\u06d3\\u06d5-\\u06dc\\u06df-\\u06e8\\u06ea-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710-\\u074a\\u074d-\\u07b1\\u07ca-\\u07f5\\u07fa\\u07fd\\u0800-\\u082d\\u0840-\\u085b\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u0898-\\u08e1\\u08e3-\\u0963\\u0971-\\u0983\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bc-\\u09c4\\u09c7-\\u09c8\\u09cb-\\u09ce\\u09d7\\u09dc-\\u09dd\\u09df-\\u09e3\\u09f0-\\u09f1\\u09fc\\u09fe\\u0a01-\\u0a03\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a3c\\u0a3e-\\u0a42\\u0a47-\\u0a48\\u0a4b-\\u0a4d\\u0a51\\u0a59-\\u0a5c\\u0a5e\\u0a70-\\u0a75\\u0a81-\\u0a83\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abc-\\u0ac5\\u0ac7-\\u0ac9\\u0acb-\\u0acd\\u0ad0\\u0ae0-\\u0ae3\\u0af9-\\u0aff\\u0b01-\\u0b03\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3c-\\u0b44\\u0b47-\\u0b48\\u0b4b-\\u0b4d\\u0b55-\\u0b57\\u0b5c-\\u0b5d\\u0b5f-\\u0b63\\u0b71\\u0b82-\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bbe-\\u0bc2\\u0bc6-\\u0bc8\\u0bca-\\u0bcd\\u0bd0\\u0bd7\\u0c00-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3c-\\u0c44\\u0c46-\\u0c48\\u0c4a-\\u0c4d\\u0c55-\\u0c56\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c63\\u0c80-\\u0c83\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbc-\\u0cc4\\u0cc6-\\u0cc8\\u0cca-\\u0ccd\\u0cd5-\\u0cd6\\u0cdd-\\u0cde\\u0ce0-\\u0ce3\\u0cf1-\\u0cf3\\u0d00-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d44\\u0d46-\\u0d48\\u0d4a-\\u0d4e\\u0d54-\\u0d57\\u0d5f-\\u0d63\\u0d7a-\\u0d7f\\u0d81-\\u0d83\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0dca\\u0dcf-\\u0dd4\\u0dd6\\u0dd8-\\u0ddf\\u0df2-\\u0df3\\u0e01-\\u0e3a\\u0e40-\\u0e4e\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0ec8-\\u0ece\\u0edc-\\u0edf\\u0f00\\u0f18-\\u0f19\\u0f35\\u0f37\\u0f39\\u0f3e-\\u0f47\\u0f49-\\u0f6c\\u0f71-\\u0f84\\u0f86-\\u0f97\\u0f99-\\u0fbc\\u0fc6\\u1000-\\u103f\\u1050-\\u108f\\u109a-\\u109d\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u135d-\\u135f\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1715\\u171f-\\u1734\\u1740-\\u1753\\u1760-\\u176c\\u176e-\\u1770\\u1772-\\u1773\\u1780-\\u17d3\\u17d7\\u17dc-\\u17dd\\u180b-\\u180d\\u180f\\u1820-\\u1878\\u1880-\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1920-\\u192b\\u1930-\\u193b\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a1b\\u1a20-\\u1a5e\\u1a60-\\u1a7c\\u1a7f\\u1aa7\\u1ab0-\\u1ace\\u1b00-\\u1b4c\\u1b6b-\\u1b73\\u1b80-\\u1baf\\u1bba-\\u1bf3\\u1c00-\\u1c37\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1cd0-\\u1cd2\\u1cd4-\\u1cfa\\u1d00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u20d0-\\u20f0\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d7f-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2de0-\\u2dff\\u2e2f\\u3005-\\u3006\\u302a-\\u302f\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u3099-\\u309a\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua672\\ua674-\\ua67d\\ua67f-\\ua6e5\\ua6f0-\\ua6f1\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua827\\ua82c\\ua840-\\ua873\\ua880-\\ua8c5\\ua8e0-\\ua8f7\\ua8fb\\ua8fd-\\ua8ff\\ua90a-\\ua92d\\ua930-\\ua953\\ua960-\\ua97c\\ua980-\\ua9c0\\ua9cf\\ua9e0-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa36\\uaa40-\\uaa4d\\uaa60-\\uaa76\\uaa7a-\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaef\\uaaf2-\\uaaf6\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabea\\uabec-\\uabed\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe00-\\ufe0f\\ufe20-\\ufe2f\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc ''\\u2019\\-]+$",
          "patternMessage": "validation_veterinarian_name"
         }
        },
        {
         "widget": "select",
         "column-key": "location",
         "widget-type": "input",
         "widget-label": "Location",
         "widget-readonly": false,
         "widget-data-path": "location",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {
           "page_size": 500,
           "attribute_id": "LIVESTOCK_EVENT_LOCATION"
          },
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         },
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "operator": "notEmpty"
            }
           }
          ]
         }
        },
        {
         "widget": "text",
         "column-key": "location_details",
         "widget-type": "input",
         "widget-label": "Location details",
         "widget-readonly": false,
         "widget-data-path": "location_details",
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "operator": "notEmpty"
            }
           }
          ]
         }
        },
        {
         "widget": "text",
         "column-key": "notes",
         "widget-type": "input",
         "widget-label": "Notes",
         "widget-readonly": false,
         "widget-data-path": "notes",
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "operator": "notEmpty"
            }
           }
          ]
         }
        }
       ],
       "widget-data-operations": {
        "add": true,
        "edit": true,
        "remove": true
       },
       "widget-data-dialog-title-add": "Add health event details",
       "widget-data-dialog-title-edit": "Edit health event details"
      }
     ],
     "panel-id": "vertical_panel_ls_health_event_details_1",
     "panel-orientation": "vertical"
    }
   ],
   "panel-id": "horizontal_panel_ls_health_event_details",
   "panel-orientation": "horizontal"
  }
 ],
 "section-id": "livestock_health_event_details_section_01",
 "section-title": "Health event details",
 "section-editable": true,
 "section-required-for-submit": false
}',FALSE,FALSE,FALSE,FALSE),
('997676d3-7008-59f9-b23e-613ad79bbb08','livestock_intake_identity_section_01','997676d3-7008-59f9-b23e-613ad79bbb08',FALSE,'ls_intake_identity','Farmer identity',FALSE,0,FALSE,10,'{
 "panels": [
  {
   "panels": [
    {
     "widgets": [
      {
       "widget": "text",
       "widget-id": "farmer_id",
       "widget-type": "input",
       "widget-label": "Farmer ID",
       "widget-readonly": false,
       "widget-required": true,
       "widget-data-path": "997676d3-7008-59f9-b23e-613ad79bbb08.farmer_id",
       "widget-data-validation": {"pattern": "^\\s*FR-[0-9]{10}\\s*$", "patternMessage": "validation_farmer_id"},
       "widget-data-placeholder": "FR- followed by 10 digits"
      },
      {
       "widget": "display",
       "widget-id": "fayda_fin",
       "widget-type": "display",
       "widget-label": "Fayda FIN",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "997676d3-7008-59f9-b23e-613ad79bbb08.fayda_fin"
      },
      {
       "widget": "text",
       "widget-id": "fayda_fan_id",
       "widget-type": "input",
       "widget-label": "Fayda FAN ID",
       "widget-readonly": false,
       "widget-required": false,
       "widget-data-path": "997676d3-7008-59f9-b23e-613ad79bbb08.fayda_fan_id",
       "widget-data-validation": {"pattern": "^\\s*[0-9](?:\\s*[0-9]){15}\\s*$", "patternMessage": "validation_fayda_fan_id"},
       "widget-data-placeholder": "Or enter the 16-digit FAN"
      }
     ],
     "panel-id": "vertical_panel_ls_intake_identity_ids",
     "panel-orientation": "vertical"
    }
   ],
   "panel-id": "horizontal_panel_ls_intake_identity",
   "panel-orientation": "horizontal"
  }
 ],
 "section-id": "livestock_intake_identity_section_01",
 "section-title": "Farmer identity",
 "section-editable": true,
 "section-required-for-submit": true
}',FALSE,FALSE,FALSE,FALSE),
('997676d3-7008-59f9-b23e-613ad79bbb08','livestock_livestock_location_section_03','997676d3-7008-59f9-b23e-613ad79bbb08',FALSE,'ls_livestock_location','Location',FALSE,0,FALSE,10,'{
 "panels": [
  {
   "panels": [
    {
     "widgets": [
      {
       "widget": "geo-hierarchy",
       "widget-id": "livestock_geo_hierarchy",
       "widget-type": "input",
       "widget-label": "Administrative hierarchy",
       "widget-readonly": false,
       "widget-required": true,
       "widget-data-path": {
        "value": "997676d3-7008-59f9-b23e-613ad79bbb08.geo_lowest_level_value_id",
        "hierarchy": "997676d3-7008-59f9-b23e-613ad79bbb08.geo_code_hierarchy_json"
       },
       "widget-geo-layout": {"columnSpan": 1},
       "widget-data-source": {
        "type": "api",
        "method": "POST",
        "service": "master-data",
        "levelsEndpoint": "get-all-g2p-geo-levels",
        "valuesEndpoint": "geo-level-values"
       }
      }
     ],
     "panel-id": "vertical_panel_ls_livestock_location_1",
     "panel-orientation": "vertical"
    }
   ],
   "panel-id": "horizontal_panel_ls_livestock_location",
   "panel-orientation": "horizontal"
  },
  {
   "widgets": [
    {
     "widget": "oan-geo-point",
     "widget-id": "livestock_geo_point",
     "widget-type": "input",
     "widget-label": "Holding location",
     "widget-readonly": false,
     "widget-required": false,
     "widget-data-path": {
      "latitude": "997676d3-7008-59f9-b23e-613ad79bbb08.latitude",
      "location": "997676d3-7008-59f9-b23e-613ad79bbb08.geo_lowest_level_value_id",
      "hierarchy": "997676d3-7008-59f9-b23e-613ad79bbb08.geo_code_hierarchy_json",
      "longitude": "997676d3-7008-59f9-b23e-613ad79bbb08.longitude"
     },
     "widget-data-format": {
      "bounds": [[3.3, 32.9], [15.0, 48.1]],
      "height": 420,
      "minZoom": 5,
      "boundaries": {
       "url": "/api/master-data/geo-boundary?level=woreda",
       "geoSource": {
        "method": "POST",
        "service": "master-data",
        "levelsEndpoint": "get-all-g2p-geo-levels",
        "valuesEndpoint": "geo-level-values"
       }
      }
     }
    }
   ],
   "panel-id": "location_widgets",
   "panel-orientation": "vertical"
  }
 ],
 "section-title": "Location",
 "section-required-for-submit": false
}',FALSE,FALSE,FALSE,FALSE),
('997676d3-7008-59f9-b23e-613ad79bbb08','livestock_livestock_record_section_01','997676d3-7008-59f9-b23e-613ad79bbb08',FALSE,'ls_livestock_record','Livestock record',FALSE,0,FALSE,10,'{
 "panels": [
  {
   "panels": [
    {
     "widgets": [
      {
       "widget": "profile",
       "widget-id": "farmer_profile",
       "widget-type": "profile",
       "widget-label": "Farmer",
       "widget-id-path": "997676d3-7008-59f9-b23e-613ad79bbb08.farmer_id",
       "widget-readonly": true,
       "widget-name-path": "997676d3-7008-59f9-b23e-613ad79bbb08.farmer_name",
       "widget-image-path": "997676d3-7008-59f9-b23e-613ad79bbb08.record_image_document_id",
       "widget-data-format": {"imageSize": 96, "showIdLabel": true}
      },
      {
       "widget": "display",
       "widget-id": "fayda_fin",
       "widget-type": "display",
       "widget-label": "Fayda FIN",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "997676d3-7008-59f9-b23e-613ad79bbb08.fayda_fin"
      }
     ],
     "panel-id": "vertical_panel_ls_livestock_record_profile",
     "panel-orientation": "vertical"
    },
    {
     "widgets": [
      {
       "widget": "text",
       "widget-id": "farmer_id",
       "widget-type": "input",
       "widget-label": "Farmer ID",
       "widget-readonly": false,
       "widget-required": true,
       "widget-data-path": "997676d3-7008-59f9-b23e-613ad79bbb08.farmer_id",
       "widget-data-validation": {"pattern": "^\\s*FR-[0-9]{10}\\s*$", "patternMessage": "validation_farmer_id"},
       "widget-data-placeholder": "FR- followed by 10 digits"
      },
      {
       "widget": "text",
       "widget-id": "fayda_fan_id",
       "widget-type": "input",
       "widget-label": "Fayda FAN ID",
       "widget-readonly": false,
       "widget-required": false,
       "widget-data-path": "997676d3-7008-59f9-b23e-613ad79bbb08.fayda_fan_id",
       "widget-data-validation": {"pattern": "^\\s*[0-9](?:\\s*[0-9]){15}\\s*$", "patternMessage": "validation_fayda_fan_id"},
       "widget-data-placeholder": "Or enter the 16-digit FAN"
      },
      {
       "widget": "display",
       "widget-id": "farmer_name",
       "widget-type": "display",
       "widget-label": "Farmer name (from the Farmer Registry)",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "997676d3-7008-59f9-b23e-613ad79bbb08.farmer_name",
       "widget-data-validation": {
        "pattern": "^(?=.{1,100}$)(?=.*[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0370-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u048a-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0620-\\u064a\\u066e-\\u066f\\u0671-\\u06d3\\u06d5\\u06e5-\\u06e6\\u06ee-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710\\u0712-\\u072f\\u074d-\\u07a5\\u07b1\\u07ca-\\u07ea\\u07f4-\\u07f5\\u07fa\\u0800-\\u0815\\u081a\\u0824\\u0828\\u0840-\\u0858\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u08a0-\\u08c9\\u0904-\\u0939\\u093d\\u0950\\u0958-\\u0961\\u0971-\\u0980\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bd\\u09ce\\u09dc-\\u09dd\\u09df-\\u09e1\\u09f0-\\u09f1\\u09fc\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a59-\\u0a5c\\u0a5e\\u0a72-\\u0a74\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abd\\u0ad0\\u0ae0-\\u0ae1\\u0af9\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3d\\u0b5c-\\u0b5d\\u0b5f-\\u0b61\\u0b71\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bd0\\u0c05-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3d\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c61\\u0c80\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbd\\u0cdd-\\u0cde\\u0ce0-\\u0ce1\\u0cf1-\\u0cf2\\u0d04-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d3a\\u0d3d\\u0d4e\\u0d54-\\u0d56\\u0d5f-\\u0d61\\u0d7a-\\u0d7f\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0e01-\\u0e30\\u0e32-\\u0e33\\u0e40-\\u0e46\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0eb0\\u0eb2-\\u0eb3\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0edc-\\u0edf\\u0f00\\u0f40-\\u0f47\\u0f49-\\u0f6c\\u0f88-\\u0f8c\\u1000-\\u102a\\u103f\\u1050-\\u1055\\u105a-\\u105d\\u1061\\u1065-\\u1066\\u106e-\\u1070\\u1075-\\u1081\\u108e\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1711\\u171f-\\u1731\\u1740-\\u1751\\u1760-\\u176c\\u176e-\\u1770\\u1780-\\u17b3\\u17d7\\u17dc\\u1820-\\u1878\\u1880-\\u1884\\u1887-\\u18a8\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a16\\u1a20-\\u1a54\\u1aa7\\u1b05-\\u1b33\\u1b45-\\u1b4c\\u1b83-\\u1ba0\\u1bae-\\u1baf\\u1bba-\\u1be5\\u1c00-\\u1c23\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1ce9-\\u1cec\\u1cee-\\u1cf3\\u1cf5-\\u1cf6\\u1cfa\\u1d00-\\u1dbf\\u1e00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cee\\u2cf2-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d80-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2e2f\\u3005-\\u3006\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua66e\\ua67f-\\ua69d\\ua6a0-\\ua6e5\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua801\\ua803-\\ua805\\ua807-\\ua80a\\ua80c-\\ua822\\ua840-\\ua873\\ua882-\\ua8b3\\ua8f2-\\ua8f7\\ua8fb\\ua8fd-\\ua8fe\\ua90a-\\ua925\\ua930-\\ua946\\ua960-\\ua97c\\ua984-\\ua9b2\\ua9cf\\ua9e0-\\ua9e4\\ua9e6-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa28\\uaa40-\\uaa42\\uaa44-\\uaa4b\\uaa60-\\uaa76\\uaa7a\\uaa7e-\\uaaaf\\uaab1\\uaab5-\\uaab6\\uaab9-\\uaabd\\uaac0\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaea\\uaaf2-\\uaaf4\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabe2\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d\\ufb1f-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc])[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0300-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u0483-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u0591-\\u05bd\\u05bf\\u05c1-\\u05c2\\u05c4-\\u05c5\\u05c7\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0610-\\u061a\\u0620-\\u065f\\u066e-\\u06d3\\u06d5-\\u06dc\\u06df-\\u06e8\\u06ea-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710-\\u074a\\u074d-\\u07b1\\u07ca-\\u07f5\\u07fa\\u07fd\\u0800-\\u082d\\u0840-\\u085b\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u0898-\\u08e1\\u08e3-\\u0963\\u0971-\\u0983\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bc-\\u09c4\\u09c7-\\u09c8\\u09cb-\\u09ce\\u09d7\\u09dc-\\u09dd\\u09df-\\u09e3\\u09f0-\\u09f1\\u09fc\\u09fe\\u0a01-\\u0a03\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a3c\\u0a3e-\\u0a42\\u0a47-\\u0a48\\u0a4b-\\u0a4d\\u0a51\\u0a59-\\u0a5c\\u0a5e\\u0a70-\\u0a75\\u0a81-\\u0a83\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abc-\\u0ac5\\u0ac7-\\u0ac9\\u0acb-\\u0acd\\u0ad0\\u0ae0-\\u0ae3\\u0af9-\\u0aff\\u0b01-\\u0b03\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3c-\\u0b44\\u0b47-\\u0b48\\u0b4b-\\u0b4d\\u0b55-\\u0b57\\u0b5c-\\u0b5d\\u0b5f-\\u0b63\\u0b71\\u0b82-\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bbe-\\u0bc2\\u0bc6-\\u0bc8\\u0bca-\\u0bcd\\u0bd0\\u0bd7\\u0c00-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3c-\\u0c44\\u0c46-\\u0c48\\u0c4a-\\u0c4d\\u0c55-\\u0c56\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c63\\u0c80-\\u0c83\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbc-\\u0cc4\\u0cc6-\\u0cc8\\u0cca-\\u0ccd\\u0cd5-\\u0cd6\\u0cdd-\\u0cde\\u0ce0-\\u0ce3\\u0cf1-\\u0cf3\\u0d00-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d44\\u0d46-\\u0d48\\u0d4a-\\u0d4e\\u0d54-\\u0d57\\u0d5f-\\u0d63\\u0d7a-\\u0d7f\\u0d81-\\u0d83\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0dca\\u0dcf-\\u0dd4\\u0dd6\\u0dd8-\\u0ddf\\u0df2-\\u0df3\\u0e01-\\u0e3a\\u0e40-\\u0e4e\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0ec8-\\u0ece\\u0edc-\\u0edf\\u0f00\\u0f18-\\u0f19\\u0f35\\u0f37\\u0f39\\u0f3e-\\u0f47\\u0f49-\\u0f6c\\u0f71-\\u0f84\\u0f86-\\u0f97\\u0f99-\\u0fbc\\u0fc6\\u1000-\\u103f\\u1050-\\u108f\\u109a-\\u109d\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u135d-\\u135f\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1715\\u171f-\\u1734\\u1740-\\u1753\\u1760-\\u176c\\u176e-\\u1770\\u1772-\\u1773\\u1780-\\u17d3\\u17d7\\u17dc-\\u17dd\\u180b-\\u180d\\u180f\\u1820-\\u1878\\u1880-\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1920-\\u192b\\u1930-\\u193b\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a1b\\u1a20-\\u1a5e\\u1a60-\\u1a7c\\u1a7f\\u1aa7\\u1ab0-\\u1ace\\u1b00-\\u1b4c\\u1b6b-\\u1b73\\u1b80-\\u1baf\\u1bba-\\u1bf3\\u1c00-\\u1c37\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1cd0-\\u1cd2\\u1cd4-\\u1cfa\\u1d00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u20d0-\\u20f0\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d7f-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2de0-\\u2dff\\u2e2f\\u3005-\\u3006\\u302a-\\u302f\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u3099-\\u309a\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua672\\ua674-\\ua67d\\ua67f-\\ua6e5\\ua6f0-\\ua6f1\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua827\\ua82c\\ua840-\\ua873\\ua880-\\ua8c5\\ua8e0-\\ua8f7\\ua8fb\\ua8fd-\\ua8ff\\ua90a-\\ua92d\\ua930-\\ua953\\ua960-\\ua97c\\ua980-\\ua9c0\\ua9cf\\ua9e0-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa36\\uaa40-\\uaa4d\\uaa60-\\uaa76\\uaa7a-\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaef\\uaaf2-\\uaaf6\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabea\\uabec-\\uabed\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe00-\\ufe0f\\ufe20-\\ufe2f\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc ''\\u2019\\-]+$",
        "patternMessage": "validation_farmer_name"
       }
      }
     ],
     "panel-id": "vertical_panel_ls_livestock_record_1",
     "panel-orientation": "vertical"
    }
   ],
   "panel-id": "horizontal_panel_ls_livestock_record",
   "panel-orientation": "horizontal"
  }
 ],
 "section-id": "livestock_livestock_record_section_01",
 "section-title": "Farmer and holding",
 "section-editable": true,
 "section-required-for-submit": true
}',FALSE,FALSE,FALSE,FALSE),
('997676d3-7008-59f9-b23e-613ad79bbb08','livestock_retagging_details_section_01','b853f1db-6dd6-5b16-a0d8-25a8524142e6',FALSE,'ls_retagging_details','Ear tag replacement',FALSE,0,TRUE,10,'{
 "panels": [
  {
   "panels": [
    {
     "widgets": [
      {
       "widget": "dialog-table",
       "widget-id": "ls_retagging_details_table",
       "widget-type": "dialog-table",
       "widget-label": "Ear tag replacement",
       "widget-readonly": false,
       "widget-data-path": "b853f1db-6dd6-5b16-a0d8-25a8524142e6.records",
       "widget-data-columns": [
        {
         "widget": "text",
         "column-key": "ear_tag_id",
         "widget-type": "input",
         "widget-label": "Old ear tag",
         "widget-readonly": false,
         "widget-required": true,
         "widget-data-placeholder": "e.g. ET0000000123",
         "widget-data-path": "ear_tag_id",
         "widget-placeholder": "ET followed by 10 digits, for example ET0000000123"
        },
        {
         "widget": "select",
         "column-key": "species",
         "widget-type": "input",
         "widget-label": "Species",
         "widget-readonly": true,
         "widget-data-path": "species",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {
           "page_size": 500,
           "attribute_id": "LIVESTOCK_SPECIES"
          },
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_id"
         }
        },
        {
         "widget": "text",
         "column-key": "new_ear_tag_id",
         "widget-type": "input",
         "widget-label": "New ear tag",
         "widget-readonly": false,
         "widget-required": true,
         "widget-data-placeholder": "e.g. ET0000000123",
         "widget-data-path": "new_ear_tag_id",
         "widget-placeholder": "ET followed by 10 digits, for example ET0000000123"
        },
        {
         "widget": "select",
         "column-key": "reason",
         "widget-type": "input",
         "widget-label": "Reason for replacement",
         "widget-readonly": false,
         "widget-required": true,
         "widget-data-path": "reason",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {
           "page_size": 500,
           "attribute_id": "LIVESTOCK_RETAG_REASON"
          },
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "date",
         "column-key": "retag_date",
         "widget-type": "input",
         "widget-label": "Date of retagging",
         "widget-readonly": false,
         "widget-required": true,
         "widget-data-path": "retag_date",
         "widget-data-format": {
          "calendar": "gregory",
          "dateFormat": "DD/MM/YYYY",
          "inputMethod": "picker",
          "dateConstraint": "any"
         },
         "widget-data-options": {
          "minDate": "1900-01-01",
          "minDateMessage": "validation_retag_date_min",
          "maxDate": "today",
          "maxDateMessage": "validation_date_not_future"
         },
         "widget-data-placeholder": "DD/MM/YYYY"
        },
        {
         "widget": "oan-ethiopian-twin",
         "widget-type": "input",
         "widget-label": "ethiopian_date",
         "widget-readonly": true,
         "widget-required": false,
         "widget-gregorian-field": "retag_date",
         "widget-twin-save": false,
         "column-key": "retag_date_ec",
         "column-visible-in-table": false
        },
        {
         "widget": "text",
         "column-key": "approving_officer",
         "widget-type": "input",
         "widget-label": "Approving officer",
         "widget-readonly": false,
         "widget-required": true,
         "widget-data-path": "approving_officer"
        },
        {
         "widget": "text",
         "column-key": "justification",
         "widget-type": "input",
         "widget-label": "Justification notes",
         "widget-readonly": false,
         "widget-required": true,
         "widget-data-path": "justification"
        },
        {
         "widget": "date",
         "column-key": "applied_on",
         "widget-type": "input",
         "widget-label": "Applied on",
         "widget-readonly": true,
         "widget-data-path": "applied_on",
         "widget-data-format": {
          "dateFormat": "DD/MM/YYYY",
          "inputMethod": "picker"
         },
         "widget-data-options": {
          "minDate": "1900-01-01",
          "minDateMessage": "validation_applied_on_min"
         }
        }
       ],
       "widget-data-operations": {
        "add": true,
        "edit": false,
        "remove": false
       },
       "widget-data-dialog-title-add": "Add ear tag replacement",
       "widget-data-dialog-title-edit": "Ear tag replacement"
      }
     ],
     "panel-id": "vertical_panel_ls_retagging_details_1",
     "panel-orientation": "vertical"
    }
   ],
   "panel-id": "horizontal_panel_ls_retagging_details",
   "panel-orientation": "horizontal"
  }
 ],
 "section-id": "livestock_retagging_details_section_01",
 "section-title": "Ear tag replacement",
 "section-editable": true,
 "section-required-for-submit": false
}',FALSE,FALSE,FALSE,FALSE),
('997676d3-7008-59f9-b23e-613ad79bbb08','livestock_survey_personnel_section_02','997676d3-7008-59f9-b23e-613ad79bbb08',FALSE,'ls_survey_personnel','Survey personnel',FALSE,0,FALSE,10,'{
 "panels": [
  {
   "panels": [
    {
     "widgets": [
      {
       "widget": "text",
       "widget-id": "surveyor_name",
       "widget-type": "input",
       "widget-label": "DA name",
       "widget-readonly": false,
       "widget-required": true,
       "widget-data-path": "997676d3-7008-59f9-b23e-613ad79bbb08.surveyor_name",
       "widget-data-validation": {
        "pattern": "^(?=.{1,100}$)(?=.*[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0370-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u048a-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0620-\\u064a\\u066e-\\u066f\\u0671-\\u06d3\\u06d5\\u06e5-\\u06e6\\u06ee-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710\\u0712-\\u072f\\u074d-\\u07a5\\u07b1\\u07ca-\\u07ea\\u07f4-\\u07f5\\u07fa\\u0800-\\u0815\\u081a\\u0824\\u0828\\u0840-\\u0858\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u08a0-\\u08c9\\u0904-\\u0939\\u093d\\u0950\\u0958-\\u0961\\u0971-\\u0980\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bd\\u09ce\\u09dc-\\u09dd\\u09df-\\u09e1\\u09f0-\\u09f1\\u09fc\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a59-\\u0a5c\\u0a5e\\u0a72-\\u0a74\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abd\\u0ad0\\u0ae0-\\u0ae1\\u0af9\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3d\\u0b5c-\\u0b5d\\u0b5f-\\u0b61\\u0b71\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bd0\\u0c05-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3d\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c61\\u0c80\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbd\\u0cdd-\\u0cde\\u0ce0-\\u0ce1\\u0cf1-\\u0cf2\\u0d04-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d3a\\u0d3d\\u0d4e\\u0d54-\\u0d56\\u0d5f-\\u0d61\\u0d7a-\\u0d7f\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0e01-\\u0e30\\u0e32-\\u0e33\\u0e40-\\u0e46\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0eb0\\u0eb2-\\u0eb3\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0edc-\\u0edf\\u0f00\\u0f40-\\u0f47\\u0f49-\\u0f6c\\u0f88-\\u0f8c\\u1000-\\u102a\\u103f\\u1050-\\u1055\\u105a-\\u105d\\u1061\\u1065-\\u1066\\u106e-\\u1070\\u1075-\\u1081\\u108e\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1711\\u171f-\\u1731\\u1740-\\u1751\\u1760-\\u176c\\u176e-\\u1770\\u1780-\\u17b3\\u17d7\\u17dc\\u1820-\\u1878\\u1880-\\u1884\\u1887-\\u18a8\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a16\\u1a20-\\u1a54\\u1aa7\\u1b05-\\u1b33\\u1b45-\\u1b4c\\u1b83-\\u1ba0\\u1bae-\\u1baf\\u1bba-\\u1be5\\u1c00-\\u1c23\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1ce9-\\u1cec\\u1cee-\\u1cf3\\u1cf5-\\u1cf6\\u1cfa\\u1d00-\\u1dbf\\u1e00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cee\\u2cf2-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d80-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2e2f\\u3005-\\u3006\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua66e\\ua67f-\\ua69d\\ua6a0-\\ua6e5\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua801\\ua803-\\ua805\\ua807-\\ua80a\\ua80c-\\ua822\\ua840-\\ua873\\ua882-\\ua8b3\\ua8f2-\\ua8f7\\ua8fb\\ua8fd-\\ua8fe\\ua90a-\\ua925\\ua930-\\ua946\\ua960-\\ua97c\\ua984-\\ua9b2\\ua9cf\\ua9e0-\\ua9e4\\ua9e6-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa28\\uaa40-\\uaa42\\uaa44-\\uaa4b\\uaa60-\\uaa76\\uaa7a\\uaa7e-\\uaaaf\\uaab1\\uaab5-\\uaab6\\uaab9-\\uaabd\\uaac0\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaea\\uaaf2-\\uaaf4\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabe2\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d\\ufb1f-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc])[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0300-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u0483-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u0591-\\u05bd\\u05bf\\u05c1-\\u05c2\\u05c4-\\u05c5\\u05c7\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0610-\\u061a\\u0620-\\u065f\\u066e-\\u06d3\\u06d5-\\u06dc\\u06df-\\u06e8\\u06ea-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710-\\u074a\\u074d-\\u07b1\\u07ca-\\u07f5\\u07fa\\u07fd\\u0800-\\u082d\\u0840-\\u085b\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u0898-\\u08e1\\u08e3-\\u0963\\u0971-\\u0983\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bc-\\u09c4\\u09c7-\\u09c8\\u09cb-\\u09ce\\u09d7\\u09dc-\\u09dd\\u09df-\\u09e3\\u09f0-\\u09f1\\u09fc\\u09fe\\u0a01-\\u0a03\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a3c\\u0a3e-\\u0a42\\u0a47-\\u0a48\\u0a4b-\\u0a4d\\u0a51\\u0a59-\\u0a5c\\u0a5e\\u0a70-\\u0a75\\u0a81-\\u0a83\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abc-\\u0ac5\\u0ac7-\\u0ac9\\u0acb-\\u0acd\\u0ad0\\u0ae0-\\u0ae3\\u0af9-\\u0aff\\u0b01-\\u0b03\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3c-\\u0b44\\u0b47-\\u0b48\\u0b4b-\\u0b4d\\u0b55-\\u0b57\\u0b5c-\\u0b5d\\u0b5f-\\u0b63\\u0b71\\u0b82-\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bbe-\\u0bc2\\u0bc6-\\u0bc8\\u0bca-\\u0bcd\\u0bd0\\u0bd7\\u0c00-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3c-\\u0c44\\u0c46-\\u0c48\\u0c4a-\\u0c4d\\u0c55-\\u0c56\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c63\\u0c80-\\u0c83\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbc-\\u0cc4\\u0cc6-\\u0cc8\\u0cca-\\u0ccd\\u0cd5-\\u0cd6\\u0cdd-\\u0cde\\u0ce0-\\u0ce3\\u0cf1-\\u0cf3\\u0d00-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d44\\u0d46-\\u0d48\\u0d4a-\\u0d4e\\u0d54-\\u0d57\\u0d5f-\\u0d63\\u0d7a-\\u0d7f\\u0d81-\\u0d83\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0dca\\u0dcf-\\u0dd4\\u0dd6\\u0dd8-\\u0ddf\\u0df2-\\u0df3\\u0e01-\\u0e3a\\u0e40-\\u0e4e\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0ec8-\\u0ece\\u0edc-\\u0edf\\u0f00\\u0f18-\\u0f19\\u0f35\\u0f37\\u0f39\\u0f3e-\\u0f47\\u0f49-\\u0f6c\\u0f71-\\u0f84\\u0f86-\\u0f97\\u0f99-\\u0fbc\\u0fc6\\u1000-\\u103f\\u1050-\\u108f\\u109a-\\u109d\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u135d-\\u135f\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1715\\u171f-\\u1734\\u1740-\\u1753\\u1760-\\u176c\\u176e-\\u1770\\u1772-\\u1773\\u1780-\\u17d3\\u17d7\\u17dc-\\u17dd\\u180b-\\u180d\\u180f\\u1820-\\u1878\\u1880-\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1920-\\u192b\\u1930-\\u193b\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a1b\\u1a20-\\u1a5e\\u1a60-\\u1a7c\\u1a7f\\u1aa7\\u1ab0-\\u1ace\\u1b00-\\u1b4c\\u1b6b-\\u1b73\\u1b80-\\u1baf\\u1bba-\\u1bf3\\u1c00-\\u1c37\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1cd0-\\u1cd2\\u1cd4-\\u1cfa\\u1d00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u20d0-\\u20f0\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d7f-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2de0-\\u2dff\\u2e2f\\u3005-\\u3006\\u302a-\\u302f\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u3099-\\u309a\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua672\\ua674-\\ua67d\\ua67f-\\ua6e5\\ua6f0-\\ua6f1\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua827\\ua82c\\ua840-\\ua873\\ua880-\\ua8c5\\ua8e0-\\ua8f7\\ua8fb\\ua8fd-\\ua8ff\\ua90a-\\ua92d\\ua930-\\ua953\\ua960-\\ua97c\\ua980-\\ua9c0\\ua9cf\\ua9e0-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa36\\uaa40-\\uaa4d\\uaa60-\\uaa76\\uaa7a-\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaef\\uaaf2-\\uaaf6\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabea\\uabec-\\uabed\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe00-\\ufe0f\\ufe20-\\ufe2f\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc ''\\u2019\\-]+$",
        "patternMessage": "validation_surveyor_name"
       }
      },
      {
       "widget": "text",
       "widget-id": "surveyor_mobile_number",
       "widget-type": "input",
       "widget-label": "DA mobile number",
       "widget-readonly": false,
       "widget-required": false,
       "widget-data-placeholder": "e.g. 0911223344 or +251911223344",
       "widget-data-path": "997676d3-7008-59f9-b23e-613ad79bbb08.surveyor_mobile_number"
      }
     ],
     "panel-id": "vertical_panel_ls_survey_personnel_1",
     "panel-orientation": "vertical"
    },
    {
     "widgets": [
      {
       "widget": "text",
       "widget-id": "supervisor_name",
       "widget-type": "input",
       "widget-label": "Supervisor name",
       "widget-readonly": false,
       "widget-required": false,
       "widget-data-path": "997676d3-7008-59f9-b23e-613ad79bbb08.supervisor_name",
       "widget-data-validation": {
        "pattern": "^(?=.{1,100}$)(?=.*[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0370-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u048a-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0620-\\u064a\\u066e-\\u066f\\u0671-\\u06d3\\u06d5\\u06e5-\\u06e6\\u06ee-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710\\u0712-\\u072f\\u074d-\\u07a5\\u07b1\\u07ca-\\u07ea\\u07f4-\\u07f5\\u07fa\\u0800-\\u0815\\u081a\\u0824\\u0828\\u0840-\\u0858\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u08a0-\\u08c9\\u0904-\\u0939\\u093d\\u0950\\u0958-\\u0961\\u0971-\\u0980\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bd\\u09ce\\u09dc-\\u09dd\\u09df-\\u09e1\\u09f0-\\u09f1\\u09fc\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a59-\\u0a5c\\u0a5e\\u0a72-\\u0a74\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abd\\u0ad0\\u0ae0-\\u0ae1\\u0af9\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3d\\u0b5c-\\u0b5d\\u0b5f-\\u0b61\\u0b71\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bd0\\u0c05-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3d\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c61\\u0c80\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbd\\u0cdd-\\u0cde\\u0ce0-\\u0ce1\\u0cf1-\\u0cf2\\u0d04-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d3a\\u0d3d\\u0d4e\\u0d54-\\u0d56\\u0d5f-\\u0d61\\u0d7a-\\u0d7f\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0e01-\\u0e30\\u0e32-\\u0e33\\u0e40-\\u0e46\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0eb0\\u0eb2-\\u0eb3\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0edc-\\u0edf\\u0f00\\u0f40-\\u0f47\\u0f49-\\u0f6c\\u0f88-\\u0f8c\\u1000-\\u102a\\u103f\\u1050-\\u1055\\u105a-\\u105d\\u1061\\u1065-\\u1066\\u106e-\\u1070\\u1075-\\u1081\\u108e\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1711\\u171f-\\u1731\\u1740-\\u1751\\u1760-\\u176c\\u176e-\\u1770\\u1780-\\u17b3\\u17d7\\u17dc\\u1820-\\u1878\\u1880-\\u1884\\u1887-\\u18a8\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a16\\u1a20-\\u1a54\\u1aa7\\u1b05-\\u1b33\\u1b45-\\u1b4c\\u1b83-\\u1ba0\\u1bae-\\u1baf\\u1bba-\\u1be5\\u1c00-\\u1c23\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1ce9-\\u1cec\\u1cee-\\u1cf3\\u1cf5-\\u1cf6\\u1cfa\\u1d00-\\u1dbf\\u1e00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cee\\u2cf2-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d80-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2e2f\\u3005-\\u3006\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua66e\\ua67f-\\ua69d\\ua6a0-\\ua6e5\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua801\\ua803-\\ua805\\ua807-\\ua80a\\ua80c-\\ua822\\ua840-\\ua873\\ua882-\\ua8b3\\ua8f2-\\ua8f7\\ua8fb\\ua8fd-\\ua8fe\\ua90a-\\ua925\\ua930-\\ua946\\ua960-\\ua97c\\ua984-\\ua9b2\\ua9cf\\ua9e0-\\ua9e4\\ua9e6-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa28\\uaa40-\\uaa42\\uaa44-\\uaa4b\\uaa60-\\uaa76\\uaa7a\\uaa7e-\\uaaaf\\uaab1\\uaab5-\\uaab6\\uaab9-\\uaabd\\uaac0\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaea\\uaaf2-\\uaaf4\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabe2\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d\\ufb1f-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc])[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0300-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u0483-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u0591-\\u05bd\\u05bf\\u05c1-\\u05c2\\u05c4-\\u05c5\\u05c7\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0610-\\u061a\\u0620-\\u065f\\u066e-\\u06d3\\u06d5-\\u06dc\\u06df-\\u06e8\\u06ea-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710-\\u074a\\u074d-\\u07b1\\u07ca-\\u07f5\\u07fa\\u07fd\\u0800-\\u082d\\u0840-\\u085b\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u0898-\\u08e1\\u08e3-\\u0963\\u0971-\\u0983\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bc-\\u09c4\\u09c7-\\u09c8\\u09cb-\\u09ce\\u09d7\\u09dc-\\u09dd\\u09df-\\u09e3\\u09f0-\\u09f1\\u09fc\\u09fe\\u0a01-\\u0a03\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a3c\\u0a3e-\\u0a42\\u0a47-\\u0a48\\u0a4b-\\u0a4d\\u0a51\\u0a59-\\u0a5c\\u0a5e\\u0a70-\\u0a75\\u0a81-\\u0a83\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abc-\\u0ac5\\u0ac7-\\u0ac9\\u0acb-\\u0acd\\u0ad0\\u0ae0-\\u0ae3\\u0af9-\\u0aff\\u0b01-\\u0b03\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3c-\\u0b44\\u0b47-\\u0b48\\u0b4b-\\u0b4d\\u0b55-\\u0b57\\u0b5c-\\u0b5d\\u0b5f-\\u0b63\\u0b71\\u0b82-\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bbe-\\u0bc2\\u0bc6-\\u0bc8\\u0bca-\\u0bcd\\u0bd0\\u0bd7\\u0c00-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3c-\\u0c44\\u0c46-\\u0c48\\u0c4a-\\u0c4d\\u0c55-\\u0c56\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c63\\u0c80-\\u0c83\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbc-\\u0cc4\\u0cc6-\\u0cc8\\u0cca-\\u0ccd\\u0cd5-\\u0cd6\\u0cdd-\\u0cde\\u0ce0-\\u0ce3\\u0cf1-\\u0cf3\\u0d00-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d44\\u0d46-\\u0d48\\u0d4a-\\u0d4e\\u0d54-\\u0d57\\u0d5f-\\u0d63\\u0d7a-\\u0d7f\\u0d81-\\u0d83\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0dca\\u0dcf-\\u0dd4\\u0dd6\\u0dd8-\\u0ddf\\u0df2-\\u0df3\\u0e01-\\u0e3a\\u0e40-\\u0e4e\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0ec8-\\u0ece\\u0edc-\\u0edf\\u0f00\\u0f18-\\u0f19\\u0f35\\u0f37\\u0f39\\u0f3e-\\u0f47\\u0f49-\\u0f6c\\u0f71-\\u0f84\\u0f86-\\u0f97\\u0f99-\\u0fbc\\u0fc6\\u1000-\\u103f\\u1050-\\u108f\\u109a-\\u109d\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u135d-\\u135f\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1715\\u171f-\\u1734\\u1740-\\u1753\\u1760-\\u176c\\u176e-\\u1770\\u1772-\\u1773\\u1780-\\u17d3\\u17d7\\u17dc-\\u17dd\\u180b-\\u180d\\u180f\\u1820-\\u1878\\u1880-\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1920-\\u192b\\u1930-\\u193b\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a1b\\u1a20-\\u1a5e\\u1a60-\\u1a7c\\u1a7f\\u1aa7\\u1ab0-\\u1ace\\u1b00-\\u1b4c\\u1b6b-\\u1b73\\u1b80-\\u1baf\\u1bba-\\u1bf3\\u1c00-\\u1c37\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1cd0-\\u1cd2\\u1cd4-\\u1cfa\\u1d00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u20d0-\\u20f0\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d7f-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2de0-\\u2dff\\u2e2f\\u3005-\\u3006\\u302a-\\u302f\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u3099-\\u309a\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua672\\ua674-\\ua67d\\ua67f-\\ua6e5\\ua6f0-\\ua6f1\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua827\\ua82c\\ua840-\\ua873\\ua880-\\ua8c5\\ua8e0-\\ua8f7\\ua8fb\\ua8fd-\\ua8ff\\ua90a-\\ua92d\\ua930-\\ua953\\ua960-\\ua97c\\ua980-\\ua9c0\\ua9cf\\ua9e0-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa36\\uaa40-\\uaa4d\\uaa60-\\uaa76\\uaa7a-\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaef\\uaaf2-\\uaaf6\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabea\\uabec-\\uabed\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe00-\\ufe0f\\ufe20-\\ufe2f\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc ''\\u2019\\-]+$",
        "patternMessage": "validation_supervisor_name"
       }
      },
      {
       "widget": "text",
       "widget-id": "supervisor_mobile_number",
       "widget-type": "input",
       "widget-label": "Supervisor mobile number",
       "widget-readonly": false,
       "widget-required": false,
       "widget-data-placeholder": "e.g. 0911223344 or +251911223344",
       "widget-data-path": "997676d3-7008-59f9-b23e-613ad79bbb08.supervisor_mobile_number"
      }
     ],
     "panel-id": "vertical_panel_ls_survey_personnel_2",
     "panel-orientation": "vertical"
    }
   ],
   "panel-id": "horizontal_panel_ls_survey_personnel",
   "panel-orientation": "horizontal"
  }
 ],
 "section-id": "livestock_survey_personnel_section_02",
 "section-title": "Survey personnel",
 "section-editable": true,
 "section-required-for-submit": false
}',FALSE,FALSE,FALSE,FALSE),
('997676d3-7008-59f9-b23e-613ad79bbb08','livestock_vaccination_details_section_01','51c1f6d6-856a-5e2f-84e9-ff5abdc4fb75',FALSE,'ls_vaccination_details','Vaccination details',FALSE,0,TRUE,10,'{
 "panels": [
  {
   "panels": [
    {
     "widgets": [
      {
       "widget": "dialog-table",
       "widget-id": "ls_vaccination_details_table",
       "widget-type": "dialog-table",
       "widget-label": "Vaccination details",
       "widget-readonly": false,
       "widget-data-path": "51c1f6d6-856a-5e2f-84e9-ff5abdc4fb75.records",
       "widget-data-columns": [
        {
         "widget": "oan-animal-picker",
         "column-key": "ear_tag_id",
         "widget-type": "input",
         "widget-label": "Ear tag / secondary identifier",
         "widget-autofill": {
          "fields": {
           "age": "age",
           "species": "species"
          },
          "matchField": "ear_tag_id",
          "sourceWidgetId": "ls_animal_details_table",
          "sourceSectionId": "livestock_animal_details_section_01",
          "sourceRegisterId": "041a9f79-2142-548a-a15b-a4c76fc9f6f7",
          "subjectRegisterId": "997676d3-7008-59f9-b23e-613ad79bbb08"
         },
         "widget-readonly": false,
         "widget-required": false,
         "widget-data-placeholder": "e.g. ET0000000123",
         "widget-data-path": "ear_tag_id",
         "widget-placeholder": "ET followed by 10 digits, for example ET0000000123",
         "widget-data-options": {
          "actions": [
           {
            "action": "require",
            "condition": {
             "field": "ear_tag_id",
             "operator": "empty"
            }
           }
          ]
         },
         "widget-option-filter": [
          {
           "field": "health_status",
           "value": [
            "DECEASED"
           ],
           "operator": "notIn"
          }
         ]
        },
        {
         "widget": "select",
         "column-key": "species",
         "widget-type": "input",
         "widget-label": "Species",
         "widget-readonly": true,
         "widget-data-path": "species",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {
           "page_size": 500,
           "attribute_id": "LIVESTOCK_SPECIES"
          },
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_id"
         }
        },
        {
         "widget": "text",
         "column-key": "age",
         "widget-type": "input",
         "widget-label": "Age",
         "widget-readonly": true,
         "widget-data-path": "age"
        },
        {
         "widget": "select",
         "column-key": "vaccine_type",
         "widget-type": "input",
         "widget-label": "Vaccine",
         "widget-readonly": false,
         "widget-required": false,
         "widget-data-path": "vaccine_type",
         "widget-filter-by": {
          "field": "species",
          "attribute": "species"
         },
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {
           "page_size": 500,
           "attribute_id": "VACCINE_TYPE"
          },
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_id"
         },
         "widget-data-options": {
          "actions": [
           {
            "action": "require",
            "condition": {
             "field": "vaccine_type",
             "operator": "empty"
            }
           }
          ]
         }
        },
        {
         "widget": "date",
         "column-key": "vaccination_date",
         "widget-type": "input",
         "widget-label": "Vaccination date",
         "widget-readonly": false,
         "widget-required": false,
         "widget-data-path": "vaccination_date",
         "widget-data-format": {
          "calendar": "gregory",
          "dateFormat": "DD/MM/YYYY",
          "inputMethod": "picker",
          "dateConstraint": "any"
         },
         "widget-data-default": "today",
         "widget-data-options": {
          "actions": [
           {
            "action": "require",
            "condition": {
             "field": "vaccination_date",
             "operator": "empty"
            }
           }
          ],
          "minDate": "1900-01-01",
          "minDateMessage": "validation_vaccination_date_min",
          "maxDate": "today",
          "maxDateMessage": "validation_date_not_future"
         },
         "widget-data-placeholder": "DD/MM/YYYY"
        },
        {
         "widget": "oan-ethiopian-twin",
         "widget-type": "input",
         "widget-label": "ethiopian_date",
         "widget-readonly": true,
         "widget-required": false,
         "widget-gregorian-field": "vaccination_date",
         "widget-twin-save": false,
         "column-key": "vaccination_date_ec",
         "column-visible-in-table": false
        },
        {
         "widget": "oan-next-due-date",
         "column-key": "next_due_date",
         "widget-type": "input",
         "widget-label": "Next due date",
         "widget-readonly": false,
         "widget-data-path": "next_due_date",
         "widget-data-format": {
          "calendar": "gregory",
          "dateFormat": "DD/MM/YYYY",
          "inputMethod": "picker"
         },
         "widget-date-offset": {
          "daysKey": "interval_days",
          "listCode": "VACCINE_TYPE",
          "baseField": "vaccination_date",
          "optionsField": "vaccine_type"
         },
         "widget-data-placeholder": "DD/MM/YYYY"
        },
        {
         "widget": "oan-ethiopian-twin",
         "widget-type": "input",
         "widget-label": "ethiopian_date",
         "widget-readonly": true,
         "widget-required": false,
         "widget-gregorian-field": "next_due_date",
         "widget-twin-save": false,
         "column-key": "next_due_date_ec",
         "column-visible-in-table": false
        },
        {
         "widget": "text",
         "column-key": "batch_number",
         "widget-type": "input",
         "widget-label": "Batch / lot number",
         "widget-readonly": false,
         "widget-data-path": "batch_number"
        },
        {
         "widget": "text",
         "column-key": "administered_by",
         "widget-type": "input",
         "widget-label": "Administered by",
         "widget-readonly": false,
         "widget-data-path": "administered_by"
        },
        {
         "widget": "text",
         "column-key": "notes",
         "widget-type": "input",
         "widget-label": "Notes",
         "widget-readonly": false,
         "widget-data-path": "notes"
        }
       ],
       "widget-data-operations": {
        "add": true,
        "edit": true,
        "remove": true
       },
       "widget-data-dialog-title-add": "Add vaccination details",
       "widget-data-dialog-title-edit": "Edit vaccination details"
      }
     ],
     "panel-id": "vertical_panel_ls_vaccination_details_1",
     "panel-orientation": "vertical"
    }
   ],
   "panel-id": "horizontal_panel_ls_vaccination_details",
   "panel-orientation": "horizontal"
  }
 ],
 "section-id": "livestock_vaccination_details_section_01",
 "section-title": "Vaccination details",
 "section-editable": true,
 "section-required-for-submit": false
}',FALSE,FALSE,FALSE,FALSE),
('997676d3-7008-59f9-b23e-613ad79bbb08','livestock_vaccine_schedule_details_section_01','5cdf80bf-0cdb-53e4-a4cf-71927f809250',FALSE,'ls_vaccine_schedule_details','Vaccine schedule details',FALSE,0,TRUE,10,'{
 "panels": [
  {
   "panels": [
    {
     "widgets": [
      {
       "widget": "dialog-table",
       "widget-id": "ls_vaccine_schedule_details_table",
       "widget-type": "dialog-table",
       "widget-label": "Vaccine schedule details",
       "widget-readonly": false,
       "widget-data-path": "5cdf80bf-0cdb-53e4-a4cf-71927f809250.records",
       "widget-data-columns": [
        {
         "widget": "select",
         "column-key": "vaccine_name",
         "widget-type": "input",
         "widget-label": "Vaccine",
         "widget-readonly": false,
         "widget-required": true,
         "widget-data-path": "vaccine_name",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 500, "attribute_id": "VACCINE_TYPE"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_id"
         }
        },
        {
         "widget": "select",
         "column-key": "species",
         "widget-type": "input",
         "widget-label": "Species",
         "widget-readonly": false,
         "widget-required": true,
         "widget-data-path": "species",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 500, "attribute_id": "LIVESTOCK_SPECIES"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_id"
         }
        },
        {
         "widget": "number",
         "column-key": "interval_days",
         "widget-type": "input",
         "widget-label": "Interval (days)",
         "widget-readonly": false,
         "widget-required": true,
         "widget-data-path": "interval_days",
         "widget-data-format": {"textAlign": "right", "numericType": "integer", "thousandSeparator": ","}
        },
        {
         "widget": "select",
         "column-key": "is_active",
         "widget-type": "input",
         "widget-label": "Active",
         "widget-readonly": false,
         "widget-data-path": "is_active",
         "widget-data-source": {"type": "static", "options": [{"label": "Yes", "value": true}, {"label": "No", "value": false}]}
        },
        {
         "widget": "text",
         "column-key": "notes",
         "widget-type": "input",
         "widget-label": "Notes",
         "widget-readonly": false,
         "widget-data-path": "notes"
        }
       ],
       "widget-data-operations": {"add": true, "edit": true, "remove": true},
       "widget-data-dialog-title-add": "Add vaccine schedule details",
       "widget-data-dialog-title-edit": "Edit vaccine schedule details"
      }
     ],
     "panel-id": "vertical_panel_ls_vaccine_schedule_details_1",
     "panel-orientation": "vertical"
    }
   ],
   "panel-id": "horizontal_panel_ls_vaccine_schedule_details",
   "panel-orientation": "horizontal"
  }
 ],
 "section-id": "livestock_vaccine_schedule_details_section_01",
 "section-title": "Vaccine schedule details",
 "section-editable": true
}',FALSE,FALSE,FALSE,FALSE),
('997676d3-7008-59f9-b23e-613ad79bbb08','livestock_vital_event_details_section_01','76811bf6-07df-5ed4-9466-13b782f627fe',FALSE,'ls_vital_event_details','Vital event details',FALSE,0,TRUE,10,'{
 "panels": [
  {
   "panels": [
    {
     "widgets": [
      {
       "widget": "dialog-table",
       "widget-id": "ls_vital_event_details_table",
       "widget-type": "dialog-table",
       "widget-label": "Vital event details",
       "widget-readonly": false,
       "widget-data-path": "76811bf6-07df-5ed4-9466-13b782f627fe.records",
       "widget-data-columns": [
        {
         "widget": "oan-animal-picker",
         "column-key": "ear_tag_id",
         "widget-type": "input",
         "widget-label": "Ear tag / secondary identifier",
         "widget-autofill": {
          "fields": {
           "age": "age",
           "species": "species"
          },
          "matchField": "ear_tag_id",
          "sourceWidgetId": "ls_animal_details_table",
          "sourceSectionId": "livestock_animal_details_section_01",
          "sourceRegisterId": "041a9f79-2142-548a-a15b-a4c76fc9f6f7",
          "subjectRegisterId": "997676d3-7008-59f9-b23e-613ad79bbb08"
         },
         "widget-readonly": false,
         "widget-required": false,
         "widget-data-placeholder": "e.g. ET0000000123",
         "widget-data-path": "ear_tag_id",
         "widget-placeholder": "ET followed by 10 digits, for example ET0000000123",
         "widget-data-options": {
          "actions": [
           {
            "action": "require",
            "condition": {
             "field": "ear_tag_id",
             "operator": "empty"
            }
           }
          ]
         },
         "widget-option-filter": [
          {
           "field": "health_status",
           "value": [
            "DECEASED"
           ],
           "operator": "notIn"
          },
          {
           "when": {
            "field": "event_type",
            "value": "BIRTH",
            "operator": "equals"
           },
           "field": "gender",
           "value": [
            "SEX_FEMALE",
            "FEMALE"
           ],
           "operator": "in"
          }
         ]
        },
        {
         "widget": "select",
         "column-key": "species",
         "widget-type": "input",
         "widget-label": "Species",
         "widget-readonly": true,
         "widget-data-path": "species",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {
           "page_size": 500,
           "attribute_id": "LIVESTOCK_SPECIES"
          },
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_id"
         }
        },
        {
         "widget": "text",
         "column-key": "age",
         "widget-type": "input",
         "widget-label": "Age",
         "widget-readonly": true,
         "widget-data-path": "age"
        },
        {
         "widget": "select",
         "column-key": "event_type",
         "widget-type": "input",
         "widget-label": "Event type",
         "widget-readonly": false,
         "widget-required": false,
         "widget-data-path": "event_type",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {
           "page_size": 500,
           "attribute_id": "LIVESTOCK_VITAL_EVENT_TYPE"
          },
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         },
         "widget-data-options": {
          "actions": [
           {
            "action": "require",
            "condition": {
             "field": "event_type",
             "operator": "empty"
            }
           }
          ]
         }
        },
        {
         "widget": "date",
         "column-key": "event_date",
         "widget-type": "input",
         "widget-label": "Event date",
         "widget-readonly": false,
         "widget-data-path": "event_date",
         "widget-data-format": {
          "calendar": "gregory",
          "dateFormat": "DD/MM/YYYY",
          "inputMethod": "picker",
          "dateConstraint": "any"
         },
         "widget-data-default": "today",
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "operator": "notEmpty"
            }
           },
           {
            "action": "require",
            "condition": {
             "field": "event_type",
             "operator": "notEmpty"
            }
           }
          ],
          "minDate": "1900-01-01",
          "minDateMessage": "validation_event_date_min",
          "maxDate": "today",
          "maxDateMessage": "validation_date_not_future"
         },
         "widget-data-placeholder": "DD/MM/YYYY"
        },
        {
         "widget": "oan-ethiopian-twin",
         "widget-type": "input",
         "widget-label": "ethiopian_date",
         "widget-readonly": true,
         "widget-required": false,
         "widget-gregorian-field": "event_date",
         "widget-twin-save": false,
         "column-key": "event_date_ec",
         "column-visible-in-table": false,
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "operator": "notEmpty"
            }
           }
          ]
         }
        },
        {
         "widget": "select",
         "column-key": "cause",
         "widget-type": "input",
         "widget-label": "Cause",
         "widget-readonly": false,
         "widget-data-path": "cause",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {
           "page_size": 500,
           "attribute_id": "LIVESTOCK_CAUSE_OF_DEATH"
          },
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         },
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "value": "MORTALITY",
             "operator": "equals"
            }
           }
          ]
         }
        },
        {
         "widget": "select",
         "column-key": "location",
         "widget-type": "input",
         "widget-label": "Location",
         "widget-readonly": false,
         "widget-data-path": "location",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {
           "page_size": 500,
           "attribute_id": "LIVESTOCK_EVENT_LOCATION"
          },
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         },
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "operator": "notEmpty"
            }
           }
          ]
         }
        },
        {
         "widget": "text",
         "column-key": "location_details",
         "widget-type": "input",
         "widget-label": "Location details",
         "widget-readonly": false,
         "widget-data-path": "location_details",
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "operator": "notEmpty"
            }
           }
          ]
         }
        },
        {
         "widget": "multi-select",
         "column-key": "disease_type",
         "widget-type": "input",
         "widget-label": "Disease / diagnosis",
         "widget-readonly": false,
         "widget-data-path": "disease_type",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {
           "page_size": 500,
           "attribute_id": "LIVESTOCK_DISEASE"
          },
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_id"
         },
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "value": "DISEASE",
             "operator": "equals"
            }
           },
           {
            "action": "require",
            "condition": {
             "field": "event_type",
             "value": "DISEASE",
             "operator": "equals"
            }
           }
          ]
         }
        },
        {
         "widget": "date",
         "column-key": "date_onset",
         "widget-type": "input",
         "widget-label": "Date of onset",
         "widget-readonly": false,
         "widget-data-path": "date_onset",
         "widget-data-format": {
          "calendar": "gregory",
          "dateFormat": "DD/MM/YYYY",
          "inputMethod": "picker"
         },
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "value": "DISEASE",
             "operator": "equals"
            }
           }
          ],
          "minDate": "1900-01-01",
          "minDateMessage": "validation_date_onset_min",
          "maxDate": "today",
          "maxDateMessage": "validation_date_not_future"
         },
         "widget-data-placeholder": "DD/MM/YYYY"
        },
        {
         "widget": "oan-ethiopian-twin",
         "widget-type": "input",
         "widget-label": "ethiopian_date",
         "widget-readonly": true,
         "widget-required": false,
         "widget-gregorian-field": "date_onset",
         "widget-twin-save": false,
         "column-key": "date_onset_ec",
         "column-visible-in-table": false,
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "value": "DISEASE",
             "operator": "equals"
            }
           }
          ]
         }
        },
        {
         "widget": "date",
         "column-key": "date_resolution",
         "widget-type": "input",
         "widget-label": "Date of resolution",
         "widget-readonly": false,
         "widget-data-path": "date_resolution",
         "widget-data-format": {
          "calendar": "gregory",
          "dateFormat": "DD/MM/YYYY",
          "inputMethod": "picker"
         },
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "value": "DISEASE",
             "operator": "equals"
            }
           }
          ],
          "minDate": "1900-01-01",
          "minDateField": "date_onset",
          "minDateMessage": "validation_date_resolution_after_onset",
          "maxDate": "today",
          "maxDateMessage": "validation_date_not_future"
         },
         "widget-data-placeholder": "DD/MM/YYYY"
        },
        {
         "widget": "oan-ethiopian-twin",
         "widget-type": "input",
         "widget-label": "ethiopian_date",
         "widget-readonly": true,
         "widget-required": false,
         "widget-gregorian-field": "date_resolution",
         "widget-twin-save": false,
         "column-key": "date_resolution_ec",
         "column-visible-in-table": false,
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "value": "DISEASE",
             "operator": "equals"
            }
           }
          ]
         }
        },
        {
         "widget": "text",
         "column-key": "treatment",
         "widget-type": "input",
         "widget-label": "Treatment administered",
         "widget-readonly": false,
         "widget-data-path": "treatment",
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "value": "DISEASE",
             "operator": "equals"
            }
           }
          ]
         }
        },
        {
         "widget": "text",
         "column-key": "veterinarian_name",
         "widget-type": "input",
         "widget-label": "Attending veterinarian",
         "widget-readonly": false,
         "widget-data-path": "veterinarian_name",
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "value": "DISEASE",
             "operator": "equals"
            }
           }
          ]
         },
         "widget-data-validation": {
          "pattern": "^(?=.{1,100}$)(?=.*[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0370-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u048a-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0620-\\u064a\\u066e-\\u066f\\u0671-\\u06d3\\u06d5\\u06e5-\\u06e6\\u06ee-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710\\u0712-\\u072f\\u074d-\\u07a5\\u07b1\\u07ca-\\u07ea\\u07f4-\\u07f5\\u07fa\\u0800-\\u0815\\u081a\\u0824\\u0828\\u0840-\\u0858\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u08a0-\\u08c9\\u0904-\\u0939\\u093d\\u0950\\u0958-\\u0961\\u0971-\\u0980\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bd\\u09ce\\u09dc-\\u09dd\\u09df-\\u09e1\\u09f0-\\u09f1\\u09fc\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a59-\\u0a5c\\u0a5e\\u0a72-\\u0a74\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abd\\u0ad0\\u0ae0-\\u0ae1\\u0af9\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3d\\u0b5c-\\u0b5d\\u0b5f-\\u0b61\\u0b71\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bd0\\u0c05-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3d\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c61\\u0c80\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbd\\u0cdd-\\u0cde\\u0ce0-\\u0ce1\\u0cf1-\\u0cf2\\u0d04-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d3a\\u0d3d\\u0d4e\\u0d54-\\u0d56\\u0d5f-\\u0d61\\u0d7a-\\u0d7f\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0e01-\\u0e30\\u0e32-\\u0e33\\u0e40-\\u0e46\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0eb0\\u0eb2-\\u0eb3\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0edc-\\u0edf\\u0f00\\u0f40-\\u0f47\\u0f49-\\u0f6c\\u0f88-\\u0f8c\\u1000-\\u102a\\u103f\\u1050-\\u1055\\u105a-\\u105d\\u1061\\u1065-\\u1066\\u106e-\\u1070\\u1075-\\u1081\\u108e\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1711\\u171f-\\u1731\\u1740-\\u1751\\u1760-\\u176c\\u176e-\\u1770\\u1780-\\u17b3\\u17d7\\u17dc\\u1820-\\u1878\\u1880-\\u1884\\u1887-\\u18a8\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a16\\u1a20-\\u1a54\\u1aa7\\u1b05-\\u1b33\\u1b45-\\u1b4c\\u1b83-\\u1ba0\\u1bae-\\u1baf\\u1bba-\\u1be5\\u1c00-\\u1c23\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1ce9-\\u1cec\\u1cee-\\u1cf3\\u1cf5-\\u1cf6\\u1cfa\\u1d00-\\u1dbf\\u1e00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cee\\u2cf2-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d80-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2e2f\\u3005-\\u3006\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua66e\\ua67f-\\ua69d\\ua6a0-\\ua6e5\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua801\\ua803-\\ua805\\ua807-\\ua80a\\ua80c-\\ua822\\ua840-\\ua873\\ua882-\\ua8b3\\ua8f2-\\ua8f7\\ua8fb\\ua8fd-\\ua8fe\\ua90a-\\ua925\\ua930-\\ua946\\ua960-\\ua97c\\ua984-\\ua9b2\\ua9cf\\ua9e0-\\ua9e4\\ua9e6-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa28\\uaa40-\\uaa42\\uaa44-\\uaa4b\\uaa60-\\uaa76\\uaa7a\\uaa7e-\\uaaaf\\uaab1\\uaab5-\\uaab6\\uaab9-\\uaabd\\uaac0\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaea\\uaaf2-\\uaaf4\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabe2\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d\\ufb1f-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc])[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0300-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u0483-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u0591-\\u05bd\\u05bf\\u05c1-\\u05c2\\u05c4-\\u05c5\\u05c7\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0610-\\u061a\\u0620-\\u065f\\u066e-\\u06d3\\u06d5-\\u06dc\\u06df-\\u06e8\\u06ea-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710-\\u074a\\u074d-\\u07b1\\u07ca-\\u07f5\\u07fa\\u07fd\\u0800-\\u082d\\u0840-\\u085b\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u0898-\\u08e1\\u08e3-\\u0963\\u0971-\\u0983\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bc-\\u09c4\\u09c7-\\u09c8\\u09cb-\\u09ce\\u09d7\\u09dc-\\u09dd\\u09df-\\u09e3\\u09f0-\\u09f1\\u09fc\\u09fe\\u0a01-\\u0a03\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a3c\\u0a3e-\\u0a42\\u0a47-\\u0a48\\u0a4b-\\u0a4d\\u0a51\\u0a59-\\u0a5c\\u0a5e\\u0a70-\\u0a75\\u0a81-\\u0a83\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abc-\\u0ac5\\u0ac7-\\u0ac9\\u0acb-\\u0acd\\u0ad0\\u0ae0-\\u0ae3\\u0af9-\\u0aff\\u0b01-\\u0b03\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3c-\\u0b44\\u0b47-\\u0b48\\u0b4b-\\u0b4d\\u0b55-\\u0b57\\u0b5c-\\u0b5d\\u0b5f-\\u0b63\\u0b71\\u0b82-\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bbe-\\u0bc2\\u0bc6-\\u0bc8\\u0bca-\\u0bcd\\u0bd0\\u0bd7\\u0c00-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3c-\\u0c44\\u0c46-\\u0c48\\u0c4a-\\u0c4d\\u0c55-\\u0c56\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c63\\u0c80-\\u0c83\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbc-\\u0cc4\\u0cc6-\\u0cc8\\u0cca-\\u0ccd\\u0cd5-\\u0cd6\\u0cdd-\\u0cde\\u0ce0-\\u0ce3\\u0cf1-\\u0cf3\\u0d00-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d44\\u0d46-\\u0d48\\u0d4a-\\u0d4e\\u0d54-\\u0d57\\u0d5f-\\u0d63\\u0d7a-\\u0d7f\\u0d81-\\u0d83\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0dca\\u0dcf-\\u0dd4\\u0dd6\\u0dd8-\\u0ddf\\u0df2-\\u0df3\\u0e01-\\u0e3a\\u0e40-\\u0e4e\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0ec8-\\u0ece\\u0edc-\\u0edf\\u0f00\\u0f18-\\u0f19\\u0f35\\u0f37\\u0f39\\u0f3e-\\u0f47\\u0f49-\\u0f6c\\u0f71-\\u0f84\\u0f86-\\u0f97\\u0f99-\\u0fbc\\u0fc6\\u1000-\\u103f\\u1050-\\u108f\\u109a-\\u109d\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u135d-\\u135f\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1715\\u171f-\\u1734\\u1740-\\u1753\\u1760-\\u176c\\u176e-\\u1770\\u1772-\\u1773\\u1780-\\u17d3\\u17d7\\u17dc-\\u17dd\\u180b-\\u180d\\u180f\\u1820-\\u1878\\u1880-\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1920-\\u192b\\u1930-\\u193b\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a1b\\u1a20-\\u1a5e\\u1a60-\\u1a7c\\u1a7f\\u1aa7\\u1ab0-\\u1ace\\u1b00-\\u1b4c\\u1b6b-\\u1b73\\u1b80-\\u1baf\\u1bba-\\u1bf3\\u1c00-\\u1c37\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1cd0-\\u1cd2\\u1cd4-\\u1cfa\\u1d00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u20d0-\\u20f0\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d7f-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2de0-\\u2dff\\u2e2f\\u3005-\\u3006\\u302a-\\u302f\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u3099-\\u309a\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua672\\ua674-\\ua67d\\ua67f-\\ua6e5\\ua6f0-\\ua6f1\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua827\\ua82c\\ua840-\\ua873\\ua880-\\ua8c5\\ua8e0-\\ua8f7\\ua8fb\\ua8fd-\\ua8ff\\ua90a-\\ua92d\\ua930-\\ua953\\ua960-\\ua97c\\ua980-\\ua9c0\\ua9cf\\ua9e0-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa36\\uaa40-\\uaa4d\\uaa60-\\uaa76\\uaa7a-\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaef\\uaaf2-\\uaaf6\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabea\\uabec-\\uabed\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe00-\\ufe0f\\ufe20-\\ufe2f\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc ''\\u2019\\-]+$",
          "patternMessage": "validation_veterinarian_name"
         }
        },
        {
         "widget": "select",
         "column-key": "is_notifiable",
         "widget-type": "input",
         "widget-label": "Notifiable disease",
         "widget-readonly": false,
         "widget-data-path": "is_notifiable",
         "widget-data-source": {
          "type": "static",
          "options": [
           {
            "label": "Yes",
            "value": true
           },
           {
            "label": "No",
            "value": false
           }
          ]
         },
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "value": "DISEASE",
             "operator": "equals"
            }
           },
           {
            "action": "require",
            "condition": {
             "field": "event_type",
             "value": "DISEASE",
             "operator": "equals"
            }
           }
          ]
         }
        },
        {
         "widget": "number",
         "column-key": "offspring_count",
         "widget-type": "input",
         "widget-label": "Number of offspring",
         "widget-readonly": false,
         "widget-data-path": "offspring_count",
         "widget-data-format": {
          "textAlign": "right",
          "numericType": "integer",
          "thousandSeparator": ","
         },
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "value": "BIRTH",
             "operator": "equals"
            }
           },
           {
            "action": "require",
            "condition": {
             "field": "event_type",
             "value": "BIRTH",
             "operator": "equals"
            }
           }
          ]
         }
        },
        {
         "widget": "select",
         "column-key": "offspring_gender",
         "widget-type": "input",
         "widget-label": "Sex of offspring",
         "widget-readonly": false,
         "widget-data-path": "offspring_gender",
         "widget-options-by": {
          "default": [
           "SEX_MALE",
           "SEX_FEMALE",
           "SEX_MIXED"
          ]
         },
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {
           "page_size": 500,
           "attribute_id": "LIVESTOCK_SEX"
          },
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         },
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "value": "BIRTH",
             "operator": "equals"
            }
           },
           {
            "action": "require",
            "condition": {
             "field": "event_type",
             "value": "BIRTH",
             "operator": "equals"
            }
           }
          ]
         }
        },
        {
         "widget": "select",
         "column-key": "offspring_breed",
         "widget-type": "input",
         "widget-label": "Breed of Offspring",
         "widget-readonly": false,
         "widget-data-path": "offspring_breed",
         "widget-filter-by": {
          "field": "species",
          "fallback": "unattributed",
          "attribute": "species"
         },
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {
           "page_size": 500,
           "attribute_id": "LIVESTOCK_BREED"
          },
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_id"
         },
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "value": "BIRTH",
             "operator": "equals"
            }
           }
          ]
         }
        },
        {
         "widget": "number",
         "column-key": "offspring_weight",
         "widget-type": "input",
         "widget-label": "Birth Weight (kg)",
         "widget-readonly": false,
         "widget-data-path": "offspring_weight",
         "widget-data-format": {
          "textAlign": "right",
          "numericType": "decimal",
          "decimalPlaces": 3,
          "thousandSeparator": ","
         },
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "value": "BIRTH",
             "operator": "equals"
            }
           }
          ]
         }
        },
        {
         "widget": "text",
         "column-key": "reporting_officer",
         "widget-type": "input",
         "widget-label": "Reporting officer",
         "widget-readonly": false,
         "widget-data-path": "reporting_officer",
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "operator": "notEmpty"
            }
           }
          ]
         }
        },
        {
         "widget": "text",
         "column-key": "notes",
         "widget-type": "input",
         "widget-label": "Notes",
         "widget-readonly": false,
         "widget-data-path": "notes",
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {
             "field": "event_type",
             "operator": "notEmpty"
            }
           }
          ]
         }
        }
       ],
       "widget-data-operations": {
        "add": true,
        "edit": true,
        "remove": true
       },
       "widget-data-dialog-title-add": "Add vital event details",
       "widget-data-dialog-title-edit": "Edit vital event details"
      }
     ],
     "panel-id": "vertical_panel_ls_vital_event_details_1",
     "panel-orientation": "vertical"
    }
   ],
   "panel-id": "horizontal_panel_ls_vital_event_details",
   "panel-orientation": "horizontal"
  }
 ],
 "section-id": "livestock_vital_event_details_section_01",
 "section-title": "Vital event details",
 "section-editable": true,
 "section-required-for-submit": false
}',FALSE,FALSE,FALSE,FALSE),
('f9c6a359-9563-5a43-b0fe-6c7e452037a3','livestock_farmer_record_header','f9c6a359-9563-5a43-b0fe-6c7e452037a3',FALSE,'ls_farmer_record_header','Record status',FALSE,0,FALSE,0,'{
 "panels": [
  {
   "panels": [
    {
     "widgets": [
      {
       "widget": "header-section",
       "widget-id": "registry-header",
       "widget-type": "group",
       "widget-data-path": {
        "name": "f9c6a359-9563-5a43-b0fe-6c7e452037a3.record_name",
        "status": "f9c6a359-9563-5a43-b0fe-6c7e452037a3.record_status",
        "createdAt": "f9c6a359-9563-5a43-b0fe-6c7e452037a3.created_at",
        "createdBy": "f9c6a359-9563-5a43-b0fe-6c7e452037a3.created_by",
        "functionalId": "f9c6a359-9563-5a43-b0fe-6c7e452037a3.functional_record_id",
        "statusReason": "f9c6a359-9563-5a43-b0fe-6c7e452037a3.record_status_reason",
        "lastApprovedAt": "f9c6a359-9563-5a43-b0fe-6c7e452037a3.last_approved_at",
        "lastApprovedBy": "f9c6a359-9563-5a43-b0fe-6c7e452037a3.last_approved_by"
       },
       "widget-data-format": {"nameColor": "#ED7C22", "statusColors": {"ACTIVE": "#16A34A", "ARCHIVED": "#6B7280", "INACTIVE": "#D97706"}},
       "widget-field-config": {
        "status": {
         "data-source": {
          "type": "static",
          "options": [
           {"label": "Active", "value": "ACTIVE"},
           {"label": "Inactive", "value": "INACTIVE"},
           {"label": "Archived", "value": "ARCHIVED"}
          ]
         }
        }
       }
      }
     ],
     "panel-id": "livestock_farmer_record_header_inside_panel",
     "panel-orientation": "vertical"
    }
   ],
   "panel-id": "livestock_farmer_record_header_outside_panel",
   "panel-orientation": "horizontal"
  }
 ],
 "section-id": "livestock_farmer_record_header",
 "section-title": "",
 "section-editable": true
}',FALSE,FALSE,FALSE,FALSE),
('f9c6a359-9563-5a43-b0fe-6c7e452037a3','livestock_farmer_identity_section_01','f9c6a359-9563-5a43-b0fe-6c7e452037a3',FALSE,'ls_farmer_identity','Farmer identity',FALSE,0,FALSE,10,'{
 "panels": [
  {
   "panels": [
    {
     "widgets": [
      {
       "widget": "text",
       "widget-id": "farmer_id",
       "widget-type": "input",
       "widget-label": "Farmer ID",
       "widget-readonly": false,
       "widget-required": false,
       "widget-data-placeholder": "FR- followed by 10 digits",
       "widget-data-path": "f9c6a359-9563-5a43-b0fe-6c7e452037a3.farmer_id",
       "widget-data-validation": {
        "pattern": "^\\s*FR-[0-9]{10}\\s*$",
        "patternMessage": "validation_farmer_id"
       }
      },
      {
       "widget": "text",
       "widget-id": "fayda_fan_id",
       "widget-type": "input",
       "widget-label": "Fayda FAN ID",
       "widget-readonly": false,
       "widget-required": false,
       "widget-data-placeholder": "e.g. 1234 5678 9012 3456",
       "widget-data-path": "f9c6a359-9563-5a43-b0fe-6c7e452037a3.fayda_fan_id",
       "widget-data-validation": {
        "pattern": "^\\s*[0-9](?:\\s*[0-9]){15}\\s*$",
        "patternMessage": "validation_fayda_fan_id"
       }
      },
      {
       "widget": "display",
       "widget-id": "farmer_reference_fin",
       "widget-type": "display",
       "widget-label": "Fayda FIN",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "f9c6a359-9563-5a43-b0fe-6c7e452037a3.fayda_fin"
      },
      {
       "widget": "display",
       "widget-id": "farmer_record_status",
       "widget-type": "display",
       "widget-label": "Record Status",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "f9c6a359-9563-5a43-b0fe-6c7e452037a3.record_status"
      },
      {
       "widget": "display",
       "widget-id": "farmer_record_status_reason",
       "widget-type": "display",
       "widget-label": "Status Reason",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "f9c6a359-9563-5a43-b0fe-6c7e452037a3.record_status_reason"
      }
     ],
     "panel-id": "vertical_panel_ls_farmer_identity_1",
     "panel-orientation": "vertical"
    },
    {
     "widgets": [
      {
       "widget": "display",
       "widget-id": "farmer_name",
       "widget-type": "display",
       "widget-label": "Farmer name",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "f9c6a359-9563-5a43-b0fe-6c7e452037a3.farmer_name"
      },
      {
       "widget": "text",
       "widget-id": "first_name",
       "widget-type": "input",
       "widget-label": "First name",
       "widget-readonly": false,
       "widget-required": false,
       "widget-data-path": "f9c6a359-9563-5a43-b0fe-6c7e452037a3.first_name",
       "widget-data-validation": {
        "pattern": "^(?=.{1,100}$)(?=.*[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0370-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u048a-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0620-\\u064a\\u066e-\\u066f\\u0671-\\u06d3\\u06d5\\u06e5-\\u06e6\\u06ee-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710\\u0712-\\u072f\\u074d-\\u07a5\\u07b1\\u07ca-\\u07ea\\u07f4-\\u07f5\\u07fa\\u0800-\\u0815\\u081a\\u0824\\u0828\\u0840-\\u0858\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u08a0-\\u08c9\\u0904-\\u0939\\u093d\\u0950\\u0958-\\u0961\\u0971-\\u0980\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bd\\u09ce\\u09dc-\\u09dd\\u09df-\\u09e1\\u09f0-\\u09f1\\u09fc\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a59-\\u0a5c\\u0a5e\\u0a72-\\u0a74\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abd\\u0ad0\\u0ae0-\\u0ae1\\u0af9\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3d\\u0b5c-\\u0b5d\\u0b5f-\\u0b61\\u0b71\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bd0\\u0c05-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3d\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c61\\u0c80\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbd\\u0cdd-\\u0cde\\u0ce0-\\u0ce1\\u0cf1-\\u0cf2\\u0d04-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d3a\\u0d3d\\u0d4e\\u0d54-\\u0d56\\u0d5f-\\u0d61\\u0d7a-\\u0d7f\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0e01-\\u0e30\\u0e32-\\u0e33\\u0e40-\\u0e46\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0eb0\\u0eb2-\\u0eb3\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0edc-\\u0edf\\u0f00\\u0f40-\\u0f47\\u0f49-\\u0f6c\\u0f88-\\u0f8c\\u1000-\\u102a\\u103f\\u1050-\\u1055\\u105a-\\u105d\\u1061\\u1065-\\u1066\\u106e-\\u1070\\u1075-\\u1081\\u108e\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1711\\u171f-\\u1731\\u1740-\\u1751\\u1760-\\u176c\\u176e-\\u1770\\u1780-\\u17b3\\u17d7\\u17dc\\u1820-\\u1878\\u1880-\\u1884\\u1887-\\u18a8\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a16\\u1a20-\\u1a54\\u1aa7\\u1b05-\\u1b33\\u1b45-\\u1b4c\\u1b83-\\u1ba0\\u1bae-\\u1baf\\u1bba-\\u1be5\\u1c00-\\u1c23\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1ce9-\\u1cec\\u1cee-\\u1cf3\\u1cf5-\\u1cf6\\u1cfa\\u1d00-\\u1dbf\\u1e00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cee\\u2cf2-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d80-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2e2f\\u3005-\\u3006\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua66e\\ua67f-\\ua69d\\ua6a0-\\ua6e5\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua801\\ua803-\\ua805\\ua807-\\ua80a\\ua80c-\\ua822\\ua840-\\ua873\\ua882-\\ua8b3\\ua8f2-\\ua8f7\\ua8fb\\ua8fd-\\ua8fe\\ua90a-\\ua925\\ua930-\\ua946\\ua960-\\ua97c\\ua984-\\ua9b2\\ua9cf\\ua9e0-\\ua9e4\\ua9e6-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa28\\uaa40-\\uaa42\\uaa44-\\uaa4b\\uaa60-\\uaa76\\uaa7a\\uaa7e-\\uaaaf\\uaab1\\uaab5-\\uaab6\\uaab9-\\uaabd\\uaac0\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaea\\uaaf2-\\uaaf4\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabe2\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d\\ufb1f-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc])[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0300-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u0483-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u0591-\\u05bd\\u05bf\\u05c1-\\u05c2\\u05c4-\\u05c5\\u05c7\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0610-\\u061a\\u0620-\\u065f\\u066e-\\u06d3\\u06d5-\\u06dc\\u06df-\\u06e8\\u06ea-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710-\\u074a\\u074d-\\u07b1\\u07ca-\\u07f5\\u07fa\\u07fd\\u0800-\\u082d\\u0840-\\u085b\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u0898-\\u08e1\\u08e3-\\u0963\\u0971-\\u0983\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bc-\\u09c4\\u09c7-\\u09c8\\u09cb-\\u09ce\\u09d7\\u09dc-\\u09dd\\u09df-\\u09e3\\u09f0-\\u09f1\\u09fc\\u09fe\\u0a01-\\u0a03\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a3c\\u0a3e-\\u0a42\\u0a47-\\u0a48\\u0a4b-\\u0a4d\\u0a51\\u0a59-\\u0a5c\\u0a5e\\u0a70-\\u0a75\\u0a81-\\u0a83\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abc-\\u0ac5\\u0ac7-\\u0ac9\\u0acb-\\u0acd\\u0ad0\\u0ae0-\\u0ae3\\u0af9-\\u0aff\\u0b01-\\u0b03\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3c-\\u0b44\\u0b47-\\u0b48\\u0b4b-\\u0b4d\\u0b55-\\u0b57\\u0b5c-\\u0b5d\\u0b5f-\\u0b63\\u0b71\\u0b82-\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bbe-\\u0bc2\\u0bc6-\\u0bc8\\u0bca-\\u0bcd\\u0bd0\\u0bd7\\u0c00-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3c-\\u0c44\\u0c46-\\u0c48\\u0c4a-\\u0c4d\\u0c55-\\u0c56\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c63\\u0c80-\\u0c83\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbc-\\u0cc4\\u0cc6-\\u0cc8\\u0cca-\\u0ccd\\u0cd5-\\u0cd6\\u0cdd-\\u0cde\\u0ce0-\\u0ce3\\u0cf1-\\u0cf3\\u0d00-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d44\\u0d46-\\u0d48\\u0d4a-\\u0d4e\\u0d54-\\u0d57\\u0d5f-\\u0d63\\u0d7a-\\u0d7f\\u0d81-\\u0d83\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0dca\\u0dcf-\\u0dd4\\u0dd6\\u0dd8-\\u0ddf\\u0df2-\\u0df3\\u0e01-\\u0e3a\\u0e40-\\u0e4e\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0ec8-\\u0ece\\u0edc-\\u0edf\\u0f00\\u0f18-\\u0f19\\u0f35\\u0f37\\u0f39\\u0f3e-\\u0f47\\u0f49-\\u0f6c\\u0f71-\\u0f84\\u0f86-\\u0f97\\u0f99-\\u0fbc\\u0fc6\\u1000-\\u103f\\u1050-\\u108f\\u109a-\\u109d\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u135d-\\u135f\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1715\\u171f-\\u1734\\u1740-\\u1753\\u1760-\\u176c\\u176e-\\u1770\\u1772-\\u1773\\u1780-\\u17d3\\u17d7\\u17dc-\\u17dd\\u180b-\\u180d\\u180f\\u1820-\\u1878\\u1880-\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1920-\\u192b\\u1930-\\u193b\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a1b\\u1a20-\\u1a5e\\u1a60-\\u1a7c\\u1a7f\\u1aa7\\u1ab0-\\u1ace\\u1b00-\\u1b4c\\u1b6b-\\u1b73\\u1b80-\\u1baf\\u1bba-\\u1bf3\\u1c00-\\u1c37\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1cd0-\\u1cd2\\u1cd4-\\u1cfa\\u1d00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u20d0-\\u20f0\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d7f-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2de0-\\u2dff\\u2e2f\\u3005-\\u3006\\u302a-\\u302f\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u3099-\\u309a\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua672\\ua674-\\ua67d\\ua67f-\\ua6e5\\ua6f0-\\ua6f1\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua827\\ua82c\\ua840-\\ua873\\ua880-\\ua8c5\\ua8e0-\\ua8f7\\ua8fb\\ua8fd-\\ua8ff\\ua90a-\\ua92d\\ua930-\\ua953\\ua960-\\ua97c\\ua980-\\ua9c0\\ua9cf\\ua9e0-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa36\\uaa40-\\uaa4d\\uaa60-\\uaa76\\uaa7a-\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaef\\uaaf2-\\uaaf6\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabea\\uabec-\\uabed\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe00-\\ufe0f\\ufe20-\\ufe2f\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc ''\\u2019\\-]+$",
        "patternMessage": "validation_first_name"
       }
      },
      {
       "widget": "text",
       "widget-id": "middle_name",
       "widget-type": "input",
       "widget-label": "Middle name",
       "widget-readonly": false,
       "widget-required": false,
       "widget-data-path": "f9c6a359-9563-5a43-b0fe-6c7e452037a3.middle_name",
       "widget-data-validation": {
        "pattern": "^(?=.{1,100}$)(?=.*[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0370-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u048a-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0620-\\u064a\\u066e-\\u066f\\u0671-\\u06d3\\u06d5\\u06e5-\\u06e6\\u06ee-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710\\u0712-\\u072f\\u074d-\\u07a5\\u07b1\\u07ca-\\u07ea\\u07f4-\\u07f5\\u07fa\\u0800-\\u0815\\u081a\\u0824\\u0828\\u0840-\\u0858\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u08a0-\\u08c9\\u0904-\\u0939\\u093d\\u0950\\u0958-\\u0961\\u0971-\\u0980\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bd\\u09ce\\u09dc-\\u09dd\\u09df-\\u09e1\\u09f0-\\u09f1\\u09fc\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a59-\\u0a5c\\u0a5e\\u0a72-\\u0a74\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abd\\u0ad0\\u0ae0-\\u0ae1\\u0af9\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3d\\u0b5c-\\u0b5d\\u0b5f-\\u0b61\\u0b71\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bd0\\u0c05-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3d\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c61\\u0c80\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbd\\u0cdd-\\u0cde\\u0ce0-\\u0ce1\\u0cf1-\\u0cf2\\u0d04-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d3a\\u0d3d\\u0d4e\\u0d54-\\u0d56\\u0d5f-\\u0d61\\u0d7a-\\u0d7f\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0e01-\\u0e30\\u0e32-\\u0e33\\u0e40-\\u0e46\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0eb0\\u0eb2-\\u0eb3\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0edc-\\u0edf\\u0f00\\u0f40-\\u0f47\\u0f49-\\u0f6c\\u0f88-\\u0f8c\\u1000-\\u102a\\u103f\\u1050-\\u1055\\u105a-\\u105d\\u1061\\u1065-\\u1066\\u106e-\\u1070\\u1075-\\u1081\\u108e\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1711\\u171f-\\u1731\\u1740-\\u1751\\u1760-\\u176c\\u176e-\\u1770\\u1780-\\u17b3\\u17d7\\u17dc\\u1820-\\u1878\\u1880-\\u1884\\u1887-\\u18a8\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a16\\u1a20-\\u1a54\\u1aa7\\u1b05-\\u1b33\\u1b45-\\u1b4c\\u1b83-\\u1ba0\\u1bae-\\u1baf\\u1bba-\\u1be5\\u1c00-\\u1c23\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1ce9-\\u1cec\\u1cee-\\u1cf3\\u1cf5-\\u1cf6\\u1cfa\\u1d00-\\u1dbf\\u1e00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cee\\u2cf2-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d80-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2e2f\\u3005-\\u3006\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua66e\\ua67f-\\ua69d\\ua6a0-\\ua6e5\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua801\\ua803-\\ua805\\ua807-\\ua80a\\ua80c-\\ua822\\ua840-\\ua873\\ua882-\\ua8b3\\ua8f2-\\ua8f7\\ua8fb\\ua8fd-\\ua8fe\\ua90a-\\ua925\\ua930-\\ua946\\ua960-\\ua97c\\ua984-\\ua9b2\\ua9cf\\ua9e0-\\ua9e4\\ua9e6-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa28\\uaa40-\\uaa42\\uaa44-\\uaa4b\\uaa60-\\uaa76\\uaa7a\\uaa7e-\\uaaaf\\uaab1\\uaab5-\\uaab6\\uaab9-\\uaabd\\uaac0\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaea\\uaaf2-\\uaaf4\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabe2\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d\\ufb1f-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc])[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0300-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u0483-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u0591-\\u05bd\\u05bf\\u05c1-\\u05c2\\u05c4-\\u05c5\\u05c7\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0610-\\u061a\\u0620-\\u065f\\u066e-\\u06d3\\u06d5-\\u06dc\\u06df-\\u06e8\\u06ea-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710-\\u074a\\u074d-\\u07b1\\u07ca-\\u07f5\\u07fa\\u07fd\\u0800-\\u082d\\u0840-\\u085b\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u0898-\\u08e1\\u08e3-\\u0963\\u0971-\\u0983\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bc-\\u09c4\\u09c7-\\u09c8\\u09cb-\\u09ce\\u09d7\\u09dc-\\u09dd\\u09df-\\u09e3\\u09f0-\\u09f1\\u09fc\\u09fe\\u0a01-\\u0a03\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a3c\\u0a3e-\\u0a42\\u0a47-\\u0a48\\u0a4b-\\u0a4d\\u0a51\\u0a59-\\u0a5c\\u0a5e\\u0a70-\\u0a75\\u0a81-\\u0a83\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abc-\\u0ac5\\u0ac7-\\u0ac9\\u0acb-\\u0acd\\u0ad0\\u0ae0-\\u0ae3\\u0af9-\\u0aff\\u0b01-\\u0b03\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3c-\\u0b44\\u0b47-\\u0b48\\u0b4b-\\u0b4d\\u0b55-\\u0b57\\u0b5c-\\u0b5d\\u0b5f-\\u0b63\\u0b71\\u0b82-\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bbe-\\u0bc2\\u0bc6-\\u0bc8\\u0bca-\\u0bcd\\u0bd0\\u0bd7\\u0c00-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3c-\\u0c44\\u0c46-\\u0c48\\u0c4a-\\u0c4d\\u0c55-\\u0c56\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c63\\u0c80-\\u0c83\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbc-\\u0cc4\\u0cc6-\\u0cc8\\u0cca-\\u0ccd\\u0cd5-\\u0cd6\\u0cdd-\\u0cde\\u0ce0-\\u0ce3\\u0cf1-\\u0cf3\\u0d00-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d44\\u0d46-\\u0d48\\u0d4a-\\u0d4e\\u0d54-\\u0d57\\u0d5f-\\u0d63\\u0d7a-\\u0d7f\\u0d81-\\u0d83\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0dca\\u0dcf-\\u0dd4\\u0dd6\\u0dd8-\\u0ddf\\u0df2-\\u0df3\\u0e01-\\u0e3a\\u0e40-\\u0e4e\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0ec8-\\u0ece\\u0edc-\\u0edf\\u0f00\\u0f18-\\u0f19\\u0f35\\u0f37\\u0f39\\u0f3e-\\u0f47\\u0f49-\\u0f6c\\u0f71-\\u0f84\\u0f86-\\u0f97\\u0f99-\\u0fbc\\u0fc6\\u1000-\\u103f\\u1050-\\u108f\\u109a-\\u109d\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u135d-\\u135f\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1715\\u171f-\\u1734\\u1740-\\u1753\\u1760-\\u176c\\u176e-\\u1770\\u1772-\\u1773\\u1780-\\u17d3\\u17d7\\u17dc-\\u17dd\\u180b-\\u180d\\u180f\\u1820-\\u1878\\u1880-\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1920-\\u192b\\u1930-\\u193b\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a1b\\u1a20-\\u1a5e\\u1a60-\\u1a7c\\u1a7f\\u1aa7\\u1ab0-\\u1ace\\u1b00-\\u1b4c\\u1b6b-\\u1b73\\u1b80-\\u1baf\\u1bba-\\u1bf3\\u1c00-\\u1c37\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1cd0-\\u1cd2\\u1cd4-\\u1cfa\\u1d00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u20d0-\\u20f0\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d7f-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2de0-\\u2dff\\u2e2f\\u3005-\\u3006\\u302a-\\u302f\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u3099-\\u309a\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua672\\ua674-\\ua67d\\ua67f-\\ua6e5\\ua6f0-\\ua6f1\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua827\\ua82c\\ua840-\\ua873\\ua880-\\ua8c5\\ua8e0-\\ua8f7\\ua8fb\\ua8fd-\\ua8ff\\ua90a-\\ua92d\\ua930-\\ua953\\ua960-\\ua97c\\ua980-\\ua9c0\\ua9cf\\ua9e0-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa36\\uaa40-\\uaa4d\\uaa60-\\uaa76\\uaa7a-\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaef\\uaaf2-\\uaaf6\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabea\\uabec-\\uabed\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe00-\\ufe0f\\ufe20-\\ufe2f\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc ''\\u2019\\-]+$",
        "patternMessage": "validation_middle_name"
       }
      },
      {
       "widget": "text",
       "widget-id": "last_name",
       "widget-type": "input",
       "widget-label": "Last name",
       "widget-readonly": false,
       "widget-required": false,
       "widget-data-path": "f9c6a359-9563-5a43-b0fe-6c7e452037a3.last_name",
       "widget-data-validation": {
        "pattern": "^(?=.{1,100}$)(?=.*[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0370-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u048a-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0620-\\u064a\\u066e-\\u066f\\u0671-\\u06d3\\u06d5\\u06e5-\\u06e6\\u06ee-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710\\u0712-\\u072f\\u074d-\\u07a5\\u07b1\\u07ca-\\u07ea\\u07f4-\\u07f5\\u07fa\\u0800-\\u0815\\u081a\\u0824\\u0828\\u0840-\\u0858\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u08a0-\\u08c9\\u0904-\\u0939\\u093d\\u0950\\u0958-\\u0961\\u0971-\\u0980\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bd\\u09ce\\u09dc-\\u09dd\\u09df-\\u09e1\\u09f0-\\u09f1\\u09fc\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a59-\\u0a5c\\u0a5e\\u0a72-\\u0a74\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abd\\u0ad0\\u0ae0-\\u0ae1\\u0af9\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3d\\u0b5c-\\u0b5d\\u0b5f-\\u0b61\\u0b71\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bd0\\u0c05-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3d\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c61\\u0c80\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbd\\u0cdd-\\u0cde\\u0ce0-\\u0ce1\\u0cf1-\\u0cf2\\u0d04-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d3a\\u0d3d\\u0d4e\\u0d54-\\u0d56\\u0d5f-\\u0d61\\u0d7a-\\u0d7f\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0e01-\\u0e30\\u0e32-\\u0e33\\u0e40-\\u0e46\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0eb0\\u0eb2-\\u0eb3\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0edc-\\u0edf\\u0f00\\u0f40-\\u0f47\\u0f49-\\u0f6c\\u0f88-\\u0f8c\\u1000-\\u102a\\u103f\\u1050-\\u1055\\u105a-\\u105d\\u1061\\u1065-\\u1066\\u106e-\\u1070\\u1075-\\u1081\\u108e\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1711\\u171f-\\u1731\\u1740-\\u1751\\u1760-\\u176c\\u176e-\\u1770\\u1780-\\u17b3\\u17d7\\u17dc\\u1820-\\u1878\\u1880-\\u1884\\u1887-\\u18a8\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a16\\u1a20-\\u1a54\\u1aa7\\u1b05-\\u1b33\\u1b45-\\u1b4c\\u1b83-\\u1ba0\\u1bae-\\u1baf\\u1bba-\\u1be5\\u1c00-\\u1c23\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1ce9-\\u1cec\\u1cee-\\u1cf3\\u1cf5-\\u1cf6\\u1cfa\\u1d00-\\u1dbf\\u1e00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cee\\u2cf2-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d80-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2e2f\\u3005-\\u3006\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua66e\\ua67f-\\ua69d\\ua6a0-\\ua6e5\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua801\\ua803-\\ua805\\ua807-\\ua80a\\ua80c-\\ua822\\ua840-\\ua873\\ua882-\\ua8b3\\ua8f2-\\ua8f7\\ua8fb\\ua8fd-\\ua8fe\\ua90a-\\ua925\\ua930-\\ua946\\ua960-\\ua97c\\ua984-\\ua9b2\\ua9cf\\ua9e0-\\ua9e4\\ua9e6-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa28\\uaa40-\\uaa42\\uaa44-\\uaa4b\\uaa60-\\uaa76\\uaa7a\\uaa7e-\\uaaaf\\uaab1\\uaab5-\\uaab6\\uaab9-\\uaabd\\uaac0\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaea\\uaaf2-\\uaaf4\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabe2\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d\\ufb1f-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc])[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0300-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u0483-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u0591-\\u05bd\\u05bf\\u05c1-\\u05c2\\u05c4-\\u05c5\\u05c7\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0610-\\u061a\\u0620-\\u065f\\u066e-\\u06d3\\u06d5-\\u06dc\\u06df-\\u06e8\\u06ea-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710-\\u074a\\u074d-\\u07b1\\u07ca-\\u07f5\\u07fa\\u07fd\\u0800-\\u082d\\u0840-\\u085b\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u0898-\\u08e1\\u08e3-\\u0963\\u0971-\\u0983\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bc-\\u09c4\\u09c7-\\u09c8\\u09cb-\\u09ce\\u09d7\\u09dc-\\u09dd\\u09df-\\u09e3\\u09f0-\\u09f1\\u09fc\\u09fe\\u0a01-\\u0a03\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a3c\\u0a3e-\\u0a42\\u0a47-\\u0a48\\u0a4b-\\u0a4d\\u0a51\\u0a59-\\u0a5c\\u0a5e\\u0a70-\\u0a75\\u0a81-\\u0a83\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abc-\\u0ac5\\u0ac7-\\u0ac9\\u0acb-\\u0acd\\u0ad0\\u0ae0-\\u0ae3\\u0af9-\\u0aff\\u0b01-\\u0b03\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3c-\\u0b44\\u0b47-\\u0b48\\u0b4b-\\u0b4d\\u0b55-\\u0b57\\u0b5c-\\u0b5d\\u0b5f-\\u0b63\\u0b71\\u0b82-\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bbe-\\u0bc2\\u0bc6-\\u0bc8\\u0bca-\\u0bcd\\u0bd0\\u0bd7\\u0c00-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3c-\\u0c44\\u0c46-\\u0c48\\u0c4a-\\u0c4d\\u0c55-\\u0c56\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c63\\u0c80-\\u0c83\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbc-\\u0cc4\\u0cc6-\\u0cc8\\u0cca-\\u0ccd\\u0cd5-\\u0cd6\\u0cdd-\\u0cde\\u0ce0-\\u0ce3\\u0cf1-\\u0cf3\\u0d00-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d44\\u0d46-\\u0d48\\u0d4a-\\u0d4e\\u0d54-\\u0d57\\u0d5f-\\u0d63\\u0d7a-\\u0d7f\\u0d81-\\u0d83\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0dca\\u0dcf-\\u0dd4\\u0dd6\\u0dd8-\\u0ddf\\u0df2-\\u0df3\\u0e01-\\u0e3a\\u0e40-\\u0e4e\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0ec8-\\u0ece\\u0edc-\\u0edf\\u0f00\\u0f18-\\u0f19\\u0f35\\u0f37\\u0f39\\u0f3e-\\u0f47\\u0f49-\\u0f6c\\u0f71-\\u0f84\\u0f86-\\u0f97\\u0f99-\\u0fbc\\u0fc6\\u1000-\\u103f\\u1050-\\u108f\\u109a-\\u109d\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u135d-\\u135f\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1715\\u171f-\\u1734\\u1740-\\u1753\\u1760-\\u176c\\u176e-\\u1770\\u1772-\\u1773\\u1780-\\u17d3\\u17d7\\u17dc-\\u17dd\\u180b-\\u180d\\u180f\\u1820-\\u1878\\u1880-\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1920-\\u192b\\u1930-\\u193b\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a1b\\u1a20-\\u1a5e\\u1a60-\\u1a7c\\u1a7f\\u1aa7\\u1ab0-\\u1ace\\u1b00-\\u1b4c\\u1b6b-\\u1b73\\u1b80-\\u1baf\\u1bba-\\u1bf3\\u1c00-\\u1c37\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1cd0-\\u1cd2\\u1cd4-\\u1cfa\\u1d00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u20d0-\\u20f0\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d7f-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2de0-\\u2dff\\u2e2f\\u3005-\\u3006\\u302a-\\u302f\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u3099-\\u309a\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua672\\ua674-\\ua67d\\ua67f-\\ua6e5\\ua6f0-\\ua6f1\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua827\\ua82c\\ua840-\\ua873\\ua880-\\ua8c5\\ua8e0-\\ua8f7\\ua8fb\\ua8fd-\\ua8ff\\ua90a-\\ua92d\\ua930-\\ua953\\ua960-\\ua97c\\ua980-\\ua9c0\\ua9cf\\ua9e0-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa36\\uaa40-\\uaa4d\\uaa60-\\uaa76\\uaa7a-\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaef\\uaaf2-\\uaaf6\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabea\\uabec-\\uabed\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe00-\\ufe0f\\ufe20-\\ufe2f\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc ''\\u2019\\-]+$",
        "patternMessage": "validation_last_name"
       }
      }
     ],
     "panel-id": "vertical_panel_ls_farmer_identity_2",
     "panel-orientation": "vertical"
    },
    {
     "widgets": [
      {
       "widget": "select",
       "widget-id": "gender",
       "widget-type": "input",
       "widget-label": "Gender",
       "widget-readonly": false,
       "widget-required": false,
       "widget-data-path": "f9c6a359-9563-5a43-b0fe-6c7e452037a3.gender",
       "widget-data-source": {
        "type": "api",
        "method": "POST",
        "params": {
         "page_size": 500,
         "attribute_id": "GENDER"
        },
        "service": "attributes",
        "endpoint": "values",
        "labelKey": "value_display",
        "valueKey": "value_code"
       }
      },
      {
       "widget": "date",
       "widget-id": "date_of_birth",
       "widget-type": "input",
       "widget-label": "Date of birth",
       "widget-readonly": false,
       "widget-required": false,
       "widget-data-path": "f9c6a359-9563-5a43-b0fe-6c7e452037a3.date_of_birth",
       "widget-data-format": {
        "calendar": "gregory",
        "dateFormat": "DD/MM/YYYY",
        "inputMethod": "picker",
        "dateConstraint": "past-only"
       },
       "widget-data-options": {
        "minDate": "1900-01-01",
        "minDateMessage": "validation_date_of_birth_min",
        "maxDate": "today",
        "maxDateMessage": "validation_date_not_future"
       },
       "widget-data-placeholder": "DD/MM/YYYY"
      },
      {
       "widget": "oan-ethiopian-twin",
       "widget-type": "input",
       "widget-label": "ethiopian_date",
       "widget-readonly": true,
       "widget-required": false,
       "widget-gregorian-field": "f9c6a359-9563-5a43-b0fe-6c7e452037a3.date_of_birth",
       "widget-twin-save": false,
       "widget-id": "date_of_birth_ethiopian_twin"
      },
      {
       "widget": "text",
       "widget-id": "mobile_number",
       "widget-type": "input",
       "widget-label": "Mobile number",
       "widget-readonly": false,
       "widget-required": false,
       "widget-data-placeholder": "e.g. 0911223344 or +251911223344",
       "widget-data-path": "f9c6a359-9563-5a43-b0fe-6c7e452037a3.mobile_number"
      },
      {
       "widget": "date",
       "widget-id": "registration_date",
       "widget-type": "input",
       "widget-label": "Registration date",
       "widget-readonly": false,
       "widget-required": false,
       "widget-data-path": "f9c6a359-9563-5a43-b0fe-6c7e452037a3.registration_date",
       "widget-data-format": {
        "calendar": "gregory",
        "dateFormat": "DD/MM/YYYY",
        "inputMethod": "picker",
        "dateConstraint": "past-only"
       },
       "widget-data-options": {
        "minDate": "1900-01-01",
        "minDateMessage": "validation_registration_date_min",
        "maxDate": "today",
        "maxDateMessage": "validation_date_not_future"
       },
       "widget-data-placeholder": "DD/MM/YYYY"
      },
      {
       "widget": "oan-ethiopian-twin",
       "widget-type": "input",
       "widget-label": "ethiopian_date",
       "widget-readonly": true,
       "widget-required": false,
       "widget-gregorian-field": "f9c6a359-9563-5a43-b0fe-6c7e452037a3.registration_date",
       "widget-twin-save": false,
       "widget-id": "registration_date_ethiopian_twin"
      }
     ],
     "panel-id": "vertical_panel_ls_farmer_identity_3",
     "panel-orientation": "vertical"
    }
   ],
   "panel-id": "horizontal_panel_ls_farmer_identity",
   "panel-orientation": "horizontal"
  }
 ],
 "section-id": "livestock_farmer_identity_section_01",
 "section-title": "Farmer",
 "section-editable": true
}',FALSE,FALSE,FALSE,FALSE),
('f9c6a359-9563-5a43-b0fe-6c7e452037a3','livestock_farmer_location_section_02','f9c6a359-9563-5a43-b0fe-6c7e452037a3',FALSE,'ls_farmer_location','Farmer location',FALSE,0,FALSE,10,'{
 "panels": [
  {
   "panels": [
    {
     "widgets": [
      {
       "widget": "geo-hierarchy",
       "widget-id": "farmer_geo_hierarchy",
       "widget-type": "input",
       "widget-label": "Administrative hierarchy",
       "widget-readonly": false,
       "widget-required": false,
       "widget-data-path": {
        "value": "f9c6a359-9563-5a43-b0fe-6c7e452037a3.geo_lowest_level_value_id",
        "hierarchy": "f9c6a359-9563-5a43-b0fe-6c7e452037a3.geo_code_hierarchy_json"
       },
       "widget-geo-layout": {"columnSpan": 1},
       "widget-data-source": {
        "type": "api",
        "method": "POST",
        "service": "master-data",
        "levelsEndpoint": "get-all-g2p-geo-levels",
        "valuesEndpoint": "geo-level-values"
       }
      }
     ],
     "panel-id": "vertical_panel_ls_farmer_location_1",
     "panel-orientation": "vertical"
    }
   ],
   "panel-id": "horizontal_panel_ls_farmer_location",
   "panel-orientation": "horizontal"
  }
 ],
 "section-title": "Farmer location"
}',FALSE,FALSE,FALSE,FALSE),
('f9c6a359-9563-5a43-b0fe-6c7e452037a3','livestock_farmer_livestock_records_section_01','997676d3-7008-59f9-b23e-613ad79bbb08',FALSE,'ls_farmer_livestock_records','Livestock records',FALSE,0,TRUE,0,'{
 "panels": [
  {
   "panels": [
    {
     "widgets": [
      {
       "widget": "dialog-table",
       "widget-id": "farmer_livestock_records_table",
       "widget-type": "dialog-table",
       "widget-label": "Livestock records",
       "widget-readonly": true,
       "widget-data-path": "997676d3-7008-59f9-b23e-613ad79bbb08.records",
       "widget-data-columns": [
        {
         "widget": "parent-lookup",
         "column-key": "functional_record_id",
         "widget-type": "input",
         "widget-label": "Record number",
         "widget-readonly": true,
         "widget-data-path": "functional_record_id",
         "oan-record-register": "livestock",
         "oan-record-rows": "997676d3-7008-59f9-b23e-613ad79bbb08.records"
        },
        {
         "widget": "date",
         "column-key": "registration_date",
         "widget-type": "input",
         "widget-label": "Registration date",
         "widget-readonly": true,
         "widget-data-path": "registration_date",
         "widget-data-format": {
          "calendar": "gregory",
          "dateFormat": "DD/MM/YYYY"
         }
        },
        {
         "widget": "parent-lookup",
         "widget-type": "input",
         "widget-label": "ethiopian_date",
         "widget-readonly": true,
         "widget-required": false,
         "widget-gregorian-field": "registration_date",
         "widget-twin-save": false,
         "column-key": "registration_date_ec",
         "widget-variant": "oan-ethiopian-twin",
         "widget-inline-label": true
        },
        {
         "widget": "text",
         "column-key": "total_animals",
         "widget-type": "input",
         "widget-label": "Total animals",
         "widget-readonly": true,
         "widget-data-path": "total_animals"
        },
        {
         "widget": "select",
         "column-key": "record_status",
         "widget-type": "input",
         "widget-label": "Record status",
         "widget-readonly": true,
         "widget-data-path": "record_status",
         "widget-data-source": {
          "type": "static",
          "options": [
           {
            "value": "ACTIVE",
            "label": "Active"
           },
           {
            "value": "INACTIVE",
            "label": "Inactive"
           },
           {
            "value": "ARCHIVED",
            "label": "Archived"
           }
          ]
         }
        }
       ],
       "widget-data-operations": {
        "add": false,
        "edit": false,
        "remove": false
       }
      }
     ],
     "panel-id": "vertical_panel_farmer_livestock_records",
     "panel-column-span": 3,
     "panel-orientation": "vertical"
    }
   ],
   "panel-id": "horizontal_panel_farmer_livestock_records",
   "panel-orientation": "horizontal"
  }
 ],
 "section-id": "livestock_farmer_livestock_records_section_01",
 "section-title": "Livestock records",
 "section-editable": false
}',FALSE,FALSE,FALSE,FALSE)
ON CONFLICT ("section_id") DO UPDATE SET "register_id" = EXCLUDED."register_id", "section_register_id" = EXCLUDED."section_register_id", "is_core_section" = EXCLUDED."is_core_section", "section_mnemonic" = EXCLUDED."section_mnemonic", "section_description" = EXCLUDED."section_description", "documents_required" = EXCLUDED."documents_required", "no_of_verifications_required" = EXCLUDED."no_of_verifications_required", "is_list" = EXCLUDED."is_list", "section_weightage" = EXCLUDED."section_weightage", "section_ui_schema" = EXCLUDED."section_ui_schema", "cr_auto_approve_for_bene_portal" = EXCLUDED."cr_auto_approve_for_bene_portal", "cr_auto_approve_for_agent_portal" = EXCLUDED."cr_auto_approve_for_agent_portal", "cr_auto_approve_for_staff_portal" = EXCLUDED."cr_auto_approve_for_staff_portal", "cr_auto_approve_for_partner" = EXCLUDED."cr_auto_approve_for_partner";

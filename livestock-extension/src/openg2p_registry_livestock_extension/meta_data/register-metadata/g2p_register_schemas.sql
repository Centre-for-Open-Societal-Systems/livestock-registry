-- g2p_register_schemas: the definitions as they are.
-- Edit the rows here. Every seed run upserts them, so an edit reaches existing
-- databases; removing a row also needs a data migration.
INSERT INTO "public"."g2p_register_schemas" ("register_id","deduplicate_schema","search_result_schema","filter_schema") VALUES
('041a9f79-2142-548a-a15b-a4c76fc9f6f7','[]','[
 {"order": 1, "field_name": "ear_tag_id", "display_label": "Ear Tag"},
 {"order": 2, "field_name": "species", "display_label": "Species"},
 {"order": 3, "field_name": "breed", "display_label": "Breed"},
 {"order": 4, "field_name": "health_status", "display_label": "Health Status"},
 {"order": 5, "field_name": "vaccination_status", "display_label": "Vaccination Status"},
 {"order": 6, "field_name": "gender", "display_label": "Sex"},
 {"order": 7, "field_name": "secondary_identifier", "display_label": "Secondary Identifier"}
]','[
 {
  "order": 1,
  "field_name": "species",
  "filter_type": "select",
  "display_label": "Species",
  "allowed_operators": ["eq"]
 },
 {
  "order": 2,
  "field_name": "health_status",
  "filter_type": "select",
  "display_label": "Health Status",
  "allowed_operators": ["eq"]
 },
 {
  "order": 3,
  "field_name": "vaccination_status",
  "filter_type": "select",
  "display_label": "Vaccination Status",
  "allowed_operators": ["eq"]
 }
]'),
('192c08b0-5403-5167-968a-2676d4af2879','[]','[
 {"order": 1, "field_name": "ear_tag_id", "display_label": "Ear tag"},
 {"order": 2, "field_name": "event_type", "display_label": "Event type"},
 {"order": 3, "field_name": "breeding_date", "display_label": "Breeding date"},
 {"order": 4, "field_name": "outcome", "display_label": "Outcome"}
]','[
 {
  "order": 1,
  "field_name": "event_type",
  "filter_type": "select",
  "display_label": "Event type",
  "allowed_operators": ["eq"]
 },
 {
  "order": 2,
  "field_name": "outcome",
  "filter_type": "select",
  "display_label": "Outcome",
  "allowed_operators": ["eq"]
 }
]'),
('51c1f6d6-856a-5e2f-84e9-ff5abdc4fb75','[]','[
 {"order": 1, "field_name": "ear_tag_id", "display_label": "Ear tag"},
 {"order": 2, "field_name": "vaccine_type", "display_label": "Vaccine"},
 {"order": 3, "field_name": "vaccination_date", "display_label": "Vaccinated on"},
 {"order": 4, "field_name": "next_due_date", "display_label": "Next due"}
]','[
 {
  "order": 1,
  "field_name": "vaccine_type",
  "filter_type": "select",
  "display_label": "Vaccine",
  "allowed_operators": ["eq"]
 }
]'),
('5cdf80bf-0cdb-53e4-a4cf-71927f809250','[]','[
 {"order": 1, "field_name": "vaccine_name", "display_label": "Vaccine"},
 {"order": 2, "field_name": "species", "display_label": "Species"},
 {"order": 3, "field_name": "interval_days", "display_label": "Interval (days)"}
]','[
 {
  "order": 1,
  "field_name": "species",
  "filter_type": "select",
  "display_label": "Species",
  "allowed_operators": ["eq"]
 }
]'),
('6a3699f0-4b17-5d0d-b8b3-4822bfdab7aa','[]','[
 {"order": 1, "field_name": "event_timestamp", "display_label": "Timestamp"},
 {"order": 2, "field_name": "action_type", "display_label": "Action"},
 {"order": 3, "field_name": "user_name", "display_label": "User"},
 {"order": 4, "field_name": "res_model", "display_label": "Model"},
 {"order": 5, "field_name": "animal_id", "display_label": "Animal ID"}
]','[
 {
  "order": 1,
  "field_name": "action_type",
  "filter_type": "select",
  "display_label": "Action",
  "allowed_operators": ["eq"]
 }
]'),
('76811bf6-07df-5ed4-9466-13b782f627fe','[]','[
 {"order": 1, "field_name": "ear_tag_id", "display_label": "Ear tag"},
 {"order": 2, "field_name": "event_type", "display_label": "Event type"},
 {"order": 3, "field_name": "event_date", "display_label": "Event date"},
 {"order": 4, "field_name": "cause", "display_label": "Cause"}
]','[
 {
  "order": 1,
  "field_name": "event_type",
  "filter_type": "select",
  "display_label": "Event type",
  "allowed_operators": ["eq"]
 },
 {"order": 2, "field_name": "cause", "filter_type": "select", "display_label": "Cause", "allowed_operators": ["eq"]}
]'),
('997676d3-7008-59f9-b23e-613ad79bbb08','[
 {"weight": 0.35, "field_name": "farmer_id", "match_type": "exact"},
 {"weight": 0.35, "field_name": "fayda_fan_id", "match_type": "exact"},
 {"weight": 0.2, "field_name": "farmer_name", "match_type": "fuzzy", "similarity_threshold": 0.8},
 {"weight": 0.1, "field_name": "woreda", "match_type": "exact"}
]','[
 {"order": 1, "field_name": "farmer_id", "display_label": "Farmer ID"},
 {"order": 2, "field_name": "fayda_fan_id", "display_label": "Fayda FAN"},
 {"order": 3, "field_name": "fayda_fin", "display_label": "Fayda FIN"},
 {"order": 4, "field_name": "region", "display_label": "Region"},
 {"order": 5, "field_name": "zone", "display_label": "Zone"},
 {"order": 6, "field_name": "woreda", "display_label": "Woreda"},
 {"order": 7, "field_name": "kebele", "display_label": "Kebele"},
 {"order": 8, "field_name": "total_animals", "display_label": "Total livestock"},
 {"order": 9, "field_name": "status", "display_label": "Status"},
 {"order": 10, "field_name": "state", "display_label": "Approval stage"}
]','[
 {
  "order": 1,
  "field_name": "state",
  "filter_type": "select",
  "display_label": "Approval stage",
  "allowed_operators": ["eq"]
 },
 {"order": 2, "field_name": "status", "filter_type": "select", "display_label": "Status", "allowed_operators": ["eq"]},
 {
  "order": 3,
  "field_name": "source_system",
  "filter_type": "select",
  "display_label": "Source system",
  "allowed_operators": ["eq"]
 }
]'),
('a40e4a02-1b82-5b31-89df-71624bd96545','[]','[
 {"order": 1, "field_name": "ear_tag_id", "display_label": "Ear tag"},
 {"order": 2, "field_name": "event_type", "display_label": "Event type"},
 {"order": 3, "field_name": "disease_type", "display_label": "Disease"},
 {"order": 4, "field_name": "date_onset", "display_label": "Onset"}
]','[
 {
  "order": 1,
  "field_name": "event_type",
  "filter_type": "select",
  "display_label": "Event type",
  "allowed_operators": ["eq"]
 },
 {
  "order": 2,
  "field_name": "is_notifiable",
  "filter_type": "select",
  "display_label": "Notifiable",
  "allowed_operators": ["eq"]
 }
]'),
('b853f1db-6dd6-5b16-a0d8-25a8524142e6','[]','[
 {"order": 1, "field_name": "ear_tag_id", "display_label": "Old ear tag"},
 {"order": 2, "field_name": "new_ear_tag_id", "display_label": "New ear tag"},
 {"order": 3, "field_name": "reason", "display_label": "Reason"},
 {"order": 4, "field_name": "retag_date", "display_label": "Date of retagging"}
]','[
 {"order": 1, "field_name": "reason", "filter_type": "select", "display_label": "Reason", "allowed_operators": ["eq"]}
]'),
('f9c6a359-9563-5a43-b0fe-6c7e452037a3','[
 {"weight": 0.35, "field_name": "fayda_fan_id", "match_type": "exact"},
 {"weight": 0.3, "field_name": "farmer_id", "match_type": "exact"},
 {"weight": 0.2, "field_name": "first_name", "match_type": "fuzzy", "similarity_threshold": 0.8},
 {"weight": 0.15, "field_name": "last_name", "match_type": "fuzzy", "similarity_threshold": 0.8}
]','[
 {"order": 1, "field_name": "functional_record_id", "display_label": "Farmer ID"},
 {"order": 2, "field_name": "farmer_name", "display_label": "Farmer name"},
 {"order": 3, "field_name": "farmer_id", "display_label": "Farmer code"},
 {"order": 4, "field_name": "fayda_fan_id", "display_label": "Fayda FAN"},
 {"order": 5, "field_name": "fayda_fin", "display_label": "Fayda FIN"},
 {"order": 6, "field_name": "status", "display_label": "Status"}
]','[
 {"order": 1, "field_name": "status", "filter_type": "select", "display_label": "Status", "allowed_operators": ["eq"]},
 {"order": 2, "field_name": "gender", "filter_type": "select", "display_label": "Gender", "allowed_operators": ["eq"]}
]')
ON CONFLICT ("register_id") DO UPDATE SET "deduplicate_schema" = EXCLUDED."deduplicate_schema", "search_result_schema" = EXCLUDED."search_result_schema", "filter_schema" = EXCLUDED."filter_schema";

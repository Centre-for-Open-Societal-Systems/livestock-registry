-- Each register and artifact keeps one approval binding, on the default policy key.

-- Native policy resolution requires exactly one binding per effective scope.
-- The Livestock and Farmer change-request bindings and the Livestock intake binding
-- use the default fixed-reviewer policies, with no approval context fields.
UPDATE "public".g2p_registry_awe_policy_configurations c
SET policy_key=m.policy_key,context_field_names=NULL
FROM (VALUES
('997676d3-7008-59f9-b23e-613ad79bbb08','change_request','registry.change_request.livestock.default'),
('f9c6a359-9563-5a43-b0fe-6c7e452037a3','change_request','registry.change_request.livestock-farmer.default'),
('997676d3-7008-59f9-b23e-613ad79bbb08','intake_form','registry.intake_form.livestock.default')) m(register_id,artifact,policy_key)
WHERE c.register_id=m.register_id AND regexp_replace(c.policy_type,'^registry[.]','')=m.artifact
  -- The verified-update binding of the Farmer identity section is meant to differ.
  AND c.policy_key IS DISTINCT FROM 'registry.change_request.livestock-farmer.verified-update-skips-review'
  AND (c.policy_key IS DISTINCT FROM m.policy_key OR c.context_field_names IS NOT NULL);

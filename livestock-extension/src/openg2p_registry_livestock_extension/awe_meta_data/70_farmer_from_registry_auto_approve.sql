-- Intake policy for a Farmer taken from the Farmer registry's search answer: no human review.
-- The answer is already signed by the Farmer registry, consent-filtered and checked against the Livestock
-- registry's partner list before it reaches the pipeline, so the intake is approved by the workflow engine
-- itself. Both stages carry a skip_if rule that is always true; when every stage is skipped the engine
-- approves the request ("all_stages_skipped") and sends the usual request_approved callback.
-- To require a person again, point the form's binding in
-- meta_data/zz-oan/96a_farmer_from_registry_search.sql at registry.intake_form.livestock.default.
INSERT INTO public.approval_policy (id,policy_key,version,name,description,status,artifact_type,created_by,forbid_self_approval,forbid_repeat_approvers,created_at,updated_at) VALUES
('f84f9302-10cb-5514-814e-427ccfae8106','registry.intake_form.livestock-farmer.auto-approve',1,'Farmer from Farmer registry - auto approve','Intake of a Farmer the Farmer registry answered for; approved without review','active','registry.intake_form','seed',FALSE,FALSE,NOW(),NOW())
ON CONFLICT (policy_key,version) DO NOTHING;

INSERT INTO public.approval_stage (id,policy_id,stage_order,name,mode,mode_value,sla_hours,parallel_group,skip_if,on_empty,on_breach,escalation_rules_json,created_at,updated_at)
SELECT v.id,p.id,v.stage_order,v.name,'any-n',1,CAST(NULL AS integer),CAST(NULL AS integer),CAST('{"==": [1, 1]}' AS json),'block',CAST(NULL AS integer),'null',NOW(),NOW()
FROM (VALUES
('fcbf8a4e-e1e8-58b2-a492-4dd49b782903','registry.intake_form.livestock-farmer.auto-approve',1,'Auto approval'),
('04b702f3-834a-508d-a0d9-a957ddf677ac','registry.intake_form.livestock-farmer.auto-approve',2,'Second approval')) AS v(id,policy_key,stage_order,name)
JOIN public.approval_policy p ON p.policy_key=v.policy_key AND p.version=1
WHERE NOT EXISTS (SELECT 1 FROM public.approval_stage s WHERE s.policy_id=p.id AND s.stage_order=v.stage_order)
ON CONFLICT (id) DO NOTHING;

INSERT INTO public.approver_rule (id,stage_id,rule_type,rule_value,kind,required,created_at,updated_at)
SELECT v.id,s.id,'user',v.rule_value::json,'approver',FALSE,NOW(),NOW()
FROM (VALUES
('f25daac3-7d02-5f8e-8eef-743679d5e692','registry.intake_form.livestock-farmer.auto-approve',1,'{"user_id": "admin"}'),
('d4ac5696-7e56-579b-b44e-fdb9fa0b951e','registry.intake_form.livestock-farmer.auto-approve',2,'{"user_id": "admin"}')) AS v(id,policy_key,stage_order,rule_value)
JOIN public.approval_policy p ON p.policy_key=v.policy_key AND p.version=1
JOIN public.approval_stage s ON s.policy_id=p.id AND s.stage_order=v.stage_order
WHERE NOT EXISTS (SELECT 1 FROM public.approver_rule r WHERE r.stage_id=s.id AND r.rule_type='user' AND r.rule_value::text=v.rule_value)
ON CONFLICT (id) DO NOTHING;

-- Optional policy for Farmer-reference change requests: the default two human
-- stages, except that an UPDATE which came from the verified Farmer registry is
-- approved without review. Each stage carries the same skip_if rule (JSONLogic
-- over the request context); when every stage is skipped the workflow engine
-- approves the request itself ("all_stages_skipped") and sends the usual
-- request_approved callback. An ADD, or anything unverified, is never skipped.
--
-- The identity section's binding (meta_data/zz-oan/96b_farmer_update_from_registry.sql) names it. The pipeline
-- supplies change_type and source (pipeline_change_request.py): source is "farmer-registry" only for a message
-- signed by the Farmer Registry's own key (partner PARTNER_FARMER_REGISTRY). A staff edit, or a notice the
-- connector signed itself, has no such source and still goes to the two officer stages.
-- THE SWITCH for how many levels of approval a ministry wants: edit this policy's stages in the AWE policy
-- editor (a stage with no skip_if is always required, so registry updates then wait for it too), or point the
-- binding at registry.change_request.livestock-farmer.default (two officer stages, awe_meta_data/20, 30), or at
-- any policy built in the editor. An active policy version is immutable: change it with a new version.
INSERT INTO public.approval_policy (id,policy_key,version,name,description,status,artifact_type,created_by,forbid_self_approval,forbid_repeat_approvers,created_at,updated_at) VALUES
('2cc299bb-a012-52a3-aac3-e8cf4f0f6a8d','registry.change_request.livestock-farmer.verified-update-skips-review',1,'Farmer reference change request - verified updates skip review','Default two human stages; an UPDATE from the verified Farmer registry skips both','active','registry.change_request','seed',FALSE,FALSE,NOW(),NOW())
ON CONFLICT (policy_key,version) DO NOTHING;

INSERT INTO public.approval_stage (id,policy_id,stage_order,name,mode,mode_value,sla_hours,parallel_group,skip_if,on_empty,on_breach,escalation_rules_json,created_at,updated_at)
SELECT v.id,p.id,v.stage_order,v.name,'any-n',1,CAST(NULL AS integer),CAST(NULL AS integer),CAST('{"and": [{"==": [{"var": "change_type"}, "UPDATE"]}, {"==": [{"var": "source"}, "farmer-registry"]}]}' AS json),'block',CAST(NULL AS integer),'null',NOW(),NOW()
FROM (VALUES
('55b581f9-990c-54c4-995d-8281d89b189e','registry.change_request.livestock-farmer.verified-update-skips-review',1,'Stage 1 officers'),
('cd283807-6a41-5694-83f2-dc3510842cf3','registry.change_request.livestock-farmer.verified-update-skips-review',2,'Stage 2 officers')) AS v(id,policy_key,stage_order,name)
JOIN public.approval_policy p ON p.policy_key=v.policy_key AND p.version=1
WHERE NOT EXISTS (SELECT 1 FROM public.approval_stage s WHERE s.policy_id=p.id AND s.stage_order=v.stage_order)
ON CONFLICT (id) DO NOTHING;

INSERT INTO public.approver_rule (id,stage_id,rule_type,rule_value,kind,required,created_at,updated_at)
SELECT v.id,s.id,'user',v.rule_value::json,'approver',FALSE,NOW(),NOW()
FROM (VALUES
('11d2497f-e49f-531a-84f8-852af183f908','registry.change_request.livestock-farmer.verified-update-skips-review',1,'{"user_id": "alex.carter"}'),
('56ca0724-55bf-5a66-9b95-db752276cb22','registry.change_request.livestock-farmer.verified-update-skips-review',1,'{"user_id": "admin"}'),
('236013f3-55cc-53d1-a3ae-8bfa83511357','registry.change_request.livestock-farmer.verified-update-skips-review',2,'{"user_id": "nina.patel"}'),
('1c5bfee3-91f9-5a6a-93b5-06db6eb48927','registry.change_request.livestock-farmer.verified-update-skips-review',2,'{"user_id": "admin"}')) AS v(id,policy_key,stage_order,rule_value)
JOIN public.approval_policy p ON p.policy_key=v.policy_key AND p.version=1
JOIN public.approval_stage s ON s.policy_id=p.id AND s.stage_order=v.stage_order
WHERE NOT EXISTS (SELECT 1 FROM public.approver_rule r WHERE r.stage_id=s.id AND r.rule_type='user' AND r.rule_value::text=v.rule_value)
ON CONFLICT (id) DO NOTHING;

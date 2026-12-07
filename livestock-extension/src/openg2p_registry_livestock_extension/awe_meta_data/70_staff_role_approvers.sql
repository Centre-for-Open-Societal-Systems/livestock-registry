-- Staff roles approve, as the OpenG2P registry roles describe: the validator of a
-- record verifies it (stage 1) and the Data Supervisor approves the verified
-- record (stage 2). A Keycloak client role grants nothing in the approval
-- workflow engine by itself: AWE assigns a stage's tasks only to the users its
-- approver rules resolve. These `role` rules make AWE assign each stage to the
-- users who hold the role on this registry's staff portal client, looked up when
-- the stage starts (the engine's awe-admin-resolver service account reads them).
--
--   change requests:    Data Validator, then Data Supervisor
--   intake submissions: Intake Validator, then Data Supervisor
--
-- The named officer and admin rules stay; a stage still completes on one decision
-- (any-n, 1). Insert-only: stages, policies and other rules are not changed, and
-- tasks already open keep the approvers they were given when their stage started.
INSERT INTO public.approver_rule (id,stage_id,rule_type,rule_value,kind,required,created_at,updated_at)
SELECT v.id,s.id,'role',v.rule_value::json,'approver',FALSE,NOW(),NOW()
FROM (VALUES
('52c21fb8-7146-5093-b27d-5267d6b077fb','registry.change_request.livestock.default',1,'{"role": "Data Validator", "client": "livestock-registry-staff-portal"}'),
('8b47fd24-a221-5fb7-bf6f-616fdfdfd63e','registry.change_request.livestock.default',2,'{"role": "Data Supervisor", "client": "livestock-registry-staff-portal"}'),
('e7e7237d-5ca5-5963-abdb-be70767058ff','registry.change_request.livestock-farmer.default',1,'{"role": "Data Validator", "client": "livestock-registry-staff-portal"}'),
('28cf4c61-6286-523a-9f2d-929ab40bf864','registry.change_request.livestock-farmer.default',2,'{"role": "Data Supervisor", "client": "livestock-registry-staff-portal"}'),
('77ccccf6-e8a1-54a7-9551-b63d7d2aed07','registry.intake_form.livestock.default',1,'{"role": "Intake Validator", "client": "livestock-registry-staff-portal"}'),
('656c59f0-9e9b-54ef-bf5e-b662ce94b281','registry.intake_form.livestock.default',2,'{"role": "Data Supervisor", "client": "livestock-registry-staff-portal"}'),
('cd43e591-8ce4-516e-bd88-73495d8765b7','registry.change_request.livestock-farmer.verified-update-skips-review',1,'{"role": "Data Validator", "client": "livestock-registry-staff-portal"}'),
('00095a70-d22b-5477-8101-119735a81ac6','registry.change_request.livestock-farmer.verified-update-skips-review',2,'{"role": "Data Supervisor", "client": "livestock-registry-staff-portal"}')) AS v(id,policy_key,stage_order,rule_value)
JOIN public.approval_policy p ON p.policy_key=v.policy_key AND p.version=1
JOIN public.approval_stage s ON s.policy_id=p.id AND s.stage_order=v.stage_order
WHERE NOT EXISTS (SELECT 1 FROM public.approver_rule r WHERE r.stage_id=s.id AND r.rule_type='role' AND r.rule_value::text=v.rule_value)
ON CONFLICT (id) DO NOTHING;

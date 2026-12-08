-- Patch for already-seeded environments: the Animal ID of an audited change
-- (G2PAuditLog.animal_id, models/audit_log.py), written by audit_snapshot.py on
-- every audited change and shown and searched in the audit log. A fresh install
-- gets the column from the model; an existing database gets it here, on the
-- register, its history and the intake tables. Without it every approval that
-- writes an audit snapshot fails on the missing column (see 0001). Safe to
-- re-run (ADD COLUMN IF NOT EXISTS).

ALTER TABLE g2p_register_audit_logs
    ADD COLUMN IF NOT EXISTS animal_id VARCHAR;

ALTER TABLE g2p_register_history_audit_logs
    ADD COLUMN IF NOT EXISTS animal_id VARCHAR;

ALTER TABLE g2p_intake_form_audit_logs
    ADD COLUMN IF NOT EXISTS animal_id VARCHAR;

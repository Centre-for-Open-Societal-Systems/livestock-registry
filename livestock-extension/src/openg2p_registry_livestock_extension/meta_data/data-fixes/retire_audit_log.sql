-- The Audit Log screen is removed. db-seed only inserts and updates, so a database that already has the screen
-- keeps these rows, and the platform then finds no class for the register wherever it loads a Livestock record
-- with its child registers. Only the screen's metadata goes: the audit tables and their rows are kept.
-- Safe to run again and on a fresh install, where no row matches.
BEGIN;
DELETE FROM g2p_register_ui_tab_sections WHERE tab_section_id = '0083d17f-86f0-5b7b-a14b-b98c8d58035f';
DELETE FROM g2p_register_ui_tabs WHERE tab_id = 'livestock_import_batch_tab';
DELETE FROM g2p_register_sections WHERE section_id = 'livestock_audit_log_details_section_01';
DELETE FROM g2p_register_schemas WHERE register_id = '6a3699f0-4b17-5d0d-b8b3-4822bfdab7aa';
DELETE FROM g2p_register_definitions WHERE register_id = '6a3699f0-4b17-5d0d-b8b3-4822bfdab7aa';
COMMIT;

-- Rows the worker left in PROCESSING: it could not record its own failure (database connections shared between
-- the event loops of its tasks), and nothing picks such a row up again. Both kinds are written in one
-- transaction, so one still in PROCESSING has applied nothing and is safe to run again. The hour leaves alone what a
-- worker may be running now; timestamps are stored in UTC.
UPDATE incoming_classified_data SET ingestion_status = 'PENDING'
 WHERE ingestion_status = 'PROCESSING'
   AND COALESCE(transformation_date_time, classified_date_time) < (now() AT TIME ZONE 'UTC') - interval '1 hour';

UPDATE g2p_intake_form_submissions SET register_ingest_process_status = 'PENDING'
 WHERE register_ingest_process_status = 'PROCESSING'
   AND register_ingest_processed_timestamp < (now() AT TIME ZONE 'UTC') - interval '1 hour';

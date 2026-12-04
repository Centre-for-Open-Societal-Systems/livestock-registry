-- Add-only native outgestion compatibility for existing registry databases.
-- Topic IDs, source contracts and WebSub delivery checkpoints are preserved.
DO $native_compat$
BEGIN
  IF to_regclass('public.outgoing_topics') IS NOT NULL THEN
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns
        WHERE table_schema='public' AND table_name='outgoing_topics' AND column_name='topic_type') THEN
      IF EXISTS (SELECT 1 FROM public.outgoing_topics WHERE register_id IS NULL) THEN
        RAISE EXCEPTION 'Legacy outgoing topics require an explicit register/partner migration';
      END IF;
      ALTER TABLE public.outgoing_topics ADD COLUMN IF NOT EXISTS topic_type varchar NOT NULL DEFAULT 'REGISTER';
      ALTER TABLE public.outgoing_topics ALTER COLUMN topic_type DROP DEFAULT;
    END IF;
    ALTER TABLE public.outgoing_topics ADD COLUMN IF NOT EXISTS partner_id varchar;
  END IF;
END;
$native_compat$;

-- A farmer without a Fayda ID is referenced by the Farmer ID alone, so the
-- Farmer reference ledger's uid is optional. Its unique constraint stays: NULLs
-- never collide. Idempotent; inverse: ALTER COLUMN uid SET NOT NULL (only while
-- every row still has a uid).
DO $farmer_reference_uid$
BEGIN
  IF to_regclass('g2p_farmer_references') IS NOT NULL AND EXISTS (
      SELECT 1 FROM information_schema.columns
      WHERE table_name = 'g2p_farmer_references' AND column_name = 'uid'
        AND table_schema = current_schema() AND is_nullable = 'NO') THEN
    ALTER TABLE g2p_farmer_references ALTER COLUMN uid DROP NOT NULL;
  END IF;
END;
$farmer_reference_uid$;

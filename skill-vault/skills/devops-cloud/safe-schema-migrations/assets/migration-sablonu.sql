-- Migration: YYYYMMDDHHMMSS_descriptive_name
-- Description: one logical change, stated in one sentence
-- Phase: expand | backfill | migrate | contract | standalone
-- Engine: PostgreSQL (adapt syntax for other engines)
--
-- If the tool wraps files in a transaction, move any CREATE INDEX CONCURRENTLY
-- or COMMIT-in-loop statements to their own non-transactional file.

-- ============================================================================
-- UP
-- ============================================================================
SET lock_timeout = '5s';

-- Step 1: create or alter (idempotent where the tool may re-run the file)
CREATE TABLE IF NOT EXISTS table_name (
  id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  reference_id bigint NOT NULL,
  name        text NOT NULL,
  created_at  timestamptz NOT NULL DEFAULT now(),
  updated_at  timestamptz NOT NULL DEFAULT now()
);

-- Step 2: foreign key without a long lock, validated separately
ALTER TABLE table_name
  ADD CONSTRAINT fk_table_name_reference
  FOREIGN KEY (reference_id) REFERENCES other_table (id)
  ON DELETE CASCADE NOT VALID;      -- state the delete behavior on purpose
-- ALTER TABLE table_name VALIDATE CONSTRAINT fk_table_name_reference;  -- next step or file

-- Step 3: index the foreign key (own non-transactional file for CONCURRENTLY on existing tables)
-- CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_table_name_reference_id ON table_name (reference_id);

-- Data changes (DML) belong to a separate migration file, not here.

-- ============================================================================
-- DOWN  (development and tests; production reverts with a new forward migration)
-- If it cannot be reversed without losing information, replace this block with:
--   IRREVERSIBLE: <what is destroyed and why a faithful down is impossible>
-- ============================================================================
-- DROP INDEX IF EXISTS idx_table_name_reference_id;
-- ALTER TABLE table_name DROP CONSTRAINT IF EXISTS fk_table_name_reference;
-- DROP TABLE IF EXISTS table_name;

-- ============================================================================
-- VALIDATION (run after UP; record results in the PR)
-- ============================================================================
-- SELECT to_regclass('table_name') IS NOT NULL AS table_exists;
-- SELECT count(*) AS orphans FROM table_name t LEFT JOIN other_table o ON o.id = t.reference_id WHERE o.id IS NULL;
-- SELECT indexname FROM pg_indexes WHERE tablename = 'table_name';
-- SELECT conname, convalidated FROM pg_constraint WHERE conrelid = 'table_name'::regclass;

-- ============================================================================
-- NOTES
-- ============================================================================
-- Estimated duration:   <seconds on N rows, measured on a production-shaped copy>
-- Requires downtime:    yes | no
-- Locks taken:          <statement: lock level, expected hold time>
-- Reversible:           yes | no (why)
-- Down tested (up-down-up): yes | no | n/a
-- Follow-up migration:  <contract step, planned release>

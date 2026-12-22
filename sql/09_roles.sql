-- Member 1: group roles and grants. Login users are created by scripts/setup.sh.
DO $$
DECLARE r text;
BEGIN
    FOREACH r IN ARRAY ARRAY['analyst', 'reviewer', 'importer'] LOOP
        IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = r) THEN
            EXECUTE format('CREATE ROLE %I NOLOGIN', r);
        END IF;
    END LOOP;
END $$;

REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO analyst, reviewer, importer;

GRANT SELECT ON market, commodity, price_observation, monthly_price,
                review_case, case_audit, v_case_status TO analyst, reviewer;

GRANT INSERT (observation_id, reason, priority, is_test) ON review_case TO reviewer;
GRANT UPDATE (status, decision, decision_reason) ON review_case TO reviewer;

GRANT SELECT, INSERT ON market, commodity, price_observation,
                        import_run, import_rejection TO importer;
GRANT UPDATE (loaded, unchanged, rejected) ON import_run TO importer;
REVOKE EXECUTE ON FUNCTION refresh_monthly() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION refresh_monthly() TO importer;

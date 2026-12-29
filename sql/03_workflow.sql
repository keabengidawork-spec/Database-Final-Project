-- Member 5: review cases and audit.

-- One row: one review case on one observation.
CREATE TABLE IF NOT EXISTS review_case (
    case_id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    observation_id  bigint NOT NULL REFERENCES price_observation,
    reason          text NOT NULL CHECK (btrim(reason) <> ''),
    priority        text NOT NULL DEFAULT 'normal' CHECK (priority IN ('normal', 'high')),
    status          text NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'resolved')),
    decision        text CHECK (decision IN ('Keep', 'Follow up', 'Insufficient evidence')),
    decision_reason text CHECK (btrim(decision_reason) <> ''),
    is_test         boolean NOT NULL DEFAULT false,
    opened_by       text NOT NULL DEFAULT current_user,
    opened_at       timestamptz NOT NULL DEFAULT now(),
    CHECK ((status = 'open' AND decision IS NULL AND decision_reason IS NULL)
        OR (status = 'resolved' AND decision IS NOT NULL AND decision_reason IS NOT NULL))
);

CREATE UNIQUE INDEX IF NOT EXISTS one_open_case
    ON review_case (observation_id) WHERE status = 'open';

-- One row: the resolution of one case.
CREATE TABLE IF NOT EXISTS case_audit (
    audit_id    bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    case_id     bigint NOT NULL UNIQUE REFERENCES review_case,
    reviewer    text NOT NULL,
    decision    text NOT NULL,
    reason      text NOT NULL,
    resolved_at timestamptz NOT NULL DEFAULT now()
);

CREATE OR REPLACE FUNCTION audit_resolution() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, pg_temp AS $$
BEGIN
    IF OLD.status = 'resolved' THEN
        RAISE EXCEPTION 'case % is already resolved', OLD.case_id;
    END IF;
    IF NEW.status = 'resolved' THEN
        -- session_user: the login that connected, not the function owner
        INSERT INTO case_audit (case_id, reviewer, decision, reason)
        VALUES (NEW.case_id, session_user, NEW.decision, NEW.decision_reason);
    END IF;
    RETURN NEW;
END $$;

CREATE OR REPLACE TRIGGER review_case_audit
    BEFORE UPDATE ON review_case
    FOR EACH ROW EXECUTE FUNCTION audit_resolution();

CREATE OR REPLACE VIEW v_case_status AS
SELECT c.case_id, c.observation_id, k.market, m.commodity, p.price_date, p.price,
       c.priority, c.status, c.reason, c.decision, c.decision_reason,
       c.opened_at, a.reviewer, a.resolved_at, c.is_test
FROM review_case c
JOIN price_observation p USING (observation_id)
JOIN market k USING (market_id)
JOIN commodity m USING (commodity_id)
LEFT JOIN case_audit a USING (case_id);

-- Member 3: monthly summaries.

CREATE MATERIALIZED VIEW IF NOT EXISTS monthly_price AS
SELECT commodity_id, unit, pricetype, currency, priceflag, market_id,
       date_trunc('month', price_date::timestamp)::date AS month,
       avg(price) AS price,
       count(*) AS n,
       array_agg(observation_id ORDER BY observation_id) AS observation_ids
FROM price_observation
GROUP BY 1, 2, 3, 4, 5, 6, 7;

-- Runs with the owner's rights so the importer role can refresh.
CREATE OR REPLACE FUNCTION refresh_monthly() RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, pg_temp AS $$
BEGIN
    REFRESH MATERIALIZED VIEW monthly_price;
END $$;

-- One row per market and month with a qualifying price.
CREATE OR REPLACE FUNCTION series_monthly(
    p_commodity int, p_unit text, p_type text, p_currency text,
    p_flags text[], p_start date, p_end date)
RETURNS TABLE (market_id int, month date, price numeric, flags text, observation_ids text)
LANGUAGE sql STABLE AS $$
    SELECT m.market_id, m.month,
           round(sum(m.price * m.n) / sum(m.n), 4),
           string_agg(m.priceflag, '; ' ORDER BY m.priceflag),
           string_agg(array_to_string(m.observation_ids, ','), ',')
    FROM monthly_price m
    WHERE m.commodity_id = p_commodity AND m.unit = p_unit AND m.pricetype = p_type
      AND m.currency = p_currency AND m.priceflag = ANY (p_flags)
      AND m.month BETWEEN p_start AND p_end
    GROUP BY m.market_id, m.month
$$;

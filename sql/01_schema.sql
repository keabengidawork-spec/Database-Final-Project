-- Member 2: core tables. Safe to run repeatedly.

-- One row: one market in the WFP market directory.
CREATE TABLE IF NOT EXISTS market (
    market_id   integer PRIMARY KEY,
    market      text NOT NULL CHECK (market <> ''),
    countryiso3 char(3) NOT NULL,
    admin1      text,
    admin2      text,
    latitude    numeric CHECK (latitude BETWEEN -90 AND 90),
    longitude   numeric CHECK (longitude BETWEEN -180 AND 180)
);

-- One row: one commodity (or other series item) with its source ID.
CREATE TABLE IF NOT EXISTS commodity (
    commodity_id integer PRIMARY KEY,
    commodity    text NOT NULL CHECK (commodity <> ''),
    category     text NOT NULL
);

-- One row: one import execution.
CREATE TABLE IF NOT EXISTS import_run (
    run_id     bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_at     timestamptz NOT NULL DEFAULT now(),
    price_file text NOT NULL,
    sha256     char(64) NOT NULL,
    loaded     integer NOT NULL DEFAULT 0,
    unchanged  integer NOT NULL DEFAULT 0,
    rejected   integer NOT NULL DEFAULT 0
);

-- One row: one rejected input line of one run.
CREATE TABLE IF NOT EXISTS import_rejection (
    run_id  bigint NOT NULL REFERENCES import_run,
    source  text NOT NULL,
    line_no integer NOT NULL,
    reason  text NOT NULL,
    PRIMARY KEY (run_id, source, line_no)
);

-- One row: one recorded price of one series at one market on one date.
CREATE TABLE IF NOT EXISTS price_observation (
    observation_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    price_date     date NOT NULL,
    market_id      integer NOT NULL REFERENCES market,
    commodity_id   integer NOT NULL REFERENCES commodity,
    unit           text NOT NULL,
    pricetype      text NOT NULL,
    currency       text NOT NULL,
    priceflag      text NOT NULL,
    price          numeric NOT NULL CHECK (price >= 0),
    usdprice       numeric CHECK (usdprice >= 0),
    run_id         bigint NOT NULL REFERENCES import_run,
    UNIQUE (price_date, market_id, commodity_id, unit, pricetype, currency)
);

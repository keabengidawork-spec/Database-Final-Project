"""Connection helper. Uses DATABASE_URL, or the standard PG* variables."""
import os
import psycopg
from psycopg.rows import dict_row


def connect(**kwargs):
    return psycopg.connect(os.environ.get("DATABASE_URL", ""), row_factory=dict_row, **kwargs)

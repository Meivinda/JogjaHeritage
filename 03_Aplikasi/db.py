
import os
from functools import lru_cache

import geopandas as gpd
import pandas as pd
import streamlit as st

from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

_engine = None


def get_setting(name, default=None):
    """Environment variables take priority over Streamlit secrets."""

    value = os.getenv(name)
    if value and value.strip():
        return value

    aliases = {
        "PGHOST": ("host",),
        "PGPORT": ("port",),
        "PGDATABASE": ("database", "dbname"),
        "PGUSER": ("user", "username"),
        "PGPASSWORD": ("password",),
    }

    try:
        if name in st.secrets:
            return st.secrets[name]

        postgres = st.secrets.get("postgres", {})

        for key in aliases.get(name, ()):
            value = postgres.get(key)
            if value is not None and str(value).strip():
                return value
    except Exception:
        pass

    return default


def database_config():
    password = get_setting("PGPASSWORD")

    if not password:
        raise RuntimeError(
            "Password database belum dikonfigurasi. "
            "Periksa .streamlit/secrets.toml."
        )

    try:
        port = int(get_setting("PGPORT", "5432"))
    except (ValueError, TypeError) as exc:
        raise RuntimeError("PGPORT harus berupa angka.") from exc

    return {
        "username": get_setting("PGUSER", "geoserver_user"),
        "password": str(password),
        "host": get_setting("PGHOST", "localhost"),
        "port": port,
        "database": get_setting(
            "PGDATABASE", "jogjaheritage_v2"
        ),
    }


def engine():
    global _engine

    if _engine is None:
        config = database_config()

        url = URL.create(
            "postgresql+psycopg",
            username=config["username"],
            password=config["password"],
            host=config["host"],
            port=config["port"],
            database=config["database"],
        )

        _engine = create_engine(
            url,
            pool_pre_ping=True,
            pool_recycle=1800,
            pool_size=5,
            max_overflow=10,
            connect_args={"connect_timeout": 8},
        )

    return _engine


def reset_engine():
    global _engine

    if _engine is not None:
        _engine.dispose()
        _engine = None

    kolom.cache_clear()


def cek_koneksi():
    sql = text("""
        SELECT
            current_database() AS database,
            current_user AS username,
            version() AS postgres_version,
            postgis_full_version() AS postgis_version
    """)

    with engine().connect() as conn:
        return dict(conn.execute(sql).mappings().one())


def df(sql: str, params: dict | None = None):
    with engine().connect() as conn:
        return pd.read_sql_query(
            text(sql),
            conn,
            params=params or {},
        )


def gdf(sql: str, params: dict | None = None):
    with engine().connect() as conn:
        return gpd.read_postgis(
            text(sql),
            conn,
            geom_col="geom",
            params=params or {},
        )


@lru_cache(maxsize=64)
def kolom(tabel: str):
    result = df(
        """
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = 'public'
          AND table_name = :table_name
        ORDER BY ordinal_position
        """,
        {"table_name": tabel},
    )

    return tuple(result["column_name"].tolist())


def cek_tabel():
    tabel_wajib = [
        "cagar_budaya",
        "kemantren",
        "kelurahan",
        "jalan",
        "dataset_metadata",
    ]

    return {
        tabel: {
            "exists": bool(kolom(tabel)),
            "columns": list(kolom(tabel)),
        }
        for tabel in tabel_wajib
    }

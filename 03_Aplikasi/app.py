import os
import hashlib
import math
from urllib.parse import urlencode
from urllib.request import urlopen, Request
import xml.etree.ElementTree as ET
from html import escape
from functools import lru_cache

import pandas as pd
import geopandas as gpd
import streamlit as st
import folium
import altair as alt
from folium.plugins import Fullscreen, MiniMap
from streamlit_folium import st_folium
# Gunakan satu sumber koneksi database agar app.py dan db.py
# selalu membaca konfigurasi PostgreSQL yang sama.
from db import (
    df as db_df,
    gdf as db_gdf,
    kolom as db_kolom,
    engine as db_engine,
)


# =========================================================
# KONFIGURASI HALAMAN
# =========================================================
st.set_page_config(
    page_title="JogjaHeritage",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# =========================================================
# KONFIGURASI DASAR
# =========================================================
SRID_PROJECTED = 32749  # UTM zone untuk Yogyakarta
DEFAULT_CENTER = [-7.8014, 110.3647]

# Foto dokumentasi cagar budaya dari Wikimedia Commons.
# URL gambar dipilih dari halaman file Commons yang dapat diverifikasi.
HERO_IMAGE = (
    "https://thumb.wikimedia.org/wikipedia/commons/thumb/0/0c/"
    "Gedhong_Gapura_Hageng_-_Taman_Sari_Yogya_%282025%29_-_img_07.jpg/"
    "1280px-Gedhong_Gapura_Hageng_-_Taman_Sari_Yogya_%282025%29_-_img_07.jpg"
)

GALLERY_IMAGES = [
    {
        "title": "Taman Sari",
        "subtitle": "Kompleks taman air peninggalan Kesultanan Yogyakarta",
        "url": (
            "https://thumb.wikimedia.org/wikipedia/commons/thumb/0/09/"
            "Taman_Sari_Yogyakarta.jpg/1280px-Taman_Sari_Yogyakarta.jpg"
        ),
    },
    {
        "title": "Keraton Yogyakarta",
        "subtitle": "Gerbang Donopratono di lingkungan keraton",
        "url": (
            "https://thumb.wikimedia.org/wikipedia/commons/thumb/9/92/"
            "Jogja_-_Kraton_Yogyakarta_-_Donopratono_gate_%282025%29_-_img_01.jpg/"
            "1280px-Jogja_-_Kraton_Yogyakarta_-_Donopratono_gate_%282025%29_-_img_01.jpg"
        ),
    },
    {
        "title": "Benteng Vredeburg",
        "subtitle": "Museum sejarah di kawasan pusat Kota Yogyakarta",
        "url": (
            "https://thumb.wikimedia.org/wikipedia/commons/thumb/5/51/"
            "Museum_Benteng_Vredeburg_Yogyakarta.jpg/"
            "1280px-Museum_Benteng_Vredeburg_Yogyakarta.jpg"
        ),
    },
]

# =========================================================
# CSS CUSTOM
# =========================================================
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Lato:wght@400;700;900&family=Lora:ital,wght@0,400;0,500;0,600;1,400;1,500;1,600&display=swap');

    :root {
        --jh-maroon: #3b111d;
        --jh-maroon-2: #521d2a;
        --jh-cream: #f7f3eb;
        --jh-paper: #fffdf9;
        --jh-gold: #d2b078;
        --jh-gold-light: #ead9b7;
        --jh-ink: #302b29;
        --jh-muted: #766d65;
        --jh-line: #e8dfd2;
    }

    html, body, [class*="css"], [data-testid="stAppViewContainer"] {
        font-family: 'Lato', Arial, sans-serif !important;
    }

    .stApp {
        background: var(--jh-cream);
        color: var(--jh-ink);
    }

    .block-container {
        max-width: 1440px;
        padding-top: 1.1rem;
        padding-bottom: 2.6rem;
    }

    [data-testid="stHeader"] {
        background: transparent;
    }

    /* HEADER DAN HERO */
    .jh-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 1rem;
        padding: 1rem 1.35rem;
        margin-bottom: 0;
        color: #fffaf2;
        background: var(--jh-maroon);
        border-radius: 17px 17px 0 0;
        border: 1px solid rgba(255,255,255,.08);
    }

    .jh-brand {
        display: flex;
        align-items: center;
        gap: .8rem;
    }

    .jh-brand-icon {
        display: flex;
        align-items: center;
        justify-content: center;
        width: 42px;
        height: 42px;
        border: 1px solid rgba(220,190,135,.65);
        border-radius: 11px;
        color: var(--jh-gold);
        font-size: 1.55rem;
        line-height: 1;
    }

    .jh-brand-name {
        color: #fffaf2;
        font-size: 1.28rem;
        line-height: 1.15;
        font-weight: 800;
        letter-spacing: .1px;
    }

    .jh-brand-subtitle {
        margin-top: .22rem;
        color: #d9c8ad;
        font-size: .68rem;
        letter-spacing: 1.25px;
        font-weight: 600;
    }

    .jh-header-note {
        color: #d9c8ad;
        font-size: .72rem;
        font-weight: 700;
        letter-spacing: 1.1px;
        text-align: right;
    }

    .jh-hero {
        overflow: hidden;
        border-radius: 0 0 17px 17px;
        background: var(--jh-maroon);
        box-shadow: 0 12px 28px rgba(45, 20, 20, .10);
    }

    .jh-hero-photo {
        height: 360px;
        width: 100%;
        background-image:
            linear-gradient(90deg, rgba(24, 16, 16, .08), rgba(24, 16, 16, .02)),
            url('__HERO_IMAGE__');
        background-size: cover;
        background-position: center 46%;
        position: relative;
    }

    .jh-photo-credit {
        position: absolute;
        right: 14px;
        bottom: 13px;
        padding: .35rem .6rem;
        border-radius: 5px;
        background: rgba(28, 22, 20, .68);
        color: #fff;
        font-size: .68rem;
        letter-spacing: .1px;
    }

    .jh-hero-copy {
        padding: 1.65rem 1.4rem 1.85rem;
        text-align: center;
        color: #fffaf2;
        background: var(--jh-maroon);
    }

    .jh-eyebrow {
        margin: 0 0 .45rem;
        color: var(--jh-gold);
        font-size: .76rem;
        font-weight: 700;
        letter-spacing: 1.8px;
    }

    .jh-hero-title {
        margin: 0;
        color: #fffaf2;
        font-size: clamp(1.75rem, 3.4vw, 2.55rem);
        line-height: 1.16;
        font-weight: 800;
        letter-spacing: -.6px;
    }

    .jh-hero-description {
        text-align: center !important;
        max-width: 780px;
        margin: .7rem auto 1.15rem;
        color: #e8ddd1;
        font-size: 1rem;
        line-height: 1.65;
        font-weight: 400;
    }

    .jh-hero-button {
        display: inline-flex;
        align-items: center;
        gap: .6rem;
        padding: .72rem 1.1rem;
        border-radius: 9px;
        background: var(--jh-gold);
        color: var(--jh-maroon) !important;
        text-decoration: none !important;
        font-size: .92rem;
        font-weight: 800;
        transition: background .2s ease, transform .2s ease;
    }

    .jh-hero-button:hover {
        background: #e0c58e;
        transform: translateY(-1px);
    }

    /* GALERI */
    .gallery-heading {
        margin: 1.55rem 0 .8rem;
    }

    .gallery-kicker {
        color: #96784c;
        font-size: .68rem;
        font-weight: 800;
        letter-spacing: 1.6px;
        text-transform: uppercase;
    }

    .gallery-title {
        margin-top: .15rem;
        color: var(--jh-maroon);
        font-size: 1.28rem;
        font-weight: 800;
    }

    .gallery-card {
        overflow: hidden;
        height: 100%;
        background: var(--jh-paper);
        border: 1px solid var(--jh-line);
        border-radius: 13px;
        box-shadow: 0 5px 16px rgba(52, 33, 25, .055);
    }

    .gallery-card img {
        display: block;
        width: 100%;
        height: 190px;
        object-fit: cover;
        object-position: center;
    }

    .gallery-card-body {
        padding: .8rem .9rem .9rem;
    }

    .gallery-card-title {
        margin: 0;
        color: var(--jh-maroon);
        font-size: .98rem;
        font-weight: 800;
    }

    .gallery-card-subtitle {
        margin: .25rem 0 0;
        color: var(--jh-muted);
        font-size: .79rem;
        line-height: 1.45;
    }

    .gallery-credit {
        margin: .55rem 0 1.35rem;
        color: #8a8178;
        font-size: .68rem;
        line-height: 1.5;
    }

    .gallery-credit a {
        color: #775a36;
        text-decoration: underline;
        text-underline-offset: 2px;
    }

    /* JUDUL DAN KARTU KONTEN */
    .section-title {
        color: var(--jh-maroon) !important;
        font-family: 'Lato', Arial, sans-serif !important;
        font-size: 1.28rem !important;
        font-style: normal !important;
        font-weight: 800 !important;
        letter-spacing: -.2px;
        margin-top: .45rem !important;
        margin-bottom: .65rem !important;
    }

    .metric-card {
        min-height: 108px;
        background: var(--jh-paper);
        border: 1px solid var(--jh-line);
        border-radius: 14px;
        padding: 1.05rem 1.15rem;
        box-shadow: 0 5px 16px rgba(52, 33, 25, .045);
    }

    .metric-label {
        color: var(--jh-muted);
        font-size: .82rem;
        font-weight: 600;
        margin-bottom: .35rem;
    }

    .metric-value {
        color: var(--jh-maroon);
        font-size: 1.9rem;
        font-weight: 800;
        letter-spacing: -.5px;
    }

    .soft-box {
        background: var(--jh-paper);
        border: 1px solid var(--jh-line);
        border-radius: 13px;
        padding: 1rem;
        box-shadow: 0 4px 14px rgba(52, 33, 25, .04);
    }

    .small-note {
        color: var(--jh-muted);
        font-size: .84rem;
    }

    /* NAVIGASI TAB */
    [data-testid="stTabs"] {
        margin-top: .25rem;
    }

    [data-testid="stTabs"] [role="tablist"] {
        gap: .35rem;
        border-bottom: 1px solid var(--jh-line);
    }

    [data-testid="stTabs"] button[role="tab"] {
        color: #665b53;
        font-family: 'Lato', Arial, sans-serif !important;
        font-size: .88rem;
        font-weight: 700 !important;
        padding: .7rem .85rem;
    }

    [data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
        color: var(--jh-maroon) !important;
        border-bottom: 3px solid var(--jh-gold) !important;
    }

    [data-testid="stTabs"] button[role="tab"]:hover {
        color: var(--jh-maroon) !important;
    }

    /* INPUT, TABEL, DAN KOMPONEN STREAMLIT */
    [data-testid="stWidgetLabel"] p,
    label, .stSelectbox, .stMultiSelect, .stTextInput {
        font-family: 'Lato', Arial, sans-serif !important;
    }

    div[data-baseweb="select"] > div,
    div[data-baseweb="input"] > div {
        border-color: #ded3c5;
        border-radius: 9px;
        background: #fffdf9;
    }

    .stDataFrame, .stTable {
        background: var(--jh-paper);
        border: 1px solid var(--jh-line);
        border-radius: 11px;
        overflow: hidden;
    }

    div[data-testid="stAlert"] {
        border-radius: 10px;
    }

    .jh-result-count {
        background: var(--jh-paper); border: 1px solid var(--jh-line);
        border-left: 4px solid var(--jh-gold); border-radius: 9px;
        padding: .8rem 1rem; margin-top: .6rem; color: var(--jh-maroon);
    }
    .jh-result-count strong { font-size: 1.65rem; display: block; }
    .jh-detail { background: var(--jh-paper); border: 1px solid var(--jh-line);
        border-radius: 10px; padding: 1rem 1.2rem; }
    .jh-detail h4 { color: var(--jh-maroon); margin: 0 0 .55rem; }
    .jh-detail dl { display: grid; grid-template-columns: minmax(100px, 145px) 1fr;
        gap: .3rem .8rem; margin: .5rem 0; font-size: .9rem; }
    .jh-detail dt { color: var(--jh-muted); } .jh-detail dd { margin: 0; overflow-wrap: anywhere; }
    [data-testid="stTabs"] button[role="tab"]:focus-visible { outline: 2px solid var(--jh-gold); outline-offset: -2px; }
    @media (max-width: 760px) {
        .block-container {
            padding-left: .8rem;
            padding-right: .8rem;
        }

        .jh-header {
            padding: .85rem;
        }

        .jh-header-note {
            display: none;
        }

        .jh-hero-photo {
            height: 245px;
            background-position: center;
        }

        .jh-hero-copy {
            padding: 1.35rem .9rem 1.5rem;
        }

        .jh-hero-description {
            font-size: .9rem;
        }

        .gallery-card img {
            height: 150px;
        }
    }
    .jh-header {border-radius: 13px;}
    .jh-hero {border-radius: 14px; box-shadow: none;}
    .jh-hero-photo {height: 310px;}
    .jh-hero-copy {padding: 1.3rem 1.2rem 1.5rem;}
    .jh-hero-title {text-align:center !important;}
    .jh-hero-description {display:block; text-align:center !important; margin: .6rem auto .2rem !important;}
    .jh-pagehead {padding: 1.1rem 0 .5rem; border-bottom: 1px solid var(--jh-line); margin-bottom:.5rem;}
    .jh-pagehead h1 {color:var(--jh-maroon); font-size:clamp(1.65rem,3vw,2.25rem); margin:.15rem 0 .35rem; font-weight:800;}
    .jh-pagehead p {color:var(--jh-muted); margin:0 0 .5rem;}
    .jh-kicker {font-size:.7rem; font-weight:800; letter-spacing:1.5px; color:#806139; text-transform:uppercase;}
    .jh-cat {font-size:.73rem; font-weight:800; letter-spacing:.4px; text-transform:uppercase;}
    .jh-cardtitle {font-size:1.1rem; color:var(--jh-maroon); font-weight:800; margin:.35rem 0; line-height:1.35; overflow-wrap:anywhere;}
    .jh-cardmeta {font-size:.82rem; color:var(--jh-muted); line-height:1.6; overflow-wrap:anywhere;}
    [data-testid="stVerticalBlockBorderWrapper"] {border-color:var(--jh-line);}
    .stButton button, .stDownloadButton button {border-radius:8px; font-weight:700;}
    .stButton button[kind="primary"] {background:#3b111d; border-color:#3b111d; color:#fffaf2;}
    .stRadio [role="radiogroup"] {gap:.55rem 1.1rem; flex-wrap:wrap;}
    .stRadio [role="radiogroup"] label {font-weight:700;}
    .jh-footer {border-top:1px solid var(--jh-line); color:var(--jh-muted); font-size:.78rem; margin-top:2rem; padding:1rem 0;}
    @media(max-width:760px){.jh-hero-photo{height:210px;}.jh-pagehead h1{font-size:1.55rem;}}
    /* PENYEMPURNAAN TIPOGRAFI */
.jh-hero-title,
.jh-pagehead h1,
.section-title,
.gallery-title {
    font-family: 'Lora', Georgia, serif !important;
    font-style: italic !important;
    font-weight: 500 !important;
    letter-spacing: -0.3px !important;
}

.jh-hero-title {
    line-height: 1.35 !important;
}

/* TOMBOL BERANDA */
.st-key-home_catalog,
.st-key-home_map {
    margin-top: 14px !important;
    margin-bottom: 8px !important;
}

.st-key-home_catalog button {
    background: #d2b078 !important;
    color: #3b111d !important;
    border: 1px solid #d2b078 !important;
    min-height: 48px;
    border-radius: 9px !important;
}

.st-key-home_catalog button:hover {
    background: #e0c58e !important;
}

.st-key-home_map button {
    background: #fffdf9 !important;
    color: #3b111d !important;
    border: 1px solid #3b111d !important;
    min-height: 48px;
    border-radius: 9px !important;
}
    </style>
    """.replace("__HERO_IMAGE__", HERO_IMAGE),
    unsafe_allow_html=True,
)

# =========================================================
# FUNGSI KONEKSI DB
# =========================================================
def get_engine():
    """Mengambil engine tunggal yang dikelola oleh db.py."""
    return db_engine()


def run_sql(query, params=None):
    """Menjalankan query melalui koneksi terpusat di db.py."""
    return db_df(query, params)


def available_columns(table_name):
    """Mengambil daftar kolom tabel melalui db.py."""
    return list(db_kolom(table_name))


@st.cache_data(show_spinner=False, ttl=300)
def read_gdf(table_name):
    """Membaca tabel spasial menggunakan engine dari db.py."""
    allowed_tables = {
        "cagar_budaya",
        "kemantren",
        "kelurahan",
        "jalan",
    }
    if table_name not in allowed_tables:
        raise ValueError(f"Nama tabel spasial tidak diizinkan: {table_name}")

    sql = f'SELECT * FROM public."{table_name}"'
    return db_gdf(sql)


@st.cache_data(show_spinner=False, ttl=300)
def read_df(table_name):
    """Membaca tabel nonspasial menggunakan engine dari db.py."""
    allowed_tables = {"dataset_metadata"}
    if table_name not in allowed_tables:
        raise ValueError(f"Nama tabel nonspasial tidak diizinkan: {table_name}")

    sql = f'SELECT * FROM public."{table_name}"'
    return db_df(sql)


def to_crs_checked(gdf, epsg):
    if gdf is None:
        raise ValueError("Data spasial belum tersedia.")
    if gdf.crs is None:
        raise ValueError("CRS dataset belum tercatat; periksa SRID PostGIS sebelum analisis.")
    return gdf.to_crs(epsg=epsg)


def ensure_projected(gdf):
    return to_crs_checked(gdf, SRID_PROJECTED)


def ensure_latlon(gdf):
    return to_crs_checked(gdf, 4326)


# =========================================================
# LOAD DATA
# =========================================================
@st.cache_data(show_spinner=True, ttl=300)
def load_all_data():
    cagar = read_gdf("cagar_budaya")
    kemantren = read_gdf("kemantren")
    kelurahan = read_gdf("kelurahan")
    jalan = read_gdf("jalan")
    return cagar, kemantren, kelurahan, jalan


def missing_values(series):
    return series.isna() | series.astype(str).str.strip().str.lower().isin(
        ["", "none", "nan", "null", "<na>", "-", "tidak diketahui", "belum teridentifikasi"]
    )


def spatial_region_names(points, regions):
    """Satu nama wilayah per objek; tidak menebak jika hasilnya ambigu."""
    result = pd.Series(None, index=range(len(points)), dtype=object)
    if points.empty or regions.empty or "nama" not in regions.columns:
        return result
    if points.crs is None or regions.crs is None:
        raise ValueError("CRS data titik atau batas wilayah belum diketahui.")
    left = points.to_crs(epsg=SRID_PROJECTED).reset_index(drop=True)
    left = left[[left.geometry.name]].copy()
    right = regions.to_crs(epsg=SRID_PROJECTED).reset_index(drop=True)
    right = right[["nama", right.geometry.name]].rename(columns={"nama": "__wilayah"})
    right = right[~missing_values(right["__wilayah"]) & right.geometry.notna() & ~right.geometry.is_empty].copy()
    # Hindari polygon invalid yang dapat merusak predikat spasial.
    if not right.geometry.is_valid.all():
        right.geometry = right.geometry.make_valid()
    left = left[left.geometry.notna() & ~left.geometry.is_empty]
    if left.empty or right.empty:
        return result
    for predicate in ("within", "intersects"):
        # Fallback intersects hanya untuk titik tanpa pasangan within, bukan yang ambigu.
        if predicate == "within":
            pending = left
        else:
            pending = left.loc[left.index.difference(matched)]
        if pending.empty:
            break
        joined = gpd.sjoin(pending, right, how="inner", predicate=predicate)
        names = joined.groupby(level=0)["__wilayah"].agg(lambda x: sorted(set(x.astype(str).str.strip())))
        if predicate == "within":
            matched = names.index
        for idx, values in names.items():
            if len(values) == 1:
                result.at[idx] = values[0]
    return result


def enrich_region(cagar_gdf, regions, field):
    gdf = cagar_gdf.copy().reset_index(drop=True)
    if field not in gdf.columns:
        gdf[field] = None
    gdf[field] = gdf[field].astype(object)
    gdf[f"_sumber_{field}"] = "Atribut database"
    mask = missing_values(gdf[field])
    gdf.loc[mask, f"_sumber_{field}"] = "Belum teridentifikasi"
    if mask.any():
        try:
            inferred = spatial_region_names(gdf, regions)
            fill = mask & inferred.notna()
            gdf.loc[fill, field] = inferred[fill]
            gdf.loc[fill, f"_sumber_{field}"] = "Spatial join"
        except Exception as exc:
            st.warning(f"Pengisian {field} melalui spatial join belum berhasil: {exc}")
    return gdf


# =========================================================
# HELPER TAMPILAN
# =========================================================
def metric_card(label, value):
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def portal_header():
    st.markdown("""
        <div class="jh-header">
            <div class="jh-brand">
                <div class="jh-brand-icon">
                    <svg viewBox="0 0 32 32" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">
                        <path d="M3.5 10.5 16 3.8l12.5 6.7H3.5Z"/>
                        <path d="M5.5 12.5h21M7.5 12.5v12.8M13 12.5v12.8M19 12.5v12.8M24.5 12.5v12.8M5 26h22M3.5 29h25"/>
                    </svg>
                </div>
                <div>
                    <div class="jh-brand-name">JogjaHeritage</div>
                    <div class="jh-brand-subtitle">CULTURAL HERITAGE GEOPORTAL</div>
                </div>
            </div>
            <div class="jh-header-note">PORTAL WARISAN BUDAYA<br>KOTA YOGYAKARTA</div>
        </div>

    """, unsafe_allow_html=True)


def hero_section():
    st.markdown("""
        <section class="jh-hero">
            <div class="jh-hero-photo" role="img" aria-label="Gerbang Taman Sari Yogyakarta">
                <span class="jh-photo-credit">Foto: Chainwit. / Wikimedia Commons</span>
            </div>
            <div class="jh-hero-copy">
                <p class="jh-eyebrow">MENELUSURI WARISAN BUDAYA</p>
                <h1 class="jh-hero-title">Merawat Sejarah,<br>Memetakan Warisan.</h1>
                <p class="jh-hero-description">
                    Eksplorasi informasi spasial cagar budaya Kota Yogyakarta
                    dalam satu geoportal yang terintegrasi.
                </p>
            </div>
        </section>
    """, unsafe_allow_html=True)


def gallery_section():
    st.markdown(
        """
        <div class="gallery-heading">
            <div class="gallery-kicker">JEJAK WARISAN KOTA</div>
            <div class="gallery-title">Mengenal cagar budaya Yogyakarta</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    cols = st.columns(3, gap="medium")
    for col, item in zip(cols, GALLERY_IMAGES):
        with col:
            st.markdown(
                f"""
                <article class="gallery-card">
                    <img src="{item['url']}" alt="{item['title']}" loading="lazy">
                    <div class="gallery-card-body">
                        <h3 class="gallery-card-title">{item['title']}</h3>
                        <p class="gallery-card-subtitle">{item['subtitle']}</p>
                    </div>
                </article>
                """,
                unsafe_allow_html=True,
            )

    st.markdown(
        """
        <p class="gallery-credit">
            Kredit foto:
            <a href="https://commons.wikimedia.org/wiki/File:Taman_Sari_Yogyakarta.jpg" target="_blank">Taman Sari — Nanterjen (CC BY-SA 4.0)</a> ·
            <a href="https://commons.wikimedia.org/wiki/File:Jogja_-_Kraton_Yogyakarta_-_Donopratono_gate_(2025)_-_img_01.jpg" target="_blank">Keraton — Chainwit. (CC BY 4.0)</a> ·
            <a href="https://commons.wikimedia.org/wiki/File:Museum_Benteng_Vredeburg_Yogyakarta.jpg" target="_blank">Benteng Vredeburg — Nisfianisah (CC BY 4.0)</a>.
            Foto gerbang Taman Sari pada bagian utama: <a href="https://commons.wikimedia.org/wiki/File:Gedhong_Gapura_Hageng_-_Taman_Sari_Yogya_(2025)_-_img_07.jpg" target="_blank">Chainwit. (CC BY 4.0)</a>.
        </p>
        """,
        unsafe_allow_html=True,
    )


FIELD_LABELS = {
    "nama": "Nama cagar budaya", "kategori": "Kategori", "kemantren": "Kemantren",
    "kelurahan": "Kelurahan", "alamat": "Alamat", "status_penetapan": "Status penetapan",
    "deskripsi": "Deskripsi", "tahun_penetapan": "Tahun penetapan", "no_sk": "Nomor SK",
    "nomor_sk": "Nomor SK", "sumber": "Sumber data",
}
CATEGORY_COLORS = {"Bangunan": "#781f38", "Situs": "#a56d20", "Struktur": "#3d675f"}


def display_value(value):
    if value is None:
        return "Belum tersedia"
    try:
        if bool(pd.isna(value)):
            return "Belum tersedia"
    except (TypeError, ValueError):
        pass
    if str(value).strip().lower() in ("", "none", "nan", "null", "<na>", "-"):
        return "Belum tersedia"
    return str(value)


def safe_html(value):
    # Folium embeds HTML in JS template literals; neutralize delimiters as well.
    return escape(str(value)).replace("`", "&#96;").replace("$", "&#36;").replace("\\", "&#92;")


def point_location(geom):
    if geom is None or geom.is_empty:
        return None
    point = geom if geom.geom_type == "Point" else geom.representative_point()
    lat, lon = float(point.y), float(point.x)
    return [lat, lon] if math.isfinite(lat) and math.isfinite(lon) and -90 <= lat <= 90 and -180 <= lon <= 180 else None


# Atribut objek yang memang tersimpan di PostGIS, bukan informasi hasil karangan.
# Kolom internal dan kolom yang menyerupai kredensial / informasi pribadi dikecualikan.
def public_fields(columns, geometry_name="geom"):
    excluded = {"geom", "geometry", geometry_name, "wkb_geometry", "wkt", "geog"}
    sensitive = ("password", "passwd", "secret", "token", "api_key", "apikey", "credential", "email", "telepon", "phone", "nik", "pemilik")
    def allowed(c):
        s = str(c).lower()
        return not s.startswith("_") and s not in excluded and not any(x in s for x in sensitive)
    return [c for c in FIELD_LABELS if c in columns and allowed(c)] + [c for c in columns if c not in FIELD_LABELS and allowed(c)]


def attribute_pairs(row, geometry_name="geom"):
    for field in public_fields(row.index, geometry_name):
        if field == "nama":
            continue
        value = display_value(row.get(field))
        if field in ("kelurahan", "kemantren") and value == "Belum tersedia":
            value = "Belum teridentifikasi"
        yield FIELD_LABELS.get(field, str(field).replace("_", " ").capitalize()), value
    for field in ("kemantren", "kelurahan"):
        if f"_sumber_{field}" in row.index:
            yield f"Asal informasi {field}", display_value(row[f"_sumber_{field}"])


def detail_html(row, loc=None, geometry_name="geom"):
    pairs = "".join(f"<dt>{safe_html(k)}</dt><dd>{safe_html(v)}</dd>" for k,v in attribute_pairs(row, geometry_name))
    if loc:
        pairs += f"<dt>Lintang, bujur</dt><dd>{loc[0]:.6f}, {loc[1]:.6f}</dd>"
    return f'<div class="jh-detail"><div class="jh-kicker">REKAMAN POSTGIS · public.cagar_budaya</div><h4>{safe_html(display_value(row.get("nama")))}</h4><dl>{pairs}</dl></div>'


def build_base_map(location=None, zoom=13, basemap="OpenStreetMap"):
    # CARTO removed: endpoint returned API KEY REQUIRED on the user's laptop.
    m = folium.Map(location=location or DEFAULT_CENTER, zoom_start=zoom, tiles=None, control_scale=True)
    folium.TileLayer("OpenStreetMap", name="OpenStreetMap", show=basemap == "OpenStreetMap", overlay=False).add_to(m)
    Fullscreen().add_to(m)
    MiniMap(toggle_display=True).add_to(m)
    return m


def fit_extent(m, gdf, max_zoom=15):
    if not gdf.empty:
        bounds = ensure_latlon(gdf).total_bounds
        if all(math.isfinite(float(x)) for x in bounds):
            x1,y1,x2,y2 = bounds
            m.fit_bounds([[float(y1),float(x1)],[float(y2),float(x2)]],padding=(15,15),max_zoom=max_zoom)


def add_boundary_layer(m, gdf, name, style_color="#5e514a", fill_color="#d2b078", fill_opacity=0.11, show=True):
    if gdf.empty:
        return
    gdf_ll = ensure_latlon(gdf)
    fields = [c for c in ["nama"] if c in gdf_ll.columns]
    keep = fields + [gdf_ll.geometry.name]
    folium.GeoJson(
        gdf_ll[keep], name=name, show=show,
        style_function=lambda x: {"color": style_color, "weight": 1.6, "fillColor": fill_color, "fillOpacity": fill_opacity},
        highlight_function=lambda x: {"weight": 2.5, "fillOpacity": 0.18},
        tooltip=folium.GeoJsonTooltip(fields=fields, aliases=["Nama"]) if fields else None,
    ).add_to(m)


def add_road_layer(m, roads):
    if roads.empty:
        return
    simple = ensure_projected(roads[[roads.geometry.name]].copy())
    simple.geometry = simple.geometry.simplify(2, preserve_topology=True)
    simple = ensure_latlon(simple)
    folium.GeoJson(simple, name="Jaringan jalan (PostGIS)",
                   style_function=lambda x: {"color": "#8d8173", "weight": 1.25, "opacity": .65}).add_to(m)


def marker_popup(row, loc, geometry_name):
    title = safe_html(display_value(row.get("nama")))
    category = safe_html(display_value(row.get("kategori")))
    lines = "".join(f'<tr><td style="color:#766d65;padding:5px 7px;vertical-align:top;width:39%">{safe_html(k)}</td><td style="padding:5px 7px;overflow-wrap:anywhere">{safe_html(v)}</td></tr>' for k,v in attribute_pairs(row, geometry_name))
    osm = f"https://www.openstreetmap.org/?mlat={loc[0]:.6f}&mlon={loc[1]:.6f}#map=18/{loc[0]:.6f}/{loc[1]:.6f}"
    return f"""<div style="font-family:Arial,sans-serif;width:300px;max-width:100%;color:#302b29">
    <div style="background:#3b111d;color:#fffaf2;padding:12px;border-radius:7px 7px 0 0">
    <div style="font-size:10px;color:#ead9b7;letter-spacing:1px">DATA CAGAR BUDAYA · POSTGIS</div>
    <h4 style="font-size:17px;margin:5px 0;color:#fffaf2;overflow-wrap:anywhere">{title}</h4><div style="font-size:12px">{category}</div></div>
    <div style="max-height:285px;overflow-y:auto"><table style="width:100%;font-size:12px;border-collapse:collapse;table-layout:fixed;background:#fffdf9">{lines}</table></div>
    <div style="font-size:11px;padding:8px 0;color:#766d65">Lintang, bujur: {loc[0]:.6f}, {loc[1]:.6f}<br>Sumber: public.cagar_budaya · PostgreSQL/PostGIS</div>
    <a href="{osm}" target="_blank" rel="noopener noreferrer" style="display:block;background:#d2b078;color:#3b111d;text-align:center;padding:8px;font-weight:bold;text-decoration:none;border-radius:6px">Buka lokasi di OpenStreetMap ↗</a></div>"""


def add_markers(m, gdf, selected_id=None):
    if gdf.empty:
        return
    gdf_ll = ensure_latlon(gdf)
    group = folium.FeatureGroup(name="Cagar budaya (PostGIS)", show=True).add_to(m)
    for _, row in gdf_ll.iterrows():
        loc = point_location(row[gdf_ll.geometry.name])
        if loc is None:
            continue
        name = safe_html(display_value(row.get("nama")))
        category = display_value(row.get("kategori"))
        selected = selected_id is not None and row.get("_objek_id") == selected_id
        color = CATEGORY_COLORS.get(category, "#705b50")
        folium.CircleMarker(location=loc, radius=10 if selected else 7,
            color="#d2b078" if selected else "#fffaf2", weight=3 if selected else 1.4,
            fill=True, fill_color=color, fill_opacity=.95,
            popup=folium.Popup(marker_popup(row,loc,gdf_ll.geometry.name), max_width=335, show=selected), tooltip=name).add_to(group)


def themed_bar(series, label, color="#781f38", height=260, colors=None):
    if series.empty:
        st.info("Belum ada data untuk grafik ini.")
        return
    data = series.rename("Jumlah").rename_axis(label).reset_index()
    data[label] = data[label].astype(str)
    encoding = alt.Color(f"{label}:N", scale=alt.Scale(domain=list(colors), range=list(colors.values())), legend=None) if colors else alt.value(color)
    base = alt.Chart(data).encode(
        y=alt.Y(f"{label}:N", sort="-x", title=None, axis=alt.Axis(labelLimit=220, labelPadding=7)),
        x=alt.X("Jumlah:Q", title="Jumlah objek", axis=alt.Axis(tickMinStep=1, grid=True), scale=alt.Scale(domainMin=0, domainMax=max(1, float(data["Jumlah"].max()) * 1.16))),
        tooltip=[alt.Tooltip(f"{label}:N"), alt.Tooltip("Jumlah:Q", format="d")],
    )
    chart = (base.mark_bar(cornerRadiusEnd=4, size=19).encode(color=encoding) +
             base.mark_text(align="left", dx=6, color="#3b111d", fontSize=12).encode(text=alt.Text("Jumlah:Q", format="d")))
    chart = chart.properties(height=height, padding={"left": 8, "right": 30, "top": 8, "bottom": 8}).configure_view(stroke=None).configure(background="#fffdf9").configure_axis(labelFont="Lato", titleFont="Lato", labelColor="#51463e", titleColor="#51463e", gridColor="#e9e0d5", domain=False, ticks=False)
    st.altair_chart(chart, width="stretch", theme=None)


def geo_config():
    def setting(key, default):
        value = os.getenv(key)
        if value:
            return value
        try:
            return str(st.secrets.get(key, default))
        except Exception:
            return default
    return setting("GEOSERVER_BASE_URL", "http://localhost:8080/geoserver").rstrip("/"), setting("GEOSERVER_WORKSPACE", "jogjaheritage")


def add_wms_if_checked(m):
    geoserver_base, workspace = geo_config()

    try:
        folium.raster_layers.WmsTileLayer(
            url=f"{geoserver_base}/{workspace}/wms",
            layers=f"{workspace}:kemantren,{workspace}:jalan",
            name="Layer batas & jalan dari GeoServer (WMS)",
            fmt="image/png",
            transparent=True,
            overlay=True,
            control=True,
        ).add_to(m)
    except Exception:
        pass


# =========================================================
# NAVIGASI DAN HALAMAN GEOPORTAL
# =========================================================
PAGES = ("Beranda", "Cagar Budaya", "Peta Interaktif", "Statistik", "Analisis Spasial", "Infrastruktur Data", "Tentang")


def navigate(page, object_id=None):
    st.session_state["jh_page"] = page
    if object_id is not None:
        st.session_state["jh_focus"] = int(object_id)
        st.session_state["jh_reset_map"] = True


def page_header(kicker, title, description):
    st.markdown(f'<div class="jh-pagehead"><div class="jh-kicker">{safe_html(kicker)}</div><h1>{safe_html(title)}</h1><p>{safe_html(description)}</p></div>', unsafe_allow_html=True)


def download_frame(df, key, name):
    st.download_button("Unduh CSV", df.to_csv(index=False).encode("utf-8-sig"), name, "text/csv", key=key)


def object_title(row):
    return display_value(row.get("nama"))


def object_loc(row):
    return locations.get(int(row["_objek_id"]))


def object_options(frame):
    return {int(r["_objek_id"]): f"{object_title(r)} · {display_value(r.get('kemantren'))} (#{int(r['_objek_id'])+1})" for _,r in frame.iterrows()}


def region_choices(frame, field):
    return sorted(frame.loc[~missing_values(frame[field]),field].astype(str).unique()) if field in frame else []


def apply_filters(frame, keyword="", kem=None, kel=None, categories=None):
    conditions = []
    params = {}

    for field, value in (("kemantren", kem), ("kelurahan", kel)):
        if not value or value == "(Semua)":
            continue

        region_sql = f"""
        (
            SELECT CASE WHEN COUNT(DISTINCT nama) = 1
                        THEN MIN(nama) END
            FROM (
                SELECT BTRIM(r.nama) AS nama,
                       DENSE_RANK() OVER (
                           ORDER BY ST_Within(c.geom, r.geom) DESC
                       ) AS prioritas
                FROM public.{field} AS r
                WHERE ST_Intersects(c.geom, r.geom)
                  AND NULLIF(BTRIM(r.nama), '') IS NOT NULL
            ) AS pasangan
            WHERE prioritas = 1
        )
        """

        if value == "(Belum teridentifikasi)":
            conditions.append(f"{region_sql} IS NULL")
        else:
            conditions.append(f"{region_sql} = :{field}")
            params[field] = value

    if categories:
        keys = []
        for i, category in enumerate(categories):
            key = f"kat_{i}"
            keys.append(f":{key}")
            params[key] = category

        conditions.append(
            "c.kategori IN (" + ", ".join(keys) + ")"
        )

    if keyword.strip():
        params["keyword"] = keyword.strip().lower()
        conditions.append("""
        (
            STRPOS(LOWER(COALESCE(c.nama, '')), :keyword) > 0
            OR STRPOS(LOWER(COALESCE(c.alamat, '')), :keyword) > 0
            OR STRPOS(LOWER(COALESCE(c.deskripsi, '')), :keyword) > 0
        )
        """)

    sql = "SELECT c.id FROM public.cagar_budaya AS c"

    if conditions:
        sql += " WHERE " + " AND ".join(conditions)

    ids = db_df(sql, params)["id"]

    return frame[frame["id"].isin(ids)].copy()


def summary_metrics():
    values = [("Cagar budaya terdata",len(cagar)),("Kemantren",len(kemantren)),("Kelurahan",len(kelurahan)),("Jaringan jalan (km)", total_jalan_km)]
    for col,(label,val) in zip(st.columns(4),values):
        with col:
            metric_card(label,val)


def home_page():
    hero_section()
    ca,cb = st.columns(2)
    with ca:
        st.button("Jelajahi katalog cagar budaya",type="primary",width="stretch",on_click=navigate,args=("Cagar Budaya",),key="home_catalog")
    with cb:
        st.button("Buka peta interaktif",width="stretch",on_click=navigate,args=("Peta Interaktif",),key="home_map")
    summary_metrics()
    gallery_section()
    st.markdown("### Eksplorasi berdasarkan kategori")
    cat_counts = cagar["kategori"].dropna().astype(str).value_counts() if "kategori" in cagar else pd.Series(dtype=int)
    if not cat_counts.empty:
        for col,(category,count) in zip(st.columns(min(6,len(cat_counts))),cat_counts.items()):
            with col:
                metric_card(escape(category),int(count))
                st.button(f"Lihat {category}",key=f"home_cat_{category}",width="stretch",on_click=open_category,args=(category,))
    st.markdown("### Mengenal JogjaHeritage")
    st.write("Geoportal ini menyajikan informasi lokasi dan atribut cagar budaya Kota Yogyakarta, serta mendukung analisis persebaran, kepadatan wilayah, dan jarak ke jaringan jalan. Data spasial dikelola menggunakan PostgreSQL/PostGIS dan layanan peta dipublikasikan melalui GeoServer.")
    st.caption("Jumlah pada halaman ini adalah jumlah rekaman dalam dataset praktikum, bukan klaim inventaris seluruh cagar budaya resmi di Kota Yogyakarta.")


def open_category(category):
    st.session_state["jh_catalog_preset"] = category
    navigate("Cagar Budaya")


def catalog_page():
    page_header("Katalog digital", "Cagar Budaya Yogyakarta", "Temukan objek dari database berdasarkan kategori, nama, alamat, dan wilayah. Buka detail atau tampilkan lokasinya di peta.")
    if "jh_catalog_preset" in st.session_state:
        st.session_state["cat_category"] = st.session_state.pop("jh_catalog_preset")
    a,b,c = st.columns([2,1,1])
    with a:
        keyword = st.text_input("Cari nama atau alamat",placeholder="Misalnya: Malioboro",key="cat_keyword")
    with b:
        category = st.selectbox("Kategori",["(Semua)"]+region_choices(cagar,"kategori"),key="cat_category")
    with c:
        kem = st.selectbox("Kemantren",["(Semua)"]+region_choices(cagar,"kemantren"),key="cat_kem")
    results = apply_filters(cagar,keyword,kem,categories=None if category=="(Semua)" else [category])
    if "nama" in results:
        results = results.sort_values("nama",key=lambda x:x.fillna("").astype(str).str.casefold())
    st.caption(f"{len(results)} dari {len(cagar)} rekaman ditemukan.")
    if results.empty:
        st.info("Tidak ada objek yang cocok. Ubah kata kunci atau filter.")
        return
    options = object_options(results)
    # Native selectbox is reliable even on small screens; cards below are paginated.
    chosen = st.selectbox("Pilih objek untuk melihat semua atribut",list(options),format_func=options.get,index=None,placeholder="Pilih nama cagar budaya…",key="cat_chosen_"+hashlib.sha256(str(list(options)).encode()).hexdigest()[:12])
    if chosen is not None:
        row = results.loc[results["_objek_id"]==chosen].iloc[0]
        st.markdown(detail_html(row,object_loc(row),cagar.geometry.name),unsafe_allow_html=True)
        st.button("Tampilkan objek ini di peta",type="primary",on_click=navigate,args=("Peta Interaktif",chosen),key="cat_selected_map")
    page_size=9
    count_pages=(len(results)+page_size-1)//page_size
    page=st.selectbox("Halaman katalog",list(range(1,count_pages+1)),format_func=lambda x:f"{x} dari {count_pages}",key="cat_page_"+hashlib.sha256(str(list(options)).encode()).hexdigest()[:12])
    visible=results.iloc[(page-1)*page_size:page*page_size]
    for start in range(0,len(visible),3):
        for col,(_,row) in zip(st.columns(3),visible.iloc[start:start+3].iterrows()):
            with col:
                with st.container(border=True):
                    kind=display_value(row.get("kategori"))
                    color=CATEGORY_COLORS.get(kind,"#705b50")
                    st.markdown(f'<div class="jh-cat" style="color:{color}">{safe_html(kind)}</div><div class="jh-cardtitle">{safe_html(object_title(row))}</div><div class="jh-cardmeta">{safe_html(display_value(row.get("kemantren")))} · {safe_html(display_value(row.get("kelurahan")))}<br>{safe_html(display_value(row.get("alamat")))}</div>',unsafe_allow_html=True)
                    with st.expander("Informasi objek"):
                        st.markdown(detail_html(row,object_loc(row),cagar.geometry.name),unsafe_allow_html=True)
                    st.button("Lihat di peta",width="stretch",key=f"card_map_{int(row['_objek_id'])}",on_click=navigate,args=("Peta Interaktif",int(row["_objek_id"])))
    st.caption("Kartu menampilkan atribut asli yang tersedia. Foto individu tidak ditambahkan apabila tidak ada sumber foto yang terverifikasi.")


def clear_map_filters():
    for key in list(st.session_state.keys()):
        if key in ("map_keyword", "map_kem", "map_category") or key.startswith(("map_kel_", "map_selected_")) and key != "map_kel_layer":
            st.session_state.pop(key,None)


def reset_map():
    clear_map_filters()
    st.session_state["jh_focus"] = None


def map_page():
    page_header("Eksplorasi spasial", "Peta Interaktif", "Pilih objek pada peta untuk melihat rekaman atribut dari PostGIS. Gunakan filter untuk menelusuri wilayah dan kategori.")
    if st.session_state.pop("jh_reset_map",False):
        clear_map_filters()
    left,right=st.columns([1,3],gap="medium")
    with left:
        st.markdown("### Filter & pengaturan")
        keyword=st.text_input("Cari nama atau alamat",placeholder="Misalnya: Keraton",key="map_keyword")
        kem=st.selectbox("Kemantren",["(Semua)","(Belum teridentifikasi)"]+region_choices(cagar,"kemantren"),key="map_kem")
        partial=apply_filters(cagar,kem=kem)
        kel=st.selectbox("Kelurahan",["(Semua)","(Belum teridentifikasi)"]+region_choices(partial,"kelurahan"),key="map_kel_"+str(kem))
        categories=st.multiselect("Kategori (kosong = semua)",region_choices(cagar,"kategori"),key="map_category")
        filtered=apply_filters(cagar,keyword,kem,kel,categories).reset_index(drop=True)
        st.markdown(f'<div class="jh-result-count"><strong>{len(filtered)} / {len(cagar)}</strong>rekaman sesuai filter</div>',unsafe_allow_html=True)
        st.button("Reset filter",key="map_reset",on_click=reset_map,width="stretch")
        st.markdown("#### Layer peta")
        basemap=st.selectbox("Basemap",["OpenStreetMap","Tanpa basemap (tematik)"],key="map_base")
        show_kem=st.checkbox("Batas kemantren (PostGIS)",value=True,key="map_kem_layer")
        show_kel=st.checkbox("Batas kelurahan (PostGIS)",key="map_kel_layer")
        show_roads=st.checkbox("Jaringan jalan (PostGIS)",key="map_roads_layer")
        show_wms=st.checkbox("Batas & jalan (GeoServer WMS)",key="map_wms_layer")
        if show_wms:
            st.caption("WMS memerlukan GeoServer aktif dan dapat dijangkau oleh browser.")
    options=object_options(filtered)
    focus_id=st.session_state.pop("jh_focus",None)
    select_key="map_selected_"+hashlib.sha256(str(list(options)).encode()).hexdigest()[:12]
    if focus_id in options:
        st.session_state[select_key]=focus_id
    with right:
        selected=st.selectbox("Fokus ke objek (opsional)",[None]+list(options),format_func=lambda x:"Tampilkan seluruh hasil filter" if x is None else options[x],key=select_key)
        focus=locations.get(selected)
        m=build_base_map(focus,zoom=17 if focus else 13,basemap=basemap)
        if show_kem: add_boundary_layer(m,kemantren,"Batas kemantren (PostGIS)")
        if show_kel: add_boundary_layer(m,kelurahan,"Batas kelurahan (PostGIS)",style_color="#927446",fill_opacity=.025)
        if show_roads: add_road_layer(m,jalan)
        if show_wms: add_wms_if_checked(m)
        add_markers(m,filtered,selected)
        if not focus:
            # Fit only filtered objects when narrowed; initial extent is the city boundary.
            fit_extent(m,filtered if 0<len(filtered)<len(cagar) else kemantren,max_zoom=15)
        folium.LayerControl(collapsed=True).add_to(m)
        # Keep marker popups fully client-side; no rerun merely for clicking a marker.
        map_key=hashlib.sha256(repr((list(options),selected,basemap,show_kem,show_kel,show_roads,show_wms)).encode()).hexdigest()[:18]
        st_folium(m,width=None,height=610,returned_objects=[],key="jh_map_"+map_key)
        legend=" &nbsp; ".join(f'<span style="color:{color};font-size:17px">●</span> {escape(cat)}' for cat,color in CATEGORY_COLORS.items())
        st.markdown(f'<div class="small-note">{legend} &nbsp; <span style="color:#705b50">●</span> Lainnya</div>',unsafe_allow_html=True)
        st.caption("Klik marker untuk melihat atribut dari PostGIS, koordinat, dan tautan lokasi. Basemap OpenStreetMap memerlukan internet.")
    if selected is not None and selected in options:
        row=filtered.loc[filtered["_objek_id"]==selected].iloc[0]
        st.markdown(detail_html(row,object_loc(row),cagar.geometry.name),unsafe_allow_html=True)
        if not focus:
            st.warning("Objek ini tidak memiliki koordinat yang dapat dipetakan.")
    if filtered.empty:
        st.info("Tidak ada objek sesuai filter.")
        return
    unmapped=sum(int(x) not in locations for x in filtered["_objek_id"])
    if unmapped:
        st.warning(f"{unmapped} rekaman tidak memiliki geometri yang dapat ditampilkan.")
    st.markdown("### Daftar hasil eksplorasi")
    st.caption("Klik satu baris untuk membuka detail atribut di bawah tabel. Untuk zoom peta, gunakan pilihan Fokus ke objek di atas.")
    fields=[c for c in ("nama","kategori","kemantren","kelurahan","alamat","status_penetapan") if c in filtered]
    table=filtered[fields].copy().astype(object)
    for f in fields:
        table[f]=table[f].map(display_value)
        if f in ("kemantren","kelurahan"):
            table[f]=table[f].replace("Belum tersedia","Belum teridentifikasi")
    table=table.rename(columns=FIELD_LABELS)
    event=st.dataframe(table,width="stretch",height=325,hide_index=True,key="jh_table_"+hashlib.sha256(str(list(options)).encode()).hexdigest()[:12],on_select="rerun",selection_mode="single-row")
    if event.selection.rows:
        pos=event.selection.rows[0]
        if 0<=pos<len(filtered):
            row=filtered.iloc[pos]
            st.markdown(detail_html(row,object_loc(row),cagar.geometry.name),unsafe_allow_html=True)
            st.button("Fokuskan baris terpilih ke peta",key="map_table_focus",on_click=navigate,args=("Peta Interaktif",int(row["_objek_id"])))
    a,b=st.columns(2)
    with a:
        download_frame(table,"map_csv","jogjaheritage_hasil_filter.csv")
    with b:
        export=ensure_latlon(filtered)[public_fields(filtered.columns,filtered.geometry.name)+[filtered.geometry.name]].copy()
        st.download_button("Unduh GeoJSON",export.to_json(na="null",drop_id=True,default=str).encode("utf-8"),"jogjaheritage_hasil_filter.geojson","application/geo+json",key="map_geojson")

def statistics_page():
    st.markdown("<h3 class='section-title'>Ringkasan statistik cagar budaya</h3>", unsafe_allow_html=True)
    st.caption("Statistik menggunakan seluruh objek PostGIS, tidak hanya hasil filter peta. Wilayah kosong dilengkapi dengan spatial join jika pasangannya unik.")
    col_a, col_b = st.columns([1.2, 1])
    with col_a:
        st.markdown("#### Cagar budaya per kemantren")
        if "kemantren" in cagar.columns:
            values = cagar["kemantren"].mask(missing_values(cagar["kemantren"]), "Belum teridentifikasi")
            stat_kem = values.value_counts()
            if "nama" in kemantren:
                all_names = kemantren["nama"].dropna().astype(str).unique()
                stat_kem = stat_kem.reindex(stat_kem.index.union(all_names), fill_value=0)
            themed_bar(stat_kem, "Kemantren", height=max(340, len(stat_kem)*27))
        else:
            st.info("Kolom kemantren belum tersedia.")
    with col_b:
        st.markdown("#### Berdasarkan kategori")
        if "kategori" in cagar.columns:
            stat_kat = cagar["kategori"].mask(missing_values(cagar["kategori"]), "Belum tersedia").value_counts()
            colors = {str(k): CATEGORY_COLORS.get(str(k), "#927446") for k in stat_kat.index}
            themed_bar(stat_kat, "Kategori", height=max(160, len(stat_kat)*37), colors=colors)
        else:
            st.info("Kolom kategori belum tersedia.")
        st.markdown("#### Berdasarkan status penetapan")
        if "status_penetapan" in cagar.columns:
            stat_status = cagar["status_penetapan"].mask(missing_values(cagar["status_penetapan"]), "Belum tersedia").value_counts()
            themed_bar(stat_status, "Status", color="#a67c45", height=max(140, len(stat_status)*40))
            st.caption("Belum tersedia tidak berarti objek belum ditetapkan; atribut statusnya belum tercatat.")
        else:
            st.info("Kolom status penetapan belum tersedia.")
    st.markdown("#### Kelengkapan informasi wilayah")
    n_kel = int((~missing_values(cagar["kelurahan"])).sum())
    n_join = int((cagar["_sumber_kelurahan"] == "Spatial join").sum())
    c1, c2, c3 = st.columns(3)
    with c1:
        metric_card("Kelurahan terisi", f"{n_kel} / {len(cagar)}")
    with c2:
        metric_card("Dilengkapi melalui spatial join", n_join)
    with c3:
        metric_card("Kelurahan belum teridentifikasi", len(cagar)-n_kel)
    st.caption("Pengisian hasil spatial join dilakukan pada aplikasi, tanpa mengubah tabel asli PostgreSQL.")



def region_summary(points, regions, density=False):
    """Unique spatial matching; aggregate by region name before area calculation."""
    names=spatial_region_names(points,regions)
    geom=regions.geometry.name
    base=regions.loc[~missing_values(regions["nama"]),["nama",geom]].copy()
    base["nama"]=base["nama"].astype(str).str.strip()
    base=ensure_projected(base)
    base=base[base.geometry.notna() & ~base.geometry.is_empty].copy()
    if not base.geometry.is_valid.all():
        base.geometry=base.geometry.make_valid()
    base=base.dissolve(by="nama",as_index=False)
    base["jumlah_cagar"]=base["nama"].map(names.value_counts()).fillna(0).astype(int)
    if density:
        base["luas_km2"]=base.area/1_000_000
        base["kepadatan"]=base["jumlah_cagar"]/base["luas_km2"].where(base["luas_km2"]>0)
    return base,int(names.notna().sum())


def choropleth_panel(regions,field,legend,key,color):
    gh=ensure_latlon(regions)
    m=build_base_map()
    columns=["nama","jumlah_cagar"]+(["luas_km2","kepadatan"] if field=="kepadatan" else [])
    gh=gh[columns+[gh.geometry.name]].copy()
    for col in ("luas_km2","kepadatan"):
        if col in gh:
            gh[col]=gh[col].round(3)
    # Avoid binning failure for constant-valued data.
    if gh[field].dropna().nunique()>1:
        folium.Choropleth(geo_data=gh,data=gh,columns=["nama",field],key_on="feature.properties.nama",fill_color=color,fill_opacity=.75,line_opacity=.8,legend_name=legend,nan_fill_color="#d8d2c8").add_to(m)
    else:
        folium.GeoJson(gh,style_function=lambda x:{"color":"#69564a","fillColor":"#d2b078","fillOpacity":.65,"weight":1}).add_to(m)
    folium.GeoJson(gh,style_function=lambda x:{"color":"#584139","weight":1.2,"fillOpacity":.02},tooltip=folium.GeoJsonTooltip(fields=columns,aliases=["Wilayah","Jumlah objek"]+(["Luas (km²)","Objek/km²"] if field=="kepadatan" else []))).add_to(m)
    fit_extent(m,gh)
    st_folium(m,width=None,height=500,returned_objects=[],key=key)


def nearest_summary(points,roads):
    cb=ensure_projected(points.copy())
    rd=ensure_projected(roads[[roads.geometry.name]].copy())
    rd=rd[rd.geometry.notna() & ~rd.geometry.is_empty].copy()
    if rd.empty:
        raise ValueError("Jaringan jalan tidak memiliki geometri valid.")
    nearest=gpd.sjoin_nearest(cb,rd,how="left",distance_col="jarak_ke_jalan_m")
    return nearest.sort_values("jarak_ke_jalan_m").drop_duplicates("_objek_id")


def analysis_page():
    page_header("Analisis geospasial", "Analisis Spasial", "Tiga analisis dihitung dari dataset yang sama dengan peta. Luas dan jarak menggunakan proyeksi UTM zona 49S (EPSG:32749).")
    method=st.radio("Jenis analisis",["Persebaran per kemantren","Kepadatan per kelurahan","Kedekatan dengan jalan"],horizontal=True,key="analysis_type")
    try:
        if method in ("Persebaran per kemantren","Kepadatan per kelurahan"):
            density=method=="Kepadatan per kelurahan"
            regions,matched=region_summary(cagar,kelurahan if density else kemantren,density)
            if regions.empty:
                st.info("Tidak ada poligon wilayah yang dapat dianalisis.")
                return
            field="kepadatan" if density else "jumlah_cagar"
            st.caption(f"{matched} dari {len(cagar)} objek memiliki pasangan wilayah spasial unik. {len(cagar)-matched} objek di luar batas/ambigu/tidak memiliki geometri tidak dihitung. " + ("Kepadatan = jumlah objek / luas wilayah (km²)." if density else "Jumlah dihitung dari relasi titik dengan poligon kemantren."))
            c1,c2=st.columns([1,1])
            with c1: metric_card("Objek terpasangkan",matched)
            with c2: metric_card("Wilayah dianalisis",len(regions))
            left,right=st.columns([1.75,1])
            with left: choropleth_panel(regions,field,"Kepadatan (objek/km²)" if density else "Jumlah objek","analysis_density" if density else "analysis_kem","PuRd" if density else "YlOrBr")
            with right:
                table=regions[["nama","jumlah_cagar"]+(["luas_km2","kepadatan"] if density else [])].sort_values(field,ascending=False).round(3)
                st.dataframe(table.rename(columns={"nama":"Wilayah","jumlah_cagar":"Jumlah objek","luas_km2":"Luas (km²)","kepadatan":"Objek/km²"}),width="stretch",hide_index=True,height=470)
                download_frame(table,"analysis_reg_csv","analisis_kelurahan.csv" if density else "analisis_kemantren.csv")
        else:
            nearest=nearest_summary(cagar,jalan)
            dist=nearest["jarak_ke_jalan_m"].dropna()
            st.caption("Jarak Euclidean terpendek dari geometri cagar budaya ke ruas jalan terdekat. Bukan jarak tempuh, rute kendaraan, atau waktu perjalanan.")
            if dist.empty:
                st.warning("Belum ada jarak yang dapat dihitung.")
                return
            for col,(label,value) in zip(st.columns(3),[("Rata-rata (m)",dist.mean()),("Minimum (m)",dist.min()),("Maksimum (m)",dist.max())]):
                with col: metric_card(label,f"{value:.2f}")
            st.caption(f"{len(dist)} dari {len(cagar)} objek memiliki hasil jarak.")
            left,right=st.columns([1.65,1])
            with left:
                m=build_base_map()
                add_boundary_layer(m,kemantren,"Batas kemantren")
                add_road_layer(m,jalan)
                group=folium.FeatureGroup(name="Jarak ke jalan").add_to(m)
                ll=ensure_latlon(nearest)
                for _,row in ll.iterrows():
                    loc=point_location(row[ll.geometry.name]); d=row["jarak_ke_jalan_m"]
                    if loc is None or pd.isna(d): continue
                    color="#3d675f" if d<=25 else ("#a56d20" if d<=100 else "#781f38")
                    folium.CircleMarker(loc,radius=6,color=color,fill=True,fill_color=color,fill_opacity=.92,tooltip=safe_html(object_title(row)),popup=folium.Popup(f"<b>{safe_html(object_title(row))}</b><br>Jarak terdekat: {d:.2f} m",max_width=280)).add_to(group)
                fit_extent(m,kemantren); folium.LayerControl().add_to(m)
                st_folium(m,width=None,height=500,returned_objects=[],key="analysis_nearest")
                st.caption("Hijau: ≤25 m · Emas: >25–100 m · Marun: >100 m. Kelas visualisasi, bukan standar aksesibilitas resmi.")
            with right:
                table=nearest[[c for c in ("nama","kategori","jarak_ke_jalan_m") if c in nearest]].sort_values("jarak_ke_jalan_m").round(2)
                st.dataframe(table,width="stretch",height=460,hide_index=True)
                download_frame(table,"nearest_csv","analisis_jarak_jalan.csv")
    except Exception as exc:
        st.error("Analisis belum dapat dijalankan. Periksa geometri, CRS, dan struktur atribut dataset.")
        with st.expander("Detail teknis untuk pengembang"):
            st.write(str(exc))


def check_capabilities(url, service):
    # Only configured endpoint, not arbitrary URLs entered by visitors.
    req=Request(url,headers={"User-Agent":"JogjaHeritage/1.0"})
    with urlopen(req,timeout=6) as response:
        xml=response.read(4_000_001)
    if len(xml)>4_000_000:
        raise ValueError("Respons terlalu besar untuk pemeriksaan ini.")
    root=ET.fromstring(xml)
    tag=root.tag.split("}")[-1]
    allowed=("WMS_Capabilities","WMT_MS_Capabilities") if service=="WMS" else ("WFS_Capabilities",)
    if tag not in allowed:
        raise ValueError(f"Respons bukan dokumen {service} GetCapabilities ({tag}).")
    if service=="WMS":
        layers=[el.text for parent in root.iter() if parent.tag.split("}")[-1]=="Layer" for el in parent if el.tag.split("}")[-1]=="Name" and el.text]
    else:
        layers=[el.text for parent in root.iter() if parent.tag.split("}")[-1]=="FeatureType" for el in parent if el.tag.split("}")[-1]=="Name" and el.text]
    return sorted(set(layers))


def infrastructure_page():
    page_header("Infrastruktur informasi geospasial", "Data, Metadata & Layanan OGC", "Dokumentasi dataset dan akses interoperabel melalui GeoServer untuk pengguna SIG dan pengembangan aplikasi lain.")
    section=st.radio("Bagian",["Dataset & metadata","Layanan WMS/WFS","Kualitas data"],horizontal=True,key="infra_section")
    if section=="Dataset & metadata":
        st.write("Metadata mendokumentasikan sumber, cakupan, sistem koordinat, dan atribut dataset yang tersedia. Berbeda dengan atribut objek, metadata menjelaskan satu kumpulan data secara keseluruhan.")
        rows=[]
        for name,gdf in (("cagar_budaya",cagar),("kemantren",kemantren),("kelurahan",kelurahan),("jalan",jalan)):
            rows.append({"Tabel PostGIS":name,"Jumlah rekaman":len(gdf),"CRS":str(gdf.crs),"Geometri":", ".join(sorted(set(gdf.geom_type.dropna().astype(str))))})
        st.dataframe(pd.DataFrame(rows),width="stretch",hide_index=True)
        st.markdown("### Katalog metadata asli")
        try:
            metadata=read_df("dataset_metadata")
            if metadata.empty: st.info("Tabel dataset_metadata tidak berisi rekaman.")
            else:
                st.dataframe(metadata[public_fields(metadata.columns)],width="stretch",hide_index=True)
                download_frame(metadata[public_fields(metadata.columns)],"metadata_csv","metadata.csv")
        except Exception:
            st.warning("Tabel metadata belum dapat dibaca; fitur peta dan analisis tetap tersedia.")
    elif section=="Layanan WMS/WFS":
        base,workspace=geo_config()
        wms=f"{base}/{workspace}/wms?"+urlencode({"service":"WMS","version":"1.3.0","request":"GetCapabilities"})
        wfs=f"{base}/{workspace}/wfs?"+urlencode({"service":"WFS","version":"2.0.0","request":"GetCapabilities"})
        feature=f"{base}/{workspace}/ows?"+urlencode({"service":"WFS","version":"1.0.0","request":"GetFeature","typeName":f"{workspace}:cagar_budaya","outputFormat":"application/json","maxFeatures":50})
        if "localhost" in base or "127.0.0.1" in base:
            st.info("GeoServer menggunakan alamat lokal. Link hanya berfungsi pada perangkat/server yang dapat menjangkau layanan tersebut; hosting perlu alamat GeoServer publik yang aman.")
        a,b=st.columns(2)
        with a:
            st.markdown("### WMS · Web Map Service")
            st.write("Menyajikan layer sebagai gambar peta yang dirender oleh GeoServer.")
            st.link_button("Buka WMS GetCapabilities",wms)
        with b:
            st.markdown("### WFS · Web Feature Service")
            st.write("Menyediakan fitur vektor, geometri, dan atribut untuk digunakan di QGIS atau klien lain.")
            st.link_button("Buka WFS GetCapabilities",wfs)
            st.link_button("Buka contoh GeoJSON (maks. 50 objek)",feature)
        if st.button("Uji koneksi WMS dan WFS",type="primary",key="ogc_test"):
            with st.spinner("Memeriksa dokumen GetCapabilities…"):
                output=[]
                for service,url in (("WMS",wms),("WFS",wfs)):
                    try:
                        layers=check_capabilities(url,service)
                        output.append((service,True,", ".join(layers) if layers else "Dokumen valid; tidak ada layer bernama."))
                    except Exception as exc:
                        output.append((service,False,str(exc)))
                st.session_state["ogc_results"]=(base,workspace,output)
        saved=st.session_state.get("ogc_results")
        if saved and saved[:2]==(base,workspace):
            for service,ok,detail in saved[2]:
                if ok: st.success(f"{service}: GetCapabilities berhasil dibaca.")
                else: st.warning(f"{service}: belum berhasil — {detail}")
                if ok: st.caption(detail)
        st.markdown("#### Layer yang diharapkan dari konfigurasi")
        st.dataframe(pd.DataFrame({"Layer":[f"{workspace}:{x}" for x in ("cagar_budaya","kemantren","kelurahan","jalan")]}),width="stretch",hide_index=True)
        with st.expander("Endpoint untuk QGIS"):
            st.code(wms); st.code(wfs)
        st.caption("GetCapabilities membuktikan dokumen layanan dapat dibaca, bukan jaminan setiap GetMap/GetFeature berhasil.")
    else:
        st.markdown("### Kelengkapan atribut cagar budaya")
        rows=[]
        for col in public_fields(cagar.columns,cagar.geometry.name):
            missing=int(missing_values(cagar[col]).sum())
            rows.append({"Atribut":FIELD_LABELS.get(col,col),"Terisi":len(cagar)-missing,"Kosong":missing})
        st.dataframe(pd.DataFrame(rows),width="stretch",hide_index=True)
        for field in ("kemantren","kelurahan"):
            st.write(f"**{field.capitalize()}:** {int((cagar['_sumber_'+field]=='Spatial join').sum())} rekaman dilengkapi melalui spatial join; {int(missing_values(cagar[field]).sum())} belum teridentifikasi.")
        st.caption("Pengayaan wilayah dilakukan di aplikasi tanpa memperbarui tabel database. Nilai kosong tidak diartikan sebagai status hukum atau lokasi yang tidak sah.")


def about_page():
    page_header("Tentang proyek", "JogjaHeritage", "Geoportal cagar budaya Kota Yogyakarta · Tugas besar Infrastruktur Informasi Geospasial.")
    st.markdown("### Arsitektur sistem")
    st.markdown('<div class="soft-box"><b>Sumber data → audit & pembersihan → PostgreSQL/PostGIS</b><br><br>PostGIS → Python / Streamlit → Folium / Leaflet → pengguna geoportal<br>PostGIS → GeoServer → WMS/WFS → QGIS dan klien SIG lain</div>',unsafe_allow_html=True)
    a,b=st.columns(2)
    with a:
        st.markdown("### Tujuan")
        st.write("Menampilkan lokasi serta atribut cagar budaya secara interaktif, mengintegrasikan data spasial dan nonspasial, dan mendukung analisis spasial perkotaan.")
    with b:
        st.markdown("### Batasan")
        st.write("Atribut bergantung pada kelengkapan dataset. Informasi yang kosong tidak diisi secara spekulatif. Peta dasar dan foto membutuhkan koneksi internet; layanan OGC bergantung pada ketersediaan GeoServer.")
    gallery_section()


# =========================================================
# EKSEKUSI PORTAL
# =========================================================
portal_header()
try:
    cagar,kemantren,kelurahan,jalan=load_all_data()
    cagar=enrich_region(cagar,kemantren,"kemantren")
    cagar=enrich_region(cagar,kelurahan,"kelurahan")
    cagar["_objek_id"]=range(len(cagar))
    ll=ensure_latlon(cagar)
    locations={}
    for _,row in ll.iterrows():
        loc=point_location(row[ll.geometry.name])
        if loc is not None:
            locations[int(row["_objek_id"])]=loc
    total_jalan_km=round(float(ensure_projected(jalan).length.sum())/1000,1)
except Exception as exc:
    st.error("Data PostGIS belum dapat dibaca. Pastikan PostgreSQL aktif dan konfigurasi db.py / secrets.toml benar.")
    with st.expander("Detail teknis untuk pengembang"):
        st.write(str(exc))
    st.stop()

if "jh_page" not in st.session_state:
    st.session_state["jh_page"]="Beranda"
page=st.radio("Navigasi JogjaHeritage",PAGES,horizontal=True,label_visibility="collapsed",key="jh_page")
if page=="Beranda": home_page()
elif page=="Cagar Budaya": catalog_page()
elif page=="Peta Interaktif": map_page()
elif page=="Statistik": statistics_page()
elif page=="Analisis Spasial": analysis_page()
elif page=="Infrastruktur Data": infrastructure_page()
else: about_page()

st.markdown('<div class="jh-footer"><b>JogjaHeritage</b> · Cultural Heritage Geoportal<br>Infrastruktur Informasi Geospasial · PostgreSQL/PostGIS · GeoServer · Streamlit · Folium/Leaflet<br>Basemap © <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">OpenStreetMap contributors</a></div>',unsafe_allow_html=True)

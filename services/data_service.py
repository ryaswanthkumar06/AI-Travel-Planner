import pandas as pd
import os
from utils.data_validator import validate_dataframe

DATA_DIR = "data"
REQUIRED_DATASETS = ("cities.csv", "attractions.csv", "hotels.csv", "restaurants.csv", "accident_zones.csv")
_MEMORY_CACHE = {}


def ensure_datasets_seeded() -> bool:
    """
    Idempotently seeds CSV datasets only if any required dataset file is missing or empty.
    Never overwrites existing populated datasets or touches the SQLite user database.
    Returns True if seeding was executed, False if datasets were already present.
    """
    missing_or_empty = any(
        not os.path.exists(os.path.join(DATA_DIR, fname))
        or os.path.getsize(os.path.join(DATA_DIR, fname)) == 0
        for fname in REQUIRED_DATASETS
    )
    if not missing_or_empty:
        return False

    import importlib
    import sys

    if "data.db_seeder" in sys.modules:
        importlib.reload(sys.modules["data.db_seeder"])
    else:
        import data.db_seeder  # noqa: F401
    clear_data_cache()
    return True

try:
    import streamlit as st
    _st_cache = st.cache_data(show_spinner=False)
except Exception:
    def _st_cache(func):
        return func

@_st_cache
def _load_cached_raw(filename):
    path = os.path.join(DATA_DIR, filename)
    if os.path.exists(path):
        try:
            return pd.read_csv(path)
        except Exception:
            return pd.DataFrame()
    return pd.DataFrame()

def load_dataset_raw(filename):
    """Loads a CSV file from data folder with high-performance caching."""
    if filename in _MEMORY_CACHE.get("raw", {}):
        return _MEMORY_CACHE["raw"][filename].copy()
    df = _load_cached_raw(filename)
    _MEMORY_CACHE.setdefault("raw", {})[filename] = df
    return df.copy()

@_st_cache
def _validate_and_cache(filename, dataset_type):
    df = _load_cached_raw(filename)
    validation = validate_dataframe(df, dataset_type)
    return validation["valid_df"]

def get_verified_data(filename, dataset_type):
    """Loads a CSV file, runs validation once, and returns the cached valid DataFrame."""
    key = f"{filename}_{dataset_type}"
    if key in _MEMORY_CACHE.get("verified", {}):
        return _MEMORY_CACHE["verified"][key].copy()
    res = _validate_and_cache(filename, dataset_type)
    _MEMORY_CACHE.setdefault("verified", {})[key] = res
    return res.copy()

def get_validation_report(filename, dataset_type):
    """Loads a CSV file and returns the full validation dictionary."""
    df = load_dataset_raw(filename)
    return validate_dataframe(df, dataset_type)

def clear_data_cache():
    """Clears both Streamlit and in-memory data caches."""
    _MEMORY_CACHE.clear()
    try:
        import streamlit as st
        st.cache_data.clear()
    except Exception:
        pass

CITY_ALIASES = {
    # Bengaluru / Bangalore variants — CSV stores as "Bengaluru"
    "bangalore":    "Bengaluru",
    "bengaluru":    "Bengaluru",
    "bengalooru":   "Bengaluru",
    "banglore":     "Bengaluru",
    # Mysuru / Mysore variants — CSV stores as "Mysuru"
    "mysore":       "Mysuru",
    "mysuru":       "Mysuru",
    # Delhi variants — CSV stores as "Delhi"
    "new delhi":    "Delhi",
    "new_delhi":    "Delhi",
    # Mumbai variants — CSV stores as "Mumbai"
    "bombay":       "Mumbai",
    # Chennai variants — CSV stores as "Chennai"
    "madras":       "Chennai",
    # Kolkata variants — CSV stores as "Kolkata"
    "calcutta":     "Kolkata",
    # Alleppey — CSV stores as "Alleppey"
    "alappuzha":    "Alleppey",
    # Pondicherry — CSV stores as "Pondicherry"
    "puducherry":   "Pondicherry",
    "pondy":        "Pondicherry",
    # Coorg — CSV stores as "Coorg"
    "kodagu":       "Coorg",
    # Ooty variants
    "udhagamandalam": "Ooty",
    "ootacamund":   "Ooty",
    # Kodaikanal variants
    "kadaikanal":   "Kodaikanal",
    "kodai":        "Kodaikanal",
    # Varanasi — CSV stores as "Varanasi"
    "banaras":      "Varanasi",
    "benares":      "Varanasi",
    "kashi":        "Varanasi",
    # Kochi
    "cochin":       "Kochi",
    # Srinagar
    "kashmir":      "Srinagar",
    # Wayanad
    "wynad":        "Wayanad",
    # Agra
    "agra":         "Agra",
    # Darjeeling
    "darjiling":    "Darjeeling",
    # Manali
    "manaly":       "Manali",
    # Gangtok
    "gangtok":      "Gangtok",
    # Amritsar
    "amritsar":     "Amritsar",
}

def resolve_canonical_city_name(city_name):
    """Maps common alternate names (e.g. Bengaluru -> Bangalore) to database canonical names."""
    if not city_name:
        return ""
    name_lower = str(city_name).lower().strip()
    return CITY_ALIASES.get(name_lower, str(city_name).strip())

def get_city(city_name):
    """Returns details of a specific city. Returns dict or None."""
    city_name = resolve_canonical_city_name(city_name)
    df = get_verified_data("cities.csv", "cities")
    if df.empty:
        return None
    # Case-insensitive filter
    matches = df[df["city"].str.lower() == city_name.lower().strip()]
    if not matches.empty:
        return dict(matches.iloc[0])
    return None

def get_attractions(city_name):
    """Returns valid attractions for a city."""
    city_name = resolve_canonical_city_name(city_name)
    df = get_verified_data("attractions.csv", "attractions")
    if df.empty:
        return pd.DataFrame()
    return df[df["city"].str.lower() == city_name.lower().strip()]

def get_restaurants(city_name):
    """Returns valid restaurants for a city."""
    city_name = resolve_canonical_city_name(city_name)
    df = get_verified_data("restaurants.csv", "restaurants")
    if df.empty:
        return pd.DataFrame()
    return df[df["city"].str.lower() == city_name.lower().strip()]

def get_hotels(city_name):
    """Returns valid hotels for a city."""
    city_name = resolve_canonical_city_name(city_name)
    df = get_verified_data("hotels.csv", "hotels")
    if df.empty:
        return pd.DataFrame()
    return df[df["city"].str.lower() == city_name.lower().strip()]

def get_accident_zones(city_name):
    """Returns valid accident zones for a city."""
    city_name = resolve_canonical_city_name(city_name)
    df = get_verified_data("accident_zones.csv", "accident_zones")
    if df.empty:
        return pd.DataFrame()
    return df[df["city"].str.lower() == city_name.lower().strip()]

def get_cities():
    """Returns all verified cities."""
    return get_verified_data("cities.csv", "cities")


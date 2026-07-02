"""
Reads the IUCN Red List CSV and looks up conservation status by scientific name.
"""
import pandas as pd
from django.conf import settings

_CSV_PATH = settings.BASE_DIR / "data" / "iucn_red_list.csv"

# Spec: "IF species_name matches a row in the CSV where status ==
# 'Critically Endangered' THEN trigger a high-priority alert."
# Only this exact status counts as high priority -- not Endangered/Vulnerable/etc.
HIGH_PRIORITY_STATUSES = {"Critically Endangered"}

_df_cache = None


def _load_df():
    global _df_cache
    if _df_cache is None:
        _df_cache = pd.read_csv(_CSV_PATH)
    return _df_cache


def lookup_species(scientific_name):
    """
    Look up a species by scientific name.

    Tries an exact match first. If that fails, falls back to a
    genus+species prefix match -- this matters because the real Animal
    Detect API returns only "Genus species" (e.g. "Panthera pardus"),
    while some IUCN CSV rows are keyed to a subspecies
    (e.g. "Panthera pardus orientalis" for the Amur Leopard). Without
    this fallback, a real API detection of a genuinely Critically
    Endangered subspecies would silently report "not found."

    Returns a dict with conservation_status / global_population, or
    None if the species isn't in the CSV at all.
    """
    df = _load_df()
    name = scientific_name.lower().strip()

    # 1. Exact match (handles species-level CSV rows directly).
    match = df[df["Scientific_Name"].str.lower() == name]

    # 2. Fallback: CSV row starts with "<genus> <species>" -- catches
    #    subspecies rows like "Panthera pardus orientalis" when the API
    #    only gave us "Panthera pardus".
    if match.empty:
        match = df[df["Scientific_Name"].str.lower().str.startswith(name + " ")]

    if match.empty:
        return None

    row = match.iloc[0]
    return {
        "scientific_name": row["Scientific_Name"],
        "common_name": row["Common_Name"],
        "conservation_status": row["Conservation_Status"],
        "global_population": row["Global_Population"],
    }

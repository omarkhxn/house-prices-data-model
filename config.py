"""Settings shared by every script. Change REGION to rebuild the project for another English region
(then run `python run_all.py --refresh` to download again; district aliases for other regions may be needed)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw"
REF = ROOT / "data" / "reference"
MODEL = ROOT / "model"
CHECKS = ROOT / "checks"
SQL = ROOT / "sql"
PBI = ROOT / "powerbi"

REGION = "North West"
YEARS = (2022, 2023, 2024)
PPD_URL = "http://prod1.publicdata.landregistry.gov.uk.s3-website-eu-west-1.amazonaws.com/pp-{year}.csv"
ONS_URL = ("https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services/"
           "LAD25_RGN25_EN_LU_v2/FeatureServer/0/query?where=1%3D1&outFields=LAD25CD,LAD25NM,RGN25CD,RGN25NM"
           "&returnGeometry=false&orderByFields=LAD25CD&f=json")
PPD_SUBSET = RAW / "ppd_north_west_2022_2024.csv"
ONS_FILE = RAW / "ons_lad_to_region_apr2025.csv"
MANIFEST = RAW / "MANIFEST.json"
ONS_HPSSA_CURRENT = REF / "ons_hpssa_current.csv"   # ONS median price and sales per district, year ending Dec 2022 and Dec 2024
ONS_HPSSA_SEP2023 = REF / "ons_hpssa_sep2023.csv"   # older ONS edition (20 Sep 2023), old Cumbria districts; used for the vintage note only

# Official column order of the HM Land Registry Price Paid file (the download has no header row).
PPD_COLUMNS = ["transaction_id", "price", "date_of_transfer", "postcode", "property_type", "old_new",
               "duration", "paon", "saon", "street", "locality", "town_city", "district", "county",
               "ppd_category_type", "record_status"]
# Columns kept in our raw subset. Address lines and postcode are dropped on purpose (see data/SOURCES.md).
PPD_KEEP = ["transaction_id", "price", "date_of_transfer", "property_type", "old_new", "duration",
            "town_city", "district", "county", "ppd_category_type", "record_status"]

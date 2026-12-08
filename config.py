"""Project paths and verified source constants."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WEEK_ONE = ROOT.parent / "Logistics-Data-Cleaning"
DEFAULT_INPUT = WEEK_ONE / "data/cleaned/cleaned_logistics.csv"
RAW_SHA = "fa6d022ed437155e1a2f0378710602848703c8a7f203f7ff5d77805bf8480aa6"
CLEAN_SHA = "c420230cd41b5c2dfa8266c11bfb16a1d6b3e925e3ff9a0c6c00d602416c51a4"
DICTIONARY_SHA = "9828e34669bd6d77e3b4463364cc44a5d52446b5e246fc258758cfe592566c4b"
SOURCE = "https://data.mendeley.com/datasets/8gx2fvg2k6/5"
DOI = "https://doi.org/10.17632/8gx2fvg2k6.5"
SEED = 42
MIN_GROUP = 30

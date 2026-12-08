"""Read-only source ingestion, provenance and analysis input validation."""
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

import config

DATES = ["order_date", "shipping_date"]
KEYS = ["order_id", "order_item_id"]
MEASURES = ["days_for_shipping_real", "days_for_shipment_scheduled", "sales",
            "order_profit_per_order", "order_item_discount", "order_item_discount_rate",
            "product_price", "order_item_quantity"]
CATEGORIES = ["shipping_mode", "delivery_status", "market", "order_region", "order_country",
              "category_name", "customer_segment", "order_status"]
REQUIRED = DATES + KEYS + MEASURES + CATEGORIES + ["late_delivery_risk"]
STATUSES = {"Advance shipping", "Late delivery", "Shipping canceled", "Shipping on time"}


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def inspect_csv(path: Path, encoding: str) -> tuple[int, list[str]]:
    """Verify record widths independently of Pandas and preserve original headers."""
    with path.open(encoding=encoding, newline="") as stream:
        rows = csv.reader(stream, strict=True)
        header = next(rows, [])
        if not header or len(set(header)) != len(header) or any(not name.strip() for name in header):
            raise ValueError("Missing or duplicate input headers.")
        count = 0
        for position, row in enumerate(rows, 2):
            if len(row) != len(header):
                raise ValueError(f"Invalid number of fields in record {position}.")
            count += 1
    return count, header


def load_dataset(path: Path, *, expected_sha: str | None = None) -> tuple[pd.DataFrame, dict]:
    """Validate cleaned CSV and prepare analytical columns without changing the source."""
    path = Path(path)
    if path.suffix.lower() != ".csv":
        raise ValueError("The analysis accepts cleaned CSV input.")
    digest = sha256(path)
    if expected_sha and digest != expected_sha:
        raise ValueError("Input SHA-256 differs from the expected digest.")
    count, columns = inspect_csv(path, "utf-8-sig")
    if not count:
        raise ValueError("No data records.")
    if missing := set(REQUIRED) - set(columns):
        raise ValueError(f"Required columns missing: {', '.join(sorted(missing))}.")
    frame = pd.read_csv(path, usecols=REQUIRED, dtype="string", keep_default_na=False).replace("", pd.NA)
    for name in KEYS:
        if not frame[name].str.fullmatch(r"[0-9]+", na=False).all():
            raise ValueError(f"Invalid {name}.")
    if frame["order_item_id"].duplicated().any():
        raise ValueError("Duplicate order-line identifiers require source review.")
    for name in DATES:
        parsed = pd.to_datetime(frame[name], format="%Y-%m-%d %H:%M:%S", errors="coerce")
        if parsed.isna().any():
            raise ValueError(f"Invalid required timestamp in {name}.")
        frame[name] = parsed
    if frame["shipping_date"].lt(frame["order_date"]).any():
        raise ValueError("Shipping timestamp precedes order timestamp.")
    for name in MEASURES:
        values = pd.to_numeric(frame[name], errors="coerce")
        if (frame[name].notna() & (values.isna() | ~np.isfinite(values))).any():
            raise ValueError(f"Nonfinite or invalid value in {name}.")
        frame[name] = values.astype("float64")
    nonnegative = [name for name in MEASURES if name != "order_profit_per_order"]
    if (frame[nonnegative] < 0).any().any() or frame["order_item_quantity"].le(0).any():
        raise ValueError("Measurement outside the supported domain.")
    flag = frame["late_delivery_risk"].map({"True": True, "False": False, "1": True, "0": False})
    if (frame["late_delivery_risk"].notna() & flag.isna()).any():
        raise ValueError("Unrecognized risk flag.")
    frame["late_delivery_risk"] = flag.astype("boolean")
    for name in CATEGORIES:
        frame[name] = frame[name].fillna("Unknown")
    if sha256(path) != digest:
        raise ValueError("Input changed during ingestion.")
    metadata = {
        "rows": count, "columns": len(columns), "source_columns": columns, "sha256": digest,
        "analytical_types": {name: str(dtype) for name, dtype in frame.dtypes.items()},
        "order_start": str(frame["order_date"].min()), "order_end": str(frame["order_date"].max()),
        "shipping_start": str(frame["shipping_date"].min()), "shipping_end": str(frame["shipping_date"].max()),
    }
    return frame, metadata


def verify_week_one(cleaned: Path, week_one: Path) -> dict:
    """Independently verify shapes, counts, projection and hashes from Week 1 files."""
    raw = week_one / "data/raw/DataCoSupplyChainDataset.csv"
    dictionary = week_one / "data/raw/DescriptionDataCoSupplyChain.csv"
    rejected = week_one / "data/rejected/rejected_records.csv"
    recorded = json.loads((week_one / "outputs/metrics/run_metadata.json").read_text(encoding="utf-8"))
    paths = {"raw": raw, "cleaned": cleaned, "dictionary": dictionary, "rejected": rejected}
    digests = {name: sha256(path) for name, path in paths.items()}
    for name, expected in {"raw": config.RAW_SHA, "cleaned": config.CLEAN_SHA,
                           "dictionary": config.DICTIONARY_SHA}.items():
        if digests[name] != expected:
            raise ValueError(f"Unexpected Week 1 {name} digest.")
    nr, original = inspect_csv(raw, "cp1252")
    nc, exported = inspect_csv(cleaned, "utf-8-sig")
    rejected_count, _ = inspect_csv(rejected, "utf-8-sig")
    definitions, _ = inspect_csv(dictionary, "cp1252")
    excluded = [name for name in original if recorded["column_mapping"][name] not in exported]
    if nc != nr - rejected_count or len(original) - len(excluded) + 1 != len(exported):
        raise ValueError("Week 1 record or attribute reconciliation failed.")
    if {name: sha256(path) for name, path in paths.items()} != digests:
        raise ValueError("A Week 1 source changed during verification.")
    return {"raw_rows": nr, "raw_columns": len(original), "cleaned_rows": nc,
            "cleaned_columns": len(exported), "rejected_rows": rejected_count,
            "retention": nc / nr, "excluded_attributes": excluded,
            "added_attribute": "source_record", "dictionary_entries": definitions, "sha256": digests}

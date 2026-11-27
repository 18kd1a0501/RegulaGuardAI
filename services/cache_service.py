import hashlib
import json

from pathlib import Path
from services.storage_service import (
    save_data,
    load_data
)

BASE = Path(__file__).resolve().parents[1]


def create_analysis_key(obligations):

    payload = json.dumps(
        obligations,
        sort_keys=True,
        ensure_ascii=False
    )

    digest = hashlib.sha256(
        payload.encode("utf-8")
    )

    files = [
        BASE / "data/policies/policy_handbook.json",
        BASE / "data/controls/control_register.xlsx"
    ]

    for file in files:
        digest.update(file.read_bytes())

    return "analysis_v1_" + digest.hexdigest()


def get_cached_analysis(obligations):

    key = create_analysis_key(obligations)

    return load_data(key)


def cache_analysis(obligations, findings):

    key = create_analysis_key(obligations)

    save_data(key, findings)
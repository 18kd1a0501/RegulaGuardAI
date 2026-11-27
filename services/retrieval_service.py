import json
import re
import pandas as pd
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]


def tokenize(text):
    return set(
        re.findall(
            r"[a-z0-9]+",
            str(text).lower()
        )
    )


def load_knowledge_base():

    policies = json.loads(
        (BASE / "data/policies/policy_handbook.json")
        .read_text(encoding="utf-8")
    )

    controls = pd.read_excel(
        BASE / "data/controls/control_register.xlsx"
    ).fillna("").to_dict("records")

    return policies, controls


def retrieve_evidence(obligation, top_k=2):

    policies, controls = load_knowledge_base()

    query = " ".join(
        str(obligation.get(field) or "")
        for field in [
            "title",
            "requirement",
            "category",
            "source_text"
        ]
    )

    query_tokens = tokenize(query)

    ranked = []

    for policy in policies:

        related_controls = [
            c for c in controls
            if c["policy_id"] == policy["policy_id"]
        ]

        evidence = {
            "policy": policy,
            "controls": related_controls
        }

        tokens = tokenize(
            json.dumps(evidence)
        )

        score = len(query_tokens & tokens)

        ranked.append((score, evidence))

    ranked.sort(
        key=lambda item: item[0],
        reverse=True
    )

    return [
        evidence
        for score, evidence in ranked[:top_k]
        if score > 0
    ]
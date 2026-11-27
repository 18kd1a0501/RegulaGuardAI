import json
import pandas as pd
from pathlib import Path

BASE = Path(__file__).resolve().parent

policies = [
    {
        "policy_id": "POL-001",
        "title": "Privileged Access Review",
        "content": "Privileged user access must be reviewed every 180 days."
    },
    {
        "policy_id": "POL-002",
        "title": "Log Retention",
        "content": "System access logs must be retained for 6 months."
    },
    {
        "policy_id": "POL-003",
        "title": "Multi-Factor Authentication",
        "content": "MFA is mandatory for all privileged accounts."
    },
    {
        "policy_id": "POL-004",
        "title": "Incident Reporting",
        "content": "Security incidents must be reported within 24 hours."
    }
]

controls = [
    {
        "control_id": "CTL-001",
        "policy_id": "POL-001",
        "control": "Privileged Access Review",
        "implementation": "Access review every 180 days",
        "owner": "IAM Team",
        "system": "Identity Management"
    },
    {
        "control_id": "CTL-002",
        "policy_id": "POL-002",
        "control": "Log Retention",
        "implementation": "Logs retained for 6 months",
        "owner": "Infrastructure Team",
        "system": "Logging Platform"
    },
    {
        "control_id": "CTL-003",
        "policy_id": "POL-003",
        "control": "MFA",
        "implementation": "MFA enabled for all privileged accounts",
        "owner": "IT Security Team",
        "system": "Authentication Platform"
    },
    {
        "control_id": "CTL-004",
        "policy_id": "POL-004",
        "control": "Incident Reporting",
        "implementation": "Security incidents reported within 24 hours",
        "owner": "SOC Team",
        "system": "Incident Management"
    }
]

policy_path = BASE / "data/policies/policy_handbook.json"
control_path = BASE / "data/controls/control_register.xlsx"

policy_path.parent.mkdir(parents=True, exist_ok=True)
control_path.parent.mkdir(parents=True, exist_ok=True)

policy_path.write_text(
    json.dumps(policies, indent=2),
    encoding="utf-8"
)

pd.DataFrame(controls).to_excel(
    control_path,
    index=False
)

print("Mock policy handbook created")
print("Mock control register created")
print("Test data generation successful!")
from datetime import date, timedelta

from services.storage_service import (
    save_data,
    load_data
)


def generate_remediation_plans(findings):

    plans = []

    timelines = {
        "High": 7,
        "Medium": 15,
        "Low": 30,
        "None": 15
    }

    for finding in findings:

        if finding["review_status"] == "Rejected":
            continue

        if finding["status"] not in [
            "Non-compliant",
            "Partially compliant",
            "Insufficient evidence"
        ]:
            continue

        severity = finding.get(
            "severity", "Medium"
        )

        days = timelines.get(severity, 15)

        target_key = (
            "target_date_" + finding["finding_id"]
        )

        target_date = load_data(target_key)

        if target_date is None:

            target_date = str(
                date.today() + timedelta(days=days)
            )

            save_data(
                target_key,
                target_date
            )

        remaining_days = (
            date.fromisoformat(target_date)
            - date.today()
        ).days

        review_status = finding.get(
            "review_status", "Pending"
        )

        if review_status == "Approved":

            action_status = "Open"

            if remaining_days < 0:
                action_status = "Overdue"

        else:

            action_status = "Awaiting Approval"

        plans.append({
            "action_id": (
                "ACT-" + finding["finding_id"]
            ),
            "finding_id": finding["finding_id"],
            "obligation_id": finding["obligation_id"],
            "requirement": finding["requirement"],
            "gap": finding.get("gap_description"),
            "action": finding.get("recommended_action"),
            "owner": finding.get("owner", "Unassigned"),
            "priority": severity,
            "proposed_target_date": target_date,
            "remaining_days": remaining_days,
            "review_status": review_status,
            "action_status": action_status
        })

    return plans
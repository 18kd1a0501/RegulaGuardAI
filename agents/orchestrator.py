from typing import TypedDict
from uuid import uuid4

from langgraph.graph import StateGraph, START, END

from agents.extraction_agent import extract_obligations
from agents.gap_agent import analyze_gaps
from agents.remediation_agent import generate_remediation_plans

from services.cache_service import (
    get_cached_analysis,
    cache_analysis
)

from services.storage_service import save_data

from app.database import (
    save_findings,
    load_findings
)


class WorkflowState(TypedDict, total=False):

    documents: list
    obligations: list
    findings: list
    plans: list
    logs: list

    reuse_obligations: bool
    reuse_findings: bool

    status: str


def check_inputs(state):

    logs = state.get("logs", [])

    logs.append("Checking workflow inputs")

    if (
        state.get("reuse_obligations")
        and state.get("obligations")
    ):
        logs.append("Reusing saved obligations")

    elif not state.get("documents"):

        raise ValueError(
            "Upload regulatory documents first"
        )

    return {"logs": logs}


def route_extraction(state):

    if (
        state.get("reuse_obligations")
        and state.get("obligations")
    ):
        return "analyze"

    return "extract"


def extraction_node(state):

    obligations = []

    logs = state["logs"]

    for document in state["documents"]:

        results = extract_obligations(document)

        for item in results:

            item["obligation_id"] = (
                f"OBL-{uuid4().hex[:12].upper()}"
            )

        obligations.extend(results)

        logs.append(
            f"Extracted {len(results)} obligations "
            f"from {document['filename']}"
        )

    save_data("obligations", obligations)

    return {
        "obligations": obligations,
        "logs": logs
    }


def analysis_node(state):

    obligations = state["obligations"]

    logs = state["logs"]

    if not obligations:
        logs.append("No obligations found")
        return {
            "findings": [],
            "logs": logs
        }

    obligation_ids = {
        o["obligation_id"]
        for o in obligations
    }

    if state.get("reuse_findings"):

        existing = [
            f for f in load_findings()
            if f["obligation_id"] in obligation_ids
        ]

        existing_ids = {
            f["obligation_id"]
            for f in existing
        }

        if existing_ids == obligation_ids:

            logs.append(
                "Reusing historical findings. "
                "No new AI analysis performed."
            )

            return {
                "findings": existing,
                "logs": logs
            }

    findings = get_cached_analysis(obligations)

    if findings is not None:

        logs.append("Reused cached gap analysis")

    else:

        findings = analyze_gaps(obligations)

        cache_analysis(
            obligations,
            findings
        )

        logs.append(
            "Completed AI policy mapping "
            "and gap analysis"
        )

    return {
        "findings": findings,
        "logs": logs
    }


def validation_node(state):

    findings = state["findings"]

    logs = state["logs"]

    unverified = sum(
        not f.get("citation_verified")
        or not f.get("evidence_verified")
        for f in findings
    )

    logs.append(
        f"Evidence validation: {unverified} "
        "findings require additional verification"
    )

    logs.append(
        "All findings require officer review "
        "unless previously reviewed"
    )

    return {"logs": logs}


def remediation_node(state):

    findings = state["findings"]

    # Preserve existing officer decisions
    existing = {
        f["finding_id"]: f
        for f in load_findings()
    }

    findings = [
        existing.get(f["finding_id"], f)
        for f in findings
    ]

    plans = generate_remediation_plans(
        findings
    )

    logs = state["logs"]

    logs.append(
        f"Prepared {len(plans)} remediation plans"
    )

    return {
        "findings": findings,
        "plans": plans,
        "logs": logs
    }


def persistence_node(state):

    save_findings(state["findings"])

    logs = state["logs"]

    logs.append("Findings persisted in SQLite")

    logs.append(
        "Assessment finished. "
        "Officer review available."
    )

    save_data("workflow_logs", logs)

    return {
        "logs": logs,
        "status": "Completed"
    }


def build_workflow():

    graph = StateGraph(WorkflowState)

    graph.add_node(
        "check_inputs",
        check_inputs
    )

    graph.add_node(
        "extract",
        extraction_node
    )

    graph.add_node(
        "analyze",
        analysis_node
    )

    graph.add_node(
        "validate",
        validation_node
    )

    graph.add_node(
        "remediate",
        remediation_node
    )

    graph.add_node(
        "persist",
        persistence_node
    )

    graph.add_edge(
        START, "check_inputs"
    )

    graph.add_conditional_edges(
        "check_inputs",
        route_extraction,
        {
            "extract": "extract",
            "analyze": "analyze"
        }
    )

    graph.add_edge("extract", "analyze")

    graph.add_edge("analyze", "validate")

    graph.add_edge("validate", "remediate")

    graph.add_edge("remediate", "persist")

    graph.add_edge("persist", END)

    return graph.compile()
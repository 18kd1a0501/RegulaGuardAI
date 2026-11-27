from agents.orchestrator import build_workflow


def run_assessment(
    documents,
    obligations=None,
    reuse_obligations=False,
    reuse_findings=False
):

    workflow = build_workflow()

    initial_state = {
        "documents": documents,
        "obligations": obligations or [],
        "findings": [],
        "plans": [],
        "logs": [],
        "reuse_obligations": reuse_obligations,
        "reuse_findings": reuse_findings,
        "status": "Running"
    }

    result = workflow.invoke(initial_state)

    return result
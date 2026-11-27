import sys
from pathlib import Path
import json
import pandas as pd
from uuid import uuid4

from agents.gap_agent import analyze_gaps

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1])
)

import streamlit as st
from services.pdf_service import extract_pdf_text
from agents.extraction_agent import extract_obligations
from agents.remediation_agent import (
    generate_remediation_plans
)

from app.database import (
    init_db,
    save_findings,
    load_findings,
    review_finding,
    load_audit_logs
)
from services.storage_service import (
    init_storage,
    save_data,
    load_data
)

from services.cache_service import (
    get_cached_analysis,
    cache_analysis
)

from services.workflow_service import run_assessment
from frontend.theme import apply_theme

from frontend.dashboard_ui import (
    render_dashboard
)
from frontend.assistant_ui import render_assistant
from frontend.discovery_ui import render_discovery
from frontend.monitoring_ui import render_monitoring

st.set_page_config(
    page_title="RegulaGuard AI",
    page_icon="🛡️",
    layout="wide"
)
apply_theme()

init_db()
init_storage()

# Initialize application state
if "documents" not in st.session_state:
    st.session_state.documents = load_data(
        "documents", []
    )

if "obligations" not in st.session_state:
    st.session_state.obligations = load_data(
        "obligations", []
    )

if "findings" not in st.session_state:
    st.session_state.findings = load_findings()

with st.sidebar.expander("Import saved obligations"):

    saved_file = st.file_uploader(
        "Upload obligations.json",
        type=["json"],
        key="saved_obligations"
    )

    if st.button("Load Saved Obligations"):

        if saved_file:

            try:
                saved = json.loads(
                    saved_file.getvalue()
                )

                if not isinstance(saved, list):
                    raise ValueError(
                        "Expected a list of obligations"
                    )

                if not all(
                    isinstance(o, dict)
                    and "obligation_id" in o
                    and "requirement" in o
                    for o in saved
                ):
                    raise ValueError(
                        "Invalid obligation structure"
                    )

                st.session_state.obligations = saved

                save_data("obligations", saved)


                st.success(
                    f"Loaded {len(saved)} obligations"
                )

            except Exception as error:
                st.error(str(error))

with st.sidebar.expander(
    "Import saved findings"
):

    findings_file = st.file_uploader(
        "Upload findings.json",
        type=["json"],
        key="saved_findings"
    )

    if st.button("Load Saved Findings"):

        if findings_file:

            try:

                saved = json.loads(
                    findings_file.getvalue()
                )

                if not isinstance(saved, list):
                    raise ValueError(
                        "Expected a list of findings"
                    )

                required = {
                    "finding_id",
                    "obligation_id",
                    "requirement",
                    "status"
                }

                if not all(
                    isinstance(f, dict)
                    and required.issubset(f)
                    for f in saved
                ):
                    raise ValueError(
                        "Invalid findings structure"
                    )

                save_findings(saved)

                st.session_state.findings = (
                    load_findings()
                )

                st.success(
                    "Saved findings loaded"
                )

            except Exception as error:
                st.error(str(error))

st.title("🛡️ RegulaGuard AI")
st.caption(
    "From regulatory change to actionable compliance"
)

# Sidebar navigation
st.sidebar.markdown("""
<div style="padding:15px 5px;margin-bottom:15px">
<div style="font-size:28px;font-weight:800;color:white">🛡️ RegulaGuard AI</div>
<div style="font-size:12px;color:#B5C7E5">From regulatory change to actionable compliance</div>
</div>
""", unsafe_allow_html=True)

st.sidebar.divider()

st.sidebar.caption("WORKSPACE")

page = st.sidebar.radio(
    "Select Module",
    [
        "Dashboard",
        "Regulatory Circulars",
        "AI Assessment",
        "Obligation Extraction",
        "Compliance Gap Analysis",
        "Remediation Plans",
        "Officer Review",
        "Audit Trail",
        "Policy Assistant",
        "Data Discovery",
        "Regulatory Monitoring"
    ]
)

st.sidebar.divider()

st.sidebar.markdown(
    "**AI Engine**"
)

st.sidebar.caption(
    "Gemini + LangGraph"
)

st.sidebar.markdown(
    "**Storage**"
)

st.sidebar.caption(
    "SQLite Persistent Database"
)

st.sidebar.divider()

st.sidebar.caption(
    "Mavericks Gen AI Designathon 2026"
)

st.sidebar.caption(
    "RegulaGuard AI | Version 1.0"
)

st.header(page)

# Dashboard
if page == "Dashboard":

    render_dashboard()

# Regulatory document ingestion
elif page == "Regulatory Circulars":

    st.subheader("Upload Regulatory Documents")

    st.write(
        "Upload circulars issued by RBI, SEBI, "
        "IRDAI or other regulatory authorities."
    )

    files = st.file_uploader(
        "Select PDF documents",
        type=["pdf"],
        accept_multiple_files=True
    )

    if st.button(
        "Process Documents",
        type="primary",
        disabled=not files
    ):

        with st.spinner("Extracting document contents..."):

            for file in files:

                try:
                    document = extract_pdf_text(
                        file.getvalue(),
                        file.name
                    )

                    if document["total_words"] == 0:
                        st.warning(
                            f"{file.name}: No readable text. "
                            "OCR may be required."
                        )
                        continue

                    # Prevent duplicate document entries
                    st.session_state.documents = [
                        doc for doc
                        in st.session_state.documents
                        if doc["filename"] != file.name
                    ]

                    st.session_state.documents.append(
                        document
                    )
                    save_data(
                        "documents",
                        st.session_state.documents
                    )

                    st.success(
                        f"Processed: {file.name}"
                    )

                except Exception as error:
                    st.error(
                        f"{file.name}: {error}"
                    )

    st.divider()
    st.subheader("Document Repository")

    for doc in st.session_state.documents:

        with st.expander(doc["filename"]):

            col1, col2 = st.columns(2)

            col1.metric(
                "Total Pages",
                doc["total_pages"]
            )

            col2.metric(
                "Total Words",
                doc["total_words"]
            )

            for pdf_page in doc["pages"]:

                st.markdown(
                    f"**Page {pdf_page['page_number']}**"
                )

                st.text(pdf_page["text"])

                st.divider()

elif page == "AI Assessment":

    st.subheader("Agentic Compliance Assessment")

    st.caption(
        "Automated regulatory analysis "
        "powered by LangGraph and Gemini"
    )

    documents = st.session_state.documents

    obligations = st.session_state.obligations

    col1, col2 = st.columns(2)

    col1.metric(
        "Available Circulars",
        len(documents)
    )

    col2.metric(
        "Saved Obligations",
        len(obligations)
    )

    reuse_obligations = st.checkbox(
        "Reuse saved obligations",
        value=bool(obligations)
    )

    reuse_findings = st.checkbox(
        "Reuse historical findings for testing",
        value=False,
        disabled=not reuse_obligations
    )

    if reuse_obligations:

        st.caption(
            "Disable this option when analyzing "
            "new or modified circulars."
        )

    if reuse_findings:

        st.warning(
            "Historical results are reused without "
            "rechecking updated policies or controls."
        )

    if st.button(
        "Run Complete Compliance Assessment",
        type="primary"
    ):

        try:

            with st.spinner(
                "Executing LangGraph workflow..."
            ):

                result = run_assessment(
                    documents=documents,
                    obligations=obligations,
                    reuse_obligations=reuse_obligations,
                    reuse_findings=(
                        reuse_findings
                        and reuse_obligations
                    )
                )

                st.session_state.obligations = (
                    result["obligations"]
                )

                st.session_state.findings = (
                    load_findings()
                )

                st.session_state.assessment_result = (
                    result
                )

            st.success(
                "Compliance assessment completed!"
            )

        except Exception as error:

            st.error(str(error))

    result = st.session_state.get(
        "assessment_result"
    )

    if result:

        st.divider()

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Obligations",
            len(result["obligations"])
        )

        col2.metric(
            "Findings",
            len(result["findings"])
        )

        col3.metric(
            "Remediation Plans",
            len(result["plans"])
        )

        st.info(
            "Navigate to Officer Review "
            "to validate pending findings."
        )

    logs = load_data("workflow_logs", [])

    if logs:

        st.subheader("Workflow Execution History")

        for index, log in enumerate(logs, 1):

            st.markdown(
                f"**Step {index}:** {log}"
            )

elif page == "Obligation Extraction":

    st.subheader("AI Obligation Extraction")

    st.write(
        "Extract actionable regulatory obligations "
        "using Generative AI."
    )

    if not st.session_state.documents:

        st.warning(
            "Please upload and process regulatory "
            "circulars first."
        )

    else:

        st.metric(
            "Available Documents",
            len(st.session_state.documents)
        )

        if st.button(
            "Extract Obligations",
            type="primary"
        ):

            all_obligations = []

            progress = st.progress(0)

            documents = st.session_state.documents

            for index, doc in enumerate(documents):

                try:

                    with st.spinner(
                        f"Analyzing {doc['filename']}..."
                    ):

                        results = extract_obligations(doc)

                        all_obligations.extend(results)

                    st.success(
                        f"{doc['filename']}: "
                        f"{len(results)} obligations found"
                    )

                except Exception as error:

                    st.error(
                        f"{doc['filename']}: {error}"
                    )

                progress.progress(
                    (index + 1) / len(documents)
                )

            for index, item in enumerate(
                all_obligations, start=1
            ):

                item["obligation_id"] = (
                    f"OBL-{uuid4().hex[:12].upper()}"
                )

            st.session_state.obligations = (
                all_obligations
            )

        obligations = st.session_state.obligations

        if obligations:

            st.divider()

            verified = sum(
                bool(o["citation_verified"])
                for o in obligations
            )

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Total Obligations",
                len(obligations)
            )

            col2.metric(
                "Verified Quotes",
                verified
            )

            col3.metric(
                "Unverified Quotes",
                len(obligations) - verified
            )

            st.subheader("Extracted Obligations")

            for item in obligations:

                heading = (
                    f"{item['obligation_id']} - "
                    f"{item.get('title', 'Obligation')}"
                )

                with st.expander(heading):

                    st.markdown("**Requirement**")

                    st.write(item.get("requirement"))

                    col1, col2 = st.columns(2)

                    col1.write(
                        "**Category:** "
                        + str(item.get("category"))
                    )

                    col2.write(
                        "**Applicable to:** "
                        + str(item.get("applicable_to"))
                    )

                    col1.write(
                        "**Deadline:** "
                        + str(
                            item.get("deadline")
                            or "Not specified"
                        )
                    )

                    col2.write(
                        "**Frequency:** "
                        + str(
                            item.get("frequency")
                            or "Not specified"
                        )
                    )

                    st.markdown(
                        "**Plain Language Summary**"
                    )

                    st.write(
                        item.get("plain_language_summary")
                    )

                    st.markdown("**Regulatory Evidence**")

                    st.info(
                        item.get("source_text")
                        or "No source quote supplied"
                    )

                    st.caption(
                        f"Document: "
                        f"{item['source_document']} | "
                        f"Page: {item['page_number']} | "
                        f"Clause: "
                        f"{item.get('clause') or 'Unknown'}"
                    )

                    if item["citation_verified"]:

                        st.success(
                            "Source quote verified"
                        )

                    else:

                        st.warning(
                            "Source quote requires "
                            "manual verification"
                        )

            st.download_button(
                "Download Obligations JSON",
                data=__import__("json").dumps(
                    obligations,
                    indent=2
                ),
                file_name="obligations.json",
                mime="application/json"
            )

elif page == "Compliance Gap Analysis":

    st.subheader("AI Compliance Gap Analysis")

    obligations = st.session_state.obligations

    if not obligations:

        st.warning(
            "Extract obligations or import "
            "saved obligations first."
        )

    else:

        st.metric(
            "Available Obligations",
            len(obligations)
        )

        if st.button(
            "Analyze Compliance Gaps",
            type="primary"
        ):

            try:

                with st.spinner(
                    "Mapping policies and analyzing gaps..."
                ):

                    findings = get_cached_analysis(obligations)

                    if findings is not None:

                        st.info(
                            "Using saved analysis. "
                            "No additional AI request required."
                        )

                    else:

                        findings = analyze_gaps(obligations)

                        cache_analysis(
                            obligations,
                            findings
                        )

                    save_findings(findings)

                    st.session_state.findings = load_findings()

                st.success("Compliance analysis completed")

            except Exception as error:
                st.error(str(error))

        findings = st.session_state.findings

        if findings:

            compliant = sum(
                f["status"] == "Compliant"
                for f in findings
            )

            gaps = sum(
                f["status"] in [
                    "Non-compliant",
                    "Partially compliant"
                ]
                for f in findings
            )

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Analyzed Obligations",
                len(findings)
            )

            col2.metric(
                "Compliant",
                compliant
            )

            col3.metric(
                "Compliance Gaps",
                gaps
            )

            st.dataframe(
                pd.DataFrame(findings)[[
                    "finding_id",
                    "obligation_id",
                    "status",
                    "severity",
                    "owner",
                    "review_status"
                ]],
                use_container_width=True
            )

            for f in findings:

                with st.expander(
                    f"{f['finding_id']} - "
                    f"{f['requirement']}"
                ):

                    status = f["status"]

                    if status == "Compliant":
                        st.success(status)

                    elif status == "Non-compliant":
                        st.error(status)

                    else:
                        st.warning(status)

                    col1, col2 = st.columns(2)

                    with col1:

                        st.markdown(
                            "**Regulatory Requirement**"
                        )

                        st.write(f["requirement"])

                        st.info(
                            f.get("source_text") or
                            "Unavailable"
                        )

                        st.caption(
                            f"{f.get('source_document')} | "
                            f"Page {f.get('page_number')} | "
                            f"Clause {f.get('clause')}"
                        )

                    with col2:

                        st.markdown(
                            "**Internal Evidence**"
                        )

                        st.write(
                            "Policy:",
                            f.get("policy_id")
                        )

                        st.write(
                            f.get("policy_evidence")
                        )

                        st.write(
                            "Control:",
                            f.get("control_id")
                        )

                        st.write(
                            f.get("control_evidence")
                        )

                    st.markdown("**Gap Description**")

                    st.write(
                        f.get("gap_description")
                    )

                    st.write(
                        "**Severity:**",
                        f.get("severity")
                    )

                    st.write(
                        "**Responsible Owner:**",
                        f.get("owner")
                    )

                    st.markdown(
                        "**Recommended Action**"
                    )

                    st.write(
                        f.get("recommended_action")
                    )

                    st.markdown(
                        "**Evidence Confidence Score**"
                    )

                    st.progress(
                        f["confidence_score"] / 100
                    )

                    st.caption(
                        "Evidence verification: "
                        f"{f['confidence_score']}%"
                        " | Officer review required"
                    )

            st.download_button(
                "Download Findings JSON",
                data=json.dumps(
                    findings,
                    indent=2
                ),
                file_name="findings.json",
                mime="application/json"
            )

elif page == "Remediation Plans":

    st.subheader("Remediation Action Plans")

    findings = load_findings()

    plans = generate_remediation_plans(
        findings
    )

    if not plans:

        st.info(
            "No remediation actions available."
        )

    else:

        st.metric(
            "Remediation Actions",
            len(plans)
        )

        st.caption(
            "Target dates are proposed internal "
            "deadlines, subject to officer review."
        )

        for plan in plans:

            with st.expander(
                f"{plan['action_id']} - "
                f"{plan['owner']}"
            ):

                st.write(
                    "**Requirement:**",
                    plan["requirement"]
                )

                st.write(
                    "**Compliance Gap:**",
                    plan["gap"]
                )

                st.write(
                    "**Recommended Action:**",
                    plan["action"]
                )

                col1, col2 = st.columns(2)

                col1.markdown(f"**Owner:** {plan['owner']}")

                col2.markdown(f"**Priority:** {plan['priority']}")

                col1.markdown(f"**Proposed Target Date:** {plan['proposed_target_date']}")

                col2.markdown(f"**Review Status:** {plan['review_status']}")

                col1.markdown(
                    f"**Remaining Days:** {plan['remaining_days']}"
                )

                col2.markdown(
                    f"**Action Status:** {plan['action_status']}"
                )

        st.download_button(
            "Download Remediation Plans",
            data=json.dumps(
                plans,
                indent=2
            ),
            file_name="remediation_plans.json",
            mime="application/json"
        )


elif page == "Officer Review":

    st.subheader("Compliance Officer Review")

    findings = load_findings()

    if not findings:

        st.warning(
            "Import or generate findings first."
        )

    else:

        officer = st.text_input(
            "Compliance Officer Name",
            value="Demo Compliance Officer"
        )

        options = {
            f["finding_id"]: f
            for f in findings
        }

        selected_id = st.selectbox(
            "Select Finding",
            list(options.keys()),
            format_func=lambda x: (
                f"{x} - "
                f"{options[x]['requirement']}"
            )
        )

        finding = options[selected_id]

        st.write(
            "**Current Review Status:**",
            finding["review_status"]
        )

        col1, col2 = st.columns(2)

        with col1:

            st.markdown(
                "### Regulatory Evidence"
            )

            st.info(
                finding.get("source_text")
                or "Unavailable"
            )

            st.caption(
                f"{finding.get('source_document')} | "
                f"Page {finding.get('page_number')} | "
                f"Clause {finding.get('clause')}"
            )

        with col2:

            st.markdown(
                "### Internal Evidence"
            )

            st.write(
                finding.get("policy_evidence")
            )

            st.write(
                finding.get("control_evidence")
            )

        statuses = [
            "Compliant",
            "Non-compliant",
            "Partially compliant",
            "Insufficient evidence"
        ]

        severities = [
            "High", "Medium", "Low", "None"
        ]

        with st.form(
            f"review_{selected_id}"
        ):

            status = st.selectbox(
                "Compliance Status",
                statuses,
                index=statuses.index(
                    finding["status"]
                )
            )

            severity = st.selectbox(
                "Severity",
                severities,
                index=severities.index(
                    finding.get("severity", "None")
                )
            )

            gap = st.text_area(
                "Gap Description",
                value=finding.get(
                    "gap_description"
                ) or ""
            )

            action = st.text_area(
                "Recommended Action",
                value=finding.get(
                    "recommended_action"
                ) or ""
            )

            owner = st.text_input(
                "Responsible Owner",
                value=finding.get(
                    "owner", "Unassigned"
                )
            )

            remarks = st.text_area(
                "Officer Remarks"
            )

            decision = st.radio(
                "Review Decision",
                [
                    "Approved",
                    "Edited",
                    "Rejected"
                ],
                horizontal=True
            )

            submitted = st.form_submit_button(
                "Submit Decision",
                type="primary"
            )

            if submitted:

                if not officer.strip():

                    st.error(
                        "Officer name is required."
                    )

                elif not remarks.strip():

                    st.error(
                        "Please provide review remarks."
                    )

                else:

                    updated = dict(finding)

                    updated.update({
                        "status": status,
                        "severity": severity,
                        "gap_description": gap,
                        "recommended_action": action,
                        "owner": owner
                    })

                    review_finding(
                        selected_id,
                        officer,
                        decision,
                        remarks,
                        updated
                    )

                    st.session_state.findings = (
                        load_findings()
                    )

                    st.success(
                        f"Finding {decision.lower()} "
                        "successfully. Audit recorded."
                    )


elif page == "Audit Trail":

    st.subheader("Compliance Audit Trail")

    logs = load_audit_logs()

    if not logs:

        st.info(
            "No review actions recorded yet."
        )

    else:

        st.metric(
            "Recorded Audit Events",
            len(logs)
        )

        df = pd.DataFrame(logs)

        st.dataframe(
            df[[
                "id",
                "finding_id",
                "actor",
                "action",
                "remarks",
                "timestamp"
            ]],
            use_container_width=True
        )

        for log in logs:

            with st.expander(
                f"{log['finding_id']} | "
                f"{log['action']} | "
                f"{log['timestamp']}"
            ):

                st.write(
                    "**Officer:**",
                    log["actor"]
                )

                st.write(
                    "**Remarks:**",
                    log["remarks"]
                )

                col1, col2 = st.columns(2)

                with col1:

                    st.markdown("**Before Review**")

                    st.json(
                        json.loads(log["old_data"])
                    )

                with col2:

                    st.markdown("**After Review**")

                    st.json(
                        json.loads(log["new_data"])
                    )

        st.download_button(
            "Export Audit Trail",
            data=df.to_csv(index=False),
            file_name="audit_trail.csv",
            mime="text/csv"
        )

elif page == "Policy Assistant":

    render_assistant()


elif page == "Data Discovery":

    render_discovery()

elif page == "Regulatory Monitoring":

    render_monitoring()

else:
    st.info("Module under development")
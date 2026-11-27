# RegulaGuard AI

**From regulatory change to actionable compliance**

Agentic AI-powered regulatory change and compliance copilot built for Hexaware Mavericks Overnight Gen AI Designathon 2026 — Track 1: AI Regulatory Change & Compliance Copilot.

## Overview

Regulated organizations receive frequent circulars and regulatory instructions. Compliance teams must interpret requirements, identify affected policies and controls, assign corrective actions and maintain evidence of decisions. Manual processing is time-consuming and can lead to missed obligations, inconsistent interpretations and audit findings.

RegulaGuard AI brings these activities into a single evidence-driven workflow. It uses Gemini to extract obligations and assess gaps, lightweight retrieval-augmented generation (RAG) to retrieve internal policy and control evidence, LangGraph to orchestrate processing, and SQLite to preserve findings and officer decisions. All regulatory interpretations remain subject to human review.

## Key capabilities

| Module | Capability |
|---|---|
| Dashboard | Compliance metrics, status charts, department risk and review overview |
| Regulatory Circulars | PDF ingestion and page-wise text extraction |
| AI Assessment | Coordinated LangGraph workflow with reusable results |
| Obligation Extraction | Requirements, applicability, deadlines, frequency, page and clause references |
| Compliance Gap Analysis | Policy/control retrieval, evidence checks, compliance status, severity and confidence indicators |
| Remediation Plans | Proposed corrective actions, owners, persistent target dates and overdue indicators |
| Officer Review | Approve, edit or reject findings |
| Audit Trail | Persistent before-and-after review records |
| Policy Assistant | Employee Q&A grounded in approved internal policies with verified source quotes |
| Data Discovery | Local SQLite, CSV and Excel field classification and privacy risk reporting |
| Regulatory Monitoring | Official RSS discovery, deduplication, review status and export; separate synthetic demo mode |

## Architecture

```mermaid
flowchart TD
    U[Compliance officer / employee] --> UI[Streamlit UI]
    RSS[Official regulatory RSS feeds] --> M[Regulatory Watchtower]
    M --> UI
    UI --> PDF[PDF ingestion - PyMuPDF]
    PDF --> G[LangGraph orchestrator]
    G --> C{Reuse saved obligations?}
    C -- No --> E[Gemini obligation extraction]
    C -- Yes --> R[Policy and control retrieval]
    E --> R
    P[Mock approved policy handbook and control register] --> R
    R --> A[Gap analysis - Gemini or cached results]
    A --> V[Evidence checks]
    V --> T[Remediation preparation]
    T --> DB[(SQLite)]
    DB --> H[Officer review: approve / edit / reject]
    H --> DB
    H --> AU[Audit trail]
    UI --> Q[Policy Q&A - approved policy RAG]
    P --> Q
    Q --> DB
    UI --> D[Local personal data discovery]
    D --> X[Privacy discovery report]
    DB --> UI
```

### Agentic workflow

1. Validate assessment inputs and choose fresh extraction or reuse of saved obligations.
2. Extract actionable obligations and retain source references.
3. Retrieve relevant internal policies and controls using lightweight keyword-based retrieval.
4. Compare requirements with existing controls, generate findings and verify supporting evidence.
5. Prepare remediation plans and persist results; preserve previous officer decisions.
6. Hand off findings to the officer review screen. No automatic regulatory sign-off is performed.

The implementation is a controlled agentic workflow, not an unrestricted autonomous agent. The graph ends at the review handoff; officer decisions are handled separately by the application rather than a native LangGraph interrupt.

## Technology stack

- Python 3.12 (tested lab environment)
- Streamlit, Plotly and CSS for the user interface
- Google Gemini API via REST for generative AI
- LangGraph for stateful workflow orchestration
- PyMuPDF for PDF text extraction
- Pandas and openpyxl for tabular data and Excel processing
- SQLite for findings, audit history, storage and caching
- Requests and Python XML parsing for regulatory RSS feeds
- Python regular expressions for local privacy discovery

## Project structure

Key files and folders used by the prototype (additional local modules may be present):

```text
RegulaGuardAI/
├── app/
│   └── database.py
├── agents/
│   ├── extraction_agent.py
│   ├── gap_agent.py
│   ├── remediation_agent.py
│   ├── orchestrator.py
│   ├── policy_qa_agent.py
│   ├── data_discovery_agent.py
│   └── monitoring_agent.py
├── services/
│   ├── llm_service.py
│   ├── retrieval_service.py
│   ├── storage_service.py
│   ├── cache_service.py
│   └── workflow_service.py
├── frontend/
│   ├── dashboard.py
│   ├── dashboard_ui.py
│   ├── theme.py
│   ├── assistant_ui.py
│   ├── discovery_ui.py
│   └── monitoring_ui.py
├── data/
│   ├── policies/policy_handbook.json
│   ├── controls/control_register.xlsx
│   └── sample_bank.db                  # generated sample
├── acceptance_tests/
│   ├── circulars/                      # historical public RBI PDFs
│   └── reports/                        # generated acceptance reports
├── test_reports/                       # generated regression reports
├── generate_sample_database.py
├── master_test.py
├── acceptance_test.py
├── requirements.txt
└── README.md
```

## Getting started

### Prerequisites

Python 3.12, a terminal, and a Gemini API key for live AI features. Internet access is needed for dependency installation, live AI requests and live regulatory monitoring. Local and mocked testing does not require Gemini requests.

### Installation (Windows PowerShell)

From the repository root:

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

Configure a local `.env` file using the environment variable names expected by `services/llm_service.py` in the checked-out version. Use your own Gemini API key and a model available to your account. Do not commit the key or `.env` file. A consumer ChatGPT or Google subscription is not a substitute for API credentials or quota.

Ensure the mock policy handbook and control register are present in their respective data folders. Policies intended for the Q&A assistant must have `approval_status` set to `Approved`.

Generate the synthetic banking database for the privacy discovery demo:

```powershell
.\venv\Scripts\python.exe generate_sample_database.py
```

Launch the application:

```powershell
.\venv\Scripts\python.exe -m streamlit run frontend/dashboard.py
```

Open `http://localhost:8501` in your browser. On macOS/Linux, use `venv/bin/python` instead of the Windows virtual environment executable.

## Demonstration workflow

1. Upload regulatory PDFs in **Regulatory Circulars** and process the documents.
2. Open **AI Assessment** and run the complete compliance assessment. Disable reuse options for new or changed inputs; historical reuse is intended for testing and can bypass updated policy checks.
3. Inspect **Obligation Extraction** and **Compliance Gap Analysis** for requirements, source quotes, policy/control mapping and severity.
4. Open **Remediation Plans** to inspect proposed actions and owners.
5. In **Officer Review**, approve, edit or reject a finding. Confirm the corresponding change in **Audit Trail**.
6. Return to **Dashboard** to view the updated overview.
7. Demonstrate the three bonus modules: approved-policy Q&A, synthetic banking data discovery and regulatory monitoring (RBI live or clearly labelled demo mode).

## Testing and validation

### Automated regression tests

```powershell
# Offline regression checks (mocked AI and network)
.\venv\Scripts\python.exe master_test.py

# Include live Gemini and RBI integration checks
.\venv\Scripts\python.exe master_test.py --live
```

Reports are generated in `test_reports/test_results.csv` and `test_reports/test_results.json`. The runner uses an isolated temporary database and mock policy/control fixtures.

**Recorded result:** 65 test records, 63 passed, 0 failed, 0 errors and 2 skipped. This comprises 59 offline checks and four live integration checks. The two skipped records were real-circular acceptance and manual browser acceptance, which are separate activities. The 100% executed-test pass rate is not a claim of general AI accuracy.

Live checks matched the expected four synthetic obligations with four verified citations, two compliant and two non-compliant classifications, the MFA policy citation, and successful RBI feed retrieval.

### Historical regulatory acceptance testing

Place the three historical original RBI PDFs under `acceptance_tests/circulars/` with the following filenames:

| Filename | Publication |
|---|---|
| `credit_reporting.pdf` | Frequency of reporting of credit information (8 August 2024) |
| `penal_charges.pdf` | Fair Lending Practice — Penal Charges in Loan Accounts (18 August 2023) |
| `payment_accessibility.pdf` | Facilitating accessibility to digital payment systems (11 October 2024) |

```powershell
# Prepare isolated mock policies, controls and expected results
.\venv\Scripts\python.exe acceptance_test.py

# Run live acceptance assessment
.\venv\Scripts\python.exe acceptance_test.py --live

# Recompare saved results without new AI calls
.\venv\Scripts\python.exe acceptance_test.py --compare
```

Reports are generated under `acceptance_tests/reports/`. The recorded run processed five selected pages across three original circulars using eight predefined benchmark requirements and corresponding mock controls. It was not an exhaustive review of the documents or a current-law assessment.

| Metric | Recorded result |
|---|---:|
| Genuine circulars processed | 3 |
| Extracted obligations | 17 |
| Compliance findings | 17 |
| Remediation plans | 12 |
| Verified source quotes | 15 / 17 (88.2%) |
| Automated provisional benchmark passes | 6 / 8 |
| Ambiguous benchmark requiring review | 1 / 8 |
| Failed benchmark | 1 / 8 |

The credit reporting frequency benchmark had an ambiguous keyword match; subsequent manual inspection identified a matching obligation. The security-of-modifications benchmark failed because a compound requirement was combined with accessibility review and mapped to the wrong control for that benchmark. One action-plan requirement also omitted the deadline from its extracted wording. These issues demonstrate why officer validation is essential. The automated report remains unchanged; the manual resolution is not an additional automated pass.

### Privacy discovery validation

The synthetic sample database contains 3 tables and 22 columns. The recorded regression suite identified 16 potential personal-data fields and 5 high-risk fields, matching its rule-based expectations. These counts validate the fixture and rules, not real-world privacy classification accuracy.

## Design choices and safeguards

- **Evidence-first:** retain regulatory quotes, source document, page and clause references; validate supporting text before relying on it.
- **Human oversight:** approve, edit or reject findings with an audit trail. AI confidence indicators are heuristic, not calibrated probabilities.
- **Cost awareness:** reuse stored results and SHA-256-based caches; retrieve relevant evidence rather than sending the full policy corpus for every question.
- **Privacy:** discovery scans execute locally and do not send sample records to Gemini. Use public regulatory documents and synthetic or authorized data only.
- **Persistence:** SQLite stores application state and review history across restarts.
- **Resilience:** regulatory source failures are shown explicitly; successful sources can still populate the inbox.

## Business value

RegulaGuard AI aims to reduce repetitive regulatory reading and manual control mapping, improve visibility into compliance gaps, support consistent action ownership, and make review decisions traceable. Employee policy Q&A and proactive update discovery extend the workflow beyond periodic compliance assessments.

These are intended benefits; no production cost savings, time-saving percentages or regulatory accuracy guarantees have been established.

## Known limitations and future roadmap

- Improve atomic obligation extraction, applicability filtering, deadline completeness and quote verification.
- Validate against more genuine circulars, updated regulations and independently reviewed ground truth.
- Lightweight keyword retrieval may miss semantically related evidence; consider hybrid or embedding-based retrieval.
- RSS monitoring discovers feed entries, not edits to the full document. Automatic refresh works only during an active monitoring session. RBI live retrieval succeeded; SEBI experienced a DNS error in the lab. IRDAI integration is not implemented.
- Privacy discovery uses heuristics and samples up to 20 rows per table; false positives and false negatives are possible.
- The prototype does not provide production-grade authentication, role enforcement, tenant isolation, immutable audit logs or an enterprise security assessment.
- Full manual browser acceptance remains a separate validation activity.

## Repository hygiene

Before publishing, exclude `.env`, API keys, virtual environments, caches, local application databases, private backups and any confidential records. Review exported test reports before committing them. Include only authorized synthetic fixtures and shareable public source material. Keep the dependency manifest aligned with the tested environment.

## Disclaimer

This is a Designathon prototype for decision support, not legal advice or an automated certification of regulatory compliance. Historical circulars may have been amended or superseded. All AI interpretations, risk classifications and proposed actions require review by authorized professionals.

---

Built for **Hexaware Mavericks Overnight Gen AI Designathon 2026**.

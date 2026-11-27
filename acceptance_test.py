"""Historical RBI acceptance test. Run from RegulaGuardAI root.
Default: prepare fixtures and inspect PDFs, no API. --live: real assessment.
--compare: regenerate comparison from saved output without API.
"""
import argparse, csv, json, re, sys, traceback
from pathlib import Path
from contextlib import ExitStack
from unittest.mock import patch
from uuid import uuid4
from datetime import datetime

ROOT = Path(__file__).resolve().parent
BASE = ROOT / 'acceptance_tests'
DATA = BASE / 'data'
FILES = BASE / 'circulars'
REPORT = BASE / 'reports'
# Independent historical reference requirements and fictional bank controls.
# Patterns identify candidates, not semantic proof. Human review is required.
SPECS = [
('credit_reporting.pdf','2','Credit reporting frequency','Update credit information fortnightly or more frequently by agreement.','Credit information is updated monthly only.','Regulatory Reporting Team','Non-compliant',[r'fortnight|15th',r'updat|frequen|interval']),
('credit_reporting.pdf','2','Credit submission deadline','Submit credit information within seven calendar days of the reporting fortnight.','Credit information is submitted ten calendar days after each reporting period.','Regulatory Reporting Team','Non-compliant',[r'seven|\b7\b',r'submi',r'day']),
('penal_charges.pdf','3(i)','Penal charge capitalization','Do not capitalize penal charges or compute further interest on them.','Loan system computes further interest on outstanding penal charges.','Lending Operations','Non-compliant',[r'penal charge',r'capitali[sz]|further interest|interest on']),
('penal_charges.pdf','3(iii)','Board approved penal charge policy','Maintain a board-approved policy for penal charges on loans.','A penal charges policy has been approved by the board and implemented.','Lending Governance','Compliant',[r'board',r'polic',r'penal']),
('penal_charges.pdf','3(vi)','Penal charge disclosure','Disclose amount and reason for penal charges in loan agreement, applicable terms or KFS and website.','Amount and reason for penal charges are disclosed in loan agreements, applicable key fact statements and website interest rates and service charges section.','Customer Communications','Compliant',[r'disclos',r'penal charge',r'loan agreement|key fact|website|\bkfs\b']),
('payment_accessibility.pdf','2','Payment accessibility review','Review payment systems and devices for accessibility to persons with disabilities.','No accessibility review of payment systems or devices has been performed.','Digital Payments Team','Non-compliant',[r'accessib|disabilit',r'review|assess',r'payment|device']),
('payment_accessibility.pdf','2','Security of accessibility modifications','Ensure accessibility modifications do not compromise system security.','All accessibility modifications undergo security testing and release is blocked if system security would be compromised.','IT Security Team','Compliant',[r'secur',r'modif|enhanc|accessib']),
('payment_accessibility.pdf','3','Accessibility action plan deadline','Submit details and time-bound action plan to RBI within one month of circular issue.','Details of devices needing accessibility modifications and a time-bound action plan were submitted to RBI 60 days after circular issue.','Digital Payments Governance','Non-compliant',[r'one month|1 month|30 day',r'action plan|plan of action',r'submi|reserve bank|\brbi\b'])]
SOURCES = {'credit_reporting.pdf':'https://www.rbi.org.in/scripts/FS_Notification.aspx?Id=12718','penal_charges.pdf':'https://www.rbi.org.in/scripts/FS_Notification.aspx?Id=12527&Mode=0&fn=2','payment_accessibility.pdf':'https://rbi.org.in/scripts/RTGS_Notification.aspx?Id=12741'}

def dump(path, value):
    path.write_text(json.dumps(value,indent=2,ensure_ascii=False,default=str),encoding='utf-8')

def norm(text):
    return ' '.join(str(text or '').replace('\u00ad','').split()).lower()

def matches(text, patterns):
    return all(re.search(p,norm(text)) for p in patterns)

def prepare():
    import pandas as pd
    import fitz
    REPORT.mkdir(parents=True,exist_ok=True)
    (DATA/'policies').mkdir(parents=True,exist_ok=True)
    (DATA/'controls').mkdir(parents=True,exist_ok=True)
    policies=[]; controls=[]; expected=[]; docs=[]
    for i,(filename,clause,title,requirement,current,owner,status,patterns) in enumerate(SPECS,1):
        pid=f'POL-{i:03d}'; cid=f'CTL-{i:03d}'
        policies.append(dict(policy_id=pid,title=title,content=current,approval_status='Approved'))
        controls.append(dict(control_id=cid,policy_id=pid,control=title,implementation=current,owner=owner,system='Fictional commercial bank'))
        expected.append(dict(test_id=f'RBI-{i:02d}',filename=filename,clause=clause,title=title,requirement=requirement,expected_status=status,policy_id=pid,control_id=cid,owner=owner,patterns=patterns,source_url=SOURCES[filename]))
    dump(DATA/'policies/policy_handbook.json',policies)
    pd.DataFrame(controls).to_excel(DATA/'controls/control_register.xlsx',index=False)
    dump(BASE/'expected_results.json',expected)
    for filename in SOURCES:
        path=FILES/filename
        with fitz.open(path) as pdf:
            pages=[dict(page_number=i+1,text=p.get_text()) for i,p in enumerate(pdf)]
        # First two pages cover main body of these historical circulars in typical PDFs.
        # If anchors are missing, stop rather than silently substitute source text.
        selected=pages[:2]
        text=' '.join(p['text'] for p in selected)
        missing=[e['title'] for e in expected if e['filename']==filename and not matches(text,e['patterns'])]
        print(f'{filename}: {len(pages)} total pages, selected {[p["page_number"] for p in selected]}')
        if missing:
            raise ValueError(f'{filename}: benchmark anchors absent in first two pages: {missing}. Check PDF identity/text or adjust page selection explicitly.')
        docs.append(dict(filename=filename,pages=selected))
    dump(REPORT/'input_documents.json',docs)
    print('Prepared 8 policies, 8 controls and 8 expected results. No Gemini calls.')
    return docs,expected

def live(docs):
    from app import database as db
    from services import retrieval_service as ret, cache_service as cache, storage_service as storage
    from services.workflow_service import run_assessment
    run_dir=REPORT/('run_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:6]); run_dir.mkdir()
    with ExitStack() as stack:
        stack.enter_context(patch.object(db,'DB_PATH',run_dir/'acceptance.db'))
        stack.enter_context(patch.object(ret,'BASE',BASE))
        stack.enter_context(patch.object(cache,'BASE',BASE))
        db.init_db(); storage.init_storage()
        storage.save_data('documents',docs)
        print('Running actual Gemini extraction and gap analysis. Please watch terminal for errors.',flush=True)
        # Use real existing agents. No benchmark labels are supplied to the model.
        result=run_assessment(docs,reuse_obligations=False,reuse_findings=False)
        dump(run_dir/'assessment.json',result)
        dump(REPORT/'latest_assessment.json',result)
        print('Isolated run database:',run_dir/'acceptance.db')
    return result

def compare(result,docs,expected):
    obligations=result.get('obligations',[]); findings=result.get('findings',[])
    page_map={(d['filename'],p['page_number']):norm(p['text']) for d in docs for p in d['pages']}
    by_obl={}
    for f in findings: by_obl.setdefault(f.get('obligation_id'),[]).append(f)
    rows=[]; used=set()
    for e in expected:
        candidates=[o for o in obligations if o.get('source_document')==e['filename'] and matches(' '.join(str(o.get(k) or '') for k in ['requirement','source_text','title']),e['patterns'])]
        candidate_details=[]
        for o in candidates:
            quote=norm(o.get('source_text')); page=o.get('page_number'); oid=o.get('obligation_id')
            verified=bool(quote and quote in page_map.get((e['filename'],page),'') and o.get('citation_verified'))
            fs=by_obl.get(oid,[])
            for f in fs or [{}]:
                candidate_details.append(dict(obligation_id=oid,requirement=o.get('requirement'),source_text=o.get('source_text'),page=page,clause=o.get('clause'),citation_verified=verified,status=f.get('status'),policy_id=f.get('policy_id'),control_id=f.get('control_id'),owner=f.get('owner'),finding_id=f.get('finding_id'),evidence_verified=f.get('evidence_verified'),recommended_action=f.get('recommended_action')))
        a=candidate_details[0] if len(candidate_details)==1 else {}
        if not candidates: outcome='FAIL: missing obligation'
        elif len(candidate_details)!=1: outcome='REVIEW: ambiguous match'
        elif not a['citation_verified']: outcome='FAIL: source citation'
        elif a['status']!=e['expected_status']: outcome='FAIL: compliance status'
        elif a['policy_id']!=e['policy_id'] or a['control_id']!=e['control_id']: outcome='FAIL: mapping'
        elif a['owner']!=e['owner']: outcome='FAIL: owner'
        elif not a['evidence_verified']: outcome='FAIL: policy/control evidence'
        else: outcome='PASS (provisional)'
        used.update(o.get('obligation_id') for o in candidates)
        row=dict(test_id=e['test_id'],circular=e['filename'],expected_clause=e['clause'],benchmark=e['title'],expected_requirement=e['requirement'],expected_status=e['expected_status'],actual_status=a.get('status'),expected_policy=e['policy_id'],actual_policy=a.get('policy_id'),expected_control=e['control_id'],actual_control=a.get('control_id'),expected_owner=e['owner'],actual_owner=a.get('owner'),actual_clause=a.get('clause'),actual_page=a.get('page'),actual_requirement=a.get('requirement'),source_quote=a.get('source_text'),citation_verified=a.get('citation_verified'),candidate_count=len(candidate_details),result=outcome,human_review='Pending',candidates=json.dumps(candidate_details,ensure_ascii=False,default=str))
        rows.append(row); print(f"[{outcome}] {e['test_id']} {e['title']} | Expected: {e['expected_status']} | Actual: {a.get('status','unresolved')}")
    # A single extracted obligation can cover multiple benchmarks; do not count it as independent proof.
    from collections import Counter
    counts=Counter(x['result'] for x in rows)
    summary=dict(benchmark_count=len(rows),outcomes=dict(counts),documents_processed=len(docs),documents_with_extracted_obligations=len({o.get('source_document') for o in obligations}),total_extracted=len(obligations),total_findings=len(findings),total_plans=len(result.get('plans',[])),unmatched_obligations=[o for o in obligations if o.get('obligation_id') not in used],note='Historical selected-page test; regex matching is provisional. Human must confirm semantic coverage, clause numbers, duplicate/combined matches, applicability and additional obligations. No current legal compliance claim.')
    with (REPORT/'acceptance_results.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    dump(REPORT/'acceptance_results.json',dict(summary=summary,tests=rows))
    print(json.dumps({k:v for k,v in summary.items() if k!='unmatched_obligations'},indent=2))
    print('Reports:',REPORT)

if __name__=='__main__':
    parser=argparse.ArgumentParser(); g=parser.add_mutually_exclusive_group(); g.add_argument('--live',action='store_true'); g.add_argument('--compare',action='store_true'); args=parser.parse_args()
    try:
        if args.compare:
            docs=json.loads((REPORT/'input_documents.json').read_text(encoding='utf-8'))
            expected=json.loads((BASE/'expected_results.json').read_text(encoding='utf-8'))
            result=json.loads((REPORT/'latest_assessment.json').read_text(encoding='utf-8'))
            compare(result,docs,expected)
        else:
            docs,expected=prepare()
            if args.live: compare(live(docs),docs,expected)
            else: print('Preflight complete. Run acceptance_test.py --live to consume API quota.')
    except Exception:
        REPORT.mkdir(parents=True,exist_ok=True)
        (REPORT/'acceptance_error.txt').write_text(traceback.format_exc(),encoding='utf-8')
        traceback.print_exc(); sys.exit(1)

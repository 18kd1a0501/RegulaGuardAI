"""RegulaGuard AI regression suite. Run from project root; no extra packages.
Default: offline tests with mocked LLM and RSS. --live: optional actual Gemini/RBI.
Reports are written to test_reports/. Production DB is never used by this suite.
"""
import argparse
import csv
import importlib
import json
import sys
import tempfile
import traceback
from pathlib import Path
from unittest.mock import patch
from contextlib import ExitStack
from datetime import date

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
parser = argparse.ArgumentParser()
parser.add_argument('--live', action='store_true', help='Enable real Gemini and RBI checks (uses quota)')
args = parser.parse_args()
rows = []

def show(value):
    return json.dumps(value, ensure_ascii=False, default=str, sort_keys=True)

def check(module, name, expected, fn, mode='Offline'):
    try:
        actual = fn()
        status = 'PASS' if actual == expected else 'FAIL'
        error = ''
    except Exception:
        actual = None
        status = 'ERROR'
        error = traceback.format_exc()
    rows.append(dict(module=module, test=name, mode=mode, expected=show(expected), actual=show(actual), result=status, details=error))
    print(f'[{status}] {module} | {name}\n  Expected: {show(expected)}\n  Actual:   {show(actual)}')
    if error: print(error.splitlines()[-1])
    return actual

def skip(module, name, reason):
    rows.append(dict(module=module,test=name,mode='Not run',expected='',actual='',result='SKIP',details=reason))
    print(f'[SKIP] {module} | {name}: {reason}')

# Independent reference fixtures, NOT derived from model output.
SPECS = [
 ('Access Review','Privileged user access must be reviewed every 90 days.','Privileged user access must be reviewed every 180 days.','Access review every 180 days','IAM Team','Non-compliant','High'),
 ('Log Retention','System access logs must be retained for 12 months.','System access logs must be retained for 6 months.','Logs retained for 6 months','Infrastructure Team','Non-compliant','Medium'),
 ('MFA','MFA is mandatory for all privileged accounts.','MFA is mandatory for all privileged accounts.','MFA enabled for all privileged accounts','IT Security Team','Compliant','None'),
 ('Incident Reporting','Security incidents must be reported within 24 hours.','Security incidents must be reported within 24 hours.','Security incidents reported within 24 hours','SOC Team','Compliant','None')]
POLICIES = [dict(policy_id=f'POL-{i:03d}',title=s[0],content=s[2],approval_status='Approved') for i,s in enumerate(SPECS,1)]
CONTROLS = [dict(control_id=f'CTL-{i:03d}',policy_id=f'POL-{i:03d}',control=s[0],implementation=s[3],owner=s[4],system='Demo system') for i,s in enumerate(SPECS,1)]
TEXT = '\n'.join(f'Clause {i}: {s[1]}' for i,s in enumerate(SPECS,1)) + '\nClause 5: This document provides background information.'
DOC = dict(filename='synthetic_test.pdf',pages=[dict(page_number=1,text=TEXT)])
RAW = [dict(title=s[0],requirement=s[1],category=s[0],applicable_to='Banks',clause=str(i),deadline=None,frequency=None,source_text=s[1],plain_language_summary=s[1]) for i,s in enumerate(SPECS,1)]
OBL = [dict(r,obligation_id=f'OBL-{i:03d}',source_document=DOC['filename'],page_number=1,citation_verified=True,review_status='Pending') for i,r in enumerate(RAW,1)]
GAP_RAW = [dict(obligation_id=f'OBL-{i:03d}',policy_id=f'POL-{i:03d}',control_id=f'CTL-{i:03d}',status=s[5],severity=s[6],required=s[1],current=s[3],gap_description='Demo gap comparison',owner=s[4],recommended_action='Align control with requirement') for i,s in enumerate(SPECS,1)]
EXPECTED_STATUS = {o['obligation_id']:s[5] for o,s in zip(OBL,SPECS)}

def run():
    with tempfile.TemporaryDirectory(prefix='regulaguard_tests_') as tmp, ExitStack() as stack:
        tmp = Path(tmp)
        # Patch before importing services; all original functions resolve this DB path at call time.
        db = importlib.import_module('app.database')
        stack.enter_context(patch.object(db,'DB_PATH',tmp/'test.db'))
        db.init_db()
        storage = importlib.import_module('services.storage_service')
        storage.init_storage()
        pd = importlib.import_module('pandas')
        policy_dir = tmp/'data/policies'; policy_dir.mkdir(parents=True)
        control_dir = tmp/'data/controls'; control_dir.mkdir(parents=True)
        policy_path = policy_dir/'policy_handbook.json'
        policy_path.write_text(json.dumps(POLICIES),encoding='utf-8')
        pd.DataFrame(CONTROLS).to_excel(control_dir/'control_register.xlsx',index=False)
        ext = importlib.import_module('agents.extraction_agent')
        ret = importlib.import_module('services.retrieval_service')
        gap = importlib.import_module('agents.gap_agent')
        cache = importlib.import_module('services.cache_service')
        rem = importlib.import_module('agents.remediation_agent')
        qa = importlib.import_module('agents.policy_qa_agent')
        disc = importlib.import_module('agents.data_discovery_agent')
        mon = importlib.import_module('agents.monitoring_agent')
        workflow = importlib.import_module('services.workflow_service')
        for module, attr, val in [(ret,'BASE',tmp),(cache,'BASE',tmp),(qa,'POLICY_PATH',policy_path)]:
            stack.enter_context(patch.object(module,attr,val))
        # PDF engine test; service contract unknown, so test engine explicitly.
        def pdf_engine():
            try: import pymupdf as fitz
            except ImportError: import fitz
            p = tmp/'test.pdf'
            with fitz.open() as doc:
                doc.new_page().insert_text((50,50),'Clause 1: Access review every 90 days.')
                doc.save(p)
            with fitz.open(p) as doc:
                return [len(doc),'Access review every 90 days.' in doc[0].get_text()]
        check('PDF','PyMuPDF page and text extraction',[1,True],pdf_engine)
        check('Extraction','JSON fenced response',[{'x':1}],lambda:ext.parse_json_response('```json\n[{"x":1}]\n```'))
        def extract_mock(raw):
            with patch.object(ext,'call_llm',return_value=json.dumps(raw)):
                return ext.extract_obligations(DOC)
        check('Extraction','Four independent obligations',4,lambda:len(extract_mock(RAW)))
        check('Extraction','Source quotes verified',4,lambda:sum(x['citation_verified'] for x in extract_mock(RAW)))
        check('Extraction','Invented quote flagged',False,lambda:extract_mock([dict(RAW[0],source_text='Invented quote not in document')])[0]['citation_verified'])
        check('Extraction','Empty array supported',[],lambda:extract_mock([]))
        check('Retrieval','Policy and control loading',[4,4],lambda:[len(x) for x in ret.load_knowledge_base()])
        for i,o in enumerate(OBL,1):
            check('Retrieval',f'Top-two evidence includes POL-{i:03d}',True,lambda o=o,i=i:any(x['policy']['policy_id']==f'POL-{i:03d}' for x in ret.retrieve_evidence(o)))
        def analyze_mock(raw=GAP_RAW, obligations=OBL):
            with patch.object(gap,'call_llm',return_value=json.dumps(raw)):
                return gap.analyze_gaps(obligations)
        findings = analyze_mock()
        check('Gap analysis','Expected status for each obligation (mocked LLM)',EXPECTED_STATUS,lambda:{f['obligation_id']:f['status'] for f in findings})
        check('Gap analysis','Expected owners',{o['obligation_id']:s[4] for o,s in zip(OBL,SPECS)},lambda:{f['obligation_id']:f['owner'] for f in findings})
        check('Gap analysis','Unknown control must not pass','Insufficient evidence',lambda:analyze_mock([dict(GAP_RAW[0],control_id='FAKE')],OBL[:1])[0]['status'])
        check('Gap analysis','Unverified regulatory quote must not pass','Insufficient evidence',lambda:analyze_mock(GAP_RAW[:1],[dict(OBL[0],citation_verified=False)])[0]['status'])
        check('Gap analysis','Unique finding IDs',True,lambda:not ({f['finding_id'] for f in findings}&{f['finding_id'] for f in analyze_mock()}))
        check('Storage','Documents survive independent DB read',[DOC],lambda:(storage.save_data('documents',[DOC]),storage.load_data('documents'))[1])
        check('Storage','Obligations round trip',OBL,lambda:(storage.save_data('obligations',OBL),storage.load_data('obligations'))[1])
        check('Cache','Initial cache miss',None,lambda:cache.get_cached_analysis(OBL))
        check('Cache','Saved results reused',findings,lambda:(cache.cache_analysis(OBL,findings),cache.get_cached_analysis(OBL))[1])
        check('Cache','Policy change invalidates cache',True,lambda:cache_invalidation(cache,policy_path))
        db.save_findings(findings)
        check('Database','Four findings persisted',4,lambda:len(db.load_findings()))
        check('Database','Duplicate save does not add rows',4,lambda:(db.save_findings(findings),len(db.load_findings()))[1])
        check('Remediation','Two gap action owners',sorted([SPECS[0][4],SPECS[1][4]]),lambda:sorted(p['owner'] for p in rem.generate_remediation_plans(findings)))
        check('Remediation','Proposed target dates persist',True,lambda:[p['proposed_target_date'] for p in rem.generate_remediation_plans(findings)]==[p['proposed_target_date'] for p in rem.generate_remediation_plans(findings)])
        for i,decision in enumerate(['Approved','Edited','Rejected']):
            f=findings[i]; updated=dict(f)
            if decision=='Edited': updated['recommended_action']='Officer revised action'
            check('Officer review',decision,decision,lambda f=f,decision=decision,updated=updated:(db.review_finding(f['finding_id'],'Test Officer',decision,'Automated test',updated),next(x['review_status'] for x in db.load_findings() if x['finding_id']==f['finding_id']))[1])
        check('Audit','Three audit events',3,lambda:len(db.load_audit_logs()))
        check('Audit','Edit before and after preserved',['Align control with requirement','Officer revised action'],lambda:audit_edit(db))
        check('Database','Reinitialization preserves audit records',3,lambda:(db.init_db(),len(db.load_audit_logs()))[1])
        check('Remediation','Rejected gap excluded',[],lambda:rem.generate_remediation_plans([dict(findings[0],review_status='Rejected')]))
        check('Remediation','Approved gap action is open','Open',lambda:next(p['action_status'] for p in rem.generate_remediation_plans(db.load_findings()) if p['finding_id']==findings[0]['finding_id']))
        def historical_workflow():
            with patch.object(ext,'call_llm',side_effect=AssertionError('Unexpected extraction API call')),patch.object(gap,'call_llm',side_effect=AssertionError('Unexpected gap API call')):
                result=workflow.run_assessment([DOC],OBL,True,True)
                return [result['status'],len(result['findings']),len(result['plans'])]
        check('LangGraph','Historical path without LLM',['Completed',4,2],historical_workflow)
        def fresh_workflow():
            def dynamic_gap(system,user):
                mapped=json.loads(user)
                by_title={s[0]:r for s,r in zip(SPECS,GAP_RAW)}
                return json.dumps([dict(by_title[e['obligation']['title']],obligation_id=e['obligation']['obligation_id']) for e in mapped])
            with patch.object(ext,'call_llm',return_value=json.dumps(RAW)),patch.object(gap,'call_llm',side_effect=dynamic_gap):
                result=workflow.run_assessment([DOC],reuse_obligations=False,reuse_findings=False)
                return [result['status'],len(result['obligations']),len(result['findings']),len(result['plans'])]
        check('LangGraph','Fresh path with mocked LLM',['Completed',4,4,2],fresh_workflow)
        def multi_workflow():
            docs = [dict(filename=f'synthetic_{i+1}.pdf',pages=[dict(page_number=1,text=r['source_text'])]) for i,r in enumerate(RAW)]
            def extract_response(system,user):
                return json.dumps([r for r in RAW if r['source_text'] in user])
            def gap_response(system,user):
                by_title={s[0]:r for s,r in zip(SPECS,GAP_RAW)}
                return json.dumps([dict(by_title[e['obligation']['title']],obligation_id=e['obligation']['obligation_id']) for e in json.loads(user)])
            with patch.object(ext,'call_llm',side_effect=extract_response) as em, patch.object(gap,'call_llm',side_effect=gap_response) as gm:
                r=workflow.run_assessment(docs,reuse_obligations=False,reuse_findings=False)
                return [len({o['source_document'] for o in r['obligations']}),len(r['obligations']),len(r['findings']),len(r['plans']),em.call_count,gm.call_count]
        check('LangGraph','Four synthetic circulars (mocked LLM)',[4,4,4,2,4,1],multi_workflow)
        question='Is MFA mandatory for privileged accounts?' 
        answer=dict(answer='Yes, MFA is mandatory.',status='Answered',citations=[dict(policy_id='POL-003',source_text=SPECS[2][2])])
        def qa_first():
            with patch.object(qa,'call_llm',return_value=json.dumps(answer)) as m:
                r=qa.ask_policy_question(question)
                return [r['status'],r['citations'][0]['policy_id'],m.call_count]
        check('Policy QA','Supported answer with verified citation',['Answered','POL-003',1],qa_first)
        def qa_cached():
            with patch.object(qa,'call_llm',side_effect=AssertionError('Cache missed')):
                r=qa.ask_policy_question(question)
                return [r['cached'],r['api_used']]
        check('Policy QA','Repeated question is cached',[True,False],qa_cached)
        def qa_unknown():
            with patch.object(qa,'call_llm',side_effect=AssertionError('Unexpected API call')):
                return qa.ask_policy_question('Annual vacation entitlement?')['status']
        check('Policy QA','Unrelated question refused','Insufficient evidence',qa_unknown)
        def qa_bad_quote():
            with patch.object(qa,'call_llm',return_value=json.dumps(dict(answer,citations=[dict(policy_id='POL-003',source_text='Invented quote')]))):
                return qa.ask_policy_question('Explain MFA requirements')['status']
        check('Policy QA','Fabricated quote refused','Insufficient evidence',qa_bad_quote)
        def qa_approval():
            original=policy_path.read_text(encoding='utf-8')
            try:
                policy_path.write_text(json.dumps([dict(p,approval_status='Draft') if p['policy_id']=='POL-003' else p for p in POLICIES]),encoding='utf-8')
                return 'POL-003' in [p['policy_id'] for p in qa.load_approved_policies()]
            finally: policy_path.write_text(original,encoding='utf-8')
        check('Policy QA','Draft policies excluded',False,qa_approval)
        cases=[('aadhaar_number',['DEMO'],'Government Identity','High',True),('pan_number',['DEMO'],'Government Identity','High',True),('account_number',['DEMO'],'Financial Identifier','High',True),('email',['a@example.com'],'Contact Information','Medium',True),('customer_name',['Demo'],'Personal Identity','Medium',True),('branch_code',['BR001'],'Not identified','Low',False),('misc',['a@example.com','b@example.com'],'Contact Information','Medium',True),('product_id',[1,2],'Not identified','Low',False)]
        for name,values,category,risk,personal in cases:
            check('Data discovery',name,[category,risk,personal],lambda name=name,values=values:classification(disc,name,values))
        sample=ROOT/'data/sample_bank.db'
        if sample.exists():
            check('Data discovery','Sample database expected schema',[3,22],lambda:scan_counts(disc,sample))
            check('Data discovery','Sample database risk counts (given rules)',[16,5],lambda:scan_risk(disc,sample))
        else: skip('Data discovery','Sample database scan','Run generate_sample_database.py first')
        check('Monitoring','Initial demo discovery',[2,2],lambda:monitor_counts(mon,1))
        check('Monitoring','Duplicate detection',[0,2],lambda:monitor_counts(mon,1))
        check('Monitoring','New demo publication',[1,3],lambda:monitor_counts(mon,2))
        check('Monitoring','Reviewed state retained',1,lambda:(mon.mark_as_reviewed(mon.load_updates('Demo')[0]['update_id'],'Demo'),sum(x['status']=='Reviewed' for x in mon.load_updates('Demo')))[1])
        check('Monitoring','Demo and live storage isolated',[],lambda:mon.load_updates('Live'))
        check('Monitoring','Reject lookalike hostname',False,lambda:mon.is_official_link('https://rbi.org.in.example.com/x','RBI'))
        check('Monitoring','Accept RBI hostname',True,lambda:mon.is_official_link('https://www.rbi.org.in/x','RBI'))
        def rss_test():
            from types import SimpleNamespace
            fake=SimpleNamespace(content=b'<rss><channel><item><title>Test circular</title><link>https://www.rbi.org.in/test</link></item></channel></rss>',raise_for_status=lambda:None)
            with patch.object(mon.requests,'get',return_value=fake):
                return [x['title'] for x in mon.fetch_updates('RBI')]
        check('Monitoring','RSS parsing (mocked network)',['Test circular'],rss_test)
        if args.live:
            def live_extract():
                r=ext.extract_obligations(DOC)
                return [len(r),sum(x['citation_verified'] for x in r)]
            check('Extraction','Real Gemini synthetic circular',[4,4],live_extract,'Live')
            check('Gap analysis','Real Gemini expected compliance',EXPECTED_STATUS,lambda:{f['obligation_id']:f['status'] for f in gap.analyze_gaps(OBL)},'Live')
            check('Policy QA','Real Gemini MFA policy',['Answered','POL-003'],lambda:live_qa(qa),'Live')
            check('Monitoring','Live RBI official feed has entries',True,lambda:bool(mon.fetch_updates('RBI')),'Live')
        else:
            for name in ['Actual Gemini extraction','Actual Gemini gap classification','Actual Gemini policy QA','Live RBI feed']:
                skip('Live integration',name,'Run with --live if desired')
        skip('Final acceptance','3–5 real circulars with independently verified ground truth','Requires real circulars and expected obligations/policy mappings; not supplied to test runner')
        skip('UI','Streamlit browser interaction and visual layout','Manual browser acceptance testing required')

def cache_invalidation(cache,path):
    old=path.read_bytes()
    try:
        path.write_bytes(old+b'\n')
        return cache.get_cached_analysis(OBL) is None
    finally: path.write_bytes(old)

def audit_edit(db):
    row=next(x for x in db.load_audit_logs() if x['action']=='Edited')
    return [json.loads(row[k])['recommended_action'] for k in ['old_data','new_data']]

def classification(disc,name,values):
    r=disc.classify_column(name,values)
    return [r['classification'],r['risk'],r['personal_data']]

def scan_counts(disc,path):
    r=disc.scan_sqlite(path)
    return [len({x['table'] for x in r}),len(r)]

def scan_risk(disc,path):
    r=disc.scan_sqlite(path)
    return [sum(x['personal_data'] for x in r),sum(x['risk']=='High' for x in r)]

def monitor_counts(mon,version):
    r=mon.monitor_regulations(demo=True,demo_version=version)
    return [r['new_count'],r['total_count']]

def live_qa(qa):
    r=qa.ask_policy_question('Is multi-factor authentication required for privileged accounts?')
    return [r['status'],r['citations'][0]['policy_id'] if r['citations'] else None]

if __name__=='__main__':
    try: run()
    except Exception:
        error=traceback.format_exc()
        rows.append(dict(module='Setup',test='Test suite initialization or execution',mode='Offline',expected='No exception',actual='',result='ERROR',details=error))
        print(error)
    folder=ROOT/'test_reports'; folder.mkdir(exist_ok=True)
    report=folder/'test_results.csv'
    with report.open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=['module','test','mode','expected','actual','result','details']); writer.writeheader(); writer.writerows(rows)
    counts={s:sum(r['result']==s for r in rows) for s in ['PASS','FAIL','ERROR','SKIP']}
    (folder/'test_results.json').write_text(json.dumps({'summary':counts,'tests':rows},indent=2,ensure_ascii=False),encoding='utf-8')
    print('\nSUMMARY:',counts,'\nReport:',report)
    sys.exit(1 if counts['FAIL'] or counts['ERROR'] else 0)

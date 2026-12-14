"""Session-scoped Streamlit workspace with actual LangGraph node progress."""
import logging
import os
import hmac
from time import perf_counter
import streamlit as st
from scout.config import missing_keys, target_postings
from scout.graph import build_graph
from scout.preferences import enabled, load_preferences, save_preferences, forget_preferences
from scout.runner import new_config, stream_run, pending
from ui.theme import apply_theme, hero
from ui.dashboard import render_dashboard, compare, label

st.set_page_config(page_title='Talent Market Scout AI',page_icon='🔎',layout='wide')
apply_theme()
ss=st.session_state
# A shared demo code protects API quota on hosted evaluation deployments.
access_code=os.getenv('SCOUT_ACCESS_CODE','')
if os.getenv('RENDER') and not access_code:
    st.error('Host administrator: configure SCOUT_ACCESS_CODE before sharing this app.')
    st.stop()
if access_code and not ss.get('demo_authorised'):
    st.subheader('Open the recruiter demo')
    with st.form('access_form'):
        entered=st.text_input('Demo access code',type='password')
        unlock=st.form_submit_button('Open workspace')
    if unlock:
        if hmac.compare_digest(entered.encode(),access_code.encode()):
            ss.demo_authorised=True; st.rerun()
        else: st.error('Incorrect demo code.')
    st.stop()
if 'history' not in ss: ss.history=[]
if 'events' not in ss: ss.events=[]

STAGES={'intake':'Understood your request','clarify':'Received your answers','plan':'Prepared the search',
        'approve_plan':'Search plan confirmed','fetch':'Found job ads','screen':'Checking how to analyse the jobs',
        'screen_direct':'Completed normal job analysis pass','screen_batch':'Analysed a group of job descriptions','merge_batches':'Combined results and checked matching jobs',
        'broaden':'Looking further back for more jobs','analyse':'Calculated hiring insights','write_brief':'Created your report','stop':'Clarification limit reached'}


def new_run():
    for k in ('scout_graph','scout_config','result','events','saved_thread','input_text','evidence_search','evidence_skill','evidence_pay','active_seconds'):
        ss.pop(k,None)
    ss.events=[]
    ss.workspace='Research'


def execute(*,request=None,answer=None,review_plan=False,target=None,preferences=None):
    try:
        if request is not None:
            ss.scout_graph=build_graph(); ss.scout_config=new_config(); ss.events=[]; ss.active_seconds=0.0
        with st.status('Researching the job market',expanded=True) as status:
            def on_node(node,value):
                message=STAGES.get(node,node)
                if node=='fetch': message+=f" · {len(value.get('seen',[]))} unique job ads so far"
                if node in ('screen_direct','screen_batch'):
                    parts=value.get('batch_results',[])
                    message+=f" · {sum(len(b['ids']) for b in parts)} ads processed or marked unavailable"
                    groups=sum(b.get('transport_groups',0) for b in parts)
                    if groups>1: message+=f' · {groups} API-sized requests'
                    if any(b.get('mode')=='recovery' for b in parts): message+=' · attempted missing-record recovery'
                if node=='merge_batches':
                    matches=value.get('relevant',[]); local=sum(j.get('assessment_method')=='exact_scope_fallback' for j in matches)
                    message+=f' · {len(matches)-local} LLM matches; {local} provisional'
                if node=='broaden': message+=f" · retry {value.get('retries',0)} of 2"
                if node=='write_brief':
                    reason=value.get('brief',{}).get('run_notes',{}).get('stop_reason')
                    if reason: message+=' · '+reason
                ss.events.append(message); st.write('✓ '+message)
            started=perf_counter()
            result=stream_run(ss.scout_graph,ss.scout_config,on_node,request=request,answer=answer,review_plan=review_plan,target=target,preferences=preferences)
            ss.active_seconds=ss.get('active_seconds',0.0)+perf_counter()-started
            ss.result=result
            wait=pending(result)
            if wait: status.update(label='Waiting for your answer',state='complete',expanded=False)
            elif result.get('brief'):
                status.update(label=f"{'Limited-evidence report' if result['brief']['run_notes'].get('coverage_warning') else 'Your hiring report is ready'} · {ss.active_seconds:.1f}s processing time",state='complete',expanded=False)
                thread=ss.scout_config['configurable']['thread_id']
                if ss.get('saved_thread')!=thread:
                    # Store completed result only; cap session history to avoid unbounded growth.
                    ss.history=(ss.history+[result])[-5:]; ss.saved_thread=thread
            elif result.get('status')=='cancelled': status.update(label='Research cancelled',state='complete',expanded=False)
            else: status.update(label='Research ended without a brief',state='error',expanded=True)
        return True
    except Exception as exc:
        # Do not print credentials or provider response bodies to the UI/logs.
        logging.getLogger(__name__).warning('Research execution failed: %s',type(exc).__name__)
        ss.pop('result',None); ss.pop('scout_graph',None); ss.pop('scout_config',None)
        st.error('Research could not finish. Check your environment keys, supported Groq model, internet connection and quotas. Start a new run.')
        return False

with st.sidebar:
    st.markdown('### TALENT / SCOUT'); st.caption('Hiring intelligence workspace · Reliability update v2')
    st.button('＋ New research',on_click=new_run,use_container_width=True)
    workspace=st.radio('Workspace',['Research','Research history','Compare markets','Preferences','About the agent'],key='workspace')
    st.divider(); st.markdown('**Connection setup**')
    missing=missing_keys(); st.write('Environment keys configured' if not missing else 'Missing environment keys')
    if missing: st.caption(', '.join(missing))
    st.caption('Key presence only; API access is verified during a run.')
    st.divider(); st.markdown('**Data source**'); st.markdown('[The Adzuna API](https://www.adzuna.co.uk/)')
    st.caption('Assessment prototype · session-only research history. No claim of complete market coverage or measured candidate supply.')

# Saved preferences survive new threads and local server restarts. They are not job history.
if 'saved_preferences' not in ss:
    try: ss.saved_preferences=load_preferences()
    except Exception:
        ss.saved_preferences={}
        ss.memory_warning=True
hero()
if workspace=='Preferences':
    st.subheader('Your research preferences')
    st.caption('Optional: save your default settings for future research on this computer.')
    if not enabled(): st.info('Persistent preferences are disabled on this shared deployment.')
    else:
        if ss.get('memory_warning'): st.warning('Could not open saved preferences. Check the SQLite package and write permissions.')
        prefs=ss.saved_preferences
        with st.form('preferences_form'):
            currencies=['','INR','USD','GBP','EUR','CAD','AUD','NZD','SGD','CHF','PLN','BRL','MXN','ZAR']
            currency=st.selectbox('Preferred currency',currencies,index=currencies.index(prefs.get('currency','')),format_func=lambda c:c or 'Local currency')
            target=st.slider('Default number of matching jobs',10,300,prefs.get('target',target_postings()))
            review=st.checkbox('Review each search plan',value=prefs.get('review_plan',False))
            save=st.form_submit_button('Remember my preferences',type='primary')
        st.caption('If the preferred currency differs from the market currency, supply an exchange rate in the hiring request; otherwise local pay is used. Explicit request details override saved currency.')
        if save:
            try:
                values={'currency':currency,'target':target,'review_plan':review}
                save_preferences(values); ss.saved_preferences=values; ss.memory_warning=False
                st.success('Preferences saved for future research.')
            except Exception: st.error('Could not save preferences. Check write permissions and dependencies.')
        if st.button('Forget saved preferences'):
            try:
                forget_preferences(); ss.saved_preferences={}; st.success('Saved preferences cleared.')
            except Exception: st.error('Could not clear preferences.')
        st.caption('Local single-user feature. No API credentials or job postings are stored here.')
elif workspace=='About the agent':
    st.subheader('How the agent works')
    st.markdown('''**Explicit LangGraph StateGraph** · typed state · two human checkpoints (second optional) · bounded retries · Pydantic brief.

**Flow:** Intake → clarify if needed → plan → optional approval → fetch → direct analysis up to 200 jobs or parallel screening with Send above 200 → merge → broaden and repeat if needed (max 2) → analyse → write brief.

**Evidence-first approach:** the model chooses tools and interprets job text; Python computes statistics. Every insight includes posting IDs and a confidence tag. The search sample is not a census.''')
    st.info('MemorySaver checkpoints and session history last for this session. The optional SQLite LangGraph Store persists preferences across local restarts. API quotas and snippet coverage limit results. Hiring outlook is a demand-only heuristic.')
    if st.checkbox('Show actual graph diagram'):
        if missing: st.info('Configure the model key first.')
        else:
            try: st.code(build_graph().get_graph().draw_mermaid(),language='text')
            except Exception: st.warning('Graph diagram unavailable; check setup.')
elif workspace=='Research history':
    st.subheader('Research history'); st.caption('Up to five completed studies in this browser session. Viewing does not call any API.')
    if not ss.history: st.info('Complete a research run to build your history.')
    else:
        chosen=st.selectbox('Open a saved study',range(len(ss.history)),index=len(ss.history)-1,format_func=lambda i:f'{i+1}. {label(ss.history[i])}')
        render_dashboard(ss.history[chosen])
elif workspace=='Compare markets': compare(ss.history)
else:
    result=ss.get('result')
    if result is None:
        st.subheader('Who are you hiring?')
        st.caption('Enter a job title and location. Add experience or remote/on-site preferences if you have them.')
        a,b,c=st.columns(3)
        for col,example in zip((a,b,c),('Data Analyst, Bangalore','Engineer, Texas','Java Developer, Hyderabad')):
            col.button(example,on_click=lambda text=example:ss.update(input_text=text),use_container_width=True)
        with st.container(border=True):
            with st.form('request_form'):
                request=st.text_area('Hiring request',key='input_text',placeholder='e.g. Data Analyst, Bangalore',max_chars=2000,height=115)
                with st.expander('Optional search settings'):
                    target=st.slider('How many matching jobs should we aim for?',10,300,ss.saved_preferences.get('target',target_postings()),step=1,help='This is a target, not a guaranteed number of jobs.')
                    review=st.checkbox('Let me review the search before starting',value=ss.saved_preferences.get('review_plan',False),help='You can approve or edit the search plan before any job search.')
                submit=st.form_submit_button('Find jobs and create my report',type='primary',use_container_width=True)
            if missing: st.info('Set the three API credentials in .env before starting.')
            if submit:
                if missing: st.error('Configure the missing keys first.')
                elif not request.strip(): st.warning('Enter a hiring request.')
                elif execute(request=request.strip(),review_plan=review,target=target,preferences=ss.saved_preferences): st.rerun()
        st.markdown('#### What you will receive')
        a,b,c=st.columns(3)
        for col,title,desc in zip((a,b,c),('Jobs and companies','Salary information','Hiring advice'),('See who is hiring and how recently','Understand advertised pay','Find skills to highlight in your job ad')):
            with col.container(border=True): st.markdown('**'+title+'**'); st.caption(desc)
    else:
        st.caption('Original hiring request'); st.text(result.get('request_text',''))
        with st.expander('See research progress',expanded=False):
            for event in ss.events: st.text('✓ '+event)
        wait=pending(result)
        if wait and wait['type']=='clarification':
            st.subheader('A few quick questions'); st.info('Answer these questions so we can find the right jobs for you.')
            with st.form('clarification_form'):
                answers=[st.text_input(q,key=f"clarify_{len(result.get('exchanges',[]))}_{i}") for i,q in enumerate(wait['questions'])]
                submit=st.form_submit_button('Continue research',type='primary',use_container_width=True)
            if submit:
                if not any(a.strip() for a in answers): st.warning('Please enter your answers.')
                else:
                    answer='\n'.join(f'{q}: {a.strip()}' for q,a in zip(wait['questions'],answers) if a.strip())
                    if execute(answer=answer): st.rerun()
        elif wait and wait['type']=='plan_approval':
            p=wait['plan']; req=wait['request']; st.subheader('Review your search')
            st.info('Check the job titles and search period below. You can edit them before we look for jobs.')
            st.text(f"{req['role']} · {req['location']} ({req['country'].upper()})")
            with st.form('plan_form'):
                titles=st.text_area('Similar job titles (one per line, up to 5)',value='\n'.join(p['titles']),height=130)
                a,b=st.columns(2); days=a.slider('Search past days',7,90,p['days']); target=b.slider('Target jobs',10,300,p['target'])
                approve=st.form_submit_button('Approve and find jobs',type='primary',use_container_width=True)
            if approve:
                variants=list(dict.fromkeys([req['role'],*[t.strip() for t in titles.splitlines() if t.strip()]]))
                if len(variants)>5 or any(len(t)>120 for t in variants): st.warning('Use up to five short, equivalent titles including the original role.')
                elif execute(answer={'action':'approve','plan':{'titles':variants,'days':days,'target':target}}): st.rerun()
            if st.button('Cancel research') and execute(answer={'action':'cancel'}): st.rerun()
        elif result.get('brief'): render_dashboard(result)
        else:
            st.warning('Research cancelled.' if result.get('status')=='cancelled' else 'No completed report. Start a new research run.')
            for note in result.get('notes',[]): st.text(note)

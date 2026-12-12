"""Session-scoped Streamlit workspace with actual LangGraph node progress."""
import logging
import streamlit as st
from scout.config import missing_keys, target_postings
from scout.graph import build_graph
from scout.runner import new_config, stream_run, pending
from ui.theme import apply_theme, hero
from ui.dashboard import render_dashboard, compare, label

st.set_page_config(page_title='Talent Market Scout AI',page_icon='🔎',layout='wide')
apply_theme()
ss=st.session_state
if 'history' not in ss: ss.history=[]
if 'events' not in ss: ss.events=[]

STAGES={'intake':'Hiring request interpreted','clarify':'Clarification received','plan':'Search strategy prepared',
        'approve_plan':'Plan review completed','fetch':'Job API queries completed','screen':'Relevance and skills screened',
        'broaden':'Search window broadened','analyse':'Market metrics calculated','write_brief':'Validated brief generated','stop':'Clarification limit reached'}


def new_run():
    for k in ('scout_graph','scout_config','result','events','saved_thread','input_text','evidence_search','evidence_skill','evidence_pay'):
        ss.pop(k,None)
    ss.events=[]
    ss.workspace='Research'


def execute(*,request=None,answer=None,review_plan=False,target=None):
    try:
        if request is not None:
            ss.scout_graph=build_graph(); ss.scout_config=new_config(); ss.events=[]
        with st.status('Agent execution',expanded=True) as status:
            def on_node(node,value):
                message=STAGES.get(node,node)
                if node=='fetch': message+=f" · {len(value.get('seen',[]))} unique candidates so far"
                if node=='screen': message+=f" · {len(value.get('relevant',[]))} relevant ads so far"
                if node=='broaden': message+=f" · retry {value.get('retries',0)} of 2"
                ss.events.append(message); st.write('✓ '+message)
            result=stream_run(ss.scout_graph,ss.scout_config,on_node,request=request,answer=answer,review_plan=review_plan,target=target)
            ss.result=result
            wait=pending(result)
            if wait: status.update(label='Paused for human input',state='complete',expanded=False)
            elif result.get('brief'):
                status.update(label='Market brief ready',state='complete',expanded=False)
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
    st.markdown('### TALENT / SCOUT'); st.caption('Hiring intelligence workspace')
    st.button('＋ New research',on_click=new_run,use_container_width=True)
    workspace=st.radio('Workspace',['Research','Research history','Compare markets','About the agent'],key='workspace')
    st.divider(); st.markdown('**Connection setup**')
    missing=missing_keys(); st.write('Environment keys configured' if not missing else 'Missing environment keys')
    if missing: st.caption(', '.join(missing))
    st.caption('Key presence only; API access is verified during a run.')
    st.divider(); st.markdown('**Data source**'); st.markdown('[The Adzuna API](https://www.adzuna.co.uk/)')
    st.caption('Assessment prototype · session-only research history. No claim of complete market coverage or measured candidate supply.')

hero()
if workspace=='About the agent':
    st.subheader('How the agent works')
    st.markdown('''**Explicit LangGraph StateGraph** · typed state · two human checkpoints (second optional) · bounded retries · Pydantic brief.

**Flow:** Intake → clarify if needed → plan → optional approval → fetch → screen → broaden and repeat if needed (max 2) → analyse → write brief.

**Evidence-first approach:** the model chooses tools and interprets job text; Python computes statistics. Every insight includes posting IDs and a confidence tag. The search sample is not a census.''')
    st.info('MemorySaver checkpoints and session history are in memory; restarting the server loses them. API quotas and snippet coverage limit results. Hiring outlook is a demand-only heuristic.')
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
        st.subheader('Start a market study')
        st.caption('Describe the job you want to hire for. Include role and location; optional seniority and work mode are supported.')
        a,b,c=st.columns(3)
        for col,example in zip((a,b,c),('Data Analyst, Bangalore','Engineer, Texas','Java Developer, Hyderabad')):
            col.button(example,on_click=lambda text=example:ss.update(input_text=text),use_container_width=True)
        with st.container(border=True):
            with st.form('request_form'):
                request=st.text_area('Hiring request',key='input_text',placeholder='e.g. Data Analyst, Bangalore',max_chars=2000,height=115)
                a,b=st.columns(2)
                target=a.slider('Target relevant advertisements',10,300,target_postings(),step=1,help='Higher targets can consume more LLM tokens. The agent may return fewer.')
                review=b.checkbox('Review search plan before fetching',value=True,help='Adds a second human-in-the-loop pause. Uncheck to run directly when the request is clear.')
                submit=st.form_submit_button('Start market research',type='primary',use_container_width=True)
            if missing: st.info('Set the three API credentials in .env before starting.')
            if submit:
                if missing: st.error('Configure the missing keys first.')
                elif not request.strip(): st.warning('Enter a hiring request.')
                elif execute(request=request.strip(),review_plan=review,target=target): st.rerun()
        st.markdown('#### What you will receive')
        a,b,c=st.columns(3)
        for col,title,desc in zip((a,b,c),('Market demand','Compensation','Hiring strategy'),('Relevant ads, employers and recency','Disclosed pay, median and middle 50%','Evidence-backed skills, title and outlook')):
            with col.container(border=True): st.markdown('**'+title+'**'); st.caption(desc)
    else:
        st.caption('Original hiring request'); st.text(result.get('request_text',''))
        with st.expander('Agent execution timeline',expanded=bool(pending(result))):
            for event in ss.events: st.text('✓ '+event)
        wait=pending(result)
        if wait and wait['type']=='clarification':
            st.subheader('Clarification checkpoint'); st.info('The agent has paused before fetching jobs. Your answer resumes the same graph thread.')
            with st.form('clarification_form'):
                answers=[st.text_input(q,key=f"clarify_{len(result.get('exchanges',[]))}_{i}") for i,q in enumerate(wait['questions'])]
                submit=st.form_submit_button('Resume agent',type='primary',use_container_width=True)
            if submit:
                if not any(a.strip() for a in answers): st.warning('Please enter your answers.')
                else:
                    answer='\n'.join(f'{q}: {a.strip()}' for q,a in zip(wait['questions'],answers) if a.strip())
                    if execute(answer=answer): st.rerun()
        elif wait and wait['type']=='plan_approval':
            p=wait['plan']; req=wait['request']; st.subheader('Search plan checkpoint')
            st.info('No job API calls have been made yet. Review or edit the equivalent title variants, date window and target. The original role and location remain fixed.')
            st.text(f"{req['role']} · {req['location']} ({req['country'].upper()})")
            with st.form('plan_form'):
                titles=st.text_area('Equivalent search titles (one per line; maximum 5 including original)',value='\n'.join(p['titles']),height=130)
                a,b=st.columns(2); days=a.slider('Lookback window (days)',7,90,p['days']); target=b.slider('Target relevant ads',10,300,p['target'])
                approve=st.form_submit_button('Approve plan and fetch jobs',type='primary',use_container_width=True)
            if approve:
                variants=list(dict.fromkeys([req['role'],*[t.strip() for t in titles.splitlines() if t.strip()]]))
                if len(variants)>5 or any(len(t)>120 for t in variants): st.warning('Use up to five short, equivalent titles including the original role.')
                elif execute(answer={'action':'approve','plan':{'titles':variants,'days':days,'target':target}}): st.rerun()
            if st.button('Cancel research') and execute(answer={'action':'cancel'}): st.rerun()
        elif result.get('brief'): render_dashboard(result)
        else:
            st.warning('Research cancelled.' if result.get('status')=='cancelled' else 'No completed report. Start a new research run.')
            for note in result.get('notes',[]): st.text(note)

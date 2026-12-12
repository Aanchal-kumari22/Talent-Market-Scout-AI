"""Streamlit interface: graph and thread stay in this browser session across reruns."""
import json
import streamlit as st
from scout.config import missing_keys
from scout.graph import build_graph
from scout.runner import new_config,start,resume,pending

st.set_page_config(page_title='Talent Market Scout',page_icon='🔎',layout='wide')
st.title('Talent Market Scout AI')
st.caption('Evidence-backed hiring research • LangGraph + Groq + Adzuna')
missing=missing_keys()
if missing:
    st.error('Configure these environment variables before running: '+', '.join(missing)); st.stop()
if 'scout_graph' not in st.session_state:
    st.session_state.scout_graph=build_graph()
if st.sidebar.button('New research run'):
    for key in ('scout_result','scout_config'):
        st.session_state.pop(key,None)
    st.rerun()
st.sidebar.markdown('**Data source:** [The Adzuna API](https://www.adzuna.co.uk/)')
st.sidebar.caption('Assessment prototype. Counts describe the collected sample, not the entire market. Do not share personal or confidential hiring information.')

def execute(answer=None, request=None):
    try:
        with st.spinner('Researching and analysing job advertisements...'):
            if request is not None:
                st.session_state.scout_config=new_config()
                result=start(st.session_state.scout_graph,request,st.session_state.scout_config)
            else:
                result=resume(st.session_state.scout_graph,answer,st.session_state.scout_config)
        st.session_state.scout_result=result
    except Exception:
        st.error('Research could not finish. Check network, API credentials and quotas; start a new run.')
        return False
    return True

if 'scout_result' not in st.session_state:
    with st.form('request_form'):
        request=st.text_area('Hiring request',placeholder='Data Analyst, Bangalore',max_chars=2000)
        submitted=st.form_submit_button('Research market',type='primary')
    if submitted:
        if not request.strip(): st.warning('Enter a role and location.')
        elif execute(request=request): st.rerun()
else:
    result=st.session_state.scout_result
    st.markdown('**Request:** '+result.get('request_text',''))
    if question:=pending(result):
        st.subheader('Clarification needed')
        st.info('The graph is paused. Your answer resumes the same thread.')
        for i,q in enumerate(question['questions'],1): st.write(f'{i}. {q}')
        with st.form('clarification_form'):
            answer=st.text_area('Your answers',max_chars=2000)
            submitted=st.form_submit_button('Resume research',type='primary')
        if submitted:
            if not answer.strip(): st.warning('Please provide an answer.')
            elif execute(answer=answer): st.rerun()
    elif b:=result.get('brief'):
        d=b['demand']; c=b['compensation']; cols=st.columns(4)
        cols[0].metric('Relevant ads',d['observed_postings']); cols[1].metric('Named employers',d['named_employers'])
        cols[2].metric('Salary disclosure',f"{c['disclosure_pct']}%")
        cols[3].metric('Median annual pay',f"{c['currency']} {c['median']:,.0f}" if c['median'] is not None else 'Unavailable')
        if b['skills']:
            st.subheader('Most requested skills'); st.bar_chart(b['skills'][:10], x='name', y='count')
        st.markdown(result['markdown'])
        a,z=st.columns(2)
        a.download_button('Download Markdown',result['markdown'],'brief.md','text/markdown')
        z.download_button('Download JSON',json.dumps(b,indent=2,ensure_ascii=False),'brief.json','application/json')
        with st.expander('Evidence IDs and search audit'): st.json({'insights':b['insights'],'searches':b['run_notes']['searches']})
    else:
        st.warning('Run ended without a report. Start a new research run.')
        for note in result.get('notes',[]): st.write(note)

"""Recruiter-facing dashboard. All displayed metrics come from the validated brief."""
import io
import json
import zipfile
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from scout.analysis import age_days, annual_salary
from datetime import datetime
from urllib.parse import urlsplit

TEAL='#136F63'
NAVY='#284B63'


def money(x, currency):
    return 'Unavailable' if x is None else f'{currency} {x:,.0f}'


def label(result):
    r=result['brief']['run_notes']['parsed_request']
    return f"{r['role']} · {r['location']}"


def bundle(result):
    """Three deliverables only; raw descriptions stay in the session."""
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('brief.json',json.dumps(result['brief'],indent=2,ensure_ascii=False))
        z.writestr('brief.md',result['markdown'])
        z.writestr('questions.json',json.dumps(result.get('exchanges',[]),indent=2,ensure_ascii=False))
    return buf.getvalue()


def bar(rows, value, axis, key):
    df=pd.DataFrame(rows)
    if df.empty:
        st.info('No verified observations available.'); return
    fig=px.bar(df.sort_values(value),x=value,y='name',orientation='h',text=value,
               labels={value:axis,'name':''},color_discrete_sequence=[TEAL])
    fig.update_traces(textposition='outside',cliponaxis=False)
    fig.update_layout(height=max(260,40*len(rows)+85),margin=dict(l=10,r=55,t=10,b=25),showlegend=False)
    st.plotly_chart(fig,use_container_width=True,key=key,config={'displaylogo':False})


def salary_chart(c):
    if c['median'] is None:
        st.info('No usable employer-disclosed salaries. Predicted salaries are excluded.'); return
    fig=go.Figure(go.Box(q1=[c['p25']],median=[c['median']],q3=[c['p75']],
                        lowerfence=[c['minimum']],upperfence=[c['maximum']],
                        orientation='h',name='Annual midpoint',marker_color=TEAL,boxpoints=False))
    fig.update_layout(height=220,margin=dict(l=5,r=20,t=10,b=45),showlegend=False,xaxis_title=c['currency']+' / year')
    st.plotly_chart(fig,use_container_width=True,key='salary_box',config={'displaylogo':False})
    st.caption('Box = middle 50%; line = median; whiskers = observed minimum and maximum, not Tukey fences.')


def evidence_explorer(result):
    jobs=result.get('relevant',[])
    if not jobs:
        st.info('No relevant advertisements to inspect.'); return
    st.caption('Private session evidence. Do not redistribute raw API content without permission.')
    a,b,c=st.columns([2,1,1])
    search=a.text_input('Filter title, employer or location',key='evidence_search').casefold().strip()
    skill=b.selectbox('Skill',['All skills']+sorted({s for j in jobs for s in j.get('skills',[])}),key='evidence_skill')
    pay=c.checkbox('Usable pay only',key='evidence_pay')
    rows=[j for j in jobs if (not search or search in ' '.join(str(j.get(k,'')) for k in ('title','company','location')).casefold())
          and (skill=='All skills' or skill in j.get('skills',[])) and (not pay or annual_salary(j) is not None)]
    st.caption(f'{len(rows)} of {len(jobs)} relevant advertisements shown')
    if not rows: return
    st.dataframe(pd.DataFrame([{'ID':j['id'],'Job title':j['title'],'Employer':j['company'],'Location':j['location'],
                               'Posted':j['created'][:10],'Annual pay (local)':money(annual_salary(j),j['currency']),
                               'Verified skills':', '.join(j.get('skills',[]))} for j in rows]),
                 use_container_width=True,hide_index=True)
    lookup={j['id']:j for j in rows}
    selected=st.selectbox('Inspect an advertisement',list(lookup),format_func=lambda k:f"{lookup[k]['title']} | {lookup[k]['company'] or 'Unnamed'} | {k}")
    j=lookup[selected]
    with st.container(border=True):
        st.text(f"{j['title']} · {j['company'] or 'Unnamed employer'}")
        st.caption('Source snippet (may be truncated)')
        st.text(j['description'] or 'Description unavailable.')
        st.write('Verified skills:', ', '.join(j.get('skills',[])) or 'None')
        try:
            parsed=urlsplit(j.get('url',''))
            if parsed.scheme=='https' and parsed.hostname:
                st.link_button('Open original listing',j['url'])
        except ValueError: pass


def render_dashboard(result):
    b=result['brief']; d=b['demand']; c=b['compensation']; n=b['run_notes']; r=b['recommendations']
    st.subheader(label(result)); st.caption(f"As of {n['as_of'][:10]} UTC · {n['parsed_request']['seniority']} seniority · {n['parsed_request']['work_mode']} work mode")
    a,z,y,x=st.columns(4)
    a.metric('Relevant ads observed',d['observed_postings']); z.metric('Named employers',d['named_employers'])
    y.metric('Median annual pay',money(c['median'],c['currency'])); x.metric('Salary disclosure',f"{c['disclosure_pct']:.1f}%" if d['observed_postings'] else 'Unavailable')
    if d['observed_postings']<n['target']:
        st.warning(f"Sample target not reached: {d['observed_postings']} of {n['target']} relevant ads. Treat findings as directional.")
    overview,skills,pay,evidence,audit=st.tabs(['Market brief','Skills & employers','Compensation','Evidence explorer','Run audit'])
    with overview:
        left,right=st.columns([1.55,1])
        with left:
            with st.container(border=True):
                st.markdown('#### Executive summary'); st.text(b['summary'])
                st.markdown('#### Hiring outlook'); st.subheader(b['hiring_outlook']); st.text(b['outlook_reason'])
        with right:
            with st.container(border=True):
                st.markdown('#### Recommended hiring strategy'); st.write('Job title:',r['job_title'])
                st.write('Annual band:', ' – '.join(money(v,c['currency']) for v in r['salary_band']) if r['salary_band'] else 'Insufficient usable pay evidence')
                st.write('Lead with:',', '.join(r['top_skills']) or 'No verified skills')
        st.markdown('#### Evidence-backed insights')
        for i in b['insights']:
            with st.container(border=True):
                left,right=st.columns([4,1]); left.text(i['finding']); right.markdown(f"**{i['confidence']}** confidence"); right.caption(f"{i['posting_count']} ads")
                with st.expander('Supporting posting IDs'): st.text(', '.join(i['evidence_ids']) or 'No supporting IDs')
    with skills:
        left,right=st.columns(2)
        with left:
            st.markdown('#### Most requested skills'); limit=st.slider('Number of skills',3,20,10,key='skill_count'); bar(b['skills'][:limit],'count','Advertisements','skill_chart')
            st.caption('Each skill counted once per relevant posting. Percentages may exceed 100% in total.')
            if b['skills']: st.dataframe(pd.DataFrame(b['skills']).drop(columns='evidence_ids'),hide_index=True,use_container_width=True)
        with right:
            st.markdown('#### Top named employers'); bar(d['top_employers'],'count','Advertisements','employer_chart')
            st.markdown('#### Posting recency')
            dated=d['dated_postings']; recent=d['last_7_days']; total=d['observed_postings']
            if total:
                fig=px.pie(names=['Last 7 days','Older dated ads','Unknown date'],values=[recent,dated-recent,total-dated],hole=.58,color_discrete_sequence=[TEAL,NAVY,'#CBD5E1'])
                fig.update_layout(height=275,margin=dict(l=5,r=5,t=5,b=5),legend=dict(orientation='h',y=-.1))
                st.plotly_chart(fig,use_container_width=True,key='recency',config={'displaylogo':False})
            else: st.info('No postings to chart.')
    with pay:
        st.markdown('#### Salary distribution'); salary_chart(c)
        a,z,y=st.columns(3); a.metric('25th percentile',money(c['p25'],c['currency'])); z.metric('Median',money(c['median'],c['currency'])); y.metric('75th percentile',money(c['p75'],c['currency']))
        total=d['observed_postings']; usable=c['usable_count']; disclosed=c['disclosed_count']
        if total:
            fig=px.pie(names=['Usable disclosed pay','Disclosed but unusable','Predicted / missing / unclassified'],values=[usable,disclosed-usable,total-disclosed],hole=.55,color_discrete_sequence=[TEAL,'#D49A45','#CBD5E1'])
            fig.update_layout(height=320,margin=dict(l=5,r=5,t=5,b=5),legend=dict(orientation='h',y=-.12))
            st.plotly_chart(fig,use_container_width=True,key='disclosure',config={'displaylogo':False})
        st.caption(f'{usable} usable annual salary observations in {c["currency"]}. No salaries invented; see audit for normalisation assumptions.')
    with evidence: evidence_explorer(result)
    with audit:
        a,z,y=st.columns(3); a.metric('Unique candidates',n['candidates']); z.metric('API queries',len(n['searches'])); y.metric('Broaden retries',n['retries'])
        st.markdown('#### Search plan and approval'); st.json({'final_plan':n.get('final_plan',{}),'plan_review':n.get('plan_review',{})})
        st.markdown('#### Questions and answers'); st.json(n['questions_and_answers'])
        st.markdown('#### Query log'); st.dataframe(pd.DataFrame(n['searches']),hide_index=True,use_container_width=True)
        st.markdown('#### Assumptions and limitations')
        for note in n['assumptions_and_limitations']: st.text('• '+note)
        with st.expander('Complete JSON brief'): st.json(b)
    st.divider(); st.markdown('#### Export client brief')
    a,z,y=st.columns(3)
    a.download_button('Download Markdown',result['markdown'],'brief.md','text/markdown',use_container_width=True)
    z.download_button('Download JSON',json.dumps(b,indent=2,ensure_ascii=False),'brief.json','application/json',use_container_width=True)
    y.download_button('Download submission ZIP',bundle(result),'market_brief.zip','application/zip',use_container_width=True)
    st.caption('Exports contain derived brief and evidence IDs, not full raw postings. Check API publication permissions before sharing.')


def compare(history):
    st.subheader('Compare completed market studies')
    if len(history)<2:
        st.info('Complete two research runs in this browser session to compare them.'); return
    names=[f"{i+1}. {label(item)}" for i,item in enumerate(history)]
    a,z=st.columns(2); one=a.selectbox('Market A',range(len(names)),format_func=lambda i:names[i],index=len(names)-2); two=z.selectbox('Market B',range(len(names)),format_func=lambda i:names[i],index=len(names)-1)
    if one==two: st.info('Select two different studies.'); return
    A,B=history[one]['brief'],history[two]['brief']
    def row(b):
        d,c,n=b['demand'],b['compensation'],b['run_notes']
        return {'Role / location':label({'brief':b}),'Observed ads':d['observed_postings'],'Named employers':d['named_employers'],'Salary disclosure':f"{c['disclosure_pct']}%" if d['observed_postings'] else 'Unavailable','Median annual pay':money(c['median'],c['currency']),'Usable pay sample':c['usable_count'],'Target':n['target'],'Search window (days)':n.get('final_plan',{}).get('days','Unknown'),'As of':n['as_of'][:10],'Hiring outlook':b['hiring_outlook']}
    st.dataframe(pd.DataFrame({'Market A':row(A),'Market B':row(B)}),use_container_width=True)
    skillset=[{s['name']:s['percentage'] for s in b['skills']} for b in (A,B)]
    union=sorted(set(skillset[0])|set(skillset[1]),key=lambda k:-max(x.get(k,0) for x in skillset))[:10]
    # Absent from the displayed top-20 list means unknown, not necessarily 0%.
    data=[{'Skill':s,'Market':m,'Share (%)':v[s]} for s in union for m,v in zip(('A','B'),skillset) if s in v]
    if data:
        fig=px.bar(pd.DataFrame(data),x='Skill',y='Share (%)',color='Market',barmode='group',color_discrete_sequence=[TEAL,NAVY]); fig.update_layout(height=350)
        st.plotly_chart(fig,use_container_width=True,config={'displaylogo':False})
        st.caption('Missing bars mean not in the reported skill list, not necessarily zero demand.')
    st.warning('Compare sample observations only. Different search scopes, dates, sample sizes or currencies make direct market rankings unreliable. No currency conversion is inferred.')

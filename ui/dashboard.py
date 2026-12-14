"""Recruiter-facing dashboard. All displayed metrics come from the validated brief."""
import io
import json
import zipfile
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from scout.analysis import annual_salary
from scout.presentation import overview, money
from urllib.parse import urlsplit

TEAL='#136F63'
NAVY='#284B63'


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
    fig.update_xaxes(dtick=1 if df[value].max()<=12 else None)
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
    pay=c.checkbox('Show jobs with salary',key='evidence_pay')
    rows=[j for j in jobs if (not search or search in ' '.join(str(j.get(k,'')) for k in ('title','company','location')).casefold())
          and (skill=='All skills' or skill in j.get('skills',[])) and (not pay or annual_salary(j) is not None)]
    st.caption(f'{len(rows)} of {len(jobs)} relevant advertisements shown')
    if not rows: return
    st.dataframe(pd.DataFrame([{'Job title':j['title'],'Employer':j['company'],'Location':j['location'],
                               'Posted':j['created'][:10],'Annual pay (local)':money(annual_salary(j),j['currency']),
                               'Skills':', '.join(j.get('skills',[])), 'Assessment':'Provisional (local)' if j.get('assessment_method')=='exact_scope_fallback' else 'LLM assessed'} for j in rows]),
                 use_container_width=True,hide_index=True)
    lookup={j['id']:j for j in rows}
    selected=st.selectbox('Choose a job to see more',list(lookup),format_func=lambda k:f"{lookup[k]['title']} | {lookup[k]['company'] or 'Unnamed'} | {lookup[k]['location']}")
    j=lookup[selected]
    with st.container(border=True):
        st.text(f"{j['title']} · {j['company'] or 'Unnamed employer'}")
        st.caption('Provisional title/location match, not LLM verified.' if j.get('assessment_method')=='exact_scope_fallback' else 'LLM-assessed match.')
        st.caption('Source snippet (may be truncated)')
        st.text(j['description'] or 'Description unavailable.')
        st.write('Skills mentioned:', ', '.join(j.get('skills',[])) or 'None')
        try:
            parsed=urlsplit(j.get('url',''))
            if parsed.scheme=='https' and parsed.hostname:
                st.link_button('Open original listing',j['url'])
        except ValueError: pass


def render_dashboard(result):
    """Client report first, actual source jobs second, technical audit last."""
    b=result['brief']; d=b['demand']; c=b['compensation']; n=b['run_notes']; r=b['recommendations']
    v=overview(b); req=n['parsed_request']; usable=c['usable_count']
    st.subheader(label(result))
    scope=[req.get('seniority','Any'),req.get('work_mode','Any')]
    scope=[x for x in scope if x and x.casefold()!='any']
    st.caption(' · '.join([*scope, f"Report date: {n['as_of'][:10]}", f"Search: last {n.get('final_plan',{}).get('days','?')} days"]))
    if n.get('coverage_warning'): st.warning(n['coverage_warning'])
    provisional=n.get('locally_recovered_count',0); confirmed=n.get('llm_matching_count',v['count']-provisional)
    unavailable=not v['count'] and bool(n.get('coverage_warning'))
    a,z,y,x=st.columns(4)
    a.metric('LLM matching jobs','Unavailable' if unavailable else confirmed); z.metric('Companies in sample','Unavailable' if unavailable else v['companies'])
    if provisional: st.caption(f'{provisional} additional provisional matches. Charts and salary below describe the combined sample, not a fully verified market.')
    # Short values avoid the ellipsis in the four-column metric layout.
    band=r['salary_band']
    short_pay=(f"₹{band[0]/100000:g}–{band[1]/100000:g} LPA" if band and c['currency']=='INR' else (money(c['median'],c['currency']) if band else 'Not enough data'))
    y.metric('Provisional pay' if provisional and band else 'Suggested pay' if band and c['currency']=='INR' else 'Observed pay' if band else 'Suggested pay',short_pay,help=v['salary']+' per year; based on '+str(usable)+' usable salaries.')
    x.metric('New jobs (7 days)',v['recent'] if v['recent'] is not None else 'Unknown')
    if not unavailable:
        if v['short_sample'] or confirmed<n['target']:
            st.warning(v['reliability']+' — '+v['warning'])
        else: st.caption(v['warning'])
    report,jobs,details=st.tabs(['Market Report','Job Listings','Research Details'])
    with report:
        st.markdown('### 1. Market summary')
        st.write(b['summary'])
        st.markdown('### 2. Hiring recommendations')
        left,right=st.columns(2)
        with left.container(border=True):
            st.caption('Suggested job title'); st.write(r['job_title'])
            st.caption('Provisional annual salary' if provisional else 'Suggested annual salary'); st.write(v['salary'])
            if v['has_band'] and (usable<15 or c['disclosure_pct']<30): st.caption(f"Low confidence — preliminary range based on {usable} salaries ({c['disclosure_pct']:.1f}% disclose pay).")
            st.caption('Skills to highlight'); st.write(', '.join(r['top_skills']) or 'No confirmed skills yet')
        with right.container(border=True):
            st.caption('Hiring outlook'); st.write(b['hiring_outlook']+' — indicative only')
            st.write(b['outlook_reason'])
            if v['short_sample']: st.caption('Too few matching jobs for a reliable difficulty estimate.')
        actions=[]
        if confirmed<n['target']: actions.append('Collect more matching job ads before relying on the findings.')
        if not v['has_band'] or usable<15 or c['disclosure_pct']<30: actions.append('Verify more employer-disclosed salaries before setting a budget.')
        if r['top_skills']: actions.append('Use the confirmed skills as a starting point for the job description.')
        if actions:
            st.markdown('**What to do next**'); st.write(' '.join(actions))
        st.markdown('### 3. Job demand and skills')
        left,right=st.columns(2)
        with left:
            st.markdown('**Top hiring companies**'); bar(d['top_employers'][:6],'count','Matching jobs','employer_chart')
        with right:
            st.markdown('**Most requested skills**'); bar(b['skills'][:8],'count','Matching jobs','skill_chart')
        st.caption('Counts show explicit skill mentions in available job snippets, once per posting. Full requirements may not be visible.')
        st.markdown('### 4. Salary insights (annual)')
        if usable==1:
            st.write(f"**Observed pay: {money(c['median'],c['currency'])}** — one usable salary only, not a market salary estimate.")
        elif usable>1:
            a,z=st.columns(2); a.metric('Median of observed salaries',money(c['median'],c['currency'])); z.metric('Middle half of observed pay',money(c['p25'],c['currency'])+' – '+money(c['p75'],c['currency']))
            with st.expander('Explore salary distribution'): salary_chart(c)
        else: st.write('No usable employer-disclosed pay was found.')
        if not v['has_band']: st.caption('At least five usable salaries are needed to recommend a salary band.')
        elif usable<15 or c['disclosure_pct']<30: st.warning('Preliminary salary range only. Verify more salaries before setting the hiring budget.')
        st.caption(f"{c['disclosed_count']} of {v['count']} jobs disclose pay; {usable} usable annual salaries.")
        if v['count']: st.progress(c['disclosure_pct']/100,text=f"{c['disclosure_pct']:.1f}% disclose pay")
        st.markdown('### 5. Key findings and confidence')
        st.dataframe(pd.DataFrame([{'Finding':i['finding'],'Supporting ads':i['posting_count'],'Confidence':i['confidence']} for i in b['insights']]),hide_index=True,use_container_width=True)
        st.caption('Low = limited evidence; Medium = partial evidence; High = stronger sample evidence. Confidence is not a guarantee.')
    with jobs:
        st.markdown('### Explore matching jobs'); evidence_explorer(result)
    with details:
        st.markdown('### How the research was done')
        if n.get('model_issues'): st.write('Groq issue(s) encountered: '+', '.join(n['model_issues']))
        if n.get('locally_recovered_count'): st.caption(f"{n['locally_recovered_count']} matching ads recovered locally (not LLM verified).")
        a,z,y=st.columns(3); a.metric('Job ads collected',n['candidates']); z.metric('LLM matching jobs',confirmed); y.metric('Extra searches',n['retries'])
        if 'llm_assessed_count' in n:
            st.table(pd.DataFrame([{'Assessment result':'LLM matching','Ads':confirmed},{'Assessment result':'LLM rejected','Ads':n['llm_rejected_count']},{'Assessment result':'Local provisional matches','Ads':provisional},{'Assessment result':'Unassessed','Ads':n['unassessed_count']}]))
            st.write(f"Successfully assessed by LLM: {n['llm_assessed_count']} of {n['candidates']}.")
        if n.get('stop_reason'): st.info(n['stop_reason'])
        if d.get('provider_query_count') is not None:
            q=d['provider_query_scope']; st.caption(f"Adzuna reported {d['provider_query_count']:,} results for the original title query ({q['days']} days), before screening. This is not the verified matching count.")
        st.write(f"Normal analysis passes: {n.get('direct_passes',0)} · Parallel batches: {n.get('batches_processed',0)}")
        if n.get('provider_request_groups'): st.caption(f"Planned direct provider-sized request groups: {n['provider_request_groups']} (token-budget safeguard, not parallel Send batches).")
        if 'analysis_request_count' in n: st.caption(f"Analysis API calls: {n['analysis_request_count']} (includes recovery, excludes planning).")
        if n.get('recovery_groups'): st.caption(f"Normal passes with recovery: {n['recovery_groups']}. Missing records retried once per group.")
        if 'analysis_worker_seconds' in n:
            st.caption(f"Analysis worker time: {n['analysis_worker_seconds']:.1f}s (sum, not wall-clock time). API query time: {sum(q.get('elapsed_seconds',0) for q in n['searches']):.1f}s.")
        if n.get('unassessed_count'): st.warning(f"{n['unassessed_count']} job ads could not be assessed and are excluded from findings.")
        st.caption('Up to 200: normal graph analysis, with smaller API requests only when the token budget requires them. Above 200: parallel Send processing. Extra searches are limited to two.')
        with st.expander('Search plan and clarification history'):
            plan=n.get('final_plan',{}); st.write('Titles: '+', '.join(plan.get('titles',[])))
            st.write(f"Location: {req['location']} · Search window: {plan.get('days','?')} days · Target: {n['target']}")
            for exchange in n['questions_and_answers']:
                st.write('Questions: '+' / '.join(exchange['questions'])); st.write('Answer: '+str(exchange['answer']))
            if not n['questions_and_answers']: st.write('No clarification needed.')
            if n.get('plan_review'): st.json(n['plan_review'])
        with st.expander('Evidence and confidence details'):
            st.dataframe(pd.DataFrame([{'Finding':i['finding'],'Confidence':i['confidence'],'Ads':i['posting_count'],'Source IDs':', '.join(i['evidence_ids'])} for i in b['insights']]),hide_index=True,use_container_width=True)
        with st.expander('Technical search log and assumptions'):
            st.dataframe(pd.DataFrame(n['searches']),hide_index=True,use_container_width=True)
            for note in n['assumptions_and_limitations']: st.text('• '+note)
    st.divider(); st.markdown('### Download your report')
    a,z,y=st.columns(3)
    a.download_button('Readable report (.md)',result['markdown'],'brief.md','text/markdown',use_container_width=True)
    z.download_button('Data report (.json)',json.dumps(b,indent=2,ensure_ascii=False),'brief.json','application/json',use_container_width=True)
    y.download_button('Both reports (.zip)',bundle(result),'market_brief.zip','application/zip',use_container_width=True)
    st.caption('Source: Adzuna. Check API publication permissions before sharing.')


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

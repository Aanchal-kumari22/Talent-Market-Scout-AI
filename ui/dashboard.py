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
                               'Skills':', '.join(j.get('skills',[]))} for j in rows]),
                 use_container_width=True,hide_index=True)
    lookup={j['id']:j for j in rows}
    selected=st.selectbox('Choose a job to see more',list(lookup),format_func=lambda k:f"{lookup[k]['title']} | {lookup[k]['company'] or 'Unnamed'} | {lookup[k]['location']}")
    j=lookup[selected]
    with st.container(border=True):
        st.text(f"{j['title']} · {j['company'] or 'Unnamed employer'}")
        st.caption('Source snippet (may be truncated)')
        st.text(j['description'] or 'Description unavailable.')
        st.write('Skills mentioned:', ', '.join(j.get('skills',[])) or 'None')
        try:
            parsed=urlsplit(j.get('url',''))
            if parsed.scheme=='https' and parsed.hostname:
                st.link_button('Open original listing',j['url'])
        except ValueError: pass


def render_dashboard(result):
    b=result['brief']; d=b['demand']; c=b['compensation']; n=b['run_notes']; r=b['recommendations']
    view=overview(b)
    st.subheader(label(result))
    st.caption(f"Hiring report · {n['as_of'][:10]} UTC · Search up to {n.get('final_plan',{}).get('days','?')} days")
    a,z,y,x=st.columns(4)
    a.metric('Jobs found',view['count']); z.metric('Companies hiring',view['companies'])
    y.metric('Median annual pay',money(c['median'],c['currency']) if c['usable_count'] else 'Not available',help=f"Based on {c['usable_count']} usable salaries; small samples are not reliable market estimates.")
    x.metric('New jobs (7 days)',view['recent'] if view['recent'] is not None else 'Unknown')
    if d.get('provider_query_count') is not None:
        q=d['provider_query_scope']; st.caption(f"Adzuna reports {d['provider_query_count']:,} results for the exact-title query ({q['days']} days), before screening. The Jobs found number above is our verified sample, not the full market.")
    if view['short_sample'] or view['count']<n['target']:
        st.warning(view['reliability']+' — '+view['warning'])
    else: st.caption(view['reliability']+' · '+view['warning'])
    if any(q.get('error') for q in n['searches']):
        st.info('Some searches failed. The report uses only the data we could collect. See Advanced details for the cause.')
    summary, skills, pay, evidence, audit=st.tabs(['Overview','Skills & companies','Salary','Jobs found','Advanced details'])
    with summary:
        st.markdown('### What we found')
        for fact in view['facts']: st.write('• '+fact)
        left,right=st.columns(2)
        with left.container(border=True):
            st.markdown('#### Your hiring plan')
            st.caption('Suggested job title'); st.write(r['job_title'])
            st.caption('Suggested annual salary'); st.write(view['salary'])
            st.caption('Skills to highlight in your job ad')
            if r['top_skills']:
                for skill in r['top_skills']: st.write('• '+skill)
                if view['short_sample']: st.caption('These skills come from a small sample. Check more job ads before using them as requirements.')
            else: st.write('No confirmed skills yet.')
        with right.container(border=True):
            st.markdown('#### How difficult is hiring?')
            st.write(b['hiring_outlook']+' · indicative only')
            st.caption(b['outlook_reason'])
            if view['short_sample']: st.warning('Not enough evidence to estimate hiring difficulty reliably.')
            st.caption('We can see job ads, but not how many qualified candidates are available.')
            st.markdown('#### What to do next')
            if view['short_sample']: st.write('Collect more matching jobs before making a hiring decision.')
            if not view['has_band']: st.write('Check more employer-disclosed salaries before setting a budget.')
            if r['top_skills']: st.write('Review the most common skills before writing your job description.')
            if not view['short_sample'] and view['has_band'] and not r['top_skills']: st.write('Review the original job descriptions to identify role-specific skills.')
        st.caption('Explore the other tabs for charts and original job links. Full evidence and confidence ratings are in Advanced details.')
    with skills:
        left,right=st.columns(2)
        with left:
            st.markdown('### Skills employers mention')
            limit=st.slider('Show up to this many skills',3,20,5,key='skill_count')
            bar(b['skills'][:limit],'count','Number of jobs','skill_chart')
            st.caption('A skill is counted once per job. Hover over a bar to see its count.')
        with right:
            st.markdown('### Companies hiring'); bar(d['top_employers'],'count','Number of jobs','employer_chart')
        if view['short_sample']: st.info('Few jobs were found, so these rankings are only a starting point.')
    with pay:
        st.markdown('### What do these jobs pay?')
        st.write(f"{c['disclosed_count']} of {view['count']} jobs disclose pay; {c['usable_count']} have usable annual salary information.")
        if c['usable_count']:
            a,z=st.columns(2); a.metric('Observed median annual pay',money(c['median'],c['currency'])); z.metric('Middle half of observed pay',money(c['p25'],c['currency'])+' – '+money(c['p75'],c['currency']))
            with st.expander('View salary spread chart'): salary_chart(c)
        if not view['has_band']:
            st.info('Not enough salary information for a reliable recommendation. We need at least 5 usable salaries.')
        if view['count']:
            st.progress(c['disclosure_pct']/100,text=f"{c['disclosure_pct']:.1f}% of matching jobs disclose pay")
        st.caption('Only employer-disclosed pay is used. Estimated or missing salaries are excluded.')
    with evidence:
        st.markdown('### Explore the matching jobs'); evidence_explorer(result)
    with audit:
        st.markdown('### How we reached these findings')
        st.caption(b['summary']); st.write('Formal hiring outlook: '+b['hiring_outlook']); st.caption(b['outlook_reason'])
        for i in b['insights']:
            with st.container(border=True):
                st.write(i['finding']); st.caption(f"{i['confidence']} confidence · {i['posting_count']} supporting ads")
                with st.expander('Supporting posting IDs'): st.text(', '.join(i['evidence_ids']) or 'No supporting IDs')
        a,z,y=st.columns(3); a.metric('Unique ads retrieved',n['candidates']); z.metric('API queries',len(n['searches'])); y.metric('Search retries',n['retries'])
        with st.expander('Search plan and approval'): st.json({'final_plan':n.get('final_plan',{}),'plan_review':n.get('plan_review',{})})
        with st.expander('Questions and answers'): st.json(n['questions_and_answers'])
        st.caption(f"{n.get('batches_processed',0)} analysis batches · {n.get('unassessed_count',0)} ads could not be assessed.")
        with st.expander('API search log'): st.dataframe(pd.DataFrame(n['searches']),hide_index=True,use_container_width=True)
        with st.expander('Assumptions and limitations'):
            for note in n['assumptions_and_limitations']: st.text('• '+note)
        with st.expander('Complete JSON brief'): st.json(b)
    st.divider(); st.markdown('### Save your report')
    a,z,y=st.columns(3)
    a.download_button('Readable report (.md)',result['markdown'],'brief.md','text/markdown',use_container_width=True)
    z.download_button('Data report (.json)',json.dumps(b,indent=2,ensure_ascii=False),'brief.json','application/json',use_container_width=True)
    y.download_button('Both reports (.zip)',bundle(result),'market_brief.zip','application/zip',use_container_width=True)
    st.caption('Source: Adzuna. Exports do not include full raw job descriptions. Check API publication permissions before sharing.')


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

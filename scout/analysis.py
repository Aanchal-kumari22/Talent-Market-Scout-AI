"""Pure statistics. Model labels relevance/skills; Python computes all numbers."""
from collections import Counter
from datetime import datetime, timezone
import math, re
from scout.models import SalaryStats, Insight

ALIASES = {'postgres':'postgresql','postgres sql':'postgresql','postgre sql':'postgresql',
           'js':'javascript','nodejs':'node.js','node js':'node.js','reactjs':'react',
           'react.js':'react','react js':'react','amazon web services':'aws','ms excel':'excel',
           'microsoft excel':'excel','structured query language':'sql','powerbi':'power bi',
           'power bi desktop':'power bi','python3':'python','python 3':'python','microsoft power bi':'power bi','restful api':'rest api','rest apis':'rest api','restful apis':'rest api','k8s':'kubernetes','node.js developer':'node.js','java developer':'java','.net developer':'.net','python developer':'python','frontend development':'front-end development','front end development':'front-end development','full stack development':'full-stack development'}

def canonical(name):
    key = ' '.join(name.lower().strip().split())
    return ALIASES.get(key,key)

def useful_skill(name):
    # A role label or generic outcome is not a concrete skill.
    vague = {'high-performance software','automation environment','scalable automation',
             'actionable insights','software solutions','sdk','software','technology'}
    return bool(name) and name not in vague and not re.search(
        r'\b(developer|engineer|analyst|designer|manager|specialist|consultant)$', name)


def verified_skills(job, assessment):
    text = (job['title']+' '+job['description']).casefold()
    found = set()
    for s in assessment.skills:
        quote = s.quote.strip().casefold()
        name = canonical(s.name)
        # Require an actual excerpt and a literal canonical/alias mention within it.
        variants = {name, s.name.strip().casefold(), *[k for k,v in ALIASES.items() if v == name]}
        if quote and quote in text and useful_skill(name) and any(v and re.search(r'(?<!\w)'+re.escape(v)+r'(?!\w)', quote) for v in variants):
            found.add(name)
    return sorted(found)

def positive(x):
    try:
        n = float(x)
        return n if math.isfinite(n) and n > 0 else None
    except (TypeError,ValueError):
        return None

def disclosed(job):
    flag = job.get('salary_is_predicted')
    return str(flag).lower() in ('0','false') and any(positive(job.get(k)) for k in ('salary_min','salary_max'))

def annual_salary(job):
    if not disclosed(job):
        return None
    a,b = positive(job.get('salary_min')),positive(job.get('salary_max'))
    if a is not None and b is not None and a > b:
        return None
    mid = (a+b)/2 if a is not None and b is not None else a or b
    period = str(job.get('salary_period') or 'annual').strip().lower()
    factors = {'annual':1,'annually':1,'year':1,'yearly':1,'per year':1,'yearly salary':1,
               'hour':2080,'hourly':2080,'per hour':2080,'month':12,'monthly':12,'per month':12,
               'week':52,'weekly':52,'per week':52,'day':260,'daily':260,'per day':260}
    factor = factors.get(period)
    if factor is None:
        return None
    return positive(mid*factor)

def quantile(values, q):
    vals = sorted(values)
    pos = (len(vals)-1)*q
    lo,hi = math.floor(pos),math.ceil(pos)
    return round(vals[lo]+(vals[hi]-vals[lo])*(pos-lo),2)

def confidence(n, coverage=1.0):
    if n >= 50 and coverage >= .60: return 'High'
    if n >= 15 and coverage >= .30: return 'Medium'
    return 'Low'

def age_days(job, now):
    try:
        date = datetime.fromisoformat(job['created'].replace('Z','+00:00'))
        if date.tzinfo is None: date=date.replace(tzinfo=timezone.utc)
        days = (now-date).days
        return days if days >= 0 else None
    except (ValueError,TypeError,KeyError):
        return None

def compute(jobs, request, local_currency, now=None):
    now = now or datetime.now(timezone.utc)
    ids = [j['id'] for j in jobs]; n=len(jobs)
    currency = local_currency
    rate=1.0
    fx = positive(request.get('fx_rate'))
    desired = request.get('currency','').upper()
    if desired and desired != local_currency and fx:
        currency=desired; rate=fx
    employer_map, skill_map = {}, {}
    dates, salary_rows, disclosure_ids = [], [], []
    for j in jobs:
        if j.get('company'):
            k=j['company'].casefold()
            employer_map.setdefault(k,{'name':j['company'],'ids':[]})['ids'].append(j['id'])
        for skill in {canonical(s) for s in j.get('skills',[]) if s.strip()}:
            skill_map.setdefault(skill,[]).append(j['id'])
        age=age_days(j,now)
        if age is not None: dates.append((j['id'],age))
        if disclosed(j): disclosure_ids.append(j['id'])
        val=annual_salary(j)
        if val is not None and j.get('currency') == local_currency:
            converted=positive(val*rate)
            if converted is not None: salary_rows.append((j['id'],converted))
    employers=[{'name':v['name'],'count':len(v['ids']),'evidence_ids':v['ids']} for v in employer_map.values()]
    employers.sort(key=lambda x:(-x['count'],x['name'].lower()))
    skills=[{'name':k,'count':len(v),'percentage':round(100*len(v)/n,1) if n else 0,'evidence_ids':v} for k,v in skill_map.items()]
    skills.sort(key=lambda x:(-x['count'],x['name']))
    salaries=[x[1] for x in salary_rows]
    stats=SalaryStats(currency=currency,disclosed_count=len(disclosure_ids),usable_count=len(salaries),
                      disclosure_pct=round(100*len(disclosure_ids)/n,1) if n else 0,
                      median=quantile(salaries,.5) if salaries else None,p25=quantile(salaries,.25) if salaries else None,
                      p75=quantile(salaries,.75) if salaries else None,minimum=round(min(salaries),2) if salaries else None,
                      maximum=round(max(salaries),2) if salaries else None)
    insights=[]
    def add(finding,evidence,coverage=1.0):
        insights.append(Insight(finding=finding,confidence=confidence(len(evidence),coverage),posting_count=len(evidence),evidence_ids=evidence).model_dump())
    add(f'{n} distinct relevant advertisements were observed in the collected sample, not a census.',ids)
    recent=[i for i,a in dates if a<7]
    add(f'{len(recent)} of {len(dates)} dated advertisements were posted in the last 7 days.',[i for i,a in dates],len(dates)/n if n else 0)
    add(f'{len(employers)} distinct named employers; leading employer: '+(f"{employers[0]['name']} ({employers[0]['count']} ads)." if employers else 'not available.'),[i for e in employers for i in e['evidence_ids']],sum(e['count'] for e in employers)/n if n else 0)
    add(f'{stats.disclosed_count} of {n} advertisements disclose non-predicted pay ({stats.disclosure_pct:.1f}%).',ids)
    add((f'One usable annual salary: {currency} {stats.median:,.2f}; insufficient to estimate market pay.' if len(salaries)==1 else f'Median observed annual pay: {currency} {stats.median:,.2f}; middle half: {stats.p25:,.2f}–{stats.p75:,.2f}.') if salaries else 'No usable employer-disclosed salaries; no salary band recommended.',[i for i,_ in salary_rows],len(salaries)/n if n else 0)
    for s in skills[:8]:
        add(f"{s['name']} appears in {s['count']} of {n} relevant ads ({s['percentage']}%).",s['evidence_ids'],s['count']/n if n else 0)
    return {'demand':{'observed_postings':n,'dated_postings':len(dates),'last_7_days':len(recent),'named_employers':len(employers),'top_employers':employers[:10]},
            'compensation':stats.model_dump(),'skills':skills[:20],'insights':insights,
            'titles':[name for name,_ in Counter(j['title'] for j in jobs).most_common(10)],
            'salary_ids':[i for i,_ in salary_rows], 'as_of':now.isoformat()}

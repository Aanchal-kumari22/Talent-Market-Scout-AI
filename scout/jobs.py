"""Bound LangChain tool; no scraping, no API key leakage in errors."""
import os, time, re, hashlib
from html import unescape
import requests
from langchain_core.tools import tool
from scout.config import CURRENCIES

@tool
def search_jobs(title: str, location: str, country: str, days: int = 30, page: int = 1) -> dict:
    """Search Adzuna job advertisements for a title, city/region, country code, days old and page. Returns up to 50 postings."""
    country = country.lower()
    if country not in CURRENCIES or not title.strip() or not location.strip() or not 1 <= page <= 20 or not 1 <= days <= 90:
        return {'jobs': [], 'error': 'Invalid search parameters.'}
    app_id, app_key = os.getenv('ADZUNA_APP_ID'), os.getenv('ADZUNA_APP_KEY')
    if not app_id or not app_key:
        return {'jobs': [], 'error': 'Adzuna credentials are missing.'}
    # Adzuna location alias: both spellings denote the same city.
    where = 'Bangalore' if country=='in' and location.strip().casefold()=='bengaluru' else location
    params = {'app_id':app_id, 'app_key':app_key, 'what':title, 'where':where,
              'max_days_old':days, 'results_per_page':50, 'sort_by':'relevance', 'content-type':'application/json'}
    for attempt in range(3):
        try:
            response = requests.get(f'https://api.adzuna.com/v1/api/jobs/{country}/search/{page}',
                                    params=params, timeout=(5, 20))
            if response.status_code in (429, 500, 502, 503, 504):
                if attempt < 2:
                    delay = response.headers.get('Retry-After','')
                    # Do not ignore a server-requested long wait; return a partial run.
                    if delay and (not delay.isdigit() or int(delay) > 8):
                        return {'jobs': [], 'error': f'Adzuna HTTP {response.status_code}; retry later.'}
                    time.sleep(max(2**attempt, int(delay or 0)))
                    continue
                return {'jobs': [], 'error': f'Adzuna HTTP {response.status_code} after retries.'}
            if response.status_code != 200:
                return {'jobs': [], 'error': f'Adzuna HTTP {response.status_code}; check credentials, country and quota.'}
            data = response.json()
            if not isinstance(data, dict) or not isinstance(data.get('results'), list):
                return {'jobs': [], 'error': 'Unexpected Adzuna response format.'}
            jobs = [normalize(row, country) for row in data['results'] if isinstance(row, dict) and row.get('title')]
            return {'jobs':jobs, 'api_count':data.get('count'), 'error':None}
        except requests.RequestException:
            if attempt < 2:
                time.sleep(2**attempt)
                continue
            return {'jobs':[], 'error':'Adzuna connection or timeout after retries.'}
        except (ValueError, TypeError):
            return {'jobs':[], 'error':'Malformed Adzuna response.'}
    return {'jobs':[], 'error':'Search failed.'}

def clean(value):
    return ' '.join(unescape(re.sub(r'<[^>]*>', ' ', str(value or ''))).split())

def nested_name(value):
    return clean(value.get('display_name')) if isinstance(value, dict) else clean(value)

def normalize(row, country):
    title, company, loc = clean(row.get('title')), nested_name(row.get('company')), nested_name(row.get('location'))
    description = clean(row.get('description'))[:3000]
    fingerprint = hashlib.sha256(f'{title}|{company}|{loc}|{description}'.lower().encode()).hexdigest()[:24]
    return {'id':str(row.get('id') or fingerprint), 'fingerprint':fingerprint,
            'title':title,'company':company,'location':loc,'description':description,
            'created':str(row.get('created') or ''),'url':str(row.get('redirect_url') or ''),
            'salary_min':row.get('salary_min'),'salary_max':row.get('salary_max'),
            'salary_is_predicted':row.get('salary_is_predicted'),
            'salary_period':row.get('salary_period') or row.get('salary_unit'),
            'currency':CURRENCIES[country]}

def merge_unique(old, new):
    result, ids, fingerprints = [], set(), set()
    for job in [*old,*new]:
        if job['id'] in ids or job['fingerprint'] in fingerprints:
            continue
        result.append(job); ids.add(job['id']); fingerprints.add(job['fingerprint'])
    return result

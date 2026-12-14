"""Environment configuration; never log credentials."""
import os
from dotenv import load_dotenv
from pathlib import Path
from langchain_groq import ChatGroq

load_dotenv(Path(__file__).resolve().parents[1] / '.env')
CURRENCIES = {'in':'INR','us':'USD','gb':'GBP','ca':'CAD','au':'AUD','nz':'NZD',
              'de':'EUR','fr':'EUR','nl':'EUR','at':'EUR','it':'EUR','es':'EUR',
              'be':'EUR','pl':'PLN','br':'BRL','mx':'MXN','sg':'SGD','za':'ZAR','ch':'CHF'}

def target_postings():
    try:
        return min(300, max(10, int(os.getenv('TARGET_POSTINGS', '60'))))
    except ValueError:
        return 60

def make_model(model_name=None):
    name=model_name or os.getenv('GROQ_MODEL','openai/gpt-oss-20b')
    # Keep one retry policy in scout/llm.py, not another inside the SDK.
    kwargs={'model':name,'temperature':0,'max_retries':0,'timeout':20}
    if name in ('openai/gpt-oss-20b','openai/gpt-oss-120b'):
        kwargs['reasoning_effort']='low'
    return ChatGroq(**kwargs)

def missing_keys():
    return [k for k in ('GROQ_API_KEY','ADZUNA_APP_ID','ADZUNA_APP_KEY') if not os.getenv(k)]

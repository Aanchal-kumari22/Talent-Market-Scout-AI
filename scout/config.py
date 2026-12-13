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

def make_model():
    return ChatGroq(model=os.getenv('GROQ_MODEL', 'openai/gpt-oss-20b'),
                    temperature=0, max_retries=2, timeout=45)

def missing_keys():
    return [k for k in ('GROQ_API_KEY','ADZUNA_APP_ID','ADZUNA_APP_KEY') if not os.getenv(k)]

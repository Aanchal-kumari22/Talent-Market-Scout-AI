"""Opt-in persistent preferences using the real LangGraph SQLite Store.

Only a local single-user profile is supported. Never save API keys, job text,
requests, or personal information here. Hosted deployments disable this feature
unless explicitly configured as private single-user workspaces.
"""
import os
from pathlib import Path

NAMESPACE = ('local-user', 'preferences')
KEY = 'research'


def enabled():
    return os.getenv('ENABLE_LOCAL_MEMORY', 'true').lower() == 'true'


def _path():
    path = Path(os.getenv('SCOUT_MEMORY_PATH', '.scout_data/preferences.sqlite'))
    path.parent.mkdir(parents=True, exist_ok=True)
    return str(path)


def clean_preferences(values):
    """Constrain preferences to harmless, predictable values."""
    currency = str(values.get('currency', '')).upper()
    if currency not in ('', 'INR', 'USD', 'GBP', 'EUR', 'CAD', 'AUD', 'NZD', 'SGD', 'CHF', 'PLN', 'BRL', 'MXN', 'ZAR'):
        currency = ''
    try: target=int(values.get('target',60))
    except (TypeError,ValueError): target=60
    return {'currency': currency, 'target': max(10, min(300, target)),
            'review_plan': bool(values.get('review_plan', False))}


def load_preferences():
    if not enabled():
        return {}
    from langgraph.store.sqlite import SqliteStore
    # The context manager closes SQLite connections after every operation.
    with SqliteStore.from_conn_string(_path()) as store:
        store.setup()
        item = store.get(NAMESPACE, KEY)
        return clean_preferences(item.value) if item else {}


def save_preferences(values):
    if not enabled():
        raise RuntimeError('Local memory is disabled.')
    from langgraph.store.sqlite import SqliteStore
    with SqliteStore.from_conn_string(_path()) as store:
        store.setup()
        store.put(NAMESPACE, KEY, clean_preferences(values))


def forget_preferences():
    if not enabled():
        return
    from langgraph.store.sqlite import SqliteStore
    with SqliteStore.from_conn_string(_path()) as store:
        store.setup()
        store.delete(NAMESPACE, KEY)

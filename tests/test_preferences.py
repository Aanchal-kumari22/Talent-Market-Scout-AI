"""Preference tests use a temporary SQLite database, not real user data."""
from scout.preferences import clean_preferences, load_preferences, save_preferences, forget_preferences


def test_clean_preference_values():
    assert clean_preferences({'currency':'inr','target':400,'review_plan':True}) == {'currency':'INR','target':300,'review_plan':True}
    assert clean_preferences({'currency':'not a currency','target':'bad'})['target']==60


def test_store_roundtrip(monkeypatch,tmp_path):
    monkeypatch.setenv('ENABLE_LOCAL_MEMORY','true')
    monkeypatch.setenv('SCOUT_MEMORY_PATH',str(tmp_path/'prefs.sqlite'))
    assert load_preferences()=={}
    save_preferences({'currency':'INR','target':30,'review_plan':True})
    # Each call opens a fresh Store, proving persistence beyond one instance.
    assert load_preferences()=={'currency':'INR','target':30,'review_plan':True}
    forget_preferences()
    assert load_preferences()=={}


def test_disabled_memory(monkeypatch):
    monkeypatch.setenv('ENABLE_LOCAL_MEMORY','false')
    assert load_preferences()=={}

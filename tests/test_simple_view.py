"""Synthetic data for presentation tests only; not real market evidence."""
from scout.presentation import overview, money


def fixture(count=3, usable=1, band=None, dated=3):
    return {'demand':{'observed_postings':count,'named_employers':count,'last_7_days':min(2,dated),'dated_postings':dated},
            'compensation':{'currency':'INR','usable_count':usable,'disclosed_count':usable},
            'run_notes':{'target':60},'recommendations':{'salary_band':band},'hiring_outlook':'Competitive'}


def test_small_sample_no_salary_band():
    v=overview(fixture())
    assert v['count']==3 and v['salary']=='Not enough data'
    assert v['outlook']=='Not enough evidence to determine'
    assert '3 of the 60' in v['warning']
    assert '1 of 3' in v['facts'][-1]


def test_larger_sample_and_salary():
    v=overview(fixture(60,15,[500000,800000],60))
    assert v['salary']=='₹5.00 lakh – ₹8.00 lakh'
    assert v['outlook']=='Competitive (estimate)' and not v['short_sample']


def test_empty_sample_and_missing_dates():
    v=overview(fixture(0,0,None,0))
    assert v['recent'] is None and v['reliability']=='No matching data'
    assert v['salary']=='Not enough data'


def test_money_formats():
    assert money(None,'INR')=='Not available'
    assert money(50000,'USD')=='USD 50,000'
    assert money(95000,'INR')=='₹95,000'

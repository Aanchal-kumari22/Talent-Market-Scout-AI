from scout.fast_analysis import grounded_skills, resolve_rows, compact_postings
from scout.models import CompactJobAssessment


def job(i, description='Power BI, SQL and Python; Postgres and PostgreSQL'):
    return {'id':str(i),'title':'Data Analyst','location':'Bangalore','description':description}


def test_grounded_catalog_and_aliases():
    skills=grounded_skills(job(1), ['AWS','PostgreSQL','SQL'])
    assert set(skills)=={'power bi','sql','python','postgresql'}


def test_no_substring_or_unsupported_skills():
    assert grounded_skills(job(1,'JavaScript and MySQL'), ['Java','SQL','Docker'])==['javascript','mysql']


def test_all_rows_sent_and_missing_not_invented():
    jobs=[job(i) for i in range(200)]
    assert [j['i'] for j in compact_postings(jobs)]==list(range(200))
    rows=[CompactJobAssessment(i=0,relevant=True,skills=[]),CompactJobAssessment(i=1,relevant=False)]
    relevant,failed=resolve_rows(jobs,rows)
    assert len(relevant)==1 and len(failed)==198 and '1' not in failed


def test_duplicate_or_invalid_indices_not_accepted():
    rows=[CompactJobAssessment(i=0,relevant=True),CompactJobAssessment(i=0,relevant=False),CompactJobAssessment(i=5,relevant=True)]
    relevant,failed=resolve_rows([job(0)],rows)
    assert not relevant and failed==['0']

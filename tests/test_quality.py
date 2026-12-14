from scout.quality import coverage, search_decision, apply_quality_cap
from scout.fast_analysis import request_groups, resolve_rows
from scout.models import CompactJobAssessment, WireAssessment


def sample(n):
    return [{'id':str(i),'title':'Data Analyst','location':'Bangalore','description':'SQL and Python. '*40} for i in range(n)]


def test_149_fallback_matches_do_not_satisfy_target():
    jobs=sample(149)
    local=[{**j,'assessment_method':'exact_scope_fallback'} for j in jobs]
    q=coverage(jobs,local,[],[j['id'] for j in jobs])
    assert q['llm_matching_count']==q['llm_assessed_count']==0
    assert q['locally_recovered_count']==q['llm_unavailable_count']==149
    assert search_decision(q,100,0)=='broaden'
    assert search_decision(q,100,1)=='broaden'
    assert search_decision(q,100,2)=='retry_limit'
    assert search_decision(q,100,0,provider_blocked=True)=='model_provider_blocked'
    findings=[{'confidence':'High'},{'confidence':'Medium'}]
    apply_quality_cap(findings,q)
    assert all(i['confidence']=='Low' for i in findings)


def test_mixed_coverage_and_success_stop():
    jobs=sample(5)
    matches=[{**jobs[0],'assessment_method':'llm'},{**jobs[1],'assessment_method':'exact_scope_fallback'}]
    q=coverage(jobs,matches,['3'],['0','1','2','3'])
    assert q['llm_matching_count']==1 and q['llm_rejected_count']==1
    assert q['llm_assessed_count']==2 and q['unassessed_count']==2
    assert q['collected_count']==5 and q['llm_unavailable_count']==3
    assert search_decision(q,1,0)=='target_met'
    assert search_decision(q,2,0,jobs_blocked=True)=='jobs_provider_blocked'


def test_token_groups_keep_every_full_snippet():
    jobs=sample(149)
    groups=list(request_groups(jobs,5500))
    assert len(groups)>1
    assert [job for group in groups for job in group]==jobs
    assert list(request_groups(jobs[:2]))==[jobs[:2]]


def test_wire_schema_is_strict_and_has_required_fields():
    schema=WireAssessment.model_json_schema()
    assert schema['additionalProperties'] is False and schema['required']==['jobs']
    row=schema['$defs']['WireJobAssessment']
    assert row['additionalProperties'] is False
    assert set(row['required'])=={'i','relevant','skills'}


def test_successful_model_rows_are_tagged_and_rejections_are_not_recovered():
    jobs=sample(2)
    relevant,failed=resolve_rows(jobs,[CompactJobAssessment(i=0,relevant=True,skills=['SQL']),CompactJobAssessment(i=1,relevant=False)])
    assert len(relevant)==1 and relevant[0]['assessment_method']=='llm'
    assert not failed

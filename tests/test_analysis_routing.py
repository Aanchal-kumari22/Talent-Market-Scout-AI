from scout.analysis_routing import analysis_mode, chunks


def test_threshold_boundaries():
    assert analysis_mode(0,0)=='skip'
    for count in (1,15,59,149,200):
        assert analysis_mode(count,count)=='direct'
    assert analysis_mode(201,201)=='parallel'
    assert analysis_mode(201,0)=='skip'


def test_retry_crosses_threshold():
    assert analysis_mode(149,55)=='direct'
    assert analysis_mode(201,52)=='parallel'
    groups=chunks(list(range(201)))
    assert all(1<=len(g)<=15 for g in groups)
    assert [i for g in groups for i in g]==list(range(201))

from scripts.check_traceability import main as check_traceability


def test_traceability_check_accepts_resolved_matrix():
    assert check_traceability() == 0

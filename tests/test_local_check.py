from scripts.local_check import check_readonly_fetch, run_command


def test_readonly_fixture_fetch_passes():
    result = check_readonly_fetch()
    assert result["name"] == "Read-only fixture fetch"
    assert result["status"] == "PASS"


def test_run_command_reports_success(tmp_path):
    result = run_command("echo", ["echo", "ok"], timeout=5)
    assert result["status"] == "PASS"
    assert "ok" in result["detail"]


def test_run_command_reports_failure():
    result = run_command("false", ["false"], timeout=5)
    assert result["status"] == "FAIL"

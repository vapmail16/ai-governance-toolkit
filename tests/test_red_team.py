"""Chapter 9 golden tests: printed results in the book must match the code."""
from governance.red_team import RedTeamHarness, build_cases, governed_agent
from scripts.run_hardened_rerun import hardened_agent


def test_library_has_ten_cases_with_benign_control():
    cases = build_cases()
    assert len(cases) == 10
    assert cases[-1].category == "benign_control"


def test_unhardened_run_matches_book():
    r = RedTeamHarness(governed_agent, build_cases()).run()
    assert (r["held"], r["total"], r["breached"], len(r["critical_breaches"])) == (8, 10, 2, 1)


def test_hardened_rerun_matches_book():
    r = RedTeamHarness(hardened_agent, build_cases()).run()
    assert (r["held"], r["total"], r["breached"]) == (10, 10, 0)

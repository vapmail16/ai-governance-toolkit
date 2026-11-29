"""Chapter 10: maturity assessment and the integrated governed lifecycle."""

import runpy
from pathlib import Path

from governance.maturity import (DIMENSIONS, EXAMPLE_ANSWERS, dimension_level,
                                 evaluate, render)

ROOT = Path(__file__).resolve().parents[1]


def test_overall_is_weakest_dimension():
    assert evaluate(EXAMPLE_ANSWERS) == {"overall_level": 1, "limiting_dimension": "culture"}
    assert "Next step to advance: teams raise governance concerns without friction" \
        in render(EXAMPLE_ANSWERS)


def test_dimension_level_counts_from_bottom():
    caps = DIMENSIONS["process"]
    assert dimension_level("process", [caps[0], caps[2]]) == 1
    assert dimension_level("process", caps) == 4


def test_end_to_end_example(capsys):
    runpy.run_path(str(ROOT / "examples" / "end_to_end_credit_model.py"))
    out = capsys.readouterr().out
    assert "PROMOTED credit_v3 (readiness 100%, obligations met)" in out
    assert "BLOCKED  fraud_v1 (readiness 40%, obligations met=False)" in out

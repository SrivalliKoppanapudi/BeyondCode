import pytest

from scripts.check_coverage import passes_coverage


@pytest.mark.parametrize(
    ("lines", "branches", "passes"),
    [(80, 80, True), (79, 100, False), (100, 79, False)],
)
def test_r15_enforces_both_coverage_thresholds(lines: int, branches: int, passes: bool) -> None:
    assert (
        passes_coverage(
            {
                "num_statements": 100,
                "covered_lines": lines,
                "num_branches": 100,
                "covered_branches": branches,
            }
        )
        == passes
    )


def test_r15_empty_application_report_cannot_pass() -> None:
    with pytest.raises(ValueError, match="no application statements"):
        passes_coverage({"num_statements": 0, "num_branches": 0})

import pytest

from solana_bench.report import interval, load, outcomes, report, split_detect, t_critical


def by_case(*groups):
    return {f"c{i}": [bool(x) for x in g] for i, g in enumerate(groups)}


@pytest.mark.parametrize("df, want", [(5, 2.571), (12, 2.179), (13, 2.160), (19, 2.093), (1000, 1.962)])
def test_t_critical_matches_published_values(df, want):
    assert t_critical(df) == pytest.approx(want, abs=0.002)


def test_interval_counts_cases_not_samples():
    one = by_case(*[[1]] * 7, *[[0]] * 7)
    three = by_case(*[[1, 1, 1]] * 7, *[[0, 0, 0]] * 7)
    assert interval(one) == interval(three)  # repeating a sample adds no information
    # n = 14, p = 0.5, t(13) = 2.160: centre 0.5, half = t / (1 + t²/14) * sqrt(.25/14 + t²/784)
    assert interval(three) == pytest.approx((0.25, 0.75), abs=0.001)


def test_interval_rises_with_the_rate():
    bounds = [interval(by_case(*[[1, 0, 0]] * k, *[[0, 0, 0]] * (13 - k))) for k in range(14)]
    assert bounds == sorted(bounds) and [b[1] for b in bounds] == sorted(b[1] for b in bounds)


def test_interval_at_zero_and_one_counts_each_case_once():
    lo, hi = interval(by_case(*[[0, 0, 0]] * 13))
    t2 = t_critical(12) ** 2
    assert lo == 0 and hi == pytest.approx(t2 / (13 + t2))
    assert interval(by_case(*[[1, 1, 1]] * 13)) == pytest.approx((1 - hi, 1.0))


def run_file(task="detect", model="lmstudio:m/x", agentic=False):
    grades = {
        "SOL-0001": [{"correct": True}, {"correct": False}, {"correct": False}],
        "SOL-0002": [{"correct": False}] * 3,
        "SOL-0003": [
            {"correct": False, "false_positive": True},
            {"correct": True, "false_positive": False},
            {"correct": False, "reason": "empty"},
        ],
        "SOL-9999": [{"correct": True, "false_positive": False}] * 3,
    }
    clean = {"SOL-0003", "SOL-9999"}
    if task != "detect":
        grades = {c: g for c, g in grades.items() if c not in clean}
    outputs = [{"case": c, "sample": i, "grade": g} for c, gs in grades.items() for i, g in enumerate(gs)]
    per_case = {c: {"source": "clean" if c in clean else "audit"} for c in grades}
    return {
        "task": task,
        "model": model,
        "agentic": agentic,
        "outputs": outputs,
        "summary": {"per_case": per_case},
    }


def test_detect_split_separates_buggy_and_clean():
    found, alarms, unusable = split_detect(run_file())
    assert found == {"SOL-0001": [True, False, False], "SOL-0002": [False] * 3}
    assert alarms == {"SOL-0003": [True, False, False], "SOL-9999": [False] * 3}
    assert unusable == 1


def test_report_has_baseline_and_no_case_ids():
    runs = {"detect": {"m/x": run_file(), "m/cut": run_file()}, "patch": {"m/x": run_file("patch")}}
    text = report(runs, {}, {"m/cut"})
    assert '| `always "no bug"` | 50% (6/12) |' in text
    assert "**17%** (1/6)" in text and "1/2" in text
    assert "SOL-" not in text
    main, _, cut = text.partition("Token-limited, not ranked:")
    assert "m/cut" not in main and "m/cut" in cut


def test_exclusion_drops_a_case():
    assert set(outcomes(run_file("exploit"), skip={"SOL-0002"})) == {"SOL-0001"}


def test_load_refuses_ungraded(tmp_path):
    (tmp_path / "a.json").write_text('{"task": "detect", "model": "a:b", "outputs": []}')
    with pytest.raises(SystemExit, match="not graded"):
        load(tmp_path)

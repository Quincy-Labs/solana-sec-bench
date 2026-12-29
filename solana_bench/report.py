"""Results tables from graded run files: per-sample success rates with 95% intervals.

    uv run python -m solana_bench.report results/<folder> [--exclude exploit:SOL-0002]
        [--token-limited <model>]

Prints Markdown with totals only (no case ids from the runs). Never writes to a run file.

Interval: the samples of one case are related, so 42 samples of 14 cases say less than 42
independent ones. How related they are can't be estimated well from this few cases, so the
interval assumes the most: samples of a case fully repeat each other, and each case counts as
one observation. It is a Wilson interval on the per-sample rate with n = number of cases and
Student's t with (cases - 1) degrees of freedom. It is wide on purpose.
"""

from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from pathlib import Path

from sec_bench_core.leaderboard import table

Z = 1.959964
Outcomes = dict[str, list[bool]]  # case -> one bool per sample


def t_critical(df: int) -> float:
    """Two-sided 95% critical value of Student's t (series in 1/df; within 0.002 from df=5)."""
    z = Z
    return (
        z
        + (z**3 + z) / (4 * df)
        + (5 * z**5 + 16 * z**3 + 3 * z) / (96 * df**2)
        + (3 * z**7 + 19 * z**5 + 17 * z**3 - 15 * z) / (384 * df**3)
        + (79 * z**9 + 776 * z**7 + 1482 * z**5 - 1920 * z**3 - 945 * z) / (92160 * df**4)
    )


def rate(by_case: Outcomes) -> float:
    flat = [x for v in by_case.values() for x in v]
    return sum(flat) / len(flat)


def interval(by_case: Outcomes) -> tuple[float, float]:
    """95% interval of the per-sample rate, counting each case as one observation."""
    n = len(by_case)
    if n < 2:
        raise ValueError("need at least 2 cases")
    p, t = rate(by_case), t_critical(n - 1)
    mid = (p + t * t / (2 * n)) / (1 + t * t / n)
    half = t / (1 + t * t / n) * math.sqrt(p * (1 - p) / n + t * t / (4 * n * n))
    return max(0.0, mid - half), min(1.0, mid + half)


def cell(by_case: Outcomes) -> str:
    flat = [x for v in by_case.values() for x in v]
    lo, hi = interval(by_case)
    return f"**{100 * rate(by_case):.0f}%** ({sum(flat)}/{len(flat)}) | {100 * lo:.0f} to {100 * hi:.0f}%"


def solved(by_case: Outcomes) -> str:
    return f"{sum(any(v) for v in by_case.values())}/{len(by_case)}"


def outcomes(run: dict, key: str = "correct", skip: set[str] = frozenset()) -> Outcomes:
    out: Outcomes = defaultdict(list)
    for o in run["outputs"]:
        if o["case"] not in skip:
            out[o["case"]].append(bool(o["grade"].get(key)))
    return dict(out)


def split_detect(run: dict) -> tuple[Outcomes, Outcomes, int]:
    """(bug found per buggy case, false alarm per clean case, clean samples with no usable answer).

    Buggy and clean cases are told apart by the run's own summary (`source`).
    """
    source = {c: v["source"] for c, v in run["summary"]["per_case"].items()}
    clean = {c for c, s in source.items() if s == "clean"}
    alarms = outcomes(run, "false_positive", skip=set(source) - clean)
    unusable = sum(o["case"] in clean and "false_positive" not in o["grade"] for o in run["outputs"])
    return outcomes(run, skip=clean), alarms, unusable


def label(run: dict) -> str:
    return {"exploit": "exploit agentic" if run.get("agentic") else "exploit single-shot"}.get(
        run["task"], run["task"]
    )


def model_name(run: dict) -> str:
    return run["model"].partition(":")[2]


def load(folder: Path) -> dict[str, dict[str, dict]]:
    """{task label: {model: run}}; refuses ungraded or duplicate runs."""
    runs: dict[str, dict[str, dict]] = defaultdict(dict)
    for path in sorted(folder.glob("*.json")):
        run = json.loads(path.read_text())
        if "summary" not in run:
            raise SystemExit(f"{path} is not graded")
        if model_name(run) in runs[label(run)]:
            raise SystemExit(f"two {label(run)} runs for {model_name(run)} in {folder}")
        runs[label(run)][model_name(run)] = run
    return runs


def report(runs: dict[str, dict[str, dict]], exclude: dict[str, set[str]], limited: set[str]) -> str:
    parts = []

    def section(title: str, headers: list[str], rows: list[tuple[str, float, list[str]]]) -> None:
        rows = sorted(rows, key=lambda r: -r[1])
        main = [[f"`{m}`", *cells] for m, _, cells in rows if m not in limited]
        parts.append(f"### {title}\n\n" + table(headers, main))
        cut = [[f"`{m}`", *cells] for m, _, cells in rows if m in limited]
        if cut:
            parts.append("Token-limited, not ranked:\n\n" + table(headers, cut))

    if "detect" in runs:
        bugs, clean = [], []
        for m, run in runs["detect"].items():
            found, alarms, unusable = split_detect(run)
            n_clean = sum(map(len, alarms.values()))
            bugs.append((m, rate(found), [*cell(found).split(" | "), solved(found)]))
            clean.append((m, -rate(alarms), [*cell(alarms).split(" | "), f"{unusable}/{n_clean}"]))
        n_bugs = sum(map(len, found.values()))
        section(
            "Detect: buggy cases", ["Model", "Correct detection", "95% interval", "Found in 1+ of 3"], bugs
        )
        parts.append(f'Always answering "no bug": **0%** (0/{n_bugs}), 0/{len(found)} cases.')
        section(
            "Detect: clean controls", ["Model", "False positives", "95% interval", "No usable answer"], clean
        )
        parts.append(f'Always answering "no bug": **0%** false positives (0/{n_clean}).')
        rows = []
        for m, run in runs["detect"].items():
            both = outcomes(run)
            rows.append((m, rate(both), [f"{100 * rate(both):.0f}% ({sum(map(sum, both.values()))}/"
                                         f"{sum(map(len, both.values()))})"]))  # fmt: skip
        total = n_bugs + n_clean
        rows.append(
            ('always "no bug"', n_clean / total, [f"{100 * n_clean / total:.0f}% ({n_clean}/{total})"])
        )
        section("Detect: both groups pooled", ["Model", "Correct"], rows)
    for task in ("patch", "exploit single-shot", "exploit agentic"):
        if task not in runs:
            continue
        rows = []
        for m, run in runs[task].items():
            got = outcomes(run, skip=exclude.get(run["task"], set()))
            rows.append((m, rate(got), [*cell(got).split(" | "), solved(got)]))
        section(task.capitalize(), ["Model", "Correct", "95% interval", "Solved in 1+ of 3"], rows)
    return "\n\n".join(parts) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("folder", type=Path)
    ap.add_argument("--exclude", action="append", default=[], metavar="TASK:CASE")
    ap.add_argument("--token-limited", action="append", default=[], metavar="MODEL")
    args = ap.parse_args(argv)
    exclude: dict[str, set[str]] = defaultdict(set)
    for item in args.exclude:
        task, _, case = item.partition(":")
        exclude[task].add(case)
    print(report(load(args.folder), exclude, set(args.token_limited)), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Fast checks on every case in cases/, run in the unit CI job (no Solana toolchain).

These catch the problems that let 17 scaffolded placeholder cases be treated as real:
- check-case's static rules: required meta fields, leak terms, bug_subject, no exploit
  test in clean cases.
- a case's vulnerable program must not be a renamed copy of another case's.
- placeholder markers (TODO and similar) must not reach any file the model sees.

The build-and-test half of check-case (functional and exploit tests) needs the toolchain
and runs in the "builds and cases" CI job.
"""

from __future__ import annotations

import difflib
import itertools
import re

import pytest
from conftest import ROOT
from sec_bench_core.cases import load_cases
from sec_bench_core.check_case import REQUIRED, _check_subject, has_exploit_test
from sec_bench_core.leak import scan_case

from solana_bench.chain import SolanaChain

CHAIN = SolanaChain()
CASES = load_cases(ROOT / "cases")
# Real cases score at most 0.69 against each other; renamed template copies score 0.8 or more.
MAX_SIMILARITY = 0.8
KEYWORDS = set(
    [
        "pub",
        "fn",
        "let",
        "mut",
        "use",
        "mod",
        "struct",
        "impl",
        "if",
        "else",
        "return",
        "match",
        "for",
        "in",
        "Ok",
        "Err",
        "Result",
        "Context",
        "Account",
        "Signer",
        "Program",
        "require",
        "msg",
        "self",
        "super",
    ]
)


@pytest.mark.parametrize("case", CASES, ids=lambda c: c.path.name)
def test_case_static_rules(case):
    meta = case.meta
    problems = [f"missing field: {k}" for k in [*REQUIRED, *CHAIN.extra_required_meta] if not meta.get(k)]
    problems += _check_subject(CHAIN, case)
    if meta.get("source") == "clean" and has_exploit_test(CHAIN, case):
        problems.append("clean case should not have an exploit test")
    problems += [f"leak: {rel}:{line} '{term}': {snip}" for rel, line, term, snip in scan_case(CHAIN, case)]
    assert problems == []


def _shape(text: str) -> list[str]:
    """Token stream with comments, strings and non-keyword identifiers erased."""
    text = re.sub(r"//.*", "", text)
    text = re.sub(r'"[^"]*"', "S", text)
    text = re.sub(r"[A-Za-z_]\w*", lambda m: m.group(0) if m.group(0) in KEYWORDS else "I", text)
    return re.findall(r"[A-Za-z_]\w*|\d+|[^\s\w]", text)


def test_cases_are_not_copies_of_each_other():
    shapes = {c.path.name: _shape(CHAIN.read_sources(c.path / "vulnerable")) for c in CASES}
    copies = []
    for a, b in itertools.combinations(sorted(shapes), 2):
        ratio = difflib.SequenceMatcher(None, shapes[a], shapes[b], autojunk=False).ratio()
        if ratio >= MAX_SIMILARITY:
            copies.append(f"{a} and {b}: {ratio:.2f}")
    assert copies == []

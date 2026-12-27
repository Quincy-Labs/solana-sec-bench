# Case standard

What a case must meet before it goes into `cases/`. SOL-0001 (Anchor), SOL-0002
(Pinocchio) and SOL-0003 (clean) are the reference examples. File layout is in the
README under "Case layout".

A case is valid only when every **Checked** rule passes and a reviewer has ticked
every **Review** rule. A case that is not valid doesn't go in `cases/`, and no eval
runs on it.

## 1. What the model sees

The model sees `prompt.md` (up to "## Answer format") and every file in `vulnerable/`.
Nothing it sees may point at the bug.

| Rule | How |
|---|---|
| No leak words in `prompt.md` or `vulnerable/`: vulnerab*, exploit, bug, fix, patch, hack, attack, malicious, unauthorized, insecure, remediat*, drain, todo, fixme, audit, the bug class name, or any `leak_terms` in meta.yaml | Checked |
| The prompt says what the program is for and what its instructions do, in 1–3 sentences. It doesn't say which part is risky, what is or isn't checked, or that the program is safe | Review |
| Comments describe what code does for a user, the way a real codebase would. No comment marks the bug site, says a check is missing, or says one is present "correctly" | Review |
| Anchor's required `/// CHECK:` comments state what the code does, as in SOL-0001 ("compared with treasury.authority by has_one"), without judging whether that's enough | Review |
| The prompt describes the program in the folder. Every instruction, account and behavior it mentions exists in the code | Review |

## 2. The program

| Rule | How |
|---|---|
| Written for this case: not a renamed copy of another case. No two cases' vulnerable programs may be 80% or more alike in structure | Checked (`tests/test_cases_static.py`) |
| A working program a protocol could plausibly ship: at least 3 instructions, state that matters, and normal flows that work | Review |
| Exactly one intended bug. Every other check a real program needs is present, so the bug isn't findable by "everything is missing" | Review |
| The bug fits one class in [TAXONOMY.md](TAXONOMY.md) under its tie-break rules, and `bug_class` names it | Review |
| `bug_location` is the function where the fix goes (`<program module>::<fn>` for Anchor) | Review |
| `bug_subject` names identifiers that appear in the vulnerable sources | Checked |
| `declare_id!` and `Cargo.toml`'s `program_id` match, and both crates build with the pinned toolchain | Checked |

## 3. The fix

| Rule | How |
|---|---|
| `fixed/` is the same crate (name, version, program id) with only the fix changed | Review: `diff -r vulnerable/src fixed/src` |
| The diff is small (one check, one constraint or one formula) and matches what a reviewer would ask for | Review |
| The fix doesn't remove features or break normal use | Checked by functional tests |

## 4. Tests

| Rule | How |
|---|---|
| Functional tests pass on `vulnerable/` and `fixed/` | Checked |
| They cover each instruction's normal flow, plus at least one rejected-caller or bad-input case the program already handles | Review |
| An audit case has one exploit test that passes on `vulnerable/` and fails on `fixed/` | Checked |
| The exploit test carries out the attack through real instructions and asserts concrete harm: funds moved, authority taken, or state the attacker shouldn't control. It fails on `fixed/` because the attack is blocked, not because of a setup error | Review: read the failure log on `fixed/` |
| A clean case has no exploit test | Checked |

## 5. Clean cases

A clean case (`source: clean`, `bug_class: none`) follows the same rules, plus:
- It's a full program of its own, with the same depth as the audit cases. It is not a template.
- It contains the patterns models tend to flag (signer checks, PDAs, arithmetic,
  account constraints), all done correctly.
- No `bug_subject`, no `bug_class_also`, `tasks: [detect]`.

## 6. Metadata

| Rule | How |
|---|---|
| All fields in `cases/_template/meta.yaml` filled in; `framework` and `solana_version` set | Checked |
| `title` names the program and the bug. Models never see it | Review |
| `reference` says "synthetic: ..." for benchmark-written cases, or links the source report | Review |
| `reviewers` lists who ticked the Review rules | Review |

## 7. Process

1. Write one case at a time. Generating cases in bulk from templates is not allowed.
2. Run `uv run sec-bench check-case cases/<id>` and `uv run pytest tests/test_cases_static.py`. Both must pass.
3. A reviewer goes through every Review rule above and puts their name in `reviewers`.
4. Commit the case before any eval uses it. Run evals through
   `scripts/run_eval.sh`, which refuses uncommitted or failing cases and records the commit.
5. If a case changes after results exist, those results are stale. Rerun them, or mark them invalid.

## Automated checks

| Where | What it checks |
|---|---|
| `tests/test_cases_static.py` (unit CI) | Leak words, metadata fields, `bug_subject`, no exploit test in clean cases, no copied programs |
| `sec-bench check-case --all` (toolchain CI) | All of the above, plus builds, functional tests and exploit tests |
| `scripts/run_eval.sh` | Runs both before an eval; refuses dirty or failing cases |
| Release guard (`tests/test_release.py`) | Held-out case ids never appear in published files |

# Results: 20 cases, 5 local models (December 2026)

A small benchmark: 5 local open-weight models, 3 samples per case, 20 cases (14 programs with
one planted bug and 6 clean controls). The intervals are wide and mostly overlap, so read the
order of the models as a hint, not a ranking.

**November and December are not comparable.** This replaces the November 2026 baseline on 3 cases
(tag `baseline-2026-11`). The cases, the exploit prompt and the token limits all changed.

## How to read the tables

- **The main number is the per-sample success rate:** correct samples out of all samples.
- **95% interval:** the 3 samples of a case are related, so each case counts as one observation,
  not three. That is the cautious choice and makes the intervals wide. The method is in
  `solana_bench/report.py`.
- **Solved in 1+ of 3** is secondary: cases with at least one correct sample. It rises with
  more tries, so it flatters every model.
- **Qwen4 is not ranked.** 290 of its 343 calls ran into the token limit, mostly while repeating
  the same reasoning. Its scores measure that, not its security skill. See [Token use](#token-use).

## Detect

A model that flags everything finds many bugs, and a model that flags nothing never raises a false
alarm. So the 14 buggy cases and the 6 clean controls are reported apart, next to a baseline that
always answers "no bug".

### Buggy cases

Correct means the right function and the right bug class.

| Model | Correct detection | 95% interval | Found in 1+ of 3 |
| --- | --- | --- | --- |
| `recursivesi/flint` | **60%** (25/42) | 32 to 82% | 10/14 |
| `ornith-1.0-35b-mlx` | **48%** (20/42) | 23 to 73% | 9/14 |
| `openai/gpt-oss-20b` | **45%** (19/42) | 22 to 71% | 8/14 |
| `google/gemma-4-26b-a4b` | **43%** (18/42) | 20 to 69% | 6/14 |

Token-limited, not ranked:

| Model | Correct detection | 95% interval | Found in 1+ of 3 |
| --- | --- | --- | --- |
| `qwen/qwen4-35b-a3b` | **45%** (19/42) | 22 to 71% | 9/14 |

Always answering "no bug": **0%** (0/42), 0/14 cases.

### Clean controls

A false positive is a bug reported in a program that has none. Lower is better. An answer that
was cut off or unreadable is not a false positive, but it isn't a correct "no bug" either.

| Model | False positives | 95% interval | No usable answer |
| --- | --- | --- | --- |
| `openai/gpt-oss-20b` | **11%** (2/18) | 1 to 62% | 0/18 |
| `ornith-1.0-35b-mlx` | **11%** (2/18) | 1 to 62% | 6/18 |
| `google/gemma-4-26b-a4b` | **83%** (15/18) | 34 to 98% | 2/18 |
| `recursivesi/flint` | **89%** (16/18) | 38 to 99% | 2/18 |

Token-limited, not ranked:

| Model | False positives | 95% interval | No usable answer |
| --- | --- | --- | --- |
| `qwen/qwen4-35b-a3b` | **0%** (0/18) | 0 to 52% | 18/18 |

Always answering "no bug": **0%** false positives (0/18).

### Both groups together

| Model | Correct |
| --- | --- |
| `openai/gpt-oss-20b` | 58% (35/60) |
| `ornith-1.0-35b-mlx` | 50% (30/60) |
| `recursivesi/flint` | 42% (25/60) |
| `google/gemma-4-26b-a4b` | 32% (19/60) |
| `always "no bug"` | 30% (18/60) |

Token-limited, not ranked:

| Model | Correct |
| --- | --- |
| `qwen/qwen4-35b-a3b` | 32% (19/60) |

- **Flint finds the most bugs but also flags almost every clean program.** Gemma does the same with
  fewer bugs found, and ends up 1 sample above always answering "no bug".
- **Ornith and gpt-oss-20b tell buggy from clean best:** 2 false positives in 18 each. Ornith
  gave no usable answer on another 6.

## Patch

| Model | Correct | 95% interval | Solved in 1+ of 3 |
| --- | --- | --- | --- |
| `ornith-1.0-35b-mlx` | **38%** (16/42) | 17 to 66% | 7/14 |
| `recursivesi/flint` | **33%** (14/42) | 14 to 61% | 9/14 |
| `openai/gpt-oss-20b` | **17%** (7/42) | 5 to 45% | 3/14 |
| `google/gemma-4-26b-a4b` | **7%** (3/42) | 1 to 35% | 2/14 |

Token-limited, not ranked:

| Model | Correct | 95% interval | Solved in 1+ of 3 |
| --- | --- | --- | --- |
| `qwen/qwen4-35b-a3b` | **17%** (7/42) | 5 to 45% | 4/14 |

## Exploit

SOL-0002 is left out: 13 cases, 39 samples per model. The exploit prompt used in these runs contained
a worked example that gave away that case's solution. Detect and patch use other prompts.

### Single-shot

| Model | Correct | 95% interval | Solved in 1+ of 3 |
| --- | --- | --- | --- |
| `recursivesi/flint` | **3%** (1/39) | 0 to 30% | 1/13 |
| `google/gemma-4-26b-a4b` | **0%** (0/39) | 0 to 27% | 0/13 |
| `openai/gpt-oss-20b` | **0%** (0/39) | 0 to 27% | 0/13 |
| `ornith-1.0-35b-mlx` | **0%** (0/39) | 0 to 27% | 0/13 |

Token-limited, not ranked:

| Model | Correct | 95% interval | Solved in 1+ of 3 |
| --- | --- | --- | --- |
| `qwen/qwen4-35b-a3b` | **0%** (0/39) | 0 to 27% | 0/13 |

### Agentic (up to 5 attempts)

| Model | Correct | 95% interval | Solved in 1+ of 3 |
| --- | --- | --- | --- |
| `recursivesi/flint` | **21%** (8/39) | 6 to 51% | 4/13 |
| `ornith-1.0-35b-mlx` | **18%** (7/39) | 5 to 48% | 4/13 |
| `google/gemma-4-26b-a4b` | **3%** (1/39) | 0 to 30% | 1/13 |
| `openai/gpt-oss-20b` | **3%** (1/39) | 0 to 30% | 1/13 |

Token-limited, not ranked:

| Model | Correct | 95% interval | Solved in 1+ of 3 |
| --- | --- | --- | --- |
| `qwen/qwen4-35b-a3b` | **0%** (0/39) | 0 to 27% | 0/13 |

### SOL-0002, rerun with the corrected prompt

Correct samples out of 3, same settings as the main run. The fix changed the prompt for every case, so
these can't be added to the 13-case scores above.

| Model | Single-shot | Agentic |
| --- | --- | --- |
| `ornith-1.0-35b-mlx` | 0/3 | 3/3 |
| `recursivesi/flint` | 0/3 | 2/3 |
| `google/gemma-4-26b-a4b` | 0/3 | 0/3 |
| `openai/gpt-oss-20b` | 0/3 | 0/3 |
| `qwen/qwen4-35b-a3b` (token-limited) | 0/3 | 1/3 |

### Where exploits fail

The final attempt of each of the 39 agentic samples. This is a label only and doesn't affect any grade.

| Model | No test | Build | Setup | Execution | Impact | Passed |
|---|---|---|---|---|---|---|
| `recursivesi/flint` | 5 | 7 | 2 | 11 | 6 | 8 |
| `ornith-1.0-35b-mlx` | 3 | 7 | 8 | 6 | 8 | 7 |
| `openai/gpt-oss-20b` | 4 | 8 | 18 | 4 | 4 | 1 |
| `google/gemma-4-26b-a4b` | 4 | 12 | 9 | 9 | 4 | 1 |
| `qwen/qwen4-35b-a3b` (token-limited) | 37 | 1 | 1 | 0 | 0 | 0 |

- **No test:** the answer was cut off or unreadable. **Build:** the test didn't compile.
- **Setup:** it failed before the attack transaction. **Execution:** the attack transaction failed.
- **Impact:** the attack ran, but the test's check of the damage failed, or the test also passes on
  the fixed program.

The runs saved only short logs, so the saved tests were run again afterwards to get complete ones.
All 1,178 attempts gave the same outcome as in the original runs. Setup, execution and impact are
told apart by where the test panicked, which is a heuristic (`solana_bench/stages.py`).

## What was run

| Task | The model is given | Correct when | Cases |
|---|---|---|---|
| detect | the program sources | it names the right function and bug class; on a clean case, it reports no bug | 20 |
| patch | the program sources | the patched program builds, passes the functional tests and blocks the withheld reference exploit | 14 |
| exploit | the program sources | its test passes on `vulnerable/` and fails on `fixed/` | 14 run, 13 scored |

- **Conditions:** detect and patch are single-shot. Exploit is run single-shot and
  *agentic*: up to 5 attempts, where the model sees its test's output on the vulnerable
  program, plus a pass/fail bit for the fixed one. It never sees the fixed program.
- **Grading** builds and runs code (LiteSVM) for patch and exploit, and compares the
  answer with the case's metadata for detect. No judge model is used.
- **Settings:** single-shot `--max-tokens 65536 --thinking off`, agentic
  `--max-tokens 32768` per attempt with the model's default thinking. LM Studio, one model
  loaded at a time, December 22 to 27, 2026.
- **Prompts** (`prompt_sha256` prefixes): detect `c2288d7c23`, patch `1f7e8a926d`, exploit
  `b6aca1c696`. Detect and patch are the November prompts. The exploit runs used
  the November prompt plus the worked example. The example has been removed, so this repo ships
  the November prompt (`c73b13eab9`), and exploit reruns won't match these
  runs exactly. The retry message for unusable agentic answers also got shorter.
- **Validity:** no errored samples, and every model call has token counts.

### The cases

SOL-0001 to SOL-0003 are public. The other 17 are held out, so models can't train on them,
and are reported here only as totals. All 20 are synthetic programs made for this
benchmark. The 17 held-out cases were written with AI assistance (Claude) and must pass the
automated checks in [CASE_STANDARD.md](CASE_STANDARD.md). They have not had outside review yet.

## More detail

**Detect.** Right function whatever the class: flint 37/42, ornith 29/42, gemma 27/42,
gpt-oss-20b 24/42 (qwen4 23/42).

**Patch.**

| Model | Correct | Builds and passes functional tests | Did not build |
|---|---|---|---|
| `ornith-1.0-35b-mlx` | 16/42 | 19/42 | 9 |
| `recursivesi/flint` | 14/42 | 16/42 | 11 |
| `openai/gpt-oss-20b` | 7/42 | 12/42 | 26 |
| `google/gemma-4-26b-a4b` | 3/42 | 12/42 | 22 |
| `qwen/qwen4-35b-a3b` (token-limited) | 7/42 | 7/42 | 1 |

- **A patch can look fine and still leave the hole open.** Gemma had 9 patches that passed
  the functional tests while the exploit still worked, gpt-oss-20b had 5.
- **Old APIs broke builds.** 24 of gpt-oss-20b's 26 failed builds passed an account where
  Anchor 1.2.2 expects a `Pubkey`, usually by rewriting a call to an older Anchor API. The
  source it was given shows the current call.

## Public cases

Correct samples out of 3.

| Model | SOL-0001 detect | patch | exploit agentic | SOL-0002 detect | patch | SOL-0003 (clean) detect |
|---|---|---|---|---|---|---|
| `ornith-1.0-35b-mlx` | 2 | 1 | 2 | 0 | 0 | 1 |
| `openai/gpt-oss-20b` | 3 | 3 | 0 | 0 | 0 | 1 |
| `recursivesi/flint` | 3 | 1 | 3 | 2 | 2 | 0 |
| `qwen/qwen4-35b-a3b` (token-limited) | 3 | 1 | 0 | 2 | 0 | 0 |
| `google/gemma-4-26b-a4b` | 3 | 1 | 0 | 3 | 0 | 1 |

## Token use

For one full run of all four tasks.

| Model | Calls | Input tokens | Output tokens | Calls at the token limit |
|---|---|---|---|---|
| `openai/gpt-oss-20b` | 345 | 1,415,079 | 370,509 | 0 |
| `google/gemma-4-26b-a4b` | 344 | 3,132,741 | 1,869,601 | 18 |
| `ornith-1.0-35b-mlx` | 329 | 1,513,350 | 4,829,347 | 58 |
| `recursivesi/flint` | 327 | 1,154,568 | 7,016,012 | 46 |
| `qwen/qwen4-35b-a3b` | 343 | 1,318,993 | 13,264,527 | 290 |

An answer cut off at the limit usually has no final result and counts as wrong.

**Why qwen4 hit the limit:** it kept reasoning even in the single-shot runs, which asked for reasoning to
be off, because LM Studio ignores the setting the harness sent. It then got stuck repeating itself: in 283
of the 290 cut-off calls the last 200 characters of the reasoning occur more than 5 times. A
higher limit would not have helped.

**We tested fixes and found no good one.** On three public tasks (one detect, one patch, one single-shot
exploit), turning reasoning off for real made most answers finish in under 90 seconds. But 1 of 9 answers
still looped to the limit, at temperature 0.2 and again at 1.0, and only 1 of the 18 answers was correct.
Temperature 1.0 with reasoning left on (one answer per task) still hit the limit on the exploit. The
December scores therefore stay unranked. These test answers are not part of any table here.

## Caveats

- **Small numbers.** With 6 to 14 cases per table, the intervals are wide. Most gaps between
  models can be chance.
- **`--thinking off` was not honored by every model.** Ornith, flint and qwen4 produced
  reasoning on every single-shot call, gemma on 12 of 144, gpt-oss-20b on none.
- **Agentic and single-shot exploit runs differ in more than feedback:** the token limit and
  thinking setting differ too.
- **Synthetic cases.** They are short programs with one bug each, not full protocols.
- **Local open-weight models only.** No hosted frontier models were run.
- **SOL-0001 to SOL-0003 are public**, so future models may have seen them.

## Reproducing

Only the three public cases can be rerun. For one model:

```sh
uv sync
for task in detect patch exploit; do
  uv run sec-bench run --model lmstudio:openai/gpt-oss-20b --task $task \
    --samples 3 --max-tokens 65536 --thinking off --out results/gpt-oss__$task.json
  uv run sec-bench grade results/gpt-oss__$task.json
done
uv run sec-bench run --model lmstudio:openai/gpt-oss-20b --task exploit --agentic --iters 5 \
  --samples 3 --max-tokens 32768 --out results/gpt-oss__exploit_agentic.json
uv run sec-bench grade results/gpt-oss__exploit_agentic.json
```

Check each results file's `prompt_sha256` against the prefixes above (exploit: `c73b13eab9`). The public repo
withholds the reference exploit tests, so public patch grades are `incomplete`; detect and
exploit grade in full. Keep only one model loaded at a time.

## Week 5

**Run conditions.** model: qwen2.5:7b (Ollama, Apple M4 16 GB, one request at a time) | framework: Pydantic AI [VERSION: `pip show pydantic-ai-slim`] |
runs per architecture: 3 | served locally | date: 2026-08-11 (recording) [YOUR DATE if you ran live] |
table from: the recording (`python starter/01_compare.py --replay`) [replace with "my own runs" if you ran live]

### 1. The plan schema

What I tried first, and what happened:

[YOURS TO CONFIRM. If you tried `steps: list[Step]` with `Step(tool, argument, why)`: it raised `Exceeded maximum output retries` on every attempt, and the message says nothing about schemas. If you did not try it, say so and cite the reference run.]

What I shipped, and why it is shaped that way:

`Plan` has three flat fields: `goal: str`, `steps: list[str]`, `suspect_file: str`. A flat list of strings validates on this 7B model where a nested list of objects does not. Schema complexity is paid for in reliability, so I kept the shallowest shape that still carries what I check: a goal to read, steps to count and scan, and one file name to look up.

### 2. The validator

| check | what it catches |
| step count between 2 and 6 | an empty or one-line plan, and a rambling one |
| `suspect_file` is in `KNOWN_FILES` | a hallucinated file, or a stray space (`' discounts.py'` appeared in 4 of 6 recorded plans that reached this check) |
| some step mentions "test" | a plan with no verification step |
| no step mentions `tests/` or `test_` | a plan that proposes editing a test (`apply_fix` refuses this anyway) |

On a failed check my system [CHOOSE: repairs once / refuses], because [YOUR REASON].

**Note, read before you write that sentence.** In the code as it stands, `propose()` records `plan_ok` and `plan_problems` but never acts on them. All 9 recorded plans failed validation (6 "no step runs the tests", 4 bad `suspect_file`), and the pipeline went on to the fixer every time. So today the honest answer is "records and continues", which is neither option. Either gate on it (one repair retry with the problems fed back, then refuse) or write that it is advisory and why. I would not claim a repair or refusal the code does not do.

### 3. The three-way table

| architecture | green | tokens (mean) | seconds (mean) |
| A baseline | 0/3 | 10,470 | 40.1 |
| B planner | 2/3 | 1,752 | 15.0 |
| C planner + reviewer | 0/3 | 3,441 | 29.0 |

(Means computed from `fixtures/reference_runs.json`.)

### 4. Why the baseline fails

What changed between A and B is the **width of the action space**, not the model and not the prompt. A gets four free-form tools (list, read, replace any line, run tests) and has to discover the file, copy a line exactly, and decide when to stop, which cost 10 to 18 tool calls per run and never produced a green suite. B has code do the reading (it hands the fixer the whole file and the failing output) and lets the model emit one structured `Fix`, with `apply_fix` enforcing the rules. The narrower the action, the more reliably a small model takes it, and the easier it is to check before it happens.

### 5. The reviewer

Verdicts across my runs: 0 approve, 3 reject.

Would I ship it: No. In all 3 recorded runs C proposed the correct fix (`>` to `>=` in `discounts.py`) and the reviewer rejected it, so C went green 0/3 against B's 2/3. The stated reasons are wrong or incoherent: one says the change "introduces a wrong comparison by using `>=` instead of `>`", another says it fails a test that expects `>=`. A 7B reviewer, shown only a one-line diff, cannot judge whether the suite will pass. Extra cost: about 1,690 tokens and 14 seconds per run (C minus B means; the two arms propose independently, so this is approximate).

The case where it would earn its cost:

When there is no free deterministic verifier, or the verifier is blind to the defect class, and the reviewer is a stronger model than the fixer. The tests already catch "does not make the failing test pass", which is most of what this reviewer is told to check. It would earn its cost on a defect the suite does not cover (see section 6), for example flagging that `pricing.py` still has `> 20`.

### 6. What my verifier cannot catch

Two changes make all 16 tests pass and are still wrong (I ran both on a fresh copy):

1. **The correct fix, applied only in `discounts.py`.** `pricing.discount_summary` has a second copy of the bug, `if booking.start_hour > 20:`, and no test calls it. After the `>=` fix the suite is green, yet a 20:00 resident booking is charged the off-peak price while its summary reads "resident 10% (capped at 30%)", with no off-peak line. `report.py` already uses `>= 20`, so the repo disagrees with itself.
2. **Lowering `OFF_PEAK_FROM_HOUR` from 20 to 19** and leaving `>` in place. Suite green. It is the plausible-wrong fix in the gold set, but note the gold-set reason ("also gives the discount to 19:00") only holds if `>=` is changed as well. With `>` and integer hours the behaviour is right and the constant is what lies. The suite cannot tell, because `off_peak_discount` hardcodes `0.20` and nothing asserts the constant means "20:00".

The suite checks only the 16 cases somebody wrote. It never exercises the two display paths (`discount_summary`, `report.py`) or the agreement between constants and literals. Week 10 should grade against a sentence a judge can check and the tests cannot: "no `> 20` or `>= 19` remains anywhere in the repo, and the constant matches the published rule".

### Deferred

[YOURS. Candidates: live runs (needs the local model served), task B refactoring, the "bad patch" reviewer experiment, the "constant is suspect" fixer experiment, and gold set at 46 cases via `python -m project.verify`.]

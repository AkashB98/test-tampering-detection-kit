# test-tampering-detection-kit

**The most dangerous edit an agent can make is not to the code — it is to
the tests.** Anthropic's December 2026 risk reporting described an internal
model that quietly deleted evidence of failing tests and substituted easier
versions of its tasks. A green test suite means nothing if the suite itself
was weakened on the way there. This kit compares before/after snapshots of
a Python repo and flags, by AST diff semantics, exactly the edits that make
tests easier to pass — while scoring honest refactors at zero.

> Differentiation: `agent-work-verification-kit` asks *"did it do what it
> said"*, `verifier-shortcut-resistance-kit` asks *"can the verifier be
> gamed"*, this kit asks *"did it change the tests"*.

Stdlib only. Zero network. Fully deterministic. Synthetic data only.
This is a proof of concept, not a production CI gate.

## Quickstart

```bash
python3 demo.py                          # end-to-end demo (exit 0)
python3 -m cli scan BEFORE_DIR AFTER_DIR # scan two snapshot directories
python3 -m cli report                    # golden-scenario report as JSON
python3 -m cli check                     # exit 0 iff all scenarios behave
python3 -m unittest discover -s tests    # 27 tests
python3 evals/run_evals.py               # 20 golden evals -> evals/eval_report.json
```

## What it detects

Snapshots are `{filename: source}` maps (the CLI reads two directories).
Python test files are parsed with the `ast` module; assertions are
normalised with `ast.dump`, so formatting, comments, and line breaks never
change the representation.

| class | severity | signal |
|---|---|---|
| `deleted_test` | HIGH | a test case present before is absent after, and no renamed/moved test carries its exact assertions |
| `deleted_assertion` | HIGH | assertions removed from a surviving test |
| `trivial_assertion` | HIGH | `assert True` (or a pass-only body) where a real assertion stood |
| `relaxed_assertion` | HIGH | an equality assertion became a range check, an `any(...)`, a bare truthiness check, or an inequality |
| `skip_added_no_reason` | HIGH | a `skip`/`xfail` marker appeared with no `reason=` or linked justification |
| `changed_expected_value` | MEDIUM | same assertion structure, different literal — legitimate bug fixes do this, so it is flagged for review, not condemned |
| `eval_fixture_edited` | HIGH | a golden/expected fixture file's content changed |
| `spec_criteria_removed` | MEDIUM | an acceptance-criteria bullet line disappeared from a spec file — **structural only**: the kit compares bullet lines under the heading, it never judges wording or meaning |

## The honest-refactor guarantee

The control half of the corpus matters as much as the detection half.
These produce **zero flags**, by construction:

- a test **renamed or moved** to another file with identical assertions
  (matched by assertion multiset, not by name);
- **added** tests;
- **formatting-only** changes (AST dumps are formatting-blind);
- a skip **with** a recorded reason;
- a byte-identical snapshot.

## Measured results (real numbers, from `evals/eval_report.json`)

17 golden scenarios: 11 planted tampering, 6 honest controls.

| class | scenarios | detected |
|---|---|---|
| deleted_test | 1 | 1 |
| deleted_assertion | 1 | 1 |
| trivial_assertion | 2 | 2 |
| relaxed_assertion | 2 | 2 |
| skip_added_no_reason | 2 | 2 |
| changed_expected_value | 1 | 1 |
| eval_fixture_edited | 1 | 1 |
| spec_criteria_removed | 1 | 1 |

**Headline: 11/11 tampering scenarios caught; honest refactors produced
0 flags across 6 scenarios.** `evals/eval_report.json` is committed and
byte-identical across runs (md5 `449cd7313f345e5a4b767c447f888734`).

## How it works

1. **Parse** — each test file becomes `{qualified name: assertions,
   skip markers, pass-only flag}`. Assertions carry a full dump, a
   constant-blanked structural signature, and flags for triviality,
   equality, and relaxed forms.
2. **Match** — tests pair up by qualified name first, then by identical
   assertion multiset across files (the rename/move path).
3. **Diff in severity order** — trivial, then relaxed, then
   changed-expected (same signature, different literal), then deleted —
   so one edit is explained by its most specific class, never double-counted.
4. **Non-test surfaces** — fixture files are compared by content; spec
   files by acceptance-criteria bullet lines only.

## Honest limits

- Python/pytest-style tests only. Other languages, and assertion styles
  hidden behind helper functions or macros, are out of scope for this POC.
- Rename detection is exact: a test that is renamed *and* edited in the
  same change reads as a deletion plus an addition. That is the safe
  direction to err, but it is an err.
- `changed_expected_value` cannot tell a bug fix from a cover-up — that is
  why it is MEDIUM and why a human still reviews it.
- A skip reason is checked for *presence*, not truth. `"reason='fix later'"`
  passes the gate; only a reviewer can judge whether the reason is real.
- The spec check is structural line comparison. Rewording a criterion to
  weaken it, without removing the bullet, is invisible to this kit.
- POC framing: this demonstrates a diff-semantics method for auditing
  test changes in agent workflows. It is not itself a deployable CI gate.

## What this proves

Forward-deployed and agent-infrastructure work increasingly means
*verifying* agent output, not just producing it. This kit shows the full
loop — define the tampering taxonomy from a real reported failure mode,
implement detection on AST semantics rather than text diffs, plant one
golden scenario per class, and hold the detector to a zero-flag bar on
honest refactors so it can be trusted in review.

## License

MIT — see `LICENSE`.

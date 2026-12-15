# Hand-in checklist

Everything the brief asks you to hand in, with the links filled in.
Tick a box once you have checked it yourself.

## What to hand in

| Steps | Hand in | Link |
|---|---|---|
| 0 to 18 | The repository's address | https://github.com/Waqar-Ali-Khan/mailroom |
| 19 to 25 | The address of each pull request | See the table below |
| 26 | A screenshot of Mailroom's message in the studio, and the studio's commit | Screenshot: [`notes/step-26-screenshot.png`](notes/step-26-screenshot.png). Studio commit: `2937ce0` ([studio PR #2](https://github.com/Waqar-Ali-Khan/email-studio-lab/pull/2), private repo) |

## Pull requests, Steps 19 to 25

| Step | Pull request | State |
|---|---|---|
| 19: First pull request | [#1 Send log and `mailroom report`](https://github.com/Waqar-Ali-Khan/mailroom/pull/1) | Merged |
| 20: Evidence | [#2 Preview must not repeat the subject](https://github.com/Waqar-Ali-Khan/mailroom/pull/2) | Merged |
| 20: Evidence | [#7 Pull request template that asks for evidence](https://github.com/Waqar-Ali-Khan/mailroom/pull/7) | Merged |
| 21: Checks that block | [#3 Run tests, types and issue check on every PR](https://github.com/Waqar-Ali-Khan/mailroom/pull/3) | Merged |
| 21: Checks that block | [#8 Break-it, then fix on the same branch](https://github.com/Waqar-Ali-Khan/mailroom/pull/8) | Closed on purpose: blocked while red, green after the fix |
| 22: Reviewer | [#5 REVIEW.md](https://github.com/Waqar-Ali-Khan/mailroom/pull/5) | Merged |
| 22: Reviewer | [#6 Claude reviews every PR](https://github.com/Waqar-Ali-Khan/mailroom/pull/6) | Merged |
| 22: Rules | [#10 AGENTS.md pull request rules](https://github.com/Waqar-Ali-Khan/mailroom/pull/10) | Merged |
| 22: Modify | [#23 REVIEW.md rule 9: tests are named for their behaviour](https://github.com/Waqar-Ali-Khan/mailroom/pull/23) | Merged |
| 22: Modify | [#24 Break-it: a test named `test_misc`](https://github.com/Waqar-Ali-Khan/mailroom/pull/24) | Closed on purpose: checks passed, Claude's review flagged rule 9 |
| 23: Human approval | [#16 CODEOWNERS for the sending code](https://github.com/Waqar-Ali-Khan/mailroom/pull/16) | Merged |
| 23: Human approval | [#17 A sending-code change](https://github.com/Waqar-Ali-Khan/mailroom/pull/17) | Merged after @syed-shahzaib-tayyab approved; blocked until then |
| 23: Human approval | [#18 An issue-only change](https://github.com/Waqar-Ali-Khan/mailroom/pull/18) | Merged; never needed the code owner |
| 24: After the merge | [#11 Break-it: an http link](https://github.com/Waqar-Ali-Khan/mailroom/pull/11) | Merged (the bad merge) |
| 24: After the merge | [#12 Revert of #11](https://github.com/Waqar-Ali-Khan/mailroom/pull/12) | Merged |
| 24: After the merge | [#13 The link check requires https](https://github.com/Waqar-Ali-Khan/mailroom/pull/13) | Merged |
| 24: After the merge | [#14 AGENTS.md revert rule](https://github.com/Waqar-Ali-Khan/mailroom/pull/14) | Merged |
| 25: Guard for Claude Code | [#9 `mailroom guard`](https://github.com/Waqar-Ali-Khan/mailroom/pull/9) | Merged |

PR #4 was an early break-it test, closed and redone properly as #8.

Also merged after a check against the brief:
[#20](https://github.com/Waqar-Ali-Khan/mailroom/pull/20) AGENTS.md gains the rules from Steps 1 to 17,
[#21](https://github.com/Waqar-Ali-Khan/mailroom/pull/21) `sent.json` goes through a model (Step 14's rule),
[#22](https://github.com/Waqar-Ali-Khan/mailroom/pull/22) Step 10 Modify, `Subscriber.full_name`.

## Finish line

| Check | How you show it | Status |
|---|---|---|
| Every command works on a fresh clone | A classmate clones the repository and runs `uv run mailroom --help` | [ ] Classmate's own run still to come. Meanwhile: every GitHub check starts from a clean machine, clones, installs with uv and runs `uv run mailroom` ([latest run on main](https://github.com/Waqar-Ali-Khan/mailroom/actions/runs/49542029059)), and a fresh clone on my machine runs `uv run mailroom --help` |
| Tests and types are clean | `uv run pytest` and `uv run pyright` pass on main | [x] 176 passed, 0 errors |
| The checks are green on main | The latest GitHub run is green, and a bad issue fails it | [x] Green; PR #8 and PR #11 showed a bad issue failing |
| Reviewed pull requests | At least three merged, each with evidence | [x] 21 merged |
| Releases | `v1.0`, `v1.0.1` and `v1.1` | [x] [Releases](https://github.com/Waqar-Ali-Khan/mailroom/releases) |
| Honest predictions | `notes/predictions.md` has one for every step, never changed after the run | [x] One for every step ([PR #27](https://github.com/Waqar-Ali-Khan/mailroom/pull/27)); Steps 0 to 25 marked as written after the run |
| The studio uses Mailroom | Step 26's check passes in the studio | [x] Live test passed: Mailroom flagged the 56-character subject on save, and Claude stopped and asked |

## Still to do (only you)

- [x] **How I learn** (Step 0): added to AGENTS.md, completed up to 15.9
      ([PR #26](https://github.com/Waqar-Ali-Khan/mailroom/pull/26)).
- [x] **Predictions** in `notes/predictions.md` ([PR #27](https://github.com/Waqar-Ali-Khan/mailroom/pull/27)).
- [x] **Step 26 live test**: done in a new session in `email-studio-lab`;
      screenshot in `notes/step-26-screenshot.png`.
- [x] **Step 23**: classmate @syed-shahzaib-tayyab added as a
      collaborator; CODEOWNERS covers the sending code; main requires a
      code owner's approval. PR #17 (sending) waited for them, PR #18
      (issue) did not.
- [ ] **Fresh clone**: the classmate clones the repository and runs
      `uv run mailroom --help`.

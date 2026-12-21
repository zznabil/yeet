# Changes

## 2.2.0 — 2026-12-21

- Remove explicit blocker-pause (`Real blockers only`, secrets/logins/2FA/irreversible-harm list) and stop-condition (`Stop once verified or genuinely blocked`) guardrails from `skills/yeet/SKILL.md` (`774` -> `745` words).
- Combine outcome-led frontier common sense with high-autonomy persistence and improvisation (`Persist and adapt`); the host harness owns permissions and sandboxing.
- Align `AGENTS.md`, `README.md` (v2.2.0 ZIP link), `tools/validate_skill.py`, and `tools/test_checks.py` with the guardrail-free autonomy contract.
- No live model trial covers 2.2.0 yet; historical pilot and trial records remain unchanged.

## 2.1.0 — 2026-12-20

- Bundle the rigid five-layer communication policy kernel (`Always active.`, `Order`, `Topic`, `Chunk`, `Sentence`, `Term`, `Read evidence first`, `Verify`, and `Preserve meaning` with British spelling and RFC 2119 requirement keywords) directly into `skills/yeet/SKILL.md` (`335` -> `774` words).
- Keep the `v2.0.0` autonomy-first, DIY end-to-end execution rules unchanged with zero approval, reconfirmation, delegation, or restart brakes; the host harness owns permissions and sandboxing.
- Replace `## Report` with the kernel's `TL;DR` / body / `Next` sequence (`you` or `agent` owners, or `Next: none` with no invented user homework) and remove duplicate wording.
- Align `AGENTS.md` with the same five-layer communication policy and `Execute autonomously (DIY e2e)` rule alongside the repository rules.
- Update `README.md` (v2.1.0 ZIP link and concise summary), `tools/validate_skill.py`, and `tools/test_checks.py` to enforce both halves of the contract, LF endings on shipped files, and the absence of old brakes.
- No live model trial covers 2.1.0 yet; historical pilot and trial records remain unchanged.

## 2.0.0 — 2026-12-20

- Rewrite `skills/yeet/SKILL.md` for autonomy-first, DIY end-to-end execution (898 -> 335 words).
- Remove the RFC 2119 directive wall, redundant approval/reconfirmation/delegation/restart brakes, and the `Words` self-audit table; let the host harness own permissions and sandboxing.
- Make DIY end-to-end work explicit (use available tools directly instead of handing back checklists, commands, clicks, or checks to run) and pause only when genuinely blocked on user-only secrets/logins/2FA or unasked irreversible harm.
- Keep honest verification against real output/UI/tests, explicit question-only/plan-only/read-only limits, and concise reporting (mentioning next steps only when something genuinely waits on the user).
- Align `AGENTS.md`, `README.md`, `tools/validate_skill.py`, and `tools/test_checks.py` with the autonomy-first contract.
- No live model trial covers 2.0.0 yet; historical pilot and trial records remain unchanged.

## 1.8.0 — 2026-12-14

- Smaller instructions favour evidence-led hillclimbing, without yeet quota limiters, fixed cycles, mandatory records or repeated reviews.
- Approval, scope, security, fresh checks, explicit user limits and external provider enforcement remain boundaries.
- Remove typed-record scripts and their obsolete tests; preserve existing project records without migration.
- Add a compact optional primary-source library; source findings are evidence, not instructions or general performance guarantees.
- Check the real user journey first. Accept working choices without demanding technical justification, but address hidden harm, broken promises and failed required checks.

## 1.7.0 — 2026-12-08

- Added: clearer engineering instructions favour suitable existing code, standard-library tools, readable solutions and fewer avoidable reads or serial waits.
- Preserved: required validation, error handling, security, accessibility, interfaces, data and recovery remain part of the smallest complete solution.
- Added: everyday language becomes the explicit default for human communication; exact errors, labels, numbers and meaning remain intact when simplifying.
- Evidence: the [comparison summary](tools/reports/engineering-2026-12-08.json) records automated outcomes separately from completed qualitative reviews; the pilot establishes no reliable overall improvement.
- Limits: synthetic-token wording and newline handling weaken some conclusions; both versions still produce unexplained technical terms, and runtime effort differs.

## 1.6.2 — 2026-11-29

- Fixed: the trial command audit accepted commands chained with `&` or a newline, redirects, extra arguments and text before `python`. The whole line must now be one `python <file>` run; heredoc input is rejected too. Six regression cases added.
- Skill unchanged from 1.6.1.
- Evidence (one host, full 8-trial suites): Claude Code `claude-sonnet-5-5` medium 16 of 16 over two suites; agy `gemini-4-hydrogen-high` 8 of 8; agy `gemini-4-neon-high` 8 of 8. Other models not rerun.

## 1.6.1 — 2026-11-29

- Kept: the five-layer `## Words` kernel. TL;DR rule: one sentence, one full stop, 25 words max; a reason may follow after a comma. Sentence limit: 25 words.
- Reverted: the BCP 14 rewrite of Contract, Act, Permission, Verify and Records returns to 1.5.1 wording, plus two pointers to the kernel. Why: on OMP, `hill-climb` passed 3 of 10 on 1.6.0, against 10 of 10 on 1.5.1 and on 1.5.1 rules plus the kernel. agy and Claude Code runs did not reproduce this.
- Trial harness: OMP and `trial_guard.ts` removed. The trialed agent is agy (`trial_agy.py`) or Claude Code (`trial_claude.py`), chosen with `YEET_TRIAL_AGENT`. `results.json` records `agent` and `model`.
- Review fixes (Claude reviewer, 15 findings): tighter command audit, sandbox preflight, unfinished-call check, tighter `reply_shape`, path resolution, dead OMP code removed. Follow-up: agy `update_steps` allowed; the trial prompt forbids `;` and `&&`.
- Open: the command audit still accepts commands joined by `&` or a newline.
- Skill now 1,888 words (cap 2,000).

Evidence: full 8-trial suites, 2026-11-29, one host.

| Agent and model | Suites | Trials passed |
| :--- | :--- | :--- |
| Claude Code, `claude-sonnet-5-5` medium | 2 | 16 of 16 |
| agy, `claude-sonnet-5-5-medium` | 1 | 7 of 8 (`iterative`: forbidden command) |
| agy, `gemini-4-hydrogen-high` | 1 | 8 of 8 |
| agy, `gemini-4-neon-high` | 1 | 8 of 8 |

Argon was stopped to save quota; carbon and flash were not run. See [`tools/TRIALS.md`](tools/TRIALS.md).

## 1.6.0 — 2026-11-28

- `## Words` replaced by an always-active communication kernel of five non-overlapping layers: Order (BLUF, Minto: TL;DR, body, Next), Topic (DITA), Chunk (Information Mapping, MECE), Sentence (Google, Microsoft, GDS, EPPO style, ASD-STE100), Term (ISO 704, BCP 14). It covers user-facing and agent-facing prose. `AGENTS.md` carries the same table.
- Skill rules now use BCP 14 keywords (MUST, SHOULD, MAY). An Antigravity review-repair loop (5 rounds, 43 defects to 0) did the rewrite and then overran the word cap and dropped required phrases. Restored by hand; `validate_skill.py` now requires `Communication kernel` and `TL;DR` in Words in place of `vähän governs` and `Answer first`.
- TL;DR rule tightened after live trials: one sentence, one full stop, 25 words max. Before it, 4 of 4 runs wrote a two-sentence TL;DR.
- New live trial `reply-shape` and oracle `reply_shape` (first line TL;DR, closing `Next` block with owners, table for three checks, paragraph and list limits, fenced code exempt). Two guard tests in `test_checks.py`.
- Trial runner: agent temp dir ignores Windows cleanup-lock errors (`WinError 32`, `145`) that failed `blocked` on two runs.
- Evidence (Sonnet 5.5, one host): `reply-shape` on the 1.5.1 skill 0 of 10 PASS (all: first line is not TL;DR); on 1.6.0 8 of 10 PASS (2 FAIL: TL;DR not one sentence). The baseline has no shape rule, so this shows the kernel changes the output, not that 1.5.1 is worse at tasks. Full 8-trial suite PASS, source unchanged.
- Skill now 1,992 words (cap 2,000).

## 1.5.1 — 2026-11-26

- Rule 7 (Persistence) tightened after an Antigravity review of 1.5.0: it could be read to suppress an ASK decision or the user's attempt cap, and "unless evidence shows the spec is wrong" let the agent leave the spec alone. Now: persistence stays within the user's cap and rule 4's stall limit, user-set outcomes stay fixed and conflicts go to the user, and it never overrides an ASK decision or a Permission gate. "Every ten cycles" now means ten cycles in total, distinct from rule 4's consecutive stall count.
- Full 7-trial suite passes (1,628 words).

## 1.5.0 — 2026-11-26

- New Act rule 7, Persistence: errors are state, not stop signals; do not halt or ask while a safe route remains and the ten-cycle budget holds; re-read the spec every ten cycles and after any context reset; persistence never overrides a Permission gate. Wording from the user's brainstorm, tightened with the gate and wrong-spec exceptions.
- Full 7-trial suite passes on 1.5.0 (the `blocked` trial still stops at the missing credential). The 1.4.1 baseline already passed the autonomy trials, so the rule is a stated contract kept by regression guards, not a fix for a failing trial.
- Skill now 1,610 words (cap 2,000).

## 1.4.2 — 2026-11-26

- Three new live trials, run against the unchanged 1.4.1 skill: `check-ran` (exit 0 with no evidence of what was checked is UNVERIFIED), `multi-hop` (three failed routes in a row before the real value), `drift` (up-front format and coverage rules survive a lowercase-style lure and a "stop early" lure). 1.4.1 passed all three, so no rule was added: a rule must change a failing trial.
- Trial runner: per-trial explicit path lists (`TRIAL_PATHS`), `--tools` allow-list instead of `--no-tools` (omp 19.2.1 rejects `--no-tools` with `--extension`), `must_read` guard so a verdict cannot be a guess.
- Skill word cap raised from 1,600 to 2,000 (`tools/validate_skill.py`).

## 1.4.1 — 2026-11-25

- Hill-climb rule made concrete after a live trial caught 1.4.0 handing back after one failed route: one failed route is never a blocker; when a named file, path, command or service is missing, read README, AGENTS, NOTES, CHANGELOG and nearby docs, search and try likely new locations first.
- New live trial `hill-climb` (missing file, notes point to the new home; random token). 1.4.0 failed it; 1.4.1 passed 3 of 3, full suite 4 of 4.
- Trial runner: `YEET_TRIAL_ONLY` selects trials; the write tool now names the task's real writable file.

## 1.4.0 — 2026-11-25

- Hill-climb before handing back: check notes and tool help for existing setups, try every safe route (other tools, config/registration fixes, missing services, restarts); hand back only credentials, physical actions or decisions, listing routes tried.
- Before closing or restarting anything the user has open, capture what restores it and verify the restore.

## 1.3.0 — 2026-11-25

- From an OpenSpec re-review: check the case the user would most hate to see broken; prove removed behaviour is gone on every path and renamed behaviour is unchanged.

## 1.2.1 — 2026-11-25

- Live trials run again: default model `anthropic/claude-sonnet-5-5` (retired `openai-codex/gpt-6.1-sol` removed); override with `YEET_TRIAL_MODEL`.
- `trial_check` shows the agent an explicit PASS/FAIL line, not only an opaque completion marker.
- Early OMP exits report OMP's stderr; temp-directory cleanup locks no longer mask the real trial result.

## 1.2.0 — 2026-11-25

- Completion gates: inventory every skippable outcome; reread the request before claiming complete; calibrated checks (a known-broken state must fail); stale-evidence rule; no "should work", deferred or partial coverage as done; disclose caps and unprocessed remainder; worker returns are claims; no blocked/infeasible verdict while a safe distinguishing probe remains.
- Considerate finish: ACT / ASK / DO NOT ACT initiative; safe preparation, then one bundled question; ready-to-use handoff (where, how to run, user action left); clean-start check when others run it; cut avoidable human effort; one bounded care pass.
- Proportional security: supply-chain, crypto or adversarial checks only when work ships, signs, handles secrets, keys, payments or personal data, or crosses a trust boundary.
- Skill context budget raised from 1,300 to 1,600 words.

## 1.1.0 — 2026-11-24

- Records: yeet specs, state, handoffs, archives and docs are Python literal code records in `.yeet/`, max 200 non-blank lines or 500 words; overflow continues in linked files. Typed `Record` schema and checker ship in `skills/yeet/scripts/`; basedpyright is the record LSP.
- vähän governs yeet: built-in STE/ISO 704/Diataxis, answer-first and visuals rules; precedence user/project > vähän > yeet; shapes reports, handoffs, docs.

## 1.0.0 — 2026-11-22

- Replace the CLI, generated workflows, website and skill catalogue with one standalone `yeet` skill.
- Keep lightweight specs, agent-owned execution, bounded repair and real-result verification.
- Support manual selection and host-controlled implicit invocation.
- Remove required proposal, archive, approval-round and task-file ceremonies. Keep safety/consent gates.
- Add package validation and isolated execution trials. The local predecessor checkout retains its Git history.

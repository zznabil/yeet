**TL;DR:** yeet guides an agent from your request to a checked result; this README shows the workflow, permission limits and evidence.

![yeet: a portable agent skill, from your prompt to a verified result](assets/readme/hero.svg)

[Install](#install) · [Invoke](#invoke) · [Evidence](#evidence) · [Maintain](#maintain) · [MIT licence](LICENSE)

## Work

![Inspect the request and evidence, build the smallest complete solution, check actual results, then deliver; failed checks return to repair](assets/readme/workflow.svg)

## Boundaries

![ACT inside clear permission; ASK for unavailable facts, your choices or required approval; DO NOT ACT on speculative or unrelated work](assets/readme/boundaries.svg)

<details>
<summary>Working limits</summary>

### Scope

The agent MUST honour question-only, plan-only and read-only requests.
Existing tools and an active host determine what the agent can do; the skill does not enforce obedience.

### Permission

The agent MUST obtain required permission before deletion, publication, spending or production changes.
Project rules and exact prior grants still apply.

### Completion

The agent MUST report missing evidence, failed checks and blockers.
The spec stays in context; interruption recovery MAY use a short note in the project's existing format.
No proposal round or orchestration stack is required.

</details>

## Install

Download the [portable ZIP](https://github.com/zznabil/yeet/releases/download/v1.8.0/yeet-v1.8.0.zip) or use [`skills/yeet`](skills/yeet) from source.
You MUST copy the complete `yeet` folder, including `agents/`, to your host's skill directory.
When upgrading, back up the old folder and replace it rather than merging obsolete scripts into the new copy.

| Host | Destination |
| :--- | :--- |
| Codex or OMP | `~/.agents/skills/yeet/` |
| Claude Code | `~/.claude/skills/yeet/` |
| Other agents | Their documented skill directory |

You MUST restart or reload skills if your host requires it.
You SHOULD confirm `yeet` appears in the host's skill list.

## Invoke

| Host | Example |
| :--- | :--- |
| Codex | `$yeet fix this bug and verify the result` |
| OMP | `/skill:yeet fix this bug and verify the result` |
| Hosts with slash skills | `/yeet fix this bug and verify the result` |

You MAY use an ordinary request for automatic selection; the host and model decide whether to select yeet.
You SHOULD give the outcome and hard constraints; you MAY add a budget, check or approval limit.
The agent SHOULD use small evidence-led experiments and pivot on stalls, continuing through safe, useful routes until verified success or a genuine blocker.
Yeet imposes no iteration, token or spending limit; explicit user limits, interruption and external provider enforcement still apply.
## Replies

![Start with the result, show evidence and limits, then name the next owner; preserve exact code, paths, errors and numbers](assets/readme/replies.svg)

## Evidence

![Engineering pilot: Codex records thirteen versus fifteen automated passes; OMP ties at sixteen; human cases receive separate completed reviews, with no proven overall gain](assets/readme/evidence.svg)

[Historical pilot data](tools/reports/engineering-2026-12-08.json) · [Historical trials](tools/TRIALS.md) · [Harness provenance](docs/harnesses.md)

The image and historical trials describe earlier versions. They do not establish how 1.8.0 behaves.
[Earlier candidate measurements and host limits](tools/reports/lean-harness-2026-12-10.json) remain historical evidence for the superseded quota-aware candidate.
[Package measurements and evidence limits](tools/reports/lean-no-limiter-2026-12-10.json) separate current measurements from earlier host trials.


<details>
<summary>How to read the evidence</summary>

### Comparison limits

The pilot does not establish broad reliability, faster execution or reliable improvement from the new instructions.
Both versions preserve meaning but still use unexplained technical terms.
Synthetic-token wording and newline handling weaken some task conclusions.
Runtime efforts differ; earlier setup failures and invalidated runs remain separate.

### Coverage limits

The validator checks package shape, metadata, links and rule coverage; it does not prove agent behaviour.
Basic HTML checks do not establish full browser accessibility.
Serving model identity and some confinement claims remain unproven; the linked data records the limits.

</details>

## Maintain

<details>
<summary>Package checks</summary>

### Requirements

Package checks require Python 3.10+ and the standard library.

### Commands

```text
python tools/validate_skill.py
python tools/test_checks.py
```

### Candidate checks

The candidate-only host task tests a failed first route, a documented fallback and an independently blocked check.
Actual tool traces, unchanged acceptance criteria and honest partial reporting determine the result.
Discovery, native skill loading and task execution remain separate evidence.
[Supported host verification route](docs/host-verification.md) prepares a candidate-only check without authorising model usage.

</details>

<details>
<summary>Published live-trial runner</summary>

### Requirements

Live trials require Windows, Codex native MXC for isolated checks, and a signed-in agent under test.
Confinement checks MUST fail closed.
The published runner supports `agy` and `claude`; the OMP pilot uses a separate experimental runner.

### Configuration

| `YEET_TRIAL_AGENT` | Agent | Default model |
| :--- | :--- | :--- |
| `agy` (default) | Antigravity CLI | `gemini-4-hydrogen-high` |
| `claude` | Claude Code | `claude-sonnet-5-5`, effort `medium` |

You MAY override the model with `YEET_TRIAL_MODEL` and Claude Code effort with `YEET_TRIAL_EFFORT`.
Claude Code has no OS sandbox on native Windows.

### Command

You MUST run one suite at a time.

```text
python tools/evaluate_skill.py
```

</details>

<details>
<summary>Update or uninstall</summary>

### Update

You MUST inspect the new skill before replacing the installed `yeet` folder.
Updates are manual.

### Uninstall

You MAY remove the installed `yeet` folder; project work MUST remain untouched.

</details>

[Design sources](CREDITS.md) · [Changes](CHANGELOG.md) · [MIT licence](LICENSE)

**Next**

1. you: Install the skill and give it the outcome you need.

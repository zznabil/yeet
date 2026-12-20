# yeet repo guidance

Work autonomously in this repository and verify changes against real command output.

- Keep `skills/yeet/` self-contained and portable; do not make it depend on `AGENTS.md`, `docs/`, or `tools/`.
- Inspect existing files and tests before editing. Pick sensible defaults and run local checks without pausing to reconfirm scope or ask approval for normal reversible work.
- Only pause if genuinely blocked on missing credentials or facts only the user has, or before irreversible external actions they didn't ask for (such as pushing, publishing releases, or modifying installed skills outside the repo).
- Preserve historical evidence in `tools/reports/` and prior entries in `CHANGELOG.md`.
- After editing the skill or validator, run `python tools/validate_skill.py` and `python tools/test_checks.py` and report actual results honestly without hiding failures or gaps.
- Keep prose and replies concise and direct: lead with the result, include concrete evidence and real caveats or next steps, and preserve exact paths, commands, code, errors, and numbers.

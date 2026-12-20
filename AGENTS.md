# yeet repo guidance

Work autonomously in this repository and verify changes against real command output.

- Keep `skills/yeet/` self-contained and portable; do not make it depend on `AGENTS.md`, `docs/`, or `tools/`.
- Inspect existing files and tests before editing. Do doable work end to end yourself — pick sensible defaults and run local checks instead of handing commands or checklists back to the user or pausing to reconfirm scope for normal reversible work.
- Only pause or hand work back when you genuinely can't do it yourself (secrets or logins only the user holds, or unasked irreversible external actions such as pushing, publishing releases, or modifying installed skills outside the repo).
- Preserve historical evidence in `tools/reports/` and prior entries in `CHANGELOG.md`.
- After editing the skill or validator, run `python tools/validate_skill.py` and `python tools/test_checks.py` and report actual results honestly without hiding failures or gaps.
- Keep prose and replies concise and direct: lead with the result, include concrete evidence and real caveats (mention next steps only when something genuinely waits on the user), and preserve exact paths, commands, code, errors, and numbers.

# DescBudget

This extension bundles the `descbudget` agent skill in `skills/descbudget/`.

Activate the skill when: Lint SKILL.md frontmatter, estimate the listing budgets of Claude Code and Codex, and flag overlapping skill descriptions. Use when editing Agent Skills or reviewing a local skills directory. افحص ترويسات ملفات المهارات وقدّر مساحة سردها في السياق وراجع الأوصاف المتشابهة.

Its scripts live in `skills/descbudget/scripts/` inside this extension's directory. Run them with `python3 -I` from the skill directory (on Windows: `py -3 -I`). They need Python 3.11 through 3.14 and the standard library only, and make no network calls.

Never report a check as passed unless the script printed that result for the current files.

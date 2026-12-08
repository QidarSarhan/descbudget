<!-- Paste into your project's AGENTS.md. For tools that read AGENTS.md but not agent skills. -->
## DescBudget

When the task matches the following, read `.agents/skills/descbudget/SKILL.md` first and follow it:
Lint SKILL.md frontmatter, estimate the listing budgets of Claude Code and Codex, and flag overlapping skill descriptions. Use when editing Agent Skills or reviewing a local skills directory. افحص ترويسات ملفات المهارات وقدّر مساحة سردها في السياق وراجع الأوصاف المتشابهة.

Copy the `descbudget` skill folder to `.agents/skills/descbudget/` so the paths above resolve. Run its scripts with `python3 -I` (on Windows: `py -3 -I`); never report a check as passed without the script output.

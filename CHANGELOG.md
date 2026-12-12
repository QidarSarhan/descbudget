# Changelog

## [0.1.1] - 2026-12-08

### Fixed

- Corrected the collision documentation to say that only validated skills count.
- Replaced the invalid example path in `SKILL.md` with a skills directory placeholder.
- Supported quoted titles in relative Markdown links.
- Ignored links inside fenced code blocks and inline code spans.
- Confined relative link checks to the skill directory.
- Decoded percent escapes in relative link paths before resolving them.

### Documented

- The budget simulation counts only `description`. Omitting `when_to_use` can understate Claude Code estimates because its cap applies to both fields combined.

## [0.1.0] - 2026-12-08

- First public release: offline Agent Skill frontmatter checks, listing budget estimates for Claude Code and Codex, and description overlap advice.
- Same-name collision report for eight agents with evidence labels; allocation uses the bundled model and live precedence requires a client check.
- English and Arabic documentation.

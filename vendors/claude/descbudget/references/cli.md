# CLI and evidence reference

The positional argument is a directory containing skill folders. The CLI scans one level in name order. It ignores hidden directories, symlinked directories and Windows junctions. It rejects symlinked `SKILL.md` files. Cloud placeholders can be scanned when accessible. A skill with findings is excluded from the simulation and overlap comparison.

## Frontmatter

The Agent Skills specification sets the name and description limits. Names use 1–64 ASCII lowercase letters, digits and single separating hyphens, and match the directory name. Descriptions must be non-blank strings with at most 1,024 characters. [Agent Skills specification](https://agentskills.io/specification)

Supported YAML is a top-level mapping with bare keys and single-line plain or quoted scalars, literal and folded block scalars without explicit indentation indicators, and an optional indented scalar mapping for `metadata`. Double quotes support JSON-style escapes and single quotes escape an apostrophe by doubling it. Duplicate keys, malformed delimiters, malformed indentation, flow collections, aliases, explicit tags and other unsupported forms produce findings. A plain description containing colon followed by whitespace, whitespace followed by hash, or a trailing colon needs quoting. For example, use `description: "Check before deploy: indexes"`. YAML itself allows an inline comment after a plain scalar, but the linter rejects that form for descriptions to avoid silently dropping trigger text.

## Budget inputs

- `--context-tokens N` sets the window size. Omit it or pass zero to use the profile without a supplied context size.
- `--chars-per-token N` adjusts the positive integer conversion factor. The estimate uses an assumed four characters per token. Supply a value measured for your language and model.
- `--claude-code-budget-chars N` and `--codex-budget-chars N` replace the corresponding total budget.
- `--claude-entry-cap-chars N` replaces Claude Code's description cap. A zero cap allows headers only. A zero total budget allows no entries.
- `--agent claude-code` or `--agent codex` narrows the report. Repeat to select both profiles.

| Profile | Inputs from vendor docs | Estimate status |
| --- | --- | --- |
| Claude Code | About 1% of context (`skillListingBudgetFraction`) and a 1,536-character cap (`skillListingMaxDescChars`) on the combined `description` and `when_to_use` text. Supply context or an explicit total to simulate. | PARTIAL |
| Codex | About 2% of context when known, otherwise about 8,000 characters. | PARTIAL |

The numeric inputs above are partially documented. The listing estimate uses the local format, conversion and allocation rules below. Run the simulator on your skill directory and compare the result with the list shown by your client. The 1,024-character Agent Skills description limit is PARTIAL. [Claude Code skills](https://code.claude.com/docs/en/skills), [Claude Code settings](https://code.claude.com/docs/en/settings-reference#skilllistingbudgetfraction), [Codex skills](https://developers.openai.com/codex/skills)

The model counts Unicode code points in `- NAME: DESCRIPTION\n`, including five separator characters and the name. It converts a known context window to characters before applying the percentage and rounding down. It reserves each name and its separators in folder-name order when they fit, then divides remaining characters across scanned descriptions up to the description cap. The model counts only `description` toward the description cap. It omits `when_to_use`, so estimates for skills that use that field can be understated for Claude Code, which caps the combined text. Smaller description demands are satisfied first. Integer remainders follow ascending demand and then folder-name order, with the later entry receiving the remainder. Rows show included, truncated or dropped along with unbounded and modeled character counts. An entry can fit as a name alone. Paths, wrapper messages, runtime settings, discovery scope and agent-specific ordering can change actual listing behavior. The simulation cannot prove if an agent will list or load a skill.

## Same-name collisions

Pass `--user-root USER_SKILLS_DIR` to compare immediate skill folder names with those in `SKILLS_DIR`. The comparison uses the same directory and file filters as the scanner. A folder counts only when its regular `SKILL.md` parses and passes validation, including the name check. The comparison skips folders with findings that prevent validation. The normal lint output reports those findings when their root is scanned. For each shared name, the comparison reports rules for `claude-code`, `codex`, `copilot-cli`, `gemini-cli`, `hermes`, `antigravity`, `cursor`, and `opencode`. Hermes and Cursor have collision rules only. The test suite compares synthetic roots. For live precedence, invoke two same-name skills with distinct markers from the user and project roots in a fresh client session. `--agent` selects budget profiles only. The `user_dir` and `project_dir` keys in `collision_rules.json` are descriptive metadata. The CLI ignores them and uses only the supplied roots. A missing path or a path that is not a directory produces exit `2`.

Each `LINT-005` finding reports the prototype outcome and its evidence. The state `official` retains the prototype's `official` label, `derived` corresponds to `single-agent`, and `unknown` corresponds to `none`. JSON includes the original label as `prototype_evidence` and adds a `collisions` array when `--user-root` is supplied.

## Overlap and exit codes

`--overlap-threshold` accepts a number from 0 to 1 inclusive (default 0.6). The checker case-folds descriptions, extracts contiguous alphanumeric tokens and compares unique sets with Jaccard similarity, the size of the intersection divided by the size of the union. Pairs must share a token and meet the threshold. The scores estimate wording overlap from token sets. To check routing, try representative requests in the target agent with both skills installed.

`--json` writes a deterministic report to stdout, with `issues`, `agents` and `overlaps`. A missing or unreadable project `SKILL.md` produces a file finding. An inaccessible root, a rules file error or an exceeded scan limit produces a JSON object with `error`. Argument syntax errors follow argparse conventions and go to stderr.

Exit `0` means the scan had no exit-triggering findings. Exit `1` means the scan found lint issues or, with `--strict`, reported a collision, truncated a description, or dropped a skill from the simulated listing. Exit `2` covers invalid arguments, root or rules errors and scan limits. Overlap advice is always advisory.

Each skill or rules file may contain up to 1 MiB (1,048,576 bytes). Each root may contain up to 512 visible, non-linked skill directories, including folders missing a skill file. The report allows up to 4,096 findings in each category (lint, overlap and collision). Exceeding a limit stops the scan without a partial report.

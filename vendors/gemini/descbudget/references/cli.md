# CLI and evidence reference

The positional argument is a directory containing skill folders. The CLI scans one level in name order. It ignores hidden directories, symlinked directories and Windows junctions. It rejects symlinked `SKILL.md` files. Cloud placeholders can be scanned when accessible. A skill with findings is excluded from the simulation and overlap comparison.

## Frontmatter

The Agent Skills specification sets the name and description limits. Names use 1–64 ASCII lowercase letters, digits and single separating hyphens, and match the directory name. Descriptions must be non-blank strings with at most 1,024 characters. [Agent Skills specification](https://agentskills.io/specification)

Supported YAML is a top-level mapping with bare keys and single-line plain or quoted scalars, literal and folded block scalars without explicit indentation indicators, and an optional indented scalar mapping for `metadata`. Double quotes support JSON-style escapes and single quotes escape an apostrophe by doubling it. Duplicate keys, malformed delimiters, malformed indentation, flow collections, aliases, explicit tags and other unsupported forms produce findings. A plain description containing colon followed by whitespace, whitespace followed by hash, or a trailing colon needs quoting. For example, use `description: "Check before deploy: indexes"`. YAML itself allows an inline comment after a plain scalar, but the linter rejects that form for descriptions to avoid silently dropping trigger text.

## Budget inputs

Use `--agent codex` or `--agent claude-code` to select one profile. By default the CLI reports both. `--context-tokens N` supplies the model window. Omit it or pass zero for an unknown window. `--chars-per-token N` sets a positive conversion factor, assumed to be four. The model multiplies the window by this factor, applies the profile percentage and rounds down to whole characters. All counts are Unicode code points.

### Codex CLI

Starting with 0.176.0, the initial list contains names and locations only. **Descriptions are not listed by default.** They remain required in `SKILL.md` and still participate in lint and overlap checks. The instructions loaded after selection are outside this budget.

- `--codex-location-prefix DIR` sets the installed parent directory of the skill folders. The default `~/.agents/skills` is a literal assumption. Use the actual prefix for a closer estimate. The scanner neither expands `~` nor reads that directory. It appends the validated name and `SKILL.md` using the prefix’s slash style.
- `--codex-descriptions` models 0.175.0 or a client restarted after setting `omit_skill_descriptions = false` under `[features]` in `~/.codex/config.toml`. The estimator never reads or changes that file.
- The default budget is up to 2% of the context window, or 8,000 **characters** if the window is unknown. `--codex-max-context-tokens N` models `skills.max_context_tokens`. A positive override replaces the default and is capped at 10,000 **tokens** before conversion. `--codex-budget-chars N` is a separate simulation override in characters, including zero. Choose at most one override.

The estimated line is `- NAME (file: DIR/NAME/SKILL.md)\n`. When enabled, the description adds `: DESCRIPTION` immediately after the first name. The separator only appears when at least one description character fits. Codex shortens descriptions first, then omits skills and warns if the list still exceeds the budget. The simulation reserves complete names and locations before sharing space for descriptions. Omitting descriptions by default counts as `included` when the header fits. It never triggers `--strict` on its own.

The Codex JSON profile reports `descriptions_listed`, `location_prefix` and `location_prefix_assumed`. Each row includes its modeled `location`. A `warning` appears on the profile if any skill is dropped.

[OpenAI skill guide](https://learn.chatgpt.com/docs/build-skills) and [configuration reference](https://learn.chatgpt.com/docs/config-file/config-reference), checked 2026-12-22.

### Claude Code

The profile uses 1% of the window. Supply a window or `--claude-code-budget-chars N` to simulate. The modeled line is `- NAME: DESCRIPTION\n`, including five separators. `--claude-entry-cap-chars N` overrides the default 1,536-character cap. Zero allows only headers. A zero total budget allows no entries.

Claude Code caps `description` and `when_to_use` together. This scanner counts only `description` and can understate usage. The client keeps names and removes descriptions in order of least use when the list overflows. The offline model has no usage history and retains its shared allocation method, which can also drop names under a very small budget.

[Claude Code skills](https://code.claude.com/docs/en/skills), checked 2026-12-22. See also [Claude Code settings](https://code.claude.com/docs/en/settings-reference#skilllistingbudgetfraction).

### How to read the estimates

Both profiles are marked PARTIAL. Formatting, token conversion and allocation are estimates. In folder-name order the simulator reserves each header that fits. It divides the balance among selected entries, satisfying smaller requests first. Ties follow scan order, with integer remainders going to later entries. Each row compares the complete line in the chosen mode (`full_chars`) with the allocation (`listed_chars`). The totals are `requested_chars` and `total_chars`. The status is `included`, `truncated` or `dropped`. Compare the result against the client’s actual list. Wrappers, location aliases, discovery scope, configuration and order can change the outcome.

## Same-name collisions

Pass `--user-root USER_SKILLS_DIR` to compare immediate skill folder names with those in `SKILLS_DIR`. The comparison uses the same directory and file filters as the scanner. A folder counts only when its regular `SKILL.md` parses and passes validation, including the name check. The comparison skips folders with findings that prevent validation. The normal lint output reports those findings when their root is scanned. For each shared name, the comparison reports rules for `claude-code`, `codex`, `copilot-cli`, `gemini-cli`, `hermes`, `antigravity`, `cursor`, and `opencode`. Hermes and Cursor have collision rules only. The test suite compares synthetic roots. For live precedence, invoke two same-name skills with distinct markers from the user and project roots in a fresh client session. `--agent` selects budget profiles only. The `user_dir` and `project_dir` keys in `collision_rules.json` are descriptive metadata. The CLI ignores them and uses only the supplied roots. A missing path or a path that is not a directory produces exit `2`.

Each `LINT-005` finding reports the collision rule from `scripts/collision_rules.json` and the basis for that rule. The stored labels `official`, `single-agent` and `none` appear as `official`, `derived` and `unknown` respectively. JSON includes the original label as `prototype_evidence` and adds a `collisions` array when `--user-root` is supplied.

## Overlap and exit codes

`--overlap-threshold` accepts a number from 0 to 1 inclusive (default 0.6). The checker case-folds descriptions, extracts contiguous alphanumeric tokens and compares unique sets with Jaccard similarity, the size of the intersection divided by the size of the union. Pairs must share a token and meet the threshold. The scores estimate wording overlap from token sets. To check routing, try representative requests in the target agent with both skills installed.

`--json` writes a deterministic report to stdout, with `issues`, `agents` and `overlaps`. A missing or unreadable project `SKILL.md` produces a file finding. An inaccessible root, a rules file error or an exceeded scan limit produces a JSON object with `error`. Argument syntax errors follow argparse conventions and go to stderr.

Exit `0` means the scan had no exit-triggering findings. Exit `1` means the scan found lint issues or, with `--strict`, reported a collision, truncated a description, or dropped a skill from the simulated listing. Exit `2` covers invalid arguments, root or rules errors and scan limits. Overlap advice is always advisory.

Each skill or rules file may contain up to 1 MiB (1,048,576 bytes). Each root may contain up to 512 visible, non-linked skill directories, including folders missing a skill file. The report allows up to 4,096 findings in each category (lint, overlap and collision). Exceeding a limit stops the scan without a partial report.

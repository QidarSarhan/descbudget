#!/usr/bin/env python3
"""Lint local Agent Skill frontmatter and estimate listing budgets."""
import argparse
from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations
import json
import os
from pathlib import Path
import re
import stat
import sys

NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
KEY = re.compile(r"([a-zA-Z0-9_-]+):(?:[ \t]+(.*)|$)")
TOKEN = re.compile(r"[^\W_]+")
BLOCK = re.compile(r"([|>])([+-]?)(?:[ \t]+#.*)?")
DESCRIPTION_LIMIT = 1024
MAX_FILE_BYTES = 1024 * 1024
MAX_SKILLS = 512
MAX_FINDINGS = 4096
MAX_MESSAGE_CHARS = 1024
LINK = re.compile(
    r"\]\((?!https?://|#|mailto:)([^)\s]+)"
    r"(?:[ \t]+(?:\"(?:[^\"\\\n]|\\.)*\"|'(?:[^'\\\n]|\\.)*'))?[ \t]*\)"
)
BT = chr(96)
FENCE = re.compile(r"^ {0,3}(" + BT + r"{3,}(?!" + BT + r")|~{3,})(.*)$")
INLINE_CODE = re.compile(
    "(?<!" + BT + ")(" + BT + "+)(?!" + BT + ").*?(?<!" + BT + r")\1(?!" + BT + ")",
    re.DOTALL,
)
PERCENT = re.compile(r"(?:%[0-9A-Fa-f]{2})+")


def unquote(text):
    """Decode percent-encoded UTF-8 bytes without importing network modules."""
    return PERCENT.sub(
        lambda m: bytes.fromhex(m.group().replace("%", "")).decode("utf-8", "replace"), text
    )


IO_REPARSE_TAG_SYMLINK = 0xA000000C
IO_REPARSE_TAG_MOUNT_POINT = 0xA0000003
RULES_PATH = Path(__file__).with_name("agent_rules.json")
COLLISION_RULES_PATH = Path(__file__).with_name("collision_rules.json")
COLLISION_EVIDENCE = {"official": "official", "single-agent": "derived", "none": "unknown"}


class FrontmatterError(ValueError):
    pass


def scalar(value, description=False):
    if not value or value.startswith("#"):
        return None
    if value.startswith("'"):
        match = re.fullmatch(r"'((?:[^']|'')*)'(?:[ \t]+#.*)?", value)
        if match:
            return match[1].replace("''", "'")
        raise FrontmatterError("invalid single-quoted scalar")
    if value.startswith('"'):
        try:
            decoded, end = json.JSONDecoder().raw_decode(value)
        except json.JSONDecodeError:
            raise FrontmatterError("invalid double-quoted scalar or unsupported YAML escape") from None
        if ((value[end:] and not re.fullmatch(r"[ \t]+#.*", value[end:]))
                or any(0xD800 <= ord(char) <= 0xDFFF for char in decoded)):
            raise FrontmatterError("invalid double-quoted scalar")
        return decoded
    if description and re.search(r"[ \t]#", value):
        raise FrontmatterError('quote the description to include " #"')
    value = re.split(r"[ \t]+#", value, maxsplit=1)[0].rstrip()
    if re.search(r":(?:[ \t]|$)", value):
        raise FrontmatterError("quote plain scalars containing a colon before whitespace or at the end")
    if value[0] in "!&*{}[],|>@%\x60" or re.match(r"[-?:](?:[ \t]|$)", value):
        raise FrontmatterError("unsupported YAML scalar or collection")
    if re.fullmatch(
        r"(?i:~|null|true|false|[+-]?(?:0x[0-9a-f]+|0o[0-7]+|"
        r"(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:e[+-]?[0-9]+)?|\.inf|\.nan))",
        value,
    ):
        return None
    return value


def block_scalar(lines, style, chomp):
    nonblank = [line for line in lines if line.strip()]
    indent = len(nonblank[0]) - len(nonblank[0].lstrip(" ")) if nonblank else 0
    if nonblank and (not indent or any(not line.startswith(" " * indent) for line in nonblank)):
        raise FrontmatterError("inconsistent block scalar indentation")
    content = [line[indent:] if line.strip() else "" for line in lines]
    parts = []
    previous = ""
    for i, line in enumerate(content):
        following = content[i + 1] if i + 1 < len(content) else ""
        separator = "\n"
        if style == ">" and following and not following.startswith((" ", "\t")):
            if line and not line.startswith((" ", "\t")):
                separator = " "
            elif not line and previous and not previous.startswith((" ", "\t")):
                separator = ""
        if line:
            previous = line
        parts.append(line + separator)
    result = "".join(parts)
    if chomp == "+":
        return result
    stripped = result.rstrip("\n")
    return stripped + "\n" if chomp == "" and stripped else stripped


def parse_metadata(lines):
    indent = None
    fields = {}
    for line in lines:
        if not line.strip():
            continue
        content = line.lstrip(" \t")
        current = len(line) - len(content)
        if "\t" in line[:current]:
            raise FrontmatterError("tab indentation in metadata")
        if content.startswith("#"):
            continue
        if indent is None:
            indent = current
        match = KEY.fullmatch(content.rstrip())
        if not current or current != indent or not match or match[1] in fields:
            raise FrontmatterError("invalid or duplicate metadata mapping entry")
        fields[match[1]] = scalar(match[2])
    return fields


def parse_frontmatter(text):
    """Read a flat YAML mapping with an optional metadata scalar mapping."""
    lines = text.replace("\r\n", "\n").split("\n")
    if lines[0].rstrip(" \t") != "---":
        raise FrontmatterError("missing opening frontmatter delimiter")
    end = next((i for i in range(1, len(lines)) if lines[i].rstrip(" \t") == "---"), None)
    if end is None:
        raise FrontmatterError("missing closing frontmatter delimiter")
    if any(re.search(r"[\x00-\x08\x0a-\x1f\x7f-\x84\x86-\x9f\ufffe\uffff]", line) for line in lines[1:end]):
        raise FrontmatterError("invalid control character in frontmatter")
    fields = {}
    i = 1
    while i < end:
        line = lines[i]
        i += 1
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        match = KEY.fullmatch(line.rstrip())
        if not match:
            raise FrontmatterError(f"line {i}: expected a top-level key and colon")
        key, value = match[1], match[2] or ""
        if key in fields:
            raise FrontmatterError(f"line {i}: duplicate key {key}")
        block = BLOCK.fullmatch(value)
        if block or (key == "metadata" and (not value or value.startswith("#"))):
            start = i
            while i < end and (not lines[i].strip() or lines[i].startswith((" ", "\t"))):
                i += 1
            if block:
                fields[key] = block_scalar(lines[start:i], *block.groups())
            else:
                fields[key] = parse_metadata(lines[start:i])
        else:
            fields[key] = scalar(value, description=key == "description")
    return fields


@dataclass(frozen=True)
class Skill:
    name: str
    description: str


def is_link(info):
    return stat.S_ISLNK(info.st_mode) or getattr(info, "st_reparse_tag", None) in (
        IO_REPARSE_TAG_SYMLINK, IO_REPARSE_TAG_MOUNT_POINT,
    )


def skill_directories(root):
    directories = []
    with os.scandir(root) as entries:
        for entry in entries:
            if entry.name.startswith("."):
                continue
            path = root / entry.name
            try:
                info = path.lstat()
            except OSError:
                continue
            if stat.S_ISDIR(info.st_mode) and not is_link(info):
                if len(directories) >= MAX_SKILLS:
                    raise ValueError(f"{root}: skill directory limit exceeded ({MAX_SKILLS})")
                directories.append(path)
    yield from sorted(directories, key=lambda path: path.name)


def has_entry(directory, name):
    with os.scandir(directory) as entries:
        return any(entry.name == name for entry in entries)


def read_input(path):
    """Check the opened file before reading and reject detectable concurrent changes."""
    if is_link(path.parent.lstat()):
        raise OSError(f"linked input directory: {path.parent}")
    before = path.lstat()
    if is_link(before) or not stat.S_ISREG(before.st_mode):
        raise OSError(f"expected a regular {path.name} file")

    def opener(name, flags):
        return os.open(name, flags | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))

    with open(path, "rb", opener=opener) as stream:
        opened = os.fstat(stream.fileno())
        if not stat.S_ISREG(opened.st_mode) or not os.path.samestat(before, opened):
            raise OSError(f"input changed before reading: {path}")
        data = stream.read(MAX_FILE_BYTES + 1)
        if len(data) > MAX_FILE_BYTES:
            raise ValueError(f"{path}: exceeds {MAX_FILE_BYTES} byte limit")
        after = path.lstat()
        if (is_link(path.parent.lstat()) or is_link(after) or not os.path.samestat(opened, after)
                or opened.st_size != len(data) or after.st_size != len(data)
                or opened.st_mtime_ns != after.st_mtime_ns):
            raise OSError(f"input changed while reading: {path}")
    return data.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")


def link_has_exact_case(root, path):
    parts = path.parts
    if parts[:len(root.parts)] == root.parts:
        current = root
        parts = parts[len(root.parts):]
    else:
        current = Path(path.anchor)
        parts = parts[1:]
    try:
        for part in parts:
            if part != ".." and not has_entry(current, part):
                return False
            current /= part
    except (FileNotFoundError, NotADirectoryError):
        return False
    return True


def matches_folder(name, directory):
    if name == directory.name:
        return True
    if name != directory.name.casefold():
        return False
    candidate = directory.with_name(name)
    try:
        return not is_link(candidate.lstat()) and candidate.samefile(directory)
    except OSError:
        return False


def relative_links(text):
    """Find relative link destinations outside fenced and inline code."""
    prose = []
    fence = None
    for line in text.splitlines():
        match = FENCE.match(line)
        if fence is not None:
            if (match and match[1][0] == fence[0] and len(match[1]) >= len(fence)
                    and not match[2].strip()):
                fence = None
        elif match and (match[1][0] == "~" or BT not in match[2]):
            yield from LINK.findall(INLINE_CODE.sub(" ", "\n".join(prose)))
            prose.clear()
            fence = match[1]
        else:
            prose.append(line)
    yield from LINK.findall(INLINE_CODE.sub(" ", "\n".join(prose)))


def lint_skill(directory):
    path = directory / "SKILL.md"
    try:
        if is_link(directory.lstat()) or not has_entry(directory, path.name):
            return None, [("file", "expected a regular SKILL.md file")]
        text = read_input(path)
        fields = parse_frontmatter(text)
    except FileNotFoundError:
        return None, [("file", "expected a regular SKILL.md file")]
    except OSError as exc:
        return None, [("file", str(exc))]
    except (FrontmatterError, UnicodeError) as exc:
        return None, [("frontmatter", str(exc))]
    name = fields.get("name")
    description = fields.get("description")
    issues = []
    if not isinstance(name, str) or not 1 <= len(name) <= 64 or not NAME.fullmatch(name):
        issues.append(("name", "use 1–64 lowercase ASCII letters, digits and single separating hyphens"))
    if isinstance(name, str) and not matches_folder(name, directory):
        issues.append(("folder", "name must match the enclosing folder"))
    if not isinstance(description, str) or not description.strip() or len(description) > DESCRIPTION_LIMIT:
        issues.append(("description", f"use a non-blank string of at most {DESCRIPTION_LIMIT} characters"))
    def link_issue(reason, rel):
        if len(issues) >= MAX_FINDINGS:
            raise ValueError(f"{path}: lint finding limit exceeded ({MAX_FINDINGS})")
        issues.append(("LINT-004", f"relative link {reason}: {rel}"))

    for rel in relative_links(text):
        try:
            root = directory.resolve()
            link = root / unquote(rel.split("#", 1)[0])
            target = link.resolve()
            if target != root and root not in target.parents:
                link_issue("escapes the skill directory", rel)
                continue
            exists = link_has_exact_case(root, link) and target.exists()
        except (OSError, RuntimeError, ValueError):
            link_issue("could not be resolved", rel)
            continue
        if not exists:
            link_issue("not found", rel)
    return (None if issues else Skill(name, description)), issues


def overlaps(skills, threshold):
    findings = []
    token_sets = [(skill.name, set(TOKEN.findall(skill.description.casefold()))) for skill in skills]
    for (left, a), (right, b) in combinations(token_sets, 2):
        shared = a & b
        union_size = len(a) + len(b) - len(shared)
        if shared and Fraction(len(shared), union_size) >= threshold:
            if len(findings) >= MAX_FINDINGS:
                raise ValueError(f"overlap finding limit exceeded ({MAX_FINDINGS})")
            findings.append({"skills": [left, right], "score": len(shared) / union_size,
                             "shared_tokens": sorted(shared)})
    return findings


def codex_location(prefix, name):
    """Model a literal installed path independently of the scanning host."""
    sep = "\\" if prefix.rfind("\\") > prefix.rfind("/") else "/"
    return sep.join((prefix.rstrip("/\\"), name, "SKILL.md"))


def simulate(skills, budget, entry_cap, *, location_prefix=None, descriptions=True):
    """Reserve complete headers before sharing space for optional text."""
    locations = None
    if location_prefix is None:
        headers = [len(f"- {s.name}: \n") for s in skills]
        separator = 0
    else:
        locations = [codex_location(location_prefix, s.name) for s in skills]
        headers = [len(f"- {s.name} (file: {path})\n") for s, path in zip(skills, locations)]
        separator = len(": ")
    requested = [len(s.description) + separator if descriptions else 0 for s in skills]
    demand = requested if entry_cap is None else [min(n, entry_cap + separator) for n in requested]
    remaining = budget
    selected = []
    for i, header in enumerate(headers):
        if header <= remaining:
            selected.append(i)
            remaining -= header

    allocations = {}
    order = sorted(selected, key=lambda i: (demand[i], i))
    for offset, i in enumerate(order):
        share = remaining // (len(order) - offset)
        # Do not allocate a colon and space without any description text.
        allocations[i] = min(share, demand[i]) if share > separator else 0
        remaining -= allocations[i]

    rows = []
    counts = {"included": 0, "truncated": 0, "dropped": 0}
    for i, skill in enumerate(skills):
        full = headers[i] + requested[i]
        used = headers[i] + allocations[i] if i in allocations else 0
        status = "dropped" if not used else "truncated" if used < full else "included"
        counts[status] += 1
        rows.append({"name": skill.name, "status": status, "full_chars": full, "listed_chars": used})
        if locations is not None:
            rows[-1]["location"] = locations[i]
    return {"total_chars": sum(row["listed_chars"] for row in rows),
            "requested_chars": sum(row["full_chars"] for row in rows), "counts": counts, "skills": rows}


def bounded_fraction(value):
    try:
        result = Fraction(value)
    except (ValueError, ZeroDivisionError):
        raise argparse.ArgumentTypeError("expected a number between 0 and 1") from None
    if not 0 <= result <= 1:
        raise argparse.ArgumentTypeError("expected a number between 0 and 1")
    return result


def nonnegative(value):
    result = int(value)
    if result < 0:
        raise argparse.ArgumentTypeError("expected a nonnegative integer")
    return result


def collisions(project_root, user_root, project_names=None):
    """Compare validated skill names across the project and user roots."""
    def names(root):
        result = set()
        for directory in skill_directories(root):
            skill, _ = lint_skill(directory)
            if skill is not None:
                result.add(skill.name)
        return result

    try:
        rules = json.loads(read_input(COLLISION_RULES_PATH))
    except FileNotFoundError:
        raise ValueError(f"missing collision rules file: {COLLISION_RULES_PATH}") from None
    if project_names is None:
        project_names = names(project_root)
    common = sorted(project_names & names(user_root))
    if len(common) * sum(not agent.startswith("_") for agent in rules) > MAX_FINDINGS:
        raise ValueError(f"collision finding limit exceeded ({MAX_FINDINGS})")
    return [
        {"skill": name, "agent": agent, "rule": "LINT-005", "collision": rule["collision"],
         "evidence": COLLISION_EVIDENCE[rule["evidence"]], "prototype_evidence": rule["evidence"]}
        for name in common
        for agent, rule in rules.items() if not agent.startswith("_")
    ]


def report(args, rules):
    skills, issues = [], []
    for directory in skill_directories(args.skills_dir):
        skill, findings = lint_skill(directory)
        if len(issues) + len(findings) > MAX_FINDINGS:
            raise ValueError(f"lint finding limit exceeded ({MAX_FINDINGS})")
        for rule, message in findings:
            if len(message) > MAX_MESSAGE_CHARS:
                message = message[:MAX_MESSAGE_CHARS - 3] + "..."
            issues.append({"skill": directory.name, "rule": rule, "message": message})
        if skill:
            skills.append(skill)

    agents = {}
    for agent in args.agent or sorted(rules):
        rule = rules[agent]
        budget = getattr(args, agent.replace("-", "_") + "_budget_chars", None)
        basis = "override"
        if agent == "codex" and args.codex_max_context_tokens is not None:
            tokens = min(args.codex_max_context_tokens, rule["max_context_tokens_cap"])
            budget = tokens * args.chars_per_token
            basis = f"skills.max_context_tokens = {tokens}"
            if tokens < args.codex_max_context_tokens:
                basis += f" (capped from {args.codex_max_context_tokens})"
        if budget is None and args.context_tokens:
            budget = args.context_tokens * args.chars_per_token * rule["context_percent"] // 100
            basis = "context estimate"
        if budget is None:
            budget = rule["unknown_context_chars"]
            basis = "profile fallback without a supplied context size" if budget is not None else "context required"
        cap = rule["entry_cap_chars"]
        cap_overridden = agent == "claude-code" and args.claude_entry_cap_chars is not None
        if cap_overridden:
            cap = args.claude_entry_cap_chars
        estimate = {
            "rule": rule, "budget_basis": basis, "budget_chars": budget, "entry_cap_chars": cap,
            "entry_cap_overridden": cap_overridden,
        }
        prefix = None
        descriptions = True
        if agent == "codex":
            prefix = args.codex_location_prefix or rule["assumed_location_prefix"]
            descriptions = args.codex_descriptions
            estimate.update(location_prefix=prefix, location_prefix_assumed=args.codex_location_prefix is None,
                            descriptions_listed=descriptions)
        simulation = None
        if budget is not None:
            simulation = simulate(skills, budget, cap, location_prefix=prefix, descriptions=descriptions)
            if agent == "codex" and simulation["counts"]["dropped"]:
                estimate["warning"] = "Some skills may be omitted because their names and locations do not fit."
        estimate["simulation"] = simulation
        agents[agent] = estimate
    result = {"issues": issues, "agents": agents, "overlaps": overlaps(skills, args.overlap_threshold),
            "context_tokens": args.context_tokens or None, "chars_per_token": args.chars_per_token,
            "overlap_threshold": float(args.overlap_threshold), "allocation_evidence": "Estimate based on the local allocation model",
            "overlap_evidence": "Estimate based on token-set similarity", "description_limit_evidence": "PARTIAL"}
    if args.user_root is not None:
        result["collisions"] = collisions(args.skills_dir, args.user_root, {s.name for s in skills})
    return result


def configure_output_streams():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")


def print_report(result):
    configure_output_streams()
    for issue in result["issues"]:
        print("{skill}: {rule}: {message}".format(**issue))
    print(f'{len(result["issues"])} lint finding(s)')
    print("Listing estimates based on bundled budget rules")
    for agent, estimate in result["agents"].items():
        print(f'{agent} [{estimate["rule"]["evidence"]}] ({estimate["budget_basis"]})')
        simulation = estimate["simulation"]
        if simulation is None:
            print("  Supply context tokens or an explicit character budget.")
            continue
        if agent == "codex":
            if estimate["descriptions_listed"]:
                print("  Codex CLI with descriptions enabled (also models 0.175.0).")
            else:
                print("  Codex CLI 0.176.0+ lists names and locations only. Descriptions are not listed by default.")
            source = "assumed" if estimate["location_prefix_assumed"] else "supplied"
            print(f'  Location prefix ({source}): {estimate["location_prefix"]}')
        cap = estimate["entry_cap_chars"]
        cap_text = "" if cap is None else f", description cap {cap}"
        print(f'  {simulation["total_chars"]}/{estimate["budget_chars"]} chars listed '
              f'({simulation["requested_chars"]} before limits{cap_text})')
        print("  {included} included, {truncated} truncated, {dropped} dropped".format(**simulation["counts"]))
        if estimate.get("warning"):
            print(f'  Warning: {estimate["warning"]}')
        for row in simulation["skills"]:
            print("  {name}: {status} ({listed_chars}/{full_chars} chars)".format(**row))
    for pair in result["overlaps"]:
        print(f'Overlap advice based on shared tokens: {" / ".join(pair["skills"])} ({pair["score"]:.3f}) '
              f'shared tokens: {", ".join(pair["shared_tokens"])}')
    if "collisions" in result:
        for finding in result["collisions"]:
            print("{rule} {skill}: {agent}: {collision} "
                  "[evidence: {evidence}, prototype: {prototype_evidence}]".format(**finding))
        print(f'{len(result["collisions"])} collision finding(s)')


def main(argv=None):
    configure_output_streams()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skills_dir", type=Path)
    parser.add_argument("--context-tokens", type=nonnegative, default=0, help="0 uses the profile without a supplied context size")
    parser.add_argument("--chars-per-token", type=nonnegative, default=4)
    parser.add_argument("--agent", choices=("claude-code", "codex"), action="append")
    parser.add_argument("--claude-code-budget-chars", type=nonnegative)
    parser.add_argument("--claude-entry-cap-chars", type=nonnegative, help="Claude Code description cap")
    parser.add_argument("--codex-descriptions", action="store_true",
                        help="include descriptions as in Codex CLI 0.175.0 or with omit_skill_descriptions = false "
                             "(0.176.0+ lists only names and locations by default)")
    parser.add_argument("--codex-location-prefix", metavar="DIR",
                        help="installed skills directory used to estimate DIR/NAME/SKILL.md")
    codex_budget = parser.add_mutually_exclusive_group()
    codex_budget.add_argument("--codex-budget-chars", type=nonnegative, help="simulation budget in characters")
    codex_budget.add_argument("--codex-max-context-tokens", type=nonnegative,
                              help="model skills.max_context_tokens (positive, capped at 10,000 tokens)")
    parser.add_argument("--overlap-threshold", type=bounded_fraction, default=Fraction(3, 5))
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--user-root", type=Path, help="compare against this user skill directory for all collision agents")
    parser.add_argument("--strict", action="store_true", help="fail on truncation, dropped skills or reported collisions")
    args = parser.parse_args(argv)
    if not args.chars_per_token:
        parser.error("--chars-per-token must be positive")
    if args.codex_max_context_tokens == 0:
        parser.error("--codex-max-context-tokens must be positive")
    if args.codex_location_prefix is not None and (
            not args.codex_location_prefix.strip() or not args.codex_location_prefix.isprintable()):
        parser.error("--codex-location-prefix must be a nonblank printable path")
    try:
        rules = json.loads(read_input(RULES_PATH))
        result = report(args, rules)
    except (OSError, ValueError) as exc:
        if args.json:
            print(json.dumps({"error": str(exc)}, indent=2))
        else:
            print(f"descbudget: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        print_report(result)
    if args.strict:
        if result.get("collisions"):
            return 1
        for estimate in result["agents"].values():
            simulation = estimate["simulation"]
            if simulation and (simulation["counts"]["truncated"] or simulation["counts"]["dropped"]):
                return 1
    return 1 if result["issues"] else 0


if __name__ == "__main__":
    sys.exit(main())

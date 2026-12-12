# Security policy

Use [GitHub private vulnerability reporting](https://github.com/QidarSarhan/descbudget/security/advisories/new). Include your operating system, Python version and a minimal synthetic example.

The CLI treats scanned files as data. It reads `SKILL.md` and the bundled budget rules, and sends findings to stdout or stderr. It uses no network, telemetry, subprocesses or dynamic code execution. Reports can contain directory names and words extracted from descriptions.

# Security policy

Please do not open a public issue. Use GitHub's private reporting: open the **Security** tab of https://github.com/QidarSarhan/descbudget and choose **Report a vulnerability**. Include your operating system, Python version and the smallest FICTIONAL reproducer. No independent security review has been done.

The CLI treats scanned files as data. It reads `SKILL.md` and the bundled budget rules, and sends findings to stdout or stderr. It uses no network, telemetry, subprocesses or dynamic code execution. Reports can contain directory names and words extracted from descriptions.

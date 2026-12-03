# Security

ContextForge does not execute repository files or make network calls. Selected file contents are written to the requested JSON output or stdout.

- Review generated bundles before sending them to any model or third party.
- Filename exclusions are heuristic and do not detect secrets embedded in ordinary files.
- Do not commit bundles containing confidential code or credentials.
- Report vulnerabilities using GitHub's private security reporting when available.

This MVP has not had an external security audit.

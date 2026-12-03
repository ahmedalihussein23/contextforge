# ContextForge

ContextForge is a local Python CLI for selecting a small, reviewable set of repository files for an AI coding task. It uses deterministic lexical matching, exact UTF-8 byte accounting, ignore patterns, and conservative path-based exclusions for common credential files.

## Why it exists

Repository packers can make it easy to include too much source. ContextForge exposes a simple baseline that makes the selection rule and byte budget visible before a bundle is passed to any model. It complements the earlier TokenBrain skill by providing executable selection logic rather than prompt instructions.

## Features

- Ranks candidate files by exact query-term occurrences, with path matches weighted for relevance.
- Applies an explicit byte budget and reports omitted-file reasons.
- Excludes common generated folders, symlinks, binary extensions, oversized files, and likely credential filenames such as `.env*`, `credentials.json`, and private keys.
- Produces JSON that a developer or downstream tool can inspect before use.
- Does not execute code, call an LLM, or send repository contents over the network.

## Install

Python 3.11+; no runtime dependencies.

```bash
python -m venv .venv
# activate the environment for your OS, then:
python -m pip install .
```

## Quick start

```bash
contextforge ./my-repository \
  --query "model routing fallback retry" \
  --budget-bytes 12000 \
  --ignore "data/**" \
  --output context-bundle.json
```

Or run from a source checkout:

```bash
python -m contextforge.cli ./my-repository --query "database connection" --budget-bytes 8000
```

The budget is in bytes, not tokens. Token counts vary by tokenizer and are intentionally not estimated here. Review the output before sending it to an external model.

## Output

The JSON response includes selected file paths and text, byte counts, lexical relevance scores, skipped paths with reasons, and an explicit note that byte sizes are not token measurements.

## Comparison and differentiation

Repomix and similar repository packers focus on packaging repository content. ContextForge's MVP is narrower: it selects files by a task query, enforces a hard byte budget, and explains path exclusions and budget omissions. It does not provide AST-aware dependency graphs, semantic search, or benchmarked relevance. No head-to-head quality or token-saving advantage has been measured.

## Safety and limitations

Path exclusions reduce accidental inclusion but are not a secret scanner. Secrets embedded in ordinary source files may still be selected. Use an established secret scanner and review the bundle before sharing. `.gitignore` semantics are not currently implemented; provide `--ignore` patterns for project-specific exclusions. Selection is lexical, not semantic. No token savings or relevance improvements are claimed.

## Tests

```bash
python -m unittest discover -s tests -v
```

Tests cover relevance ordering, byte accounting, sensitive-name exclusions, generated folders, custom ignore patterns, and invalid inputs. They use temporary local fixtures.

## License

MIT; see [LICENSE](LICENSE).

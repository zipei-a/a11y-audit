# Contributing to a11y-audit

Thanks for your interest in improving accessibility tooling. Contributions are welcome.

## How to contribute

1. Fork the repository
2. Create a feature branch: `git checkout -b my-feature`
3. Make your changes
4. Run the checker against the examples: `python3 scripts/audit.py examples/`
5. Commit with a clear message
6. Open a pull request

## What we're looking for

- **New deterministic checks** with low false-positive rates. Every check should map to a specific WCAG success criterion.
- **Corrections to criterion mappings** if you spot an error.
- **Better framework support** — if you find a JSX/Vue/Svelte edge case the checker misses.
- **Documentation improvements** — clearer explanations, better examples.

## Code guidelines

- Zero dependencies. The checker must work with Python 3 standard library only.
- Keep the script self-contained in a single file.
- Every finding must include: severity, WCAG criterion, file, line, element snippet, problem description, and fix suggestion.

## Reporting issues

When reporting a bug, please include:
- The input file (or a minimal reproduction)
- Expected behavior
- Actual behavior
- Python version

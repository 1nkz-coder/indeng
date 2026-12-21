# Contributing to indeng

Thank you for your interest in improving indeng.

## Development setup

```bash
git clone https://github.com/1nkz-coder/indeng.git
cd indeng
python -m pip install -e ".[dev]"
pytest
```

## Guidelines

- State the time unit and the allowance basis in every docstring.
- Every new function needs a test against an analytical result, an
  independent numerical check or a published worked example. Cite the source
  of any data or correlation in the docstring.
- Run `ruff check src tests examples` and `mypy src/indeng` before
  opening a pull request.
- Add an entry to `CHANGELOG.md`.

## Reporting issues

Please include a minimal example, the expected result (with its source) and
the result indeng gives.

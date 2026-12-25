<div align="center">

<img src="assets/banner.svg" alt="TokenCostLedgerLab · Reconcile model usage from explicit prices without API calls." width="100%">

**Reconcile model usage from explicit prices without API calls.**

<img src="assets/badges.svg" alt="Python 3.11+, no dependencies, v0.1.0, Ruff 0.17.8, 0BSD" height="22">

**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/TokenCostLedgerLab/actions/workflows/ci.yml)

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

</div>

## Why TokenCostLedgerLab?

- Cached tokens are billed twice.
- A model lacks a rate.
- A batch crosses the spending limit.

<img src="assets/concept.svg" alt="Compare clean and flagged examples · unknown_models" width="100%">

## Quick start

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python tokencostledgerlab.py examples/clean.json
python -m pip install .
tokencostledgerlab examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
tokencostledgerlab examples/flagged.json
```

<img src="assets/demo.svg" alt="TokenCostLedgerLab terminal output for both fixtures, exit codes 0 and 1" width="100%">

## How it works

An API budget audit should distinguish cached input, uncached input and output and expose unknown rates instead of silently charging zero.

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

```python
import json
from pathlib import Path
from tokencostledgerlab import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["records"][0]["model"] = "unknown"
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

Expected summary

```json
{
  "requests": 1,
  "tokens": 1100000,
  "known_cost_usd": "0",
  "unknown_models": 1
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
tokencostledgerlab examples/clean.json --json > report.json
```

## Input and output

rates: model -> input/cached/output USD per million tokens (decimal strings). records: model, input_tokens, cached_tokens, output_tokens (nonnegative integers); optional budget_usd.

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `rates` | object (1) | object (0) |
| `records` | array (1) | array (1) |
| `budget_usd` | `2` | — |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `requests` | `1` | `1` |
| `tokens` | `1100000` | `110` |
| `known_cost_usd` | `1.65` | `0` |
| `unknown_models` | `0` | `1` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
tokencostledgerlab [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

Uses user-provided rates, not live vendor pricing. Omits taxes, minimum charges and bill-specific adjustments.

## Development

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)

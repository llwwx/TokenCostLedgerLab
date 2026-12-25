# TokenCostLedgerLab

**Reconcile model usage from explicit prices without API calls.**

![Actual fixture results](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Input examples](examples/) · [Tests](tests/) · [License](LICENSE)

## Why

An API budget audit should distinguish cached input, uncached input and output and expose unknown rates instead of silently charging zero.

## Quick start

Python 3.11+, no runtime dependencies, GPU, API keys, or network calls.

```bash
python -m pip install .
tokencostledgerlab examples/clean.json
tokencostledgerlab examples/flagged.json --json
```

Or run without installing: `python tokencostledgerlab.py examples/clean.json`.

## Input contract

rates: model -> input/cached/output USD per million tokens (decimal strings). records: model, input_tokens, cached_tokens, output_tokens (nonnegative integers); optional budget_usd. See [clean](examples/clean.json) and [flagged](examples/flagged.json).
The analysis API returns a JSON-serializable report with `schema_version`, `ok`, `summary`, and `details`.

```python
import json
from pathlib import Path
from tokencostledgerlab import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["summary"])
```

## Real outputs (synthetic inputs)

### Clean fixture

```text
requests: 1
tokens: 1100000
known_cost_usd: 1.65
unknown_models: 0
exit: 0
```
### Flagged fixture

```text
requests: 1
tokens: 110
known_cost_usd: 0
unknown_models: 1
exit: 1
```


Exit codes: **0** means policy passed, **1** means valid input flagged a policy failure, **2** means invalid input.
Use `--json` for automation; reports are also committed in `examples/`.

## Limits

Uses user-provided rates, not live vendor pricing. Omits taxes, minimum charges and bill-specific adjustments.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

The workflow tests Linux, Windows, and macOS after installing a built wheel. See [CONTRIBUTING](CONTRIBUTING.md).
No remote services or physical devices are required. Licensed 0BSD.

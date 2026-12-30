[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/TokenCostLedgerLab/actions/workflows/ci.yml)

<img src="assets/banner.zh-CN.svg" alt="TokenCostLedgerLab · 总额有余，模型却已超支" width="100%">

**按普通输入、缓存输入和输出费率核算词元成本，即使总额合规也能发现单个模型超支。**

[快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

## 一分钟试跑

样例请求费用为 1.65 美元，低于 2 美元的总预算。但本地模型单独限额为 1.60 美元，余额为 −0.05 美元。

在仓库根目录用 Python 3.11 或更高版本运行

```bash
python tokencostledgerlab.py examples/budgets.json --json
```

[输入](examples/budgets.json) → [完整报告](examples/budgets.report.json)，`REVIEW`，退出码 `1`。

<img src="assets/concept.zh-CN.svg" alt="local 模型花费 1.65 美元。总预算还剩 0.35 美元，模型自身却超出 0.05 美元。" width="100%">

> 单独核对模型额度。缓存输入已包含在输入总数中，只按缓存费率计费一次。

<details>
<summary>查看 JSON 示例</summary>

报告中的 `summary`

```json
{"requests":1,"tokens":1100000,"known_cost_usd":"1.65","unknown_models":0,"over_budget_models":1}
```

</details>

## 怎样核对各模型余额

在 `model_budgets_usd` 中给每个模型填写非负十进制字符串。`details.model_budgets` 中的余额为该模型限额减去其已计价请求的总额。恰好为零时通过。没有请求的模型保留全部预算。若已使用的模型缺少费率，余额和 `exceeded` 均为 `null`，报告需要复核。

总预算和逐模型预算独立检查。缓存词元已包含在输入中。计算使用独立的 100 位十进制上下文，无法精确表示时拒绝出具舍入后的判定。费率以每百万词元计。样例使用虚构价格，不含账单调整。

## 为什么用 TokenCostLedgerLab

- 缓存词元重复计费。
- 某个模型没有费率。
- 批次费用超过预算。

## 工作原理

把已缓存输入、未缓存输入和输出分开计费。缺少模型费率时，报告会列出相应模型并要求复核。`known_cost_usd` 仅汇总可以计价的部分。

## 快速开始

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python tokencostledgerlab.py examples/clean.json
python -m pip install .
tokencostledgerlab examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
tokencostledgerlab examples/flagged.json
```

<img src="assets/demo.zh-CN.svg" alt="TokenCostLedgerLab 终端实录，clean.json 退出码 0，flagged.json 退出码 1" width="100%">

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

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

预期摘要

```json
{
  "requests": 1,
  "tokens": 1100000,
  "known_cost_usd": "0",
  "unknown_models": 1
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
tokencostledgerlab examples/clean.json --json > report.json
```

## 输入与输出

`rates` 按模型提供 `input`、`cached` 和 `output` 三种每百万词元美元单价，建议使用十进制字符串。`records` 的每项包含 `model` 和三个非负整数 `input_tokens`、`cached_tokens`、`output_tokens`。可用 `budget_usd` 指定总预算。

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `rates` | 对象 (1) | 对象 (0) |
| `records` | 数组 (1) | 数组 (1) |
| `budget_usd` | `2` | — |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `requests` | `1` | `1` |
| `tokens` | `1100000` | `110` |
| `known_cost_usd` | `1.65` | `0` |
| `unknown_models` | `0` | `1` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
tokencostledgerlab [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

单价由调用方提供，不查询服务商实时报价。估算不含税费、最低收费和账单中的专项调整。

## 开发验证

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，仅用标准库，版本 0.1.0，0BSD" width="490">

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)

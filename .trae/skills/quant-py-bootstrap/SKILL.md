---
name: "quant-py-bootstrap"
description: "初始化 Python 量化交易工程结构与基础工具链。用户提出“初始化量化项目/搭环境/建目录与配置/装依赖”时调用。"
---

# Python 量化工程初始化

用于初始化一个干净、可复现的 Python 量化交易工作区，默认面向 A 股日线研究：研究 → 回测 →（可选）实盘。

## 触发场景

- 用户希望“用 Python 初始化/开始一个量化项目”
- 需要建立虚拟环境/依赖、目录结构、基础配置
- 需要为小型 Python 代码库接好测试/格式化/质量检查（如 pytest）

## 默认原则

- 除非用户明确指定框架，否则优先标准库 + 最小依赖
- 不在代码或可提交文件里写入任何密钥（Token/API Key），使用环境变量或本地不入库配置

## 典型工程结构

- `pyproject.toml` (preferred) or `requirements.txt`
- `src/`：核心包（数据层/回测层/指标层）
- `data/`：本地数据（raw/cache/results），并配置忽略提交
- `notebooks/`：研究分析（可选）
- `tests/`：核心逻辑单测

## 建议最小依赖

- 研究分析：`numpy`、`pandas`、`matplotlib`
- 数据落盘：`pyarrow`（Parquet），`python-dotenv`（可选）
- 测试：`pytest`

额外依赖（如 `akshare`/`tushare`/`backtrader`/`vectorbt`）仅在确认数据源与回测风格后再添加。

## 命令示例

Virtualenv:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -U pip
```

Install deps:

```bash
pip install numpy pandas matplotlib pyarrow pytest
```

## 验收清单

- 代码包可正常导入（选定可复现的导入/安装方式）
- `pytest` 能运行并发现测试
- `data/` 等大文件目录已配置不入库

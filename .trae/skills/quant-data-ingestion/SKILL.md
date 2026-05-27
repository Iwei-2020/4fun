---
name: "quant-data-ingestion"
description: "用 Python 搭建行情数据获取/清洗/校验/缓存管道（默认 A 股日线）。用户提出“拉历史行情/做数据层/标准化 OHLCV/复权与交易日历”时调用。"
---

# 行情数据管道（A 股日线）

面向量化工作流的数据层：拉取 → 标准化 → 校验 → 缓存落盘 →（可选）数据版本管理。

## 触发场景

- 用户需要 A 股日线历史行情（OHLCV/成交额/换手率等）
- 需要可重复运行的数据管道与本地缓存（CSV/Parquet）
- 需要处理代码格式、交易日历、停复牌、复权、涨跌停等数据口径问题

## 关键决策（默认给出可落地选择）

- 标的范围：全市场/沪深300/中证500/自选池？
- 频率：默认日线（`1d`）
- 数据源（A 股常见选项）：
  - `akshare`：开箱即用，适合学习与原型；稳定性与字段口径需自行校验
  - `tushare`：需 Token；接口体系完整，适合更严肃的数据层
  - 其他：聚宽/米筐/券商/付费数据（通常需要密钥）
- 存储：Parquet；按 `source/market/freq/symbol/` 分区，文件按日期范围切分

## 标准数据契约（建议）

输出 DataFrame（或写入 Parquet）建议满足：

- Index：交易日期（`DatetimeIndex`），推荐 `Asia/Shanghai` 且仅对齐交易日
- 必备列：`open, high, low, close, volume`
- A 股常用扩展列：`amount`（成交额）、`turnover`（换手率）、`adj_factor`（复权因子，可选）
- 元信息：`symbol, market, freq, source, start, end, adjust`（不写进表也可写到旁路 json）

## 校验规则（建议至少做这些）

- 交易日期严格递增、无重复
- 价格/成交量不为负
- 停牌/缺失处理策略明确（保留缺口 vs 补齐），不要默认前复权后再随意填充
- 涨跌停约束可选校验：日内 `high/low` 合理、`close` 落在区间内

## 缓存策略

- 文件命名确定性：`symbol=...__freq=1d__adjust=...__from=...__to=....parquet`
- 支持“增量刷新”：只重拉最近 N 个交易日覆盖写入
- Token/API Key 不进代码库与可提交文件

## 示例骨架（Pandas + Parquet）

```python
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd


@dataclass(frozen=True)
class DatasetKey:
    source: str
    symbol: str
    freq: str


def normalize_ohlcv(df: pd.DataFrame, tz: str = "Asia/Shanghai") -> pd.DataFrame:
    df = df.copy()
    df.columns = [c.lower() for c in df.columns]
    df = df[["open", "high", "low", "close", "volume"]]
    df.index = pd.to_datetime(df.index).tz_localize(tz, nonexistent="shift_forward", ambiguous="NaT")
    return df


def save_parquet(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(path)
```

## 验收清单

- fetch / normalize / cache-load 三段职责清晰
- 同一时间窗口重复运行结果一致（幂等）
- 复权口径、交易日历、停牌处理在接口层就固定下来

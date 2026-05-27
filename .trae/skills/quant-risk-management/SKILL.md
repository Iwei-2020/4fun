---
name: "quant-risk-management"
description: "为量化策略加入风控、仓位管理与组合约束（默认 A 股日线）。用户提出“怎么控回撤/怎么做仓位/风险限制/风控指标”时调用。"
---

# 风险管理与仓位控制（A 股日线）

设计并实现独立于策略信号的风控层：仓位规模、暴露约束、监控与压力测试。

## 触发场景

- 用户问如何设置仓位/控制回撤
- 需要风险限制（最大仓位、行业暴露、组合杠杆/净敞口等）
- 需要止损/波动率目标/熔断（kill-switch）等规则

## 常用风控（可落地默认值）

- 仓位规模：
  - 固定权益比例
  - 波动率目标（按滚动波动缩放仓位）
  - 组合层的风险平价/等风险贡献
- 组合约束：
  - 单票最大仓位
  - 行业/主题最大暴露
  - 最大回撤/最大单日亏损
  - 连续亏损后的冷却期
- A 股日线特有约束（可选）：
  - 涨停无法买入、跌停无法卖出（会改变回撤分布）
  - 停牌与复牌跳空风险（需要单独的缺失与持仓估值处理）

## 指标与监控

- 滚动波动率、Beta（若提供基准）
- VaR（历史法即可）与 ES（Expected Shortfall）
- 回撤序列与水下时间（underwater time）

## 波动率目标示例

```python
from __future__ import annotations

import numpy as np
import pandas as pd


def vol_target_weights(
    returns: pd.DataFrame,
    target_ann_vol: float = 0.15,
    vol_lookback: int = 20,
    periods_per_year: int = 252,
) -> pd.DataFrame:
    vol = returns.rolling(vol_lookback).std() * np.sqrt(periods_per_year)
    w = (target_ann_vol / vol).replace([np.inf, -np.inf], np.nan).fillna(0.0)
    w = w.clip(0.0, 3.0)
    w = w.div(w.abs().sum(axis=1).replace(0.0, np.nan), axis=0).fillna(0.0)
    return w
```

## 验收清单

- 风控阈值集中配置，便于回测与实盘一致
- 下单前风控校验 + 成交/估值后风控监控
- 回测可量化风控对收益与回撤的影响（而不是“看起来更稳”）

---
name: "quant-backtesting"
description: "实现策略回测（向量化或事件驱动），包含成本/滑点/指标（默认 A 股日线）。用户提出“回测策略/对比策略/做回测框架/加入手续费与规则”时调用。"
---

# 策略回测（A 股日线）

把策略想法变成可重复、可解释的回测：清晰的交易规则、成本假设与评价指标。

## 触发场景

- 用户要回测某个策略（均线、RSI、因子、动量、网格等）
- 需要输出绩效指标（年化、夏普、最大回撤、换手等）
- 需要加入手续费/印花税/滑点，以及更贴近 A 股的成交规则

## 选择回测风格

- 向量化（pandas/numpy）：适合日线信号 + 按 bar 执行，开发快、性能好
- 事件驱动：适合更复杂的订单撮合（限价/分笔/部分成交/盘中逻辑）

默认从向量化开始；只有在需要限价单、盘中逻辑或更真实撮合时再升级到事件驱动。

## 最小模型组件

- 信号层：`target_position`（目标仓位）或 `orders`（订单流）
- 成交层：收盘成交 / 次日开盘成交（A 股日线常用）
- 成本层：佣金 + 过户费（如适用）+ 印花税（卖出）+ 滑点
- 组合层：现金、持仓、市值、净值曲线

## 常见陷阱

- 未来函数（用到了未来数据）
- 幸存者偏差（忽略退市/停牌样本）
- 过拟合与数据挖掘（反复调参直到“看起来有效”）
- 忽略成本/滑点（显著高估收益）

## A 股日线默认交易假设（可按需调整）

- 方向：默认仅做多（不考虑融券做空）
- 交易制度：T+1（买入后次日才能卖出）
- 一手规则：股票通常 100 股整数倍（如做股数级别回测需加入）
- 涨跌停：可选加入“涨停买不到/跌停卖不出”的约束（影响很大）

## 向量化模板（目标仓位）

```python
from __future__ import annotations

import numpy as np
import pandas as pd


def backtest_target_position(
    close: pd.Series,
    target_pos: pd.Series,
    fee_bps: float = 1.0,
    slippage_bps: float = 1.0,
) -> pd.DataFrame:
    close = close.astype("float64")
    target_pos = target_pos.reindex(close.index).fillna(0.0).clip(-1.0, 1.0)

    ret = close.pct_change().fillna(0.0)
    pos = target_pos.shift(1).fillna(0.0)
    gross = pos * ret

    turnover = (target_pos - target_pos.shift(1).fillna(0.0)).abs()
    cost = turnover * (fee_bps + slippage_bps) / 1e4

    net = gross - cost
    equity = (1.0 + net).cumprod()

    return pd.DataFrame(
        {
            "ret": ret,
            "pos": pos,
            "gross": gross,
            "cost": cost,
            "net": net,
            "equity": equity,
        }
    )
```

## 指标清单

- 收益：总收益、年化收益（CAGR）
- 风险：波动率、最大回撤、Calmar
- 风险调整：Sharpe/Sortino
- 交易维度：换手率；如是交易级回测再算胜率、持仓周期等

## 验收清单

- 回测把关键假设显式化（成交规则、成本、调仓频率）
- 输出净值曲线 + 指标 + 中间序列（方便定位问题）

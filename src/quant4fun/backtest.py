from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class BacktestParams:
    fee_bps: float = 1.0
    slippage_bps: float = 1.0
    stamp_duty_bps_sell: float = 10.0
    periods_per_year: int = 252


def backtest_target_position(
    close: pd.Series,
    target_pos: pd.Series,
    *,
    params: BacktestParams | None = None,
) -> pd.DataFrame:
    params = params or BacktestParams()
    close = close.astype("float64")
    target_pos = target_pos.reindex(close.index).fillna(0.0).clip(-1.0, 1.0)

    ret = close.pct_change().fillna(0.0)
    pos = target_pos.shift(1).fillna(0.0)
    gross = pos * ret

    prev_target = target_pos.shift(1).fillna(0.0)
    delta = target_pos - prev_target
    turnover = delta.abs()
    sell_turnover = (-delta).clip(lower=0.0)

    trading_cost = turnover * (params.fee_bps + params.slippage_bps) / 1e4
    stamp_cost = sell_turnover * params.stamp_duty_bps_sell / 1e4
    cost = trading_cost + stamp_cost

    net = gross - cost
    equity = (1.0 + net).cumprod()

    return pd.DataFrame(
        {
            "ret": ret,
            "target_pos": target_pos,
            "pos": pos,
            "gross": gross,
            "trading_cost": trading_cost,
            "stamp_cost": stamp_cost,
            "cost": cost,
            "net": net,
            "equity": equity,
            "turnover": turnover,
        }
    )


def drawdown_series(equity: pd.Series) -> pd.Series:
    peak = equity.cummax()
    return equity / peak - 1.0


def compute_metrics(
    equity: pd.Series,
    net_returns: pd.Series,
    *,
    periods_per_year: int = 252,
) -> dict[str, float]:
    equity = equity.dropna()
    net_returns = net_returns.reindex(equity.index).fillna(0.0)
    if equity.empty:
        return {}

    n = max(len(equity) - 1, 1)
    total_return = float(equity.iloc[-1] - 1.0)
    cagr = float(equity.iloc[-1] ** (periods_per_year / n) - 1.0)

    vol = float(net_returns.std(ddof=0) * np.sqrt(periods_per_year))
    mean = float(net_returns.mean() * periods_per_year)
    sharpe = float(mean / vol) if vol > 0 else 0.0

    dd = drawdown_series(equity)
    mdd = float(dd.min())
    calmar = float(cagr / abs(mdd)) if mdd < 0 else 0.0

    return {
        "total_return": total_return,
        "cagr": cagr,
        "vol": vol,
        "sharpe": sharpe,
        "max_drawdown": mdd,
        "calmar": calmar,
    }

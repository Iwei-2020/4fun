from __future__ import annotations

import numpy as np
import pandas as pd


def vol_target_weights(
    returns: pd.DataFrame,
    *,
    target_ann_vol: float = 0.15,
    vol_lookback: int = 20,
    periods_per_year: int = 252,
    max_leverage: float = 3.0,
) -> pd.DataFrame:
    vol = returns.rolling(vol_lookback).std(ddof=0) * np.sqrt(periods_per_year)
    w = (target_ann_vol / vol).replace([np.inf, -np.inf], np.nan).fillna(0.0)
    w = w.clip(0.0, max_leverage)
    denom = w.abs().sum(axis=1).replace(0.0, np.nan)
    w = w.div(denom, axis=0).fillna(0.0)
    return w


def drawdown_series(equity: pd.Series) -> pd.Series:
    peak = equity.cummax()
    return equity / peak - 1.0


def max_drawdown(equity: pd.Series) -> float:
    dd = drawdown_series(equity)
    return float(dd.min()) if not dd.empty else 0.0

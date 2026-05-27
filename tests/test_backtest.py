import pandas as pd

from quant4fun.backtest import BacktestParams, backtest_target_position, compute_metrics


def test_backtest_target_position_shapes() -> None:
    close = pd.Series([10.0, 11.0, 10.5, 12.0], index=pd.date_range("2024-01-01", periods=4))
    target = pd.Series([0.0, 1.0, 1.0, 0.0], index=close.index)
    out = backtest_target_position(close, target, params=BacktestParams(fee_bps=0.0, slippage_bps=0.0, stamp_duty_bps_sell=0.0))
    assert len(out) == len(close)
    assert {"equity", "net", "pos", "target_pos"}.issubset(out.columns)


def test_compute_metrics_non_empty() -> None:
    close = pd.Series([10.0, 11.0, 12.0, 13.0], index=pd.date_range("2024-01-01", periods=4))
    target = pd.Series([1.0, 1.0, 1.0, 1.0], index=close.index)
    out = backtest_target_position(close, target)
    m = compute_metrics(out["equity"], out["net"])
    assert "cagr" in m

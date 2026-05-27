import pandas as pd

from quant4fun.risk import drawdown_series, max_drawdown, vol_target_weights


def test_drawdown() -> None:
    equity = pd.Series([1.0, 1.2, 1.1, 1.3], index=pd.date_range("2024-01-01", periods=4))
    dd = drawdown_series(equity)
    assert dd.min() <= 0
    assert max_drawdown(equity) <= 0


def test_vol_target_weights() -> None:
    r = pd.DataFrame(
        {
            "A": [0.0, 0.01, -0.005, 0.002, 0.003],
            "B": [0.0, 0.005, -0.002, 0.001, 0.0],
        },
        index=pd.date_range("2024-01-01", periods=5),
    )
    w = vol_target_weights(r, vol_lookback=2)
    assert set(w.columns) == {"A", "B"}

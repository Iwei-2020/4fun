import pandas as pd

from quant4fun.data import DatasetKey, ParquetCache, normalize_ohlcv, normalize_symbol, validate_ohlcv


def test_normalize_symbol() -> None:
    code, market, ts_code = normalize_symbol("000001")
    assert code == "000001"
    assert market in {"SZ", "SH", "BJ"}
    assert ts_code.endswith(f".{market}")

    code, market, ts_code = normalize_symbol("600519.SH")
    assert (code, market, ts_code) == ("600519", "SH", "600519.SH")


def test_normalize_validate_ohlcv() -> None:
    df = pd.DataFrame(
        {
            "date": ["2024-01-02", "2024-01-03"],
            "open": [1.0, 1.1],
            "high": [1.2, 1.15],
            "low": [0.9, 1.05],
            "close": [1.1, 1.12],
            "volume": [100.0, 120.0],
        }
    )
    out = normalize_ohlcv(df)
    validate_ohlcv(out)
    assert out.index.is_monotonic_increasing


def test_parquet_cache_path_deterministic(tmp_path) -> None:
    cache = ParquetCache(tmp_path)
    key = DatasetKey(source="akshare", symbol="000001.SZ", adjust="qfq", start="20200101", end="20201231")
    p = cache.path_for(key)
    assert p.suffix == ".parquet"

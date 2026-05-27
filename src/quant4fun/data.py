from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Literal

import pandas as pd

from .paths import data_dir


Adjust = Literal["qfq", "hfq", "none"]


@dataclass(frozen=True)
class DatasetKey:
    source: str
    symbol: str
    freq: str = "1d"
    adjust: Adjust = "none"
    start: str | None = None
    end: str | None = None


def normalize_symbol(symbol: str) -> tuple[str, str, str]:
    s = symbol.strip().upper()
    if "." in s:
        code, market = s.split(".", 1)
        market = market.replace("XSHG", "SH").replace("XSHE", "SZ")
    else:
        code = s
        if code.startswith("6"):
            market = "SH"
        elif code.startswith(("0", "3")):
            market = "SZ"
        elif code.startswith(("4", "8")):
            market = "BJ"
        else:
            market = "SZ"
    ts_code = f"{code}.{market}"
    return code, market, ts_code


def normalize_ohlcv(
    df: pd.DataFrame,
    *,
    date_col: str = "date",
    tz: str = "Asia/Shanghai",
) -> pd.DataFrame:
    out = df.copy()
    out.columns = [str(c).strip().lower() for c in out.columns]
    if date_col not in out.columns and "trade_date" in out.columns:
        date_col = "trade_date"

    if date_col in out.columns:
        dt = pd.to_datetime(out[date_col])
        if getattr(dt.dt, "tz", None) is None:
            dt = dt.dt.tz_localize(tz)
        out = out.drop(columns=[date_col])
        out.index = dt
    else:
        idx = pd.to_datetime(out.index)
        if getattr(idx, "tz", None) is None:
            idx = idx.tz_localize(tz)
        out.index = idx

    rename = {}
    if "vol" in out.columns and "volume" not in out.columns:
        rename["vol"] = "volume"
    if "amt" in out.columns and "amount" not in out.columns:
        rename["amt"] = "amount"
    if rename:
        out = out.rename(columns=rename)

    required = ["open", "high", "low", "close", "volume"]
    missing = [c for c in required if c not in out.columns]
    if missing:
        raise ValueError(f"缺少必要字段: {missing}")

    keep = required + [c for c in ["amount", "turnover", "adj_factor"] if c in out.columns]
    out = out[keep].sort_index()
    return out


def validate_ohlcv(df: pd.DataFrame) -> None:
    required = ["open", "high", "low", "close", "volume"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"缺少必要字段: {missing}")

    if not df.index.is_monotonic_increasing:
        raise ValueError("交易日期索引必须递增")
    if df.index.has_duplicates:
        raise ValueError("交易日期索引存在重复")

    for c in ["open", "high", "low", "close", "volume"]:
        if (df[c] < 0).any():
            raise ValueError(f"字段 {c} 存在负值")

    if (df["high"] < df["low"]).any():
        raise ValueError("存在 high < low 的数据")
    if ((df["close"] < df["low"]) | (df["close"] > df["high"])).any():
        raise ValueError("存在 close 不在 [low, high] 区间内的数据")


class ParquetCache:
    def __init__(self, root: Path | None = None) -> None:
        self.root = (root or data_dir()).expanduser().resolve()

    def path_for(self, key: DatasetKey) -> Path:
        _, market, ts_code = normalize_symbol(key.symbol)
        parts = [
            f"source={key.source}",
            f"market={market}",
            f"freq={key.freq}",
            f"adjust={key.adjust}",
            f"symbol={ts_code}",
        ]
        if key.start:
            parts.append(f"from={key.start}")
        if key.end:
            parts.append(f"to={key.end}")
        filename = "__".join(parts) + ".parquet"
        return self.root / "ohlcv" / filename

    def load(self, key: DatasetKey) -> pd.DataFrame | None:
        path = self.path_for(key)
        if not path.exists():
            return None
        return pd.read_parquet(path)

    def save(self, key: DatasetKey, df: pd.DataFrame) -> Path:
        path = self.path_for(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        df.to_parquet(path)
        return path


def get_or_fetch(
    key: DatasetKey,
    fetch: Callable[[DatasetKey], pd.DataFrame],
    *,
    cache: ParquetCache | None = None,
    refresh: bool = False,
) -> pd.DataFrame:
    cache = cache or ParquetCache()
    if not refresh:
        cached = cache.load(key)
        if cached is not None:
            return normalize_ohlcv(cached)

    df = fetch(key)
    df = normalize_ohlcv(df)
    validate_ohlcv(df)
    cache.save(key, df)
    return df


def fetch_akshare_daily(key: DatasetKey) -> pd.DataFrame:
    try:
        import akshare as ak
    except Exception as e:
        raise RuntimeError("未安装 akshare，请先安装: pip install 'quant4fun[cn]'") from e

    code, _, _ = normalize_symbol(key.symbol)
    adjust = None if key.adjust == "none" else key.adjust
    df = ak.stock_zh_a_hist(
        symbol=code,
        period="daily",
        start_date=key.start,
        end_date=key.end,
        adjust=adjust,
    )

    cols = {str(c).strip(): str(c).strip() for c in df.columns}
    df = df.rename(columns=cols)

    mapping = {
        "日期": "date",
        "开盘": "open",
        "收盘": "close",
        "最高": "high",
        "最低": "low",
        "成交量": "volume",
        "成交额": "amount",
    }
    df = df.rename(columns={k: v for k, v in mapping.items() if k in df.columns})
    if "date" not in df.columns:
        raise ValueError("akshare 返回数据缺少 日期 字段")
    return df


def fetch_tushare_daily(key: DatasetKey, *, token: str | None = None) -> pd.DataFrame:
    if key.adjust != "none":
        raise NotImplementedError("tushare 复权需结合 adj_factor 自行计算，建议先用 akshare 验证流程")

    try:
        import tushare as ts
    except Exception as e:
        raise RuntimeError("未安装 tushare，请先安装: pip install 'quant4fun[cn]'") from e

    token = token or ""
    token = token.strip()
    if not token:
        raise RuntimeError("缺少 TUSHARE_TOKEN，请通过环境变量或参数传入")

    _, _, ts_code = normalize_symbol(key.symbol)
    pro = ts.pro_api(token)
    df = pro.daily(ts_code=ts_code, start_date=key.start, end_date=key.end)

    if df is None or df.empty:
        raise ValueError("tushare 返回空数据")

    df = df.rename(columns={"trade_date": "trade_date", "vol": "volume"})
    df["trade_date"] = pd.to_datetime(df["trade_date"], format="%Y%m%d")
    df = df.sort_values("trade_date")
    df = df.set_index("trade_date")
    df = df[["open", "high", "low", "close", "volume", "amount"]]
    df = df.reset_index().rename(columns={"trade_date": "date"})
    return df

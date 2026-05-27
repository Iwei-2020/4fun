from __future__ import annotations

import argparse
import os

import pandas as pd

from .backtest import BacktestParams, backtest_target_position, compute_metrics
from .data import DatasetKey, fetch_akshare_daily, fetch_tushare_daily, get_or_fetch


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="quant4fun", description="A 股日线量化脚手架")
    sub = p.add_subparsers(dest="cmd", required=True)

    fetch = sub.add_parser("fetch", help="拉取并缓存 A 股日线 OHLCV")
    fetch.add_argument("--symbol", required=True, help="股票代码，如 000001.SZ 或 600519.SH")
    fetch.add_argument("--source", default="akshare", choices=["akshare", "tushare"])
    fetch.add_argument("--adjust", default="qfq", choices=["qfq", "hfq", "none"])
    fetch.add_argument("--start", default=None, help="开始日期 YYYYMMDD")
    fetch.add_argument("--end", default=None, help="结束日期 YYYYMMDD")
    fetch.add_argument("--refresh", action="store_true", help="忽略缓存，强制重拉")
    fetch.add_argument("--tushare-token", default=None, help="tushare token（可选，优先环境变量 TUSHARE_TOKEN）")

    demo = sub.add_parser("demo-ma", help="均线策略示例：短均线 > 长均线 则满仓，否则空仓")
    demo.add_argument("--symbol", required=True, help="股票代码，如 000001.SZ 或 600519.SH")
    demo.add_argument("--source", default="akshare", choices=["akshare", "tushare"])
    demo.add_argument("--adjust", default="qfq", choices=["qfq", "hfq", "none"])
    demo.add_argument("--start", default=None, help="开始日期 YYYYMMDD")
    demo.add_argument("--end", default=None, help="结束日期 YYYYMMDD")
    demo.add_argument("--short", type=int, default=20)
    demo.add_argument("--long", type=int, default=60)
    demo.add_argument("--fee-bps", type=float, default=1.0)
    demo.add_argument("--slippage-bps", type=float, default=1.0)
    demo.add_argument("--stamp-bps-sell", type=float, default=10.0)
    demo.add_argument("--refresh", action="store_true")
    demo.add_argument("--tushare-token", default=None)

    return p.parse_args()


def _fetch_df(args: argparse.Namespace) -> pd.DataFrame:
    key = DatasetKey(
        source=args.source,
        symbol=args.symbol,
        adjust=args.adjust,
        start=args.start,
        end=args.end,
    )

    if args.source == "akshare":
        return get_or_fetch(key, fetch_akshare_daily, refresh=bool(args.refresh))

    token = args.tushare_token or os.getenv("TUSHARE_TOKEN")

    def _fetch(k: DatasetKey) -> pd.DataFrame:
        return fetch_tushare_daily(k, token=token)

    return get_or_fetch(key, _fetch, refresh=bool(args.refresh))


def main() -> None:
    args = _parse_args()

    if args.cmd == "fetch":
        df = _fetch_df(args)
        print(f"缓存完成，数据行数: {len(df)}")
        print(df.tail(5))
        return

    if args.cmd == "demo-ma":
        df = _fetch_df(args)
        close = df["close"].astype("float64")
        short_ma = close.rolling(args.short).mean()
        long_ma = close.rolling(args.long).mean()
        target = (short_ma > long_ma).astype("float64").fillna(0.0)

        params = BacktestParams(
            fee_bps=args.fee_bps,
            slippage_bps=args.slippage_bps,
            stamp_duty_bps_sell=args.stamp_bps_sell,
        )
        out = backtest_target_position(close, target, params=params)
        metrics = compute_metrics(out["equity"], out["net"], periods_per_year=params.periods_per_year)

        print(f"策略: MA({args.short})/MA({args.long})，样本数: {len(out)}")
        for k, v in metrics.items():
            print(f"{k}: {v:.6f}")
        return

    raise RuntimeError("未知命令")


if __name__ == "__main__":
    main()

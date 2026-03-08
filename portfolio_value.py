#!/usr/bin/env python3

from __future__ import annotations

import argparse
from datetime import date
from typing import Dict, Iterable

import pandas as pd
import yfinance as yf


def parse_position(raw: str) -> tuple[str, float]:
    if "=" not in raw:
        raise ValueError(f"Invalid position '{raw}'. Expected format: SYMBOL=COUNT")

    symbol_raw, count_raw = raw.split("=", 1)
    symbol = symbol_raw.strip().upper()
    if not symbol:
        raise ValueError(f"Invalid symbol in position '{raw}'.")

    try:
        count = float(count_raw.strip())
    except ValueError as exc:
        raise ValueError(f"Invalid count in position '{raw}'.") from exc

    if count <= 0:
        raise ValueError(f"Count must be > 0 in position '{raw}'.")

    return symbol, count


def parse_positions(raw_positions: Iterable[str]) -> Dict[str, float]:
    merged: Dict[str, float] = {}
    for raw in raw_positions:
        symbol, count = parse_position(raw)
        merged[symbol] = merged.get(symbol, 0.0) + count
    return merged


def collect_positions_interactively() -> Dict[str, float]:
    print("Enter positions one per line using SYMBOL=COUNT (ex: AIR.PA=12)")
    print("Press Enter on an empty line to finish.")
    rows: list[str] = []

    while True:
        line = input("> ").strip()
        if not line:
            break
        rows.append(line)

    if not rows:
        raise ValueError("No positions provided.")

    return parse_positions(rows)


def fetch_close_prices(positions: Dict[str, float], year: int) -> pd.DataFrame:
    start = pd.Timestamp(f"{year}-01-01")
    end = pd.Timestamp(f"{year + 1}-01-01")

    series_list: list[pd.Series] = []
    errors: list[str] = []

    for symbol in positions:
        try:
            history = yf.download(symbol, start=start, end=end, progress=False, auto_adjust=False)
        except Exception as exc:  # pragma: no cover
            errors.append(f"{symbol}: {exc}")
            continue

        if history.empty or "Close" not in history.columns.get_level_values(0):
            errors.append(f"{symbol}: no price data found")
            continue

        close_col = history["Close"]
        # yfinance may return a DataFrame with a second ticker-level column; squeeze to Series
        if isinstance(close_col, pd.DataFrame):
            close_col = close_col.iloc[:, 0]
        close_series = close_col.dropna()
        close_series.name = symbol
        if close_series.empty:
            errors.append(f"{symbol}: close prices are empty")
            continue

        series_list.append(close_series)

    if errors:
        error_lines = "\n".join(f"- {msg}" for msg in errors)
        raise ValueError(
            "Some symbols could not be loaded. Check symbols as shown in Apple Stocks (French stocks often end with .PA):\n"
            f"{error_lines}"
        )

    prices = pd.concat(series_list, axis=1).sort_index()
    prices = prices.ffill().dropna(how="any")

    if prices.empty:
        raise ValueError("No overlapping valid price history found for the provided symbols.")

    return prices


def format_eur(amount: float) -> str:
    as_en = f"{amount:,.2f}"
    as_fr = as_en.replace(",", " ").replace(".", ",")
    return f"{as_fr} €"


def compute_portfolio_values(prices: pd.DataFrame, positions: Dict[str, float]) -> pd.Series:
    quantities = pd.Series(positions)
    return prices.mul(quantities, axis=1).sum(axis=1)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute Dec 31 value and yearly max value for a stock portfolio (French symbols supported)."
    )
    parser.add_argument(
        "--year",
        type=int,
        default=date.today().year - 1,
        help="Year to analyze (default: last completed year).",
    )
    parser.add_argument(
        "--position",
        action="append",
        default=[],
        help="Position in the format SYMBOL=COUNT (repeat --position for multiple stocks).",
    )

    args = parser.parse_args()

    if args.position:
        positions = parse_positions(args.position)
    else:
        positions = collect_positions_interactively()

    prices = fetch_close_prices(positions, args.year)
    portfolio_values = compute_portfolio_values(prices, positions)

    dec_31 = pd.Timestamp(f"{args.year}-12-31")
    values_until_dec_31 = portfolio_values.loc[:dec_31]
    if values_until_dec_31.empty:
        raise ValueError(f"No portfolio value found on or before {args.year}-12-31.")

    dec_31_date = values_until_dec_31.index[-1]
    dec_31_value = float(values_until_dec_31.iloc[-1])

    max_date = portfolio_values.idxmax()
    max_value = float(portfolio_values.max())

    print(f"Year analyzed: {args.year}")
    print(f"Positions: {', '.join(f'{s}={q:g}' for s, q in positions.items())}")
    print(
        f"Portfolio value on 31/12/{args.year} (or last trading day before): "
        f"{format_eur(dec_31_value)} on {dec_31_date.date().isoformat()}"
    )
    print(f"Maximum portfolio value in year: {format_eur(max_value)} on {max_date.date().isoformat()}")


if __name__ == "__main__":
    main()

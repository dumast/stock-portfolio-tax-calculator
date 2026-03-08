# BNP Tax Calculator - Portfolio Year Snapshot

Quick Python script to:

- input multiple stocks with quantities
- output portfolio value on December 31st
- output the maximum portfolio value during the year and the date

This is used to calculate tax information.

This works well for French stocks if you use the Apple Stocks symbol format (often Yahoo-style), for example:

- `AIR.PA` (Airbus)
- `MC.PA` (LVMH)
- `BNP.PA` (BNP Paribas)

## Install

```bash
python3 -m pip install -r requirements.txt
```

## Run

### CLI mode

```bash
python3 portfolio_value.py --year 2025 --position AIR.PA=10 --position MC.PA=3 --position BNP.PA=20
```

### Interactive mode

```bash
python3 portfolio_value.py --year 2025
```

Then type lines like:

```text
AIR.PA=10
MC.PA=3
BNP.PA=20
```

and press Enter on an empty line to finish.

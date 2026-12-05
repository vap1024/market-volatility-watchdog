# Market Volatility Watchdog

A pure offline Python library and command line tool for two price-series checks. Feed it closed candles or asset prices; it returns JSON-serialisable events for the calling application to deliver.

## Detectors

For candle `i`, true range is `max(high-low, abs(high-prev_close), abs(low-prev_close))`. NATR over `n` ranges is `mean(TR) / last_close * 100`. Its baseline is the median of earlier NATR windows. A gap or insufficient history returns no reading. `NatrSpikeDetector` emits on the upward crossing of the configured ratio threshold, rather than on every candle above it. A too-soon crossing returns a `suppressed` event.

The depeg detector computes `(price / peg - 1) * 100` and tracks configured descending negative tiers. It reports escalation into deeper tiers and reports recovery after returning above all tiers. With the default 3600s cooldown, a fast slide through several tiers inside the cooldown reports deeper tiers as `suppressed` events, not alerts. In streaming mode invalid prices are ignored as no-data; `check_series` validates all points first and rejects invalid input with `ValueError`.

## Design lessons

An initial level-triggered detector would emit one alert per candle while NATR stayed high. The transition rule prevents that alert spam. A gap in history must fail closed instead of comparing volatility across the hole. The baseline median reduces the effect of a single unusual earlier window but lags regime changes. Depeg tiers are downward-only; upward deviation is not covered unless a caller configures a separate suitable detector.

## Install and use

```sh
pip install .
volatility-watchdog demo
volatility-watchdog check --candles examples/candles.example.csv --symbol DEMO --timeframe 900
```

Python users can import `Candle`, `NatrSpikeDetector`, `DepegDetector`, configuration dataclasses, and `Watchdog` from `volatility_watchdog`. The facade exposes `update_candles` and `update_price` methods.

## Configuration

`NatrConfig` defaults to `n=14`, `base_periods=20`, `mult=2.0`, `cooldown_s=3600`, and `min_natr_pct=None`. The `min_natr_pct` option sets an optional absolute NATR percentage floor that must be met in addition to the ratio threshold. A reading needs at least `2*n + base_periods` consecutive candles. `DepegConfig` defaults to peg `1.0`, tiers `(-2.0, -5.0, -10.0)` percent, and cooldown `3600` seconds. The synthetic demo sets its shallow tier to `-1.0%` so its `0.985` sample crosses a tier. All configuration is validated at construction; thresholds are parameters, not deployment constants.

## CLI and limits

`check` accepts a CSV with exactly the `ts,open,high,low,close` columns and prints zero or more event JSON lines followed by a summary JSON line. It evaluates each growing candle prefix, so crossings at any point in the series are reported. The summary includes `insufficient_history: true` when no prefix supports an NATR evaluation.

### Exit codes

- `0`: command completed successfully.
- `2`: malformed CSV/input or invalid command-line arguments (argparse errors).

This package does not fetch data or deliver alerts. Its historical median baseline lags changing regimes, and the default downward tiers do not detect upward depegs.

"""Candle primitives and NATR calculations."""
from dataclasses import dataclass
from statistics import median
import math


@dataclass(frozen=True)
class Candle:
    ts: int
    open: float
    high: float
    low: float
    close: float

    def __post_init__(self):
        if isinstance(self.ts, bool) or not isinstance(self.ts, int): raise ValueError("ts must be an integer")
        for name in ("open", "high", "low", "close"):
            v = getattr(self, name)
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v): raise ValueError(f"{name} must be finite")
        if min(self.open, self.high, self.low, self.close) <= 0: raise ValueError("prices must be positive")
        if self.high < max(self.open, self.close, self.low) or self.low > min(self.open, self.close, self.high): raise ValueError("invalid high/low range")


def true_ranges(candles):
    return [max(c.high-c.low, abs(c.high-p.close), abs(c.low-p.close)) for p, c in zip(candles, candles[1:])]


def natr(candles, n=14):
    if len(candles) < n + 1: return None
    close = candles[-1].close
    if close <= 0: return None
    return sum(true_ranges(candles[-(n+1):])) / n / close * 100


def natr_ratio(candles, timeframe_s, n=14, base_periods=20):
    if isinstance(timeframe_s, bool) or not isinstance(timeframe_s, (int,float)) or timeframe_s <= 0: raise ValueError("timeframe_s must be positive")
    if isinstance(n,bool) or not isinstance(n,int) or n < 2: raise ValueError("n must be >= 2")
    if isinstance(base_periods,bool) or not isinstance(base_periods,int) or base_periods < 1: raise ValueError("base_periods must be >= 1")
    need = 2*n + base_periods
    if len(candles) < need: return None
    data = list(candles[-need:])
    if any(b.ts-a.ts != timeframe_s for a,b in zip(data,data[1:])): return None
    trs = true_ranges(data)
    current = sum(trs[-n:]) / n / data[-1].close * 100
    bases=[]
    # Each baseline window is shifted one bar earlier; none shares true ranges with current.
    for shift in range(1, base_periods+1):
        end = len(trs)-n-shift+1
        vals=trs[end-n:end]
        if len(vals)!=n: return None
        bases.append(sum(vals)/n/data[end].close*100)
    base=median(bases)
    if base <= 0 or current <= 0: return None
    return {"ratio": current/base, "natr_pct": current, "baseline_natr_pct": base}

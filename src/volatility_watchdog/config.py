"""Validated configuration for the offline watchdog."""
from dataclasses import dataclass
import math


def _number(name, value, *, minimum=None, strict=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number")
    if minimum is not None and (value <= minimum if strict else value < minimum):
        op = ">" if strict else ">="
        raise ValueError(f"{name} must be {op} {minimum}")


@dataclass(frozen=True)
class NatrConfig:
    n: int = 14
    base_periods: int = 20
    mult: float = 2.0
    cooldown_s: float = 3600
    min_natr_pct: float | None = None

    def __post_init__(self):
        for name in ("n", "base_periods"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError(f"{name} must be an integer")
        if self.n < 2: raise ValueError("n must be >= 2")
        if self.base_periods < 1: raise ValueError("base_periods must be >= 1")
        _number("mult", self.mult, minimum=1, strict=True)
        _number("cooldown_s", self.cooldown_s, minimum=0)
        if self.min_natr_pct is not None: _number("min_natr_pct", self.min_natr_pct, minimum=0)


@dataclass(frozen=True)
class DepegConfig:
    peg: float = 1.0
    tiers: tuple[float, ...] = (-2.0, -5.0, -10.0)
    cooldown_s: float = 3600

    def __post_init__(self):
        _number("peg", self.peg, minimum=0, strict=True)
        _number("cooldown_s", self.cooldown_s, minimum=0)
        try: tiers = tuple(self.tiers)
        except TypeError: raise ValueError("tiers must be a sequence of finite negative numbers") from None
        object.__setattr__(self, "tiers", tiers)
        if not tiers: raise ValueError("tiers must not be empty")
        for i, tier in enumerate(tiers):
            if isinstance(tier, bool) or not isinstance(tier, (int, float)) or not math.isfinite(tier) or tier >= 0:
                raise ValueError(f"tiers[{i}] must be a finite negative number")
        if any(a <= b for a, b in zip(tiers, tiers[1:])):
            raise ValueError("tiers must be strictly descending")

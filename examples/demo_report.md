# Synthetic watchdog demo report

All observations below are generated locally from fixed placeholder values.

## NATR spike

Events: 1

- {"baseline_natr_pct": 0.2, "detector": "natr_spike", "kind": "alert", "natr_pct": 0.555556, "ratio": 2.777778, "symbol": "DEMO", "ts": 1800072000}

## Peg tiers

- {"detector": "depeg", "deviation_pct": -1.5, "kind": "alert", "price": 0.985, "symbol": "STABLE", "tier": -1.0, "ts": 1800000060}
- {"detector": "depeg", "deviation_pct": -6.0, "kind": "alert", "price": 0.94, "symbol": "STABLE", "tier": -5.0, "ts": 1800000120}
- {"detector": "depeg", "deviation_pct": -12.0, "kind": "alert", "price": 0.88, "symbol": "STABLE", "tier": -10.0, "ts": 1800000180}
- {"detector": "depeg", "deviation_pct": 0.0, "kind": "recovered", "price": 1.0, "symbol": "STABLE", "tier": -10.0, "ts": 1800000240}

"""Build a deterministic report from synthetic candle and price data."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from volatility_watchdog import Candle, DepegConfig, DepegDetector, NatrConfig, NatrSpikeDetector
import json


def synthetic_candles():
    out=[]; close=100.0; start=1_800_000_000
    for i in range(80):
        out.append(Candle(start+i*900,close,close+0.10,close-0.10,close))
    for i in range(16):
        close += (0.8 if i%2==0 else -0.8)
        out.append(Candle(start+(80+i)*900,close,close+1.0,close-1.0,close))
    return out


def build_report():
    n=NatrSpikeDetector(NatrConfig(n=5,base_periods=8,mult=2,cooldown_s=3600))
    ne=[]
    candles=synthetic_candles()
    for i in range(2*5+8,len(candles)+1):
        e=n.update("DEMO",candles[:i],900)
        if e: ne.append({key: round(value, 6) if isinstance(value, float) else value for key, value in e.items()})
    d=DepegDetector(DepegConfig(tiers=(-1.0,-5.0,-10.0),cooldown_s=0)); de=[]
    for i,p in enumerate([1.0,0.985,0.94,0.88,1.0]):
        e=d.update("STABLE",1_800_000_000+i*60,p)
        if e: de.append({key: round(value, 6) if isinstance(value, float) else value for key, value in e.items()})
    lines=["# Synthetic watchdog demo report","","All observations below are generated locally from fixed placeholder values.","", "## NATR spike","",f"Events: {len(ne)}", "", *["- "+json.dumps(e,sort_keys=True) for e in ne],"", "## Peg tiers","",*["- "+json.dumps(e,sort_keys=True) for e in de],""]
    return "\n".join(lines)


if __name__=="__main__":
    Path(__file__).with_name("demo_report.md").write_text(build_report(),encoding="utf-8")

"""Command line interface."""
import argparse
import csv
import json
import sys
from . import Candle, NatrSpikeDetector, natr_ratio


def _demo():
    from . import DepegConfig, DepegDetector, NatrConfig
    detector=NatrSpikeDetector(NatrConfig(n=5,base_periods=8,mult=2,cooldown_s=3600))
    close=100.0; candles=[]; events=[]
    for i in range(96):
        width=.1 if i<80 else 1.0
        if i>=80: close += .8 if i%2==0 else -.8
        candles.append(Candle(1_800_000_000+i*900,close,close+width,close-width,close))
        event=detector.update("DEMO",candles,900)
        if event: events.append(event)
    peg=DepegDetector(DepegConfig(tiers=(-1.0,-5.0,-10.0),cooldown_s=0)); peg_events=[]
    for i,price in enumerate((1.0,.985,.94,.88,1.0)):
        event=peg.update("STABLE",1_800_000_000+i*60,price)
        if event: peg_events.append(event)
    for event in events+peg_events: print(json.dumps({k: round(v, 6) if isinstance(v,float) else v for k,v in event.items()},sort_keys=True))


def main(argv=None):
    parser=argparse.ArgumentParser(prog="volatility-watchdog")
    sub=parser.add_subparsers(dest="command",required=True)
    sub.add_parser("demo")
    check=sub.add_parser("check")
    check.add_argument("--candles",required=True); check.add_argument("--symbol",required=True); check.add_argument("--timeframe",required=True,type=int)
    args=parser.parse_args(argv)
    try:
        if args.command=="demo": _demo(); return 0
        candles=[]
        with open(args.candles,newline="",encoding="utf-8") as f:
            reader=csv.DictReader(f)
            required={"ts","open","high","low","close"}
            if reader.fieldnames != ["ts","open","high","low","close"]: raise ValueError("CSV header must be exactly ts,open,high,low,close")
            for lineno,row in enumerate(reader,2):
                if None in row or any(v is None or v == "" for v in row.values()): raise ValueError(f"CSV row {lineno} must have exactly five numeric fields")
                try: candles.append(Candle(int(row["ts"]),float(row["open"]),float(row["high"]),float(row["low"]),float(row["close"])))
                except (TypeError,ValueError,OverflowError) as exc: raise ValueError(f"CSV row {lineno}: invalid numeric candle: {exc}") from None
        if not candles: raise ValueError("CSV contains no candles")
        detector=NatrSpikeDetector(); emitted=[]; evaluable=False
        for i in range(1,len(candles)+1):
            if natr_ratio(candles[:i],args.timeframe,detector.config.n,detector.config.base_periods) is not None: evaluable=True
            event=detector.update(args.symbol,candles[:i],args.timeframe)
            if event: emitted.append(event)
        for event in emitted: print(json.dumps(event,sort_keys=True))
        print(json.dumps({"summary":"complete","symbol":args.symbol,"candles":len(candles),"insufficient_history":not evaluable},sort_keys=True))
        return 0
    except (OSError,ValueError,csv.Error) as exc:
        print(f"error: {exc}",file=sys.stderr); return 2


if __name__=="__main__": raise SystemExit(main())

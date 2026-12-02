"""Descending stable value tier detector."""
import math
from .config import DepegConfig


class DepegDetector:
    def __init__(self, config=None):
        if config is not None and not isinstance(config, DepegConfig): raise TypeError("config must be a DepegConfig")
        self.config=config if config is not None else DepegConfig(); self._state={}

    def update(self, symbol, ts, price):
        if isinstance(ts,bool) or not isinstance(ts,int): raise ValueError("ts must be an integer")
        if isinstance(price,bool) or not isinstance(price,(int,float)) or not math.isfinite(price) or price<=0: return None
        s=self._state.setdefault(symbol,{"last_ts":None,"tier":None,"deepest_tier":None,"alert_ts":None})
        if s["last_ts"] is not None and ts<=s["last_ts"]: return None
        s["last_ts"]=ts
        dev=(price/self.config.peg-1)*100
        active=next((t for t in reversed(self.config.tiers) if dev <= t + 1e-9),None)
        if active is None:
            was=s["deepest_tier"]; s["tier"]=None; s["deepest_tier"]=None
            if was is not None: return {"detector":"depeg","symbol":symbol,"kind":"recovered","ts":ts,"price":price,"deviation_pct":dev,"tier":was}
            return None
        old=s["tier"]; s["tier"]=active
        if old is None: s["deepest_tier"]=active
        elif active < s["deepest_tier"]: s["deepest_tier"]=active
        if old is not None and active >= old: return None
        event={"detector":"depeg","symbol":symbol,"kind":"alert","ts":ts,"price":price,"deviation_pct":dev,"tier":active}
        if s["alert_ts"] is not None and ts-s["alert_ts"] < self.config.cooldown_s:
            event["kind"]="suppressed"; event["reason"]="cooldown"
        else: s["alert_ts"]=ts
        return event

    def check_series(self, symbol, points):
        points=list(points)
        for point in points:
            if not isinstance(point,(tuple,list)) or len(point)!=2: raise ValueError("each point must be a (ts, price) pair")
            ts,price=point
            if isinstance(ts,bool) or not isinstance(ts,int): raise ValueError("ts must be an integer")
            if isinstance(price,bool) or not isinstance(price,(int,float)) or not math.isfinite(price) or price<=0: raise ValueError("price must be a positive finite number")
        events=[]
        for ts,price in points:
            event=self.update(symbol,ts,price)
            if event: events.append(event)
        return events

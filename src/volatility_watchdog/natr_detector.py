"""Transition based NATR spike detector."""
from .candles import natr_ratio
from .config import NatrConfig


class NatrSpikeDetector:
    def __init__(self, config=None):
        if config is not None and not isinstance(config, NatrConfig): raise TypeError("config must be a NatrConfig")
        self.config = config if config is not None else NatrConfig()
        self._state = {}

    def update(self, symbol, candles, timeframe_s):
        candles=list(candles)
        if not candles: return None
        ts=candles[-1].ts
        state=self._state.setdefault(symbol,{"last_ts":None,"above":False,"alert_ts":None})
        if state["last_ts"] is not None and ts <= state["last_ts"]: return None
        state["last_ts"]=ts
        metrics=natr_ratio(candles,timeframe_s,self.config.n,self.config.base_periods)
        if metrics is None:
            return None
        above=metrics["ratio"] >= self.config.mult and (self.config.min_natr_pct is None or metrics["natr_pct"] >= self.config.min_natr_pct)
        crossed=above and not state["above"]
        state["above"]=above
        if not crossed: return None
        event={"detector":"natr_spike","symbol":symbol,"kind":"alert","ts":ts,**metrics}
        if state["alert_ts"] is not None and ts-state["alert_ts"] < self.config.cooldown_s:
            event["kind"]="suppressed"; event["reason"]="cooldown"
        else: state["alert_ts"]=ts
        return event

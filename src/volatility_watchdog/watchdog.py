"""Convenience facade for feeding both detectors."""
from .natr_detector import NatrSpikeDetector
from .depeg_detector import DepegDetector


class Watchdog:
    def __init__(self,natr_config=None,depeg_config=None):
        from .config import NatrConfig, DepegConfig
        if natr_config is not None and not isinstance(natr_config,NatrConfig): raise TypeError("natr_config must be a NatrConfig")
        if depeg_config is not None and not isinstance(depeg_config,DepegConfig): raise TypeError("depeg_config must be a DepegConfig")
        self.natr=NatrSpikeDetector(natr_config); self.depeg=DepegDetector(depeg_config)

    def update_candles(self,symbol,candles,timeframe_s): return self.natr.update(symbol,candles,timeframe_s)
    def update_price(self,symbol,ts,price): return self.depeg.update(symbol,ts,price)

import json, subprocess, sys
from pathlib import Path
import pytest
from volatility_watchdog import Candle, DepegConfig, DepegDetector, NatrConfig, NatrSpikeDetector, natr, natr_ratio, true_ranges

ROOT=Path(__file__).resolve().parents[1]

def flat(count, step=60, width=.1):
    return [Candle(i*step,100,100+width,100-width,100) for i in range(count)]

def test_true_range_hand_calculation():
    c=[Candle(0,10,11,9,10),Candle(1,10,14,10,10),Candle(2,10,10,6,10)]
    assert true_ranges(c)==[4,4]
    assert true_ranges([Candle(0,10,10,10,10),Candle(1,20,20,19,20)]) == [10]
    assert true_ranges([Candle(0,20,20,20,20),Candle(1,10,11,10,10)]) == [10]

def test_natr_hand_calculation():
    c=[Candle(0,10,12,9,11),Candle(1,11,14,10,13)]
    assert natr(c,1)==pytest.approx(4/13*100)

def test_natr_insufficient(): assert natr(flat(2),2) is None
def test_ratio_insufficient(): assert natr_ratio(flat(9),60,3,4) is None
def test_ratio_exact_minimum_boundary(): assert natr_ratio(flat(10),60,3,4) is not None
def test_ratio_gap_fails_closed():
    c=flat(14); c[5]=Candle(500,100,100.1,99.9,100)
    assert natr_ratio(c,60,3,4) is None
def test_ratio_zero_baseline():
    c=[Candle(i*60,100,100,100,100) for i in range(12)]
    assert natr_ratio(c,60,3,3) is None
def test_ratio_reports_metrics(): assert natr_ratio(flat(12),60,3,3) is not None
def test_median_baseline_window_before_current():
    c=flat(12)
    widths=[.1,.1,.1,.1,.1,.1,.1,3,.1,.1,.1,.1]
    c=[Candle(i*60,100,100+w,100-w,100) for i,w in enumerate(widths)]
    out=natr_ratio(c,60,2,3)
    assert out is not None
    assert out["baseline_natr_pct"] == pytest.approx(3.1)
    assert out["ratio"] == pytest.approx(.2/3.1)
def test_natr_transition_only():
    d=NatrSpikeDetector(NatrConfig(n=2,base_periods=2,mult=1.1,cooldown_s=0))
    data=flat(10)
    # Baseline is flat; widen ranges across the current and subsequent windows.
    out=[]
    for i in range(10,17):
        data.append(Candle(i*60,100,110,90,100)); e=d.update("DEMO",data,60)
        if e: out.append(e)
    assert len(out)==1
def test_natr_gap_does_not_rearm():
    d=NatrSpikeDetector(NatrConfig(n=2,base_periods=2,mult=1.1,cooldown_s=0))
    data=flat(8)
    assert d.update("DEMO",data,60) is None
    for i in range(8,12):
        data.append(Candle(i*60,100,110,90,100))
        event=d.update("DEMO",data,60)
        if i==8: assert event is not None and event["kind"]=="alert"
    # A timestamp gap invalidates the reading without changing crossing state.
    data.append(Candle(900,100,110,90,100))
    assert d.update("DEMO",data,60) is None
    for ts in (960,1020,1080,1140):
        data.append(Candle(ts,100,110,90,100))
        assert d.update("DEMO",data,60) is None
def test_natr_floor_met_while_ratio_stays_elevated_crosses_once():
    d=NatrSpikeDetector(NatrConfig(n=2,base_periods=2,mult=1.1,min_natr_pct=5,cooldown_s=0))
    data=flat(8)
    assert d.update("DEMO",data,60) is None
    # Current volatility exceeds the ratio threshold but remains below the floor.
    data.append(Candle(8*60,100,101,99,100))
    assert d.update("DEMO",data,60) is None
    # Keep the ratio elevated, then make the absolute floor true.
    data.append(Candle(9*60,100,110,90,100))
    assert d.update("DEMO",data,60) is not None
    data.append(Candle(10*60,100,110,90,100))
    assert d.update("DEMO",data,60) is None
def test_natr_same_candle_noop():
    d=NatrSpikeDetector(NatrConfig(n=2,base_periods=2,mult=1.1,cooldown_s=0)); c=flat(8)
    event=None
    for i in range(8,12):
        c.append(Candle(i*60,100,110,90,100)); event=d.update("DEMO",c,60)
        if event: break
    assert event and event["kind"]=="alert"
    last_ts=c[-1].ts
    calmer=list(c); calmer[-1]=Candle(last_ts,100,100.1,99.9,100)
    assert d.update("DEMO",calmer,60) is None
    assert d.update("DEMO",c,60) is None

def test_natr_suppressed_event_does_not_reset_alert_ts():
    d=NatrSpikeDetector(NatrConfig(n=2,base_periods=2,mult=1.1,cooldown_s=1000)); c=flat(8,step=1)
    assert d.update("DEMO",c,1) is None
    def append(ts,width):
        c.append(Candle(ts,100,100+width,100-width,100))
        return d.update("DEMO",c,1)
    first=append(8,10)
    assert first and first["kind"]=="alert"
    for ts in range(9,908): append(ts,.1)
    suppressed=append(908,10)
    assert suppressed and suppressed["kind"]=="suppressed"
    for ts in range(909,1108): append(ts,.1)
    third=append(1108,10)
    assert third and third["kind"]=="alert"
def test_natr_floor_prevents_crossing():
    d=NatrSpikeDetector(NatrConfig(n=2,base_periods=2,mult=1.1,min_natr_pct=100))
    assert d.update("DEMO",flat(8),60) is None
def test_natr_cooldown_suppressed_shape():
    d=NatrSpikeDetector(NatrConfig(n=2,base_periods=2,mult=1.1,cooldown_s=1000))
    c=flat(8); assert d.update("DEMO",c,60) is None
    for i in range(8,12): c.append(Candle(i*60,100,110,90,100)); d.update("DEMO",c,60)
    # Re-enter after quiet values, before cooldown expiry.
    for i in range(12,16): c.append(Candle(i*60,100,100.1,99.9,100)); d.update("DEMO",c,60)
    for i in range(16,20):
        c.append(Candle(i*60,100,110,90,100)); ev=d.update("DEMO",c,60)
        if ev: assert ev["kind"]=="suppressed" and ev["reason"]=="cooldown"
    # Cross again after the original alert's cooldown expires.
    for i in range(20,40): c.append(Candle(i*60,100,100.1,99.9,100)); d.update("DEMO",c,60)
    later=[]
    for i in range(40,44):
        c.append(Candle(i*60,100,110,90,100)); ev=d.update("DEMO",c,60)
        if ev: later.append(ev)
    assert any(e["kind"]=="alert" for e in later)
def test_config_invalid_n():
    with pytest.raises(ValueError,match="n"): NatrConfig(n=1)
def test_config_invalid_base():
    with pytest.raises(ValueError,match="base_periods"): NatrConfig(base_periods=0)
def test_config_invalid_mult():
    with pytest.raises(ValueError,match="mult"): NatrConfig(mult=1)
def test_config_bool_mult():
    with pytest.raises(ValueError,match="mult"): NatrConfig(mult=True)
def test_config_invalid_cooldown():
    with pytest.raises(ValueError,match="cooldown_s"): NatrConfig(cooldown_s=-1)
def test_config_invalid_min_floor():
    with pytest.raises(ValueError,match="min_natr_pct"): NatrConfig(min_natr_pct=-1)
def test_depeg_escalates_tiers():
    d=DepegDetector(); events=d.check_series("STABLE",[(1,1),(2,.975),(3,.94),(4,.88)])
    assert [e["tier"] for e in events]==[-2,-5,-10]
def test_depeg_no_repeat_within_tier():
    d=DepegDetector(); assert d.update("S",1,.94); assert d.update("S",2,.93) is None
def test_depeg_partial_recovery_rearms():
    d=DepegDetector(); assert d.update("S",1,.88)["tier"]==-10
    d.update("S",2,.94) # recovery into -5 tier
    assert d.update("S",3,.88)["tier"]==-10
def test_depeg_full_recovery():
    d=DepegDetector(); d.update("S",1,.88); d.update("S",2,.94)
    event=d.update("S",3,1)
    assert event["kind"]=="recovered" and event["tier"]==-10
def test_depeg_invalid_series_price():
    with pytest.raises(ValueError,match="price"): DepegDetector().check_series("S",[(1,0)])

def test_depeg_check_series_validates_before_mutation():
    d=DepegDetector(); d.update("S",1,.94); before=dict(d._state["S"])
    with pytest.raises(ValueError): d.check_series("S",[(2,.88),(3,0)])
    assert d._state["S"]==before
    assert d.update("S",2,.88)["tier"]==-10

@pytest.mark.parametrize("price,tier",[(.98,-2),(.95,-5),(.90,-10)])
def test_depeg_tier_boundaries(price,tier): assert DepegDetector().update("S",1,price)["tier"]==tier

def test_depeg_cooldown_kinds():
    d=DepegDetector(DepegConfig(cooldown_s=3600))
    assert d.update("S",0,.97)["kind"]=="alert"
    ev=d.update("S",60,.94)
    assert ev["kind"]=="suppressed" and ev["tier"]==-5 and ev["reason"]=="cooldown"

def test_depeg_suppressed_event_does_not_reset_alert_ts():
    d=DepegDetector(DepegConfig(cooldown_s=1000))
    assert d.update("S",0,.97)["kind"]=="alert"
    suppressed=d.update("S",900,.94)
    assert suppressed["kind"]=="suppressed"
    d.update("S",1000,1.0)
    third=d.update("S",1100,.97)
    assert third and third["kind"]=="alert"

def test_out_of_order_noop_both_detectors():
    d=DepegDetector(); first=d.update("S",10,.94); assert first
    assert d.update("S",9,.88) is None and d.update("S",11,.94) is None
    n=NatrSpikeDetector(NatrConfig(n=2,base_periods=2,mult=1.1,cooldown_s=0)); c=flat(8)
    assert n.update("S",c,60) is None
    c.append(Candle(480,100,110,90,100)); event=n.update("S",c,60); assert event
    old=list(c); old[-1]=Candle(420,100,110,90,100)
    assert n.update("S",old,60) is None

def test_natr_overlap_baseline_nonoverlap_exact():
    c=flat(10,width=.1); c[5]=Candle(c[5].ts,100,110,90,100)
    out=natr_ratio(c,60,2,2)
    assert out is not None
    assert out["baseline_natr_pct"]==pytest.approx(5.15)

def test_natr_exact_threshold_inclusive():
    c=flat(8)
    for i in range(8,10): c.append(Candle(i*60,100,110,90,100))
    ratio=natr_ratio(c,60,2,2)["ratio"]
    d=NatrSpikeDetector(NatrConfig(n=2,base_periods=2,mult=ratio,cooldown_s=0))
    d.update("S",flat(8),60)
    assert d.update("S",c,60)["kind"]=="alert"

def test_empty_tiers_and_wrong_config_types():
    with pytest.raises(ValueError,match="tiers"): DepegConfig(tiers=())
    with pytest.raises(TypeError,match="NatrConfig"): NatrSpikeDetector(DepegConfig())
    with pytest.raises(TypeError,match="DepegConfig"): DepegDetector(NatrConfig())
    from volatility_watchdog import Watchdog
    with pytest.raises(TypeError,match="NatrConfig"): Watchdog(natr_config=DepegConfig())

def test_watchdog_routes_both_detectors():
    from volatility_watchdog import Watchdog
    w=Watchdog(NatrConfig(n=2,base_periods=2,mult=1.1,cooldown_s=0),DepegConfig(cooldown_s=0))
    assert w.update_price("S",1,.94)["detector"]=="depeg"
    c=flat(8); w.update_candles("S",c,60)
    found=[]
    for i in range(8,12):
        c.append(Candle(i*60,100,110,90,100)); e=w.update_candles("S",c,60)
        if e: found.append(e)
    assert found and found[0]["detector"]=="natr_spike"
@pytest.mark.parametrize("price",[0,-1,float("nan"),float("inf"),True])
def test_depeg_streaming_invalid_is_ignored(price): assert DepegDetector().update("S",1,price) is None
def test_depeg_same_timestamp_noop():
    d=DepegDetector(); assert d.update("S",1,.94); assert d.update("S",1,.88) is None
def test_depeg_config_peg():
    with pytest.raises(ValueError,match="peg"): DepegConfig(peg=0)
def test_depeg_config_cooldown():
    with pytest.raises(ValueError,match="cooldown_s"): DepegConfig(cooldown_s=-1)
def test_depeg_config_tier_nonnegative():
    with pytest.raises(ValueError,match=r"tiers\[0\]"): DepegConfig(tiers=(1,))
def test_depeg_config_tier_order():
    with pytest.raises(ValueError,match="descending"): DepegConfig(tiers=(-5,-2))
def test_depeg_config_bool_tier():
    with pytest.raises(ValueError,match=r"tiers\[0\]"): DepegConfig(tiers=(True,))
def test_cli_csv_success():
    import os
    env={**os.environ,"PYTHONPATH":str(ROOT/"src")}
    r=subprocess.run([sys.executable,"-m","volatility_watchdog.cli","check","--candles",str(ROOT/"examples/candles.example.csv"),"--symbol","DEMO","--timeframe","900"],cwd=ROOT,text=True,capture_output=True,env=env)
    assert r.returncode==0 and '"detector": "natr_spike"' in r.stdout and '"insufficient_history": false' in r.stdout
def test_cli_malformed_no_traceback(tmp_path):
    import os
    env={**os.environ,"PYTHONPATH":str(ROOT/"src")}
    for body in ("ts,open,high,low,close\n1,100\n", "ts,open,high,low,close\n1,100,101,99,100,extra\n", "ts,open,high,low,close\n1,100,x,99,100\n"):
        p=tmp_path/"bad.csv"; p.write_text(body)
        r=subprocess.run([sys.executable,"-m","volatility_watchdog.cli","check","--candles",str(p),"--symbol","DEMO","--timeframe","900"],cwd=ROOT,text=True,capture_output=True,env=env)
        assert r.returncode==2 and "error:" in r.stderr and "Traceback" not in r.stderr
def test_demo_report_deterministic():
    import importlib.util
    spec=importlib.util.spec_from_file_location("run_demo",ROOT/"examples/run_demo.py")
    module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    build_report=module.build_report
    assert (ROOT/"examples/demo_report.md").read_text()==build_report()

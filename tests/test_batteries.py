"""Accu-selectie: SOC-sortering/rotatie en onbekende SOC."""
from conftest import HA, grid_ha

BASE = dict(grid_entity="sensor.grid", offset_entity=[], setpoint_target_min=-50, setpoint_target_max=50,
            setpoint_template="", smoothing_factor=1, smoothing_factor_zero=1, smoothing_near_targets=0,
            smoothing_near_targets_factor=1, smoothing_min_watts=0, smoothing_max_watts=10000,
            smoothing_above=0, setpoint_min=5000, setpoint_max=5000, priority_offset_template="0")


def go(run, grid, socs, **ov):
    ha, devs = grid_ha(grid, [0] * len(socs), socs=socs)
    return run(ha, battery_device=devs, **{**BASE, **ov})


def test_discharge_highest_soc_first(run):
    r = go(run, 1000, {0: 20, 1: 80, 2: 50}, sort_by_soc=1)
    assert r["device_ids"] == ["dev1", "dev2", "dev0"]


def test_charge_lowest_soc_first(run):
    r = go(run, -1000, {0: 20, 1: 80, 2: 50}, sort_by_soc=1)
    assert r["device_ids"] == ["dev0", "dev2", "dev1"]


def test_unknown_soc_goes_last(run):
    ha, devs = grid_ha(1000, [0, 0, 0], socs={0: 40, 2: 60})
    ha.states["sensor.b1_state_of_charge"] = "unknown"
    r = run(ha, battery_device=devs, **{**BASE, "sort_by_soc": 1})
    assert r["device_ids"] == ["dev2", "dev0", "dev1"]


def test_soc_rounding_keeps_original_order_within_bucket(run):
    # sort_by_soc 10: 41 en 48 zitten in dezelfde bucket -> oorspronkelijke volgorde (stabiel)
    r = go(run, -1000, {0: 48, 1: 41, 2: 90}, sort_by_soc=10)
    assert r["device_ids"] == ["dev0", "dev1", "dev2"]


def test_rotation_without_soc_sorting(run):
    r = go(run, 1000, {0: 50, 1: 50, 2: 50}, sort_by_soc=0, priority_offset_template="1")
    assert r["priority_offset"] == 1
    assert r["battery_soc_entity"][0] == "sensor.b1_state_of_charge"


def test_rotation_wraps(run):
    r = go(run, 1000, {0: 50, 1: 50}, sort_by_soc=0, priority_offset_template="5")
    assert r["priority_offset"] == 1


def test_no_batteries(run):
    r = go(run, 1000, {}, sort_by_soc=1)
    assert r["battery_count"] == 0

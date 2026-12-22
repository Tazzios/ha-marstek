"""Setpoint-berekening van de Marstek-blueprint, met nagebootste HA-states."""
import pytest
from conftest import grid_ha

BASE = dict(grid_entity="sensor.grid", offset_entity=[], setpoint_target_min=-50, setpoint_target_max=50,
            setpoint_template="", smoothing_factor=1, smoothing_factor_zero=1, smoothing_near_targets=0,
            smoothing_near_targets_factor=1, smoothing_min_watts=0, smoothing_max_watts=10000,
            smoothing_above=0, setpoint_min=5000, setpoint_max=5000)


def sp(run, grid, ac=(0,), **ov):
    ha, devs = grid_ha(grid, ac)
    return run(ha, battery_device=devs, **{**BASE, **ov})["setpoint"]


def test_grid_import_discharges(run):
    # grid 500 W import, accu 0: setpoint = net - target_max = 450
    assert sp(run, 500) == 450


def test_grid_export_charges(run):
    assert sp(run, -500) == -450


def test_inside_range_is_idle(run):
    assert sp(run, 30) == 0


def test_kw_unit(run):
    ha, devs = grid_ha(0.5, (0,), unit="kW")
    assert run(ha, battery_device=devs, **BASE)["setpoint"] == 450


def test_offset_is_subtracted(run):
    ha, devs = grid_ha(500, (0,))
    ha.states["sensor.off"] = "200"
    r = run(ha, battery_device=devs, **{**BASE, "offset_entity": "sensor.off"})
    assert r["setpoint"] == 250


def test_unknown_grid_gives_zero(run):
    ha, devs = grid_ha("unavailable", (0,))
    assert run(ha, battery_device=devs, **BASE)["setpoint"] == 0


def test_absolute_limits(run):
    assert sp(run, 9000, setpoint_max=3000) == 3000
    assert sp(run, -9000, setpoint_min=2000) == -2000


# --- grid-limiet met setpoint_template ---
def test_template_inside_limit_used(run):
    # net 0, template 100 -> predicted_net -100 binnen [-500,500]
    assert sp(run, 0, setpoint_template="100", setpoint_target_min=-500, setpoint_target_max=500) == 100


def test_template_clamped_by_grid_max(run):
    # net 1000 (accu 0). template 0 -> predicted 1000 > max 500 -> setpoint 500
    assert sp(run, 1000, setpoint_template="0", setpoint_target_min=-500, setpoint_target_max=500) == 500


def test_template_clamped_by_grid_min(run):
    # net 0, template 2000 -> predicted -2000 < min -500 -> setpoint 500
    assert sp(run, 0, setpoint_template="2000", setpoint_target_min=-500, setpoint_target_max=500) == 500


def test_template_with_battery_power(run):
    # accu levert al 400 W, grid 100 -> net 500; template 300 -> predicted 200, binnen range
    assert sp(run, 100, ac=(400,), setpoint_template="300", setpoint_target_min=-500, setpoint_target_max=500) == 300


# --- smoothing: alleen binnen de range (bewust) ---
def test_smoothing_applies_inside_range(run):
    # template 800, net 0, range ruim -> binnen; accu 0; factor .5 -> 400
    r = sp(run, 0, setpoint_template="800", setpoint_target_min=-2000, setpoint_target_max=2000,
           smoothing_factor=0.5, smoothing_above=0)
    assert r == 400


def test_no_smoothing_outside_range(run):
    # buiten range: direct terug, ondanks factor .5
    assert sp(run, 1000, smoothing_factor=0.5, smoothing_above=0) == 950


def test_smoothing_above_threshold(run):
    # raw 800 <= smoothing_above 1000 -> geen smoothing
    assert sp(run, 0, setpoint_template="800", setpoint_target_min=-2000, setpoint_target_max=2000,
              smoothing_factor=0.5, smoothing_above=1000) == 800


def test_max_difference_inside_range(run):
    assert sp(run, 0, setpoint_template="1500", setpoint_target_min=-2000, setpoint_target_max=2000,
              smoothing_max_watts=200) == 200


def test_min_difference_hysteresis(run):
    # verschil 10 < min 25 -> blijft op huidig accuvermogen
    assert sp(run, 0, ac=(100,), setpoint_template="110", setpoint_target_min=-2000, setpoint_target_max=2000,
              smoothing_min_watts=25) == 100


def test_min_difference_when_min_equals_max(run):
    # target_min == target_max: nooit 'binnen' tenzij exact gelijk; buiten -> geen hysteresis
    # buiten range (net 105 > 100): direct, geen hysteresis
    assert sp(run, 5, ac=(100,), setpoint_target_min=100, setpoint_target_max=100, smoothing_min_watts=25) == 5
    # net exact 100 = target -> binnen range, raw 0, verschil met accu (10 W) < min 25 -> blijft 10
    assert sp(run, 90, ac=(10,), setpoint_target_min=100, setpoint_target_max=100, smoothing_min_watts=25) == 10


def test_zero_crossing_factor(run):
    # accu laadt (-300), raw wil ontladen 400 -> factor_zero .5 -> .5*400+.5*-300 = 50
    assert sp(run, 0, ac=(-300,), setpoint_template="400", setpoint_target_min=-2000, setpoint_target_max=2000,
              smoothing_factor_zero=0.5) == 50

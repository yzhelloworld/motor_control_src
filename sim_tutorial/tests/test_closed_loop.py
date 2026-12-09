from mcsim.foc import run_foc
from mcsim.params import PMSMParams


def test_sensored_foc_tracks_speed():
    result = run_foc(PMSMParams(), t_end=0.6, load_step_time=0.45)
    m = result.metrics
    assert not m["has_nan"]
    assert m["final_speed_rpm"] > 990.0
    assert m["final_speed_error_rpm"] < 10.0
    assert m["max_id_a"] < 0.05
    assert m["max_iq_a"] < 3.0


def test_sensorless_foc_angle_and_speed():
    result = run_foc(
        PMSMParams(),
        sensorless=True,
        t_end=0.8,
        switch_time=0.35,
        load_step_time=0.60,
    )
    m = result.metrics
    assert not m["has_nan"]
    assert m["angle_rmse_deg"] < 5.0
    assert m["max_angle_error_deg"] < 10.0
    assert m["final_speed_rpm"] > 970.0
    assert m["invalid_samples_after_switch"] == 0

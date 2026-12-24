import pytest

from routing.services.risk import (
    classify_rain,
    classify_snow,
    classify_wind,
    evaluate_checkpoint_risk,
    summarize_route_risk,
)


@pytest.mark.parametrize(
    "wind,expected",
    [
        (0.0, "low"),
        (24.9, "low"),
        (25.0, "moderate"),
        (34.0, "moderate"),
        (34.9, "moderate"),
        (35.0, "high"),
        (44.0, "high"),
        (44.9, "high"),
        (45.0, "severe"),
        (54.0, "severe"),
        (54.9, "severe"),
        (55.0, "no_travel"),
        (72.0, "no_travel"),
    ],
)
def test_classify_wind_boundaries(wind, expected):
    assert classify_wind(wind) == expected


@pytest.mark.parametrize(
    "rain,expected",
    [
        (0.0, "low"),
        (0.09, "low"),
        (0.10, "moderate"),
        (0.24, "moderate"),
        (0.25, "high"),
        (0.49, "high"),
        (0.50, "severe"),
        (1.00, "severe"),
        (1.01, "no_travel"),
    ],
)
def test_classify_rain_boundaries(rain, expected):
    assert classify_rain(rain) == expected


@pytest.mark.parametrize(
    "snow,expected",
    [
        (0.0, "low"),
        (0.49, "low"),
        (0.5, "moderate"),
        (0.99, "moderate"),
        (1.0, "high"),
        (1.99, "high"),
        (2.0, "severe"),
        (3.0, "severe"),
        (3.01, "no_travel"),
    ],
)
def test_classify_snow_boundaries(snow, expected):
    assert classify_snow(snow) == expected


def test_load_rule_wind_55_always_no_travel():
    ev = evaluate_checkpoint_risk(wind_mph=55.0, rain_in_hr=0.0, snow_in_hr=0.0, load_weight_lb=5000)
    assert ev.level == "no_travel"
    assert ev.base_level == "no_travel"
    assert ev.load_rule_applied is not None


def test_load_rule_45_54_over_30k_escalates_to_no_travel():
    light = evaluate_checkpoint_risk(wind_mph=48.0, rain_in_hr=0.0, snow_in_hr=0.0, load_weight_lb=30_000)
    assert light.level == "severe"
    assert not light.load_escalated

    heavy = evaluate_checkpoint_risk(wind_mph=48.0, rain_in_hr=0.0, snow_in_hr=0.0, load_weight_lb=30_001)
    assert heavy.level == "no_travel"
    assert heavy.base_level == "severe"
    assert heavy.load_escalated
    assert "30,000" in (heavy.load_rule_applied or "")


def test_load_rule_35_44_over_40k_escalates_to_severe():
    mid = evaluate_checkpoint_risk(wind_mph=38.0, rain_in_hr=0.0, snow_in_hr=0.0, load_weight_lb=40_000)
    assert mid.level == "high"
    assert not mid.load_escalated

    heavy = evaluate_checkpoint_risk(wind_mph=38.0, rain_in_hr=0.0, snow_in_hr=0.0, load_weight_lb=40_001)
    assert heavy.level == "severe"
    assert heavy.base_level == "high"
    assert heavy.load_escalated
    assert "40,000" in (heavy.load_rule_applied or "")


def test_load_rule_never_downgrades_snow_no_travel():
    ev = evaluate_checkpoint_risk(wind_mph=38.0, rain_in_hr=0.0, snow_in_hr=3.5, load_weight_lb=45_000)
    assert ev.level == "no_travel"
    assert not ev.load_escalated


def test_summarize_route_risk_weighted_average():
    checkpoints = [
        {"segment_miles": 75.0, "risk": {"level": "low", "score": 1, "load_escalated": False}, "weather": {"wind_mph": 10, "rain_in_hr": 0, "snow_in_hr": 0}},
        {"segment_miles": 25.0, "risk": {"level": "severe", "score": 4, "load_escalated": True}, "weather": {"wind_mph": 40, "rain_in_hr": 0.1, "snow_in_hr": 0}},
        {"segment_miles": 0.0, "risk": {"level": "low", "score": 1, "load_escalated": False}, "weather": {"wind_mph": 5, "rain_in_hr": 0, "snow_in_hr": 0}},
    ]
    summary = summarize_route_risk(checkpoints)
    assert summary["miles_by_level"]["low"] == 75.0
    assert summary["miles_by_level"]["severe"] == 25.0
    # (75*1 + 25*4) / 100 = 1.75
    assert summary["avg_risk_score"] == 1.75
    assert summary["load_escalated_checkpoints"] == 1
    assert summary["worst_level"] == "severe"

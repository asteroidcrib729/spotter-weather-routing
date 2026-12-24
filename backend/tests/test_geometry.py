from datetime import datetime, timezone

import pytest

from routing.services.geometry import (
    haversine_miles,
    route_signature_distance,
    sample_checkpoints,
)


def test_haversine_chicago_to_denver():
    d = haversine_miles(41.8781, -87.6298, 39.7392, -104.9903)
    assert 900 < d < 940


@pytest.mark.parametrize("interval", [10, 25, 50])
def test_sample_checkpoints_intervals_and_eta(interval):
    coords = [(-87.6298, 41.8781), (-85.0, 41.8781)]
    dep = datetime(2026, 12, 25, 8, 0, tzinfo=timezone.utc)
    cps = sample_checkpoints(
        coords=coords,
        distance_miles=120.0,
        duration_minutes=120.0,
        departure_utc=dep,
        interval_miles=interval,
    )
    assert cps[0].mile_marker == 0.0
    assert cps[0].eta_utc == dep
    assert cps[-1].mile_marker == 120.0
    assert cps[-1].eta_minutes == 120.0
    assert cps[-1].segment_miles == 0.0

    # Segment miles sum accurately to route total
    total_seg = round(sum(c.segment_miles for c in cps), 2)
    assert abs(total_seg - 120.0) <= 0.1

    # ETA scales linearly (1 mile per minute in this test)
    for cp in cps:
        assert abs(cp.eta_minutes - cp.mile_marker) <= 0.2


def test_route_signature_distance_separates_corridors():
    a = [(-90.0, 40.0), (-85.0, 40.0), (-80.0, 40.0)]
    b = [(-90.0, 40.0), (-85.0, 41.5), (-80.0, 40.0)]
    assert route_signature_distance(a, a) == 0.0
    assert route_signature_distance(a, b) > 40.0

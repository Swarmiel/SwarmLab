import json
import threading
import urllib.error
import urllib.request
from http.server import HTTPServer

import pytest

from swarmlab.explore import PARAMS, _Handler, compute


def test_ideal_defaults_close_the_square_and_hide_aggregate():
    r = compute({}, aggregate=False)
    assert r["single"]["position_error"] < 1e-9 and "stats" not in r


def test_aggregate_is_deterministic_and_matches_params():
    q = {"turn_noise_deg": ["3"], "n": ["50"], "seed": ["7"]}
    a, b = compute(q, True), compute(q, True)
    assert a == b and len(a["endpoints"]) == 50


def test_out_of_range_values_are_clamped_and_nan_rejected():
    assert compute({"n": ["999999"]}, True)["n"] == PARAMS["n"][2]
    with pytest.raises(ValueError):
        compute({"side": ["nan"]}, False)


def test_server_roundtrip():
    srv = HTTPServer(("127.0.0.1", 0), _Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}"
    try:
        assert b"SwarmLab explorer" in urllib.request.urlopen(base + "/").read()
        r = json.load(urllib.request.urlopen(base + "/api/run?turn_offset_deg=2"))
        assert len(r["actual"]) == 9 and "stats" not in r
        with pytest.raises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(base + "/api/run?side=abc")
        assert e.value.code == 400
    finally:
        srv.shutdown()

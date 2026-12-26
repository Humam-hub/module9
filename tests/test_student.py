"""Student-added tests (Module 9 requirement: at least 3 of your own)."""
from aisvc.drift import drift_label, psi
from aisvc.evaluation import gate_check
from aisvc.telemetry import percentile, question_hash
from conftest import make_client


def test_percentile_handles_single_and_unsorted():
    assert percentile([7], 95) == 7            # single value
    assert percentile([3, 1, 2], 50) == 2      # sorts before ranking
    assert percentile([10, 20], 100) == 20     # p100 = max


def test_gate_boundary_values_pass():
    th = {"correctness": 0.85, "latency_p95_ms": 200}
    assert gate_check({"correctness": 0.85, "latency_p95_ms": 200}, th)["passed"]      # exactly at limit passes
    assert not gate_check({"correctness": 0.849, "latency_p95_ms": 200}, th)["passed"]  # just below quality
    assert not gate_check({"correctness": 0.85, "latency_p95_ms": 201}, th)["passed"]   # just above latency


def test_psi_empty_and_identical_are_stable():
    assert psi([], []) == 0.0                 # no data -> no drift
    assert psi([5, 5, 5], [5, 5, 5]) == 0.0   # zero-range reference, identical
    assert drift_label(psi([1, 2, 3, 4, 5], [1, 2, 3, 4, 5])) == "stable"


def test_question_hash_is_deterministic_and_private():
    a = question_hash("How many days of annual leave?")
    b = question_hash("How many days of annual leave?")
    c = question_hash("Different question entirely")
    assert a == b                             # same input -> same fingerprint
    assert a != c                             # different input -> different fingerprint
    assert len(a) == 12 and all(ch in "0123456789abcdef" for ch in a)


def test_metrics_endpoint_counts_requests():
    c = make_client()
    for _ in range(5):
        c.post("/v1/ask", json={"question": "How many days of annual leave do I get?"})
    snap = c.get("/v1/metrics").json()
    assert snap["requests"] == 5
    assert snap["error_rate"] == 0.0
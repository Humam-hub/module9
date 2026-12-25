"""Simple drift checks: has the input data changed compared with a reference period?"""
import math  # logarithm


def psi(reference: list[float], current: list[float], bins: int = 5) -> float:
    """Population Stability Index. < 0.1 stable, 0.1–0.25 some drift, >= 0.25 big drift."""
    if not reference or not current:  # nothing to compare
        return 0.0
    lo, hi = min(reference), max(reference)  # bin edges from the REFERENCE period
    width = (hi - lo) / bins or 1.0  # guard: all-identical reference values

    def shares(values: list[float]) -> list[float]:
        counts = [0] * bins
        for v in values:
            idx = min(max(int((v - lo) / width), 0), bins - 1)  # clip outliers into edge bins
            counts[idx] += 1
        return [max(c / len(values), 0.0001) for c in counts]  # zero shares -> 0.0001 so ln() is safe

    ref, cur = shares(reference), shares(current)
    return round(sum((c - r) * math.log(c / r) for r, c in zip(ref, cur)), 4)


def drift_label(value: float) -> str:
    """Turn a PSI value into a word an on-call engineer understands."""
    if value < 0.1:  # small change
        return "stable"
    if value < 0.25:
        return "moderate drift"
    return "major drift"

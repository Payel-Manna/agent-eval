import math


def wilson(passed, total, z=1.96):
    """95% confidence interval for a pass rate; behaves well for small samples."""
    if total == 0:
        return 0.0, 1.0
    rate = passed / total
    scale = 1 + z * z / total
    centre = (rate + z * z / (2 * total)) / scale
    margin = z * math.sqrt(rate * (1 - rate) / total + z * z / (4 * total ** 2)) / scale
    return max(0.0, centre - margin), min(1.0, centre + margin)

"""统计计算工具。纯函数，无内部依赖。"""


def percentile(sorted_values: list[int | float], ratio: float) -> float:
    """取分位数。`sorted_values` 必须已升序排列。"""
    if not sorted_values:
        return 0.0
    index = min(int(round((len(sorted_values) - 1) * ratio)), len(sorted_values) - 1)
    return float(sorted_values[index])

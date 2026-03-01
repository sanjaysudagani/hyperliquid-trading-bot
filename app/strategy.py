from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class StrategySnapshot:
    signal: str
    short_average: float | None
    long_average: float | None
    delta_pct: float | None


def _average(values: list[float]) -> float:
    return sum(values) / len(values)


def evaluate_signal(
    prices: list[float],
    short_window: int,
    long_window: int,
    threshold_pct: float,
) -> StrategySnapshot:
    if len(prices) < long_window:
        return StrategySnapshot(
            signal="hold",
            short_average=None,
            long_average=None,
            delta_pct=None,
        )

    short_average = _average(prices[-short_window:])
    long_average = _average(prices[-long_window:])
    delta_pct = ((short_average - long_average) / long_average) * 100 if long_average else 0.0

    if delta_pct >= threshold_pct:
        signal = "buy"
    elif delta_pct <= -threshold_pct:
        signal = "sell"
    else:
        signal = "hold"

    return StrategySnapshot(
        signal=signal,
        short_average=round(short_average, 6),
        long_average=round(long_average, 6),
        delta_pct=round(delta_pct, 6),
    )

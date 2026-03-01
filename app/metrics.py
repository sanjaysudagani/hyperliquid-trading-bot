from __future__ import annotations

from prometheus_client import Counter, Gauge

BOT_CYCLES_TOTAL = Counter(
    "hyperliquid_bot_cycles_total",
    "Total bot cycles completed",
)
BOT_ERRORS_TOTAL = Counter(
    "hyperliquid_bot_errors_total",
    "Total bot errors encountered",
)
BOT_SIGNALS_TOTAL = Counter(
    "hyperliquid_bot_signals_total",
    "Total signals generated",
    ["signal"],
)
BOT_ACTIONS_TOTAL = Counter(
    "hyperliquid_bot_actions_total",
    "Total trade actions executed",
    ["mode", "action"],
)
LAST_PRICE_USD = Gauge(
    "hyperliquid_last_price_usd",
    "Last fetched Hyperliquid mid price",
)
SHORT_MA_USD = Gauge(
    "hyperliquid_short_moving_average_usd",
    "Short moving average value",
)
LONG_MA_USD = Gauge(
    "hyperliquid_long_moving_average_usd",
    "Long moving average value",
)
CURRENT_EQUITY_USD = Gauge(
    "hyperliquid_bot_equity_usd",
    "Current bot equity in USD",
)
CURRENT_POSITION_SIZE = Gauge(
    "hyperliquid_bot_position_size",
    "Current position size in asset units",
)
LAST_RUN_TIMESTAMP = Gauge(
    "hyperliquid_bot_last_run_timestamp",
    "Last successful cycle timestamp",
)

from __future__ import annotations

import logging
import threading
from collections import deque
from copy import deepcopy
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from time import time

from app.config import Settings
from app.executor import PaperPortfolio
from app.hyperliquid_client import HyperliquidClient
from app.metrics import (
    BOT_ACTIONS_TOTAL,
    BOT_CYCLES_TOTAL,
    BOT_ERRORS_TOTAL,
    BOT_SIGNALS_TOTAL,
    CURRENT_EQUITY_USD,
    CURRENT_POSITION_SIZE,
    LAST_PRICE_USD,
    LAST_RUN_TIMESTAMP,
    LONG_MA_USD,
    SHORT_MA_USD,
)
from app.storage import append_jsonl, read_recent_jsonl
from app.strategy import evaluate_signal


@dataclass(slots=True)
class ServiceState:
    status: str
    environment: str
    dry_run: bool
    symbol: str
    last_price: float | None
    short_average: float | None
    long_average: float | None
    delta_pct: float | None
    signal: str
    position_mode: str
    position_size: float
    cash_balance: float
    equity_usd: float
    last_run: str | None
    last_success: str | None
    last_error: str | None
    cycle_count: int


class HyperliquidBotService:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.client = HyperliquidClient(settings)
        self.logger = logging.getLogger("hyperliquid-bot")
        self.history: deque[float] = deque(maxlen=max(settings.long_window * 3, 100))
        self.paper_portfolio = PaperPortfolio(cash_balance=settings.starting_cash_usd)
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._state = ServiceState(
            status="starting",
            environment=settings.environment,
            dry_run=settings.dry_run,
            symbol=settings.symbol,
            last_price=None,
            short_average=None,
            long_average=None,
            delta_pct=None,
            signal="hold",
            position_mode="flat",
            position_size=0.0,
            cash_balance=settings.starting_cash_usd,
            equity_usd=settings.starting_cash_usd,
            last_run=None,
            last_success=None,
            last_error=None,
            cycle_count=0,
        )

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self.run_forever, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=5)

    def run_forever(self) -> None:
        self.logger.info(
            "Starting Hyperliquid trading bot service for symbol=%s environment=%s dry_run=%s",
            self.settings.symbol,
            self.settings.environment,
            self.settings.dry_run,
        )

        while not self._stop_event.is_set():
            self.run_cycle()
            self._stop_event.wait(self.settings.poll_interval_seconds)

    def run_cycle(self) -> None:
        now = datetime.now(timezone.utc).isoformat()
        try:
            price = self.client.fetch_mid_price(self.settings.symbol)
            self.history.append(price)
            strategy = evaluate_signal(
                list(self.history),
                self.settings.short_window,
                self.settings.long_window,
                self.settings.signal_threshold_pct,
            )
            account_snapshot = self.client.fetch_account_snapshot()

            if self.settings.dry_run:
                position_mode = self.paper_portfolio.position_mode()
                position_size = self.paper_portfolio.asset_position
            else:
                position_mode = self.client.position_mode_for_symbol(account_snapshot, self.settings.symbol)
                position_size = self.client.position_size_for_symbol(account_snapshot, self.settings.symbol)

            action_payload: dict[str, object] | None = None
            if strategy.signal == "buy" and position_mode == "flat":
                if self.settings.dry_run:
                    action_payload = self.paper_portfolio.execute_signal(
                        "buy",
                        current_price=price,
                        order_size_usd=self.settings.order_size_usd,
                    )
                    position_mode = self.paper_portfolio.position_mode()
                    position_size = self.paper_portfolio.asset_position
                elif position_mode != "short":
                    action_payload = self.client.execute_signal("buy", self.settings.symbol, price)
                    position_mode = "long"

            if strategy.signal == "sell" and position_mode == "long":
                if self.settings.dry_run:
                    action_payload = self.paper_portfolio.execute_signal(
                        "sell",
                        current_price=price,
                        order_size_usd=self.settings.order_size_usd,
                    )
                    position_mode = self.paper_portfolio.position_mode()
                    position_size = self.paper_portfolio.asset_position
                else:
                    action_payload = self.client.execute_signal("sell", self.settings.symbol, price)
                    position_mode = "flat"
                    position_size = 0.0

            if self.settings.dry_run:
                equity_usd = self.paper_portfolio.equity(price)
                cash_balance = round(self.paper_portfolio.cash_balance, 6)
            else:
                equity_usd = self.client.account_value(account_snapshot)
                cash_balance = 0.0

            if action_payload is not None:
                append_jsonl(
                    self.settings.data_path,
                    {
                        "timestamp": now,
                        "environment": self.settings.environment,
                        "mode": "dry-run" if self.settings.dry_run else "live",
                        "symbol": self.settings.symbol,
                        "signal": strategy.signal,
                        "price": round(price, 6),
                        "short_average": strategy.short_average,
                        "long_average": strategy.long_average,
                        "delta_pct": strategy.delta_pct,
                        "action": action_payload,
                    },
                )
                BOT_ACTIONS_TOTAL.labels(
                    mode="dry-run" if self.settings.dry_run else "live",
                    action=str(action_payload["action"]),
                ).inc()

            BOT_CYCLES_TOTAL.inc()
            BOT_SIGNALS_TOTAL.labels(signal=strategy.signal).inc()
            LAST_PRICE_USD.set(price)
            LAST_RUN_TIMESTAMP.set(time())
            CURRENT_EQUITY_USD.set(equity_usd)
            CURRENT_POSITION_SIZE.set(position_size)
            if strategy.short_average is not None:
                SHORT_MA_USD.set(strategy.short_average)
            if strategy.long_average is not None:
                LONG_MA_USD.set(strategy.long_average)

            with self._lock:
                self._state.status = "running"
                self._state.last_price = round(price, 6)
                self._state.short_average = strategy.short_average
                self._state.long_average = strategy.long_average
                self._state.delta_pct = strategy.delta_pct
                self._state.signal = strategy.signal
                self._state.position_mode = position_mode
                self._state.position_size = round(position_size, 8)
                self._state.cash_balance = round(cash_balance, 6)
                self._state.equity_usd = round(equity_usd, 6)
                self._state.last_run = now
                self._state.last_success = now
                self._state.last_error = None
                self._state.cycle_count += 1

        except Exception as exc:  # pragma: no cover - defensive service guard
            self.logger.exception("Bot cycle failed: %s", exc)
            BOT_ERRORS_TOTAL.inc()
            with self._lock:
                self._state.status = "degraded"
                self._state.last_run = now
                self._state.last_error = str(exc)

    def snapshot(self) -> dict[str, object]:
        with self._lock:
            data = deepcopy(asdict(self._state))
        data["recent_events"] = read_recent_jsonl(self.settings.data_path, limit=20)
        data["config"] = self.settings.public_dict()
        return data

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from eth_account import Account
from hyperliquid.exchange import Exchange
from hyperliquid.info import Info

from app.config import Settings


@dataclass(slots=True)
class AccountSnapshot:
    margin_summary: dict[str, Any]
    asset_positions: list[dict[str, Any]]
    open_orders: list[dict[str, Any]]


class HyperliquidClient:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.info = Info(
            settings.base_url,
            skip_ws=True,
            timeout=settings.request_timeout_seconds,
        )

        self.account_address = settings.account_address
        self.exchange: Exchange | None = None

        if settings.secret_key:
            account = Account.from_key(settings.secret_key)
            if not self.account_address:
                self.account_address = account.address
            self.exchange = Exchange(
                account,
                settings.base_url,
                account_address=self.account_address,
                timeout=settings.request_timeout_seconds,
            )

    def fetch_mid_price(self, symbol: str) -> float:
        mids = self.info.all_mids()
        if symbol not in mids:
            raise ValueError(f"Symbol {symbol} was not found in Hyperliquid mids response.")
        return float(mids[symbol])

    def fetch_account_snapshot(self) -> AccountSnapshot | None:
        if not self.account_address:
            return None

        user_state = self.info.user_state(self.account_address)
        open_orders = self.info.open_orders(self.account_address)
        return AccountSnapshot(
            margin_summary=user_state.get("marginSummary", {}),
            asset_positions=user_state.get("assetPositions", []),
            open_orders=open_orders,
        )

    def position_mode_for_symbol(self, snapshot: AccountSnapshot | None, symbol: str) -> str:
        if snapshot is None:
            return "flat"

        for item in snapshot.asset_positions:
            position = item.get("position", {})
            if position.get("coin") != symbol:
                continue
            size = float(position.get("szi", "0"))
            if size > 0:
                return "long"
            if size < 0:
                return "short"

        return "flat"

    def position_size_for_symbol(self, snapshot: AccountSnapshot | None, symbol: str) -> float:
        if snapshot is None:
            return 0.0

        for item in snapshot.asset_positions:
            position = item.get("position", {})
            if position.get("coin") == symbol:
                return float(position.get("szi", "0"))
        return 0.0

    def account_value(self, snapshot: AccountSnapshot | None) -> float:
        if snapshot is None:
            return 0.0
        return float(snapshot.margin_summary.get("accountValue", "0"))

    def _asset_size_from_usd(self, symbol: str, current_price: float, notional_usd: float) -> float:
        asset = self.info.name_to_asset(symbol)
        decimals = self.info.asset_to_sz_decimals[asset]
        quantity = round(notional_usd / current_price, decimals)
        if quantity <= 0:
            raise ValueError("Calculated order size is zero. Increase order_size_usd.")
        return quantity

    def execute_signal(self, signal: str, symbol: str, current_price: float) -> dict[str, object] | None:
        if self.exchange is None:
            raise RuntimeError("Live execution requires SECRET_KEY and a valid Hyperliquid account setup.")

        if signal == "buy":
            size = self._asset_size_from_usd(
                symbol,
                current_price,
                self.settings.order_size_usd,
            )
            response = self.exchange.market_open(
                symbol,
                True,
                size,
                px=current_price,
                slippage=self.settings.max_slippage,
            )
            return {
                "action": "buy",
                "quantity": size,
                "price": round(current_price, 6),
                "response": response,
            }

        if signal == "sell":
            response = self.exchange.market_close(
                symbol,
                px=current_price,
                slippage=self.settings.max_slippage,
            )
            return {
                "action": "sell",
                "price": round(current_price, 6),
                "response": response,
            }

        return None

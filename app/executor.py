from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class PaperPortfolio:
    cash_balance: float
    asset_position: float = 0.0
    entry_price: float | None = None
    realized_pnl: float = 0.0

    def position_mode(self) -> str:
        return "long" if self.asset_position > 0 else "flat"

    def equity(self, current_price: float) -> float:
        return round(self.cash_balance + (self.asset_position * current_price), 6)

    def execute_signal(self, signal: str, current_price: float, order_size_usd: float) -> dict[str, float | str] | None:
        if signal == "buy" and self.asset_position == 0:
            notional = min(order_size_usd, self.cash_balance)
            if notional <= 0:
                return None
            quantity = notional / current_price
            self.cash_balance -= notional
            self.asset_position = quantity
            self.entry_price = current_price
            return {
                "action": "buy",
                "quantity": round(quantity, 8),
                "notional_usd": round(notional, 2),
                "price": round(current_price, 6),
            }

        if signal == "sell" and self.asset_position > 0:
            proceeds = self.asset_position * current_price
            cost_basis = self.asset_position * (self.entry_price or current_price)
            realized = proceeds - cost_basis
            quantity = self.asset_position
            self.cash_balance += proceeds
            self.asset_position = 0.0
            self.entry_price = None
            self.realized_pnl += realized
            return {
                "action": "sell",
                "quantity": round(quantity, 8),
                "notional_usd": round(proceeds, 2),
                "realized_pnl_usd": round(realized, 2),
                "price": round(current_price, 6),
            }

        return None

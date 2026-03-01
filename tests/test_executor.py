from app.executor import PaperPortfolio


def test_paper_portfolio_buy_then_sell_updates_balances():
    portfolio = PaperPortfolio(cash_balance=10000)

    buy_result = portfolio.execute_signal("buy", current_price=2000, order_size_usd=1000)
    assert buy_result is not None
    assert buy_result["action"] == "buy"
    assert portfolio.asset_position > 0
    assert portfolio.cash_balance == 9000

    sell_result = portfolio.execute_signal("sell", current_price=2200, order_size_usd=1000)
    assert sell_result is not None
    assert sell_result["action"] == "sell"
    assert portfolio.asset_position == 0
    assert portfolio.cash_balance == 10100
    assert portfolio.realized_pnl == 100

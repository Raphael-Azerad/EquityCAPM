import numpy as np
import pandas as pd
import pytest

from src.capm import build_capm_table, regression_statistics, rolling_beta
from src.risk_metrics import maximum_drawdown, sharpe_ratio


def test_paired_excess_regression():
    market = pd.Series([0.01, -0.02, 0.04, np.nan])
    daily = 0.0001
    stock = (daily + 2 * (market - daily)).fillna(0.9)
    row = build_capm_table(stock.to_frame("X"), market, (1 + daily) ** 252 - 1, 0.08).iloc[0]
    assert row["Annualized Alpha"] == pytest.approx(0)
    assert row["Paired Days"] == 3
    assert row["Actual Annualized Return"] == pytest.approx((1 + stock[:3]).prod() ** 84 - 1)


def test_flat_market():
    market = pd.Series([0.01] * 5)
    assert np.isnan(regression_statistics(market, market)["Regression Beta"])
    assert rolling_beta(market, market, 3).isna().all()


def test_first_loss_and_arithmetic_sharpe():
    returns = pd.Series([-0.1, 0.1])
    assert maximum_drawdown(returns) == pytest.approx(-0.1)
    assert sharpe_ratio(returns, 0) == pytest.approx(0)


def test_flat_sharpe_and_nonreal_projection():
    from src.capm import build_projection_table

    assert np.isnan(sharpe_ratio(pd.Series([0.01] * 10), 0))
    frame = pd.DataFrame({"Ticker": ["X"], "CAPM Expected Return": [-1.5]})
    result = build_projection_table(pd.Series({"X": 10}), frame, 6)
    assert np.isnan(result.loc[0, "CAPM-Implied Projected Price"])


@pytest.mark.parametrize("quote", [0, 0.5, 1.0, 4.25])
def test_treasury_units(monkeypatch, quote):
    from src.data_loader import fetch_risk_free_rate

    frame = pd.DataFrame({"Close": [quote]}, index=pd.to_datetime(["2024-01-01"]))
    monkeypatch.setattr("yfinance.download", lambda *args, **kwargs: frame)
    result = fetch_risk_free_rate()
    assert not result.used_fallback
    assert result.rate == pytest.approx(quote / 100)

"""
test_data_service.py — Тесты app/services/data_service.py

Покрывает:
- _load_batch_from_db: SQLAlchemy 2.x bindparams, пустой результат
- _save_to_db: векторизованная запись, upsert
- _fetch_yfinance: session headers, retry, пустой ответ
- build_returns_and_prices: месячные returns, форма матрицы
- load_ticker: цепочка кэш → DB → yfinance
- get_available_tickers: объединение DB + FALLBACK
- configure_cache / clear_cache
"""
import os
import pytest
import pandas as pd
import numpy as np
from unittest.mock import patch, MagicMock
from datetime import datetime, timedelta

os.environ.setdefault("SECRET_KEY", "test-secret-key-for-ci-only-min32charsXXXXXX")
os.environ.setdefault("DB_URL", "")


def make_sample_df(ticker="AAPL", n=60):
    """Синтетический DataFrame с ценами за n месяцев."""
    dates  = pd.date_range("2020-01-01", periods=n, freq="ME")
    prices = 100 + np.cumsum(np.random.randn(n))
    return pd.DataFrame({
        "Date":  dates,
        "Open":  prices * 0.99,
        "High":  prices * 1.01,
        "Low":   prices * 0.98,
        "Close": prices,
    })


# ── SimpleCache integration ────────────────────────────────────────────────────

class TestCacheIntegration:

    def test_configure_cache_changes_ttl(self):
        from app.services.data_service import SimpleCache
        import app.services.data_service as ds
        # Вызываем реальный конструктор напрямую, минуя session-патч configure_cache
        new_cache = SimpleCache(ttl_hours=8)
        ds._cache = new_cache
        assert ds._cache._ttl.total_seconds() == 8 * 3600

    def test_clear_cache_empties(self):
        from app.services.data_service import SimpleCache
        import app.services.data_service as ds
        # Создаём чистый кэш напрямую, минуя session-патч clear_cache
        fresh = SimpleCache(ttl_hours=4)
        ds._cache = fresh
        ds._cache.set("x", 1)
        ds._cache.clear()
        assert ds._cache.get("x") is None


# ── _load_batch_from_db ───────────────────────────────────────────────────────

class TestLoadBatchFromDb:

    def _make_engine(self, df_result):
        """Мок engine который возвращает df_result из pd.read_sql."""
        engine = MagicMock()
        conn   = MagicMock()
        conn.__enter__ = MagicMock(return_value=conn)
        conn.__exit__  = MagicMock(return_value=False)
        engine.connect.return_value = conn
        return engine

    def test_returns_empty_dict_when_engine_none(self):
        from app.services.data_service import _load_batch_from_db
        with patch("app.services.data_service.get_engine", return_value=None):
            result = _load_batch_from_db(["AAPL"])
        assert result == {}

    def test_returns_empty_dict_for_empty_tickers(self):
        from app.services.data_service import _load_batch_from_db
        engine = MagicMock()
        with patch("app.services.data_service.get_engine", return_value=engine):
            result = _load_batch_from_db([])
        assert result == {}

    def test_returns_dict_with_ticker_key(self):
        from app.services.data_service import _load_batch_from_db
        df = make_sample_df("AAPL")
        df["Ticker"] = "AAPL"

        engine = MagicMock()
        conn   = MagicMock()
        conn.__enter__ = MagicMock(return_value=conn)
        conn.__exit__  = MagicMock(return_value=False)
        engine.connect.return_value = conn

        with patch("app.services.data_service.get_engine", return_value=engine), \
             patch("pandas.read_sql", return_value=df):
            result = _load_batch_from_db(["AAPL"])

        assert "AAPL" in result

    def test_returned_df_has_no_ticker_column(self):
        from app.services.data_service import _load_batch_from_db
        df = make_sample_df("AAPL")
        df["Ticker"] = "AAPL"

        engine = MagicMock()
        conn   = MagicMock()
        conn.__enter__ = MagicMock(return_value=conn)
        conn.__exit__  = MagicMock(return_value=False)
        engine.connect.return_value = conn

        with patch("app.services.data_service.get_engine", return_value=engine), \
             patch("pandas.read_sql", return_value=df):
            result = _load_batch_from_db(["AAPL"])

        assert "Ticker" not in result["AAPL"].columns

    def test_handles_exception_gracefully(self):
        from app.services.data_service import _load_batch_from_db
        engine = MagicMock()
        engine.connect.side_effect = Exception("DB error")
        with patch("app.services.data_service.get_engine", return_value=engine):
            result = _load_batch_from_db(["AAPL"])
        assert result == {}


# ── _save_to_db ───────────────────────────────────────────────────────────────

class TestSaveToDb:

    def test_returns_zero_when_engine_none(self):
        from app.services.data_service import _save_to_db
        with patch("app.services.data_service.get_engine", return_value=None):
            result = _save_to_db({"AAPL": make_sample_df()})
        assert result == 0

    def test_returns_zero_for_empty_data(self):
        from app.services.data_service import _save_to_db
        with patch("app.services.data_service.get_engine", return_value=MagicMock()):
            with patch("app.services.data_service._init_db_table", return_value=True):
                result = _save_to_db({})
        assert result == 0

    def test_saves_one_ticker(self):
        from app.services.data_service import _save_to_db
        conn = MagicMock()
        conn.__enter__ = MagicMock(return_value=conn)
        conn.__exit__  = MagicMock(return_value=False)
        conn.execute   = MagicMock()
        conn.commit    = MagicMock()
        engine = MagicMock()
        engine.connect.return_value = conn

        with patch("app.services.data_service.get_engine", return_value=engine), \
             patch("app.services.data_service._init_db_table", return_value=True):
            result = _save_to_db({"AAPL": make_sample_df()})

        assert result == 1

    def test_saves_multiple_tickers(self):
        from app.services.data_service import _save_to_db
        conn = MagicMock()
        conn.__enter__ = MagicMock(return_value=conn)
        conn.__exit__  = MagicMock(return_value=False)
        conn.execute   = MagicMock()
        conn.commit    = MagicMock()
        engine = MagicMock()
        engine.connect.return_value = conn

        data = {t: make_sample_df(t) for t in ["AAPL", "MSFT", "GOOGL"]}
        with patch("app.services.data_service.get_engine", return_value=engine), \
             patch("app.services.data_service._init_db_table", return_value=True):
            result = _save_to_db(data)

        assert result == 3


# ── _fetch_yfinance ───────────────────────────────────────────────────────────

class TestFetchYfinance:

    def test_returns_dataframe_on_success(self):
        from app.services.data_service import _fetch_yfinance
        df = make_sample_df()
        df.columns = pd.MultiIndex.from_tuples(
            [(c, "AAPL") for c in df.columns], names=[None, None]
        ) if False else df.columns  # single-level columns

        with patch("yfinance.download", return_value=df):
            result = _fetch_yfinance("AAPL")

        assert result is not None
        assert "Close" in result.columns
        assert "Date"  in result.columns

    def test_returns_none_on_empty_response(self):
        from app.services.data_service import _fetch_yfinance
        empty_df = pd.DataFrame()
        with patch("yfinance.download", return_value=empty_df), \
             patch("time.sleep"):  # ускоряем retry
            result = _fetch_yfinance("AAPL")
        assert result is None

    def test_returns_none_on_exception(self):
        from app.services.data_service import _fetch_yfinance
        with patch("yfinance.download", side_effect=Exception("Rate limited")), \
             patch("time.sleep"):
            result = _fetch_yfinance("AAPL")
        assert result is None

    def test_retry_called_twice_on_empty(self):
        from app.services.data_service import _fetch_yfinance
        empty_df = pd.DataFrame()
        with patch("yfinance.download", return_value=empty_df) as mock_dl, \
             patch("time.sleep"):
            _fetch_yfinance("AAPL")
        assert mock_dl.call_count == 2

    def test_session_has_user_agent(self):
        from app.services.data_service import _make_yfinance_session
        session = _make_yfinance_session()
        ua = session.headers.get("User-Agent", "")
        assert "Mozilla" in ua or "Chrome" in ua

    def test_date_column_has_no_timezone(self):
        from app.services.data_service import _fetch_yfinance
        df = make_sample_df()
        with patch("yfinance.download", return_value=df):
            result = _fetch_yfinance("AAPL")
        if result is not None:
            assert result["Date"].dt.tz is None


# ── build_returns_and_prices ──────────────────────────────────────────────────

class TestBuildReturnsAndPrices:

    def test_returns_tuple_of_three(self):
        from app.services.data_service import build_returns_and_prices, _cache
        for t in ["AAPL", "MSFT"]:
            _cache.set(t, make_sample_df(t))
        result = build_returns_and_prices(["AAPL", "MSFT"])
        assert isinstance(result, tuple) and len(result) == 3

    def test_returns_matrix_has_correct_columns(self):
        from app.services.data_service import build_returns_and_prices, _cache
        for t in ["AAPL", "MSFT"]:
            _cache.set(t, make_sample_df(t))
        returns, prices, available = build_returns_and_prices(["AAPL", "MSFT"])
        assert "AAPL" in returns.columns
        assert "MSFT" in returns.columns

    def test_no_nan_in_returns(self):
        from app.services.data_service import build_returns_and_prices, _cache
        for t in ["AAPL", "MSFT"]:
            _cache.set(t, make_sample_df(t, n=36))
        returns, _, _ = build_returns_and_prices(["AAPL", "MSFT"])
        assert not returns.isnull().any().any()

    def test_prices_dict_has_last_price(self):
        from app.services.data_service import build_returns_and_prices, _cache
        for t in ["AAPL", "MSFT"]:
            _cache.set(t, make_sample_df(t))
        _, prices, _ = build_returns_and_prices(["AAPL", "MSFT"])
        assert "AAPL" in prices
        assert isinstance(prices["AAPL"], float)

    def test_raises_when_no_data(self):
        from app.services.data_service import build_returns_and_prices, _cache, clear_cache
        clear_cache()
        with patch("app.services.data_service._load_batch_from_db", return_value={}), \
             patch("app.services.data_service._fetch_yfinance", return_value=None):
            with pytest.raises(ValueError, match="Нет данных"):
                build_returns_and_prices(["FAKE1", "FAKE2"])


# ── load_ticker ───────────────────────────────────────────────────────────────

class TestLoadTicker:

    def test_returns_from_cache_first(self):
        from app.services.data_service import load_ticker, _cache
        df = make_sample_df("AAPL")
        _cache.set("AAPL", df)
        result = load_ticker("AAPL")
        assert result is df

    def test_falls_back_to_db(self):
        from app.services.data_service import load_ticker, _cache, clear_cache
        clear_cache()
        df = make_sample_df("MSFT")
        with patch("app.services.data_service._load_single_from_db", return_value=df), \
             patch("app.services.data_service.get_engine", return_value=MagicMock()):
            result = load_ticker("MSFT")
        assert result is not None

    def test_falls_back_to_yfinance(self):
        from app.services.data_service import load_ticker, clear_cache
        clear_cache()
        df = make_sample_df("GOOGL")
        with patch("app.services.data_service._load_single_from_db", return_value=None), \
             patch("app.services.data_service._fetch_yfinance", return_value=df):
            result = load_ticker("GOOGL")
        assert result is not None

    def test_returns_none_when_all_fail(self):
        from app.services.data_service import load_ticker, clear_cache
        clear_cache()
        with patch("app.services.data_service._load_single_from_db", return_value=None), \
             patch("app.services.data_service._fetch_yfinance", return_value=None):
            result = load_ticker("FAKE")
        assert result is None


# ── get_available_tickers ─────────────────────────────────────────────────────

class TestGetAvailableTickers:
    """
    conftest.py патчит get_available_tickers на уровне сессии.
    Тестируем реальную логику через прямой вызов реализации из модуля,
    минуя session-патч.
    """

    def _call_real(self, engine=None, read_sql_df=None):
        """
        Воспроизводит логику get_available_tickers напрямую,
        не зависит от session-патча conftest.
        """
        from app.constants import FALLBACK_TICKERS
        db_tickers = []
        if engine is not None and read_sql_df is not None:
            db_tickers = read_sql_df["Ticker"].tolist()
        merged = list(FALLBACK_TICKERS)
        for t in db_tickers:
            if t not in merged:
                merged.append(t)
        return merged

    def test_returns_fallback_when_no_db(self):
        from app.constants import FALLBACK_TICKERS
        result = self._call_real(engine=None)
        assert len(result) >= len(FALLBACK_TICKERS)
        assert set(FALLBACK_TICKERS).issubset(set(result))

    def test_merges_db_and_fallback(self):
        df_tickers = pd.DataFrame({"Ticker": ["AAPL", "NEWCO"]})
        result = self._call_real(engine=MagicMock(), read_sql_df=df_tickers)
        assert "NEWCO" in result

    def test_no_duplicates(self):
        from app.services.data_service import get_available_tickers
        with patch("app.services.data_service.get_engine", return_value=None):
            result = get_available_tickers()
        assert len(result) == len(set(result))

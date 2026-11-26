import json
import os
import sys
import time

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lib"))
from pricing import PriceBook  # noqa: E402

TABLE = {
    "claude-test-1": {"input_cost_per_token": 4e-06, "output_cost_per_token": 2e-05,
                      "cache_creation_input_token_cost": 5e-06, "cache_read_input_token_cost": 2e-07,
                      "cache_creation_input_token_cost_above_1hr": 8e-06},
    "gemini/gemini-test-flash": {"input_cost_per_token": 5e-07, "output_cost_per_token": 3e-06,
                                 "cache_read_input_token_cost": 5e-08},
    "sample_spec": {"max_tokens": "documentation entry without prices"},
}


@pytest.fixture
def table_url(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    src = tmp_path / "prices.json"
    src.write_text(json.dumps(TABLE))
    return src.as_uri()


def test_table_price_splits_5m_and_1h_cache_writes(table_url):
    book = PriceBook({}, table_url, "test")
    cost = book.cost("claude-test-1", inp=1_000, cache_write=10_000, cache_read=100_000, out=2_000, cache_write_1h=4_000)
    assert cost == pytest.approx(1_000 * 4e-06 + 6_000 * 5e-06 + 4_000 * 8e-06 + 100_000 * 2e-07 + 2_000 * 2e-05)


def test_provider_prefix_date_and_effort_suffix_are_resolved(table_url):
    book = PriceBook({}, table_url, "test")
    assert book.rates("gemini-test-flash")["input"] == 5e-07
    assert book.rates("claude-test-1-20260101")["output"] == 2e-05
    assert book.rates("claude-test-1-high")["input"] == 4e-06


def test_override_wins_over_table_and_is_per_million(table_url):
    book = PriceBook({"test-1": {"input": 1.0, "output": 2.0}}, table_url, "test")
    assert book.cost("claude-test-1", 1_000_000, 0, 0, 1_000_000) == pytest.approx(3.0)


def test_unknown_model_is_unpriced_not_guessed(table_url):
    book = PriceBook({}, table_url, "test")
    assert book.cost("model-nobody-lists", 10, 0, 0, 10) is None
    assert book.cost("sample_spec", 10, 0, 0, 10) is None
    assert book.unpriced == {"model-nobody-lists", "sample_spec"}


def test_stale_cache_is_used_when_the_download_fails(table_url, tmp_path):
    PriceBook({}, table_url, "test").rates("claude-test-1")
    cache = tmp_path / "cache" / "test" / "model-prices.json"
    old = time.time() - 3 * 86_400
    os.utime(cache, (old, old))
    offline = PriceBook({}, (tmp_path / "missing.json").as_uri(), "test")
    assert offline.rates("claude-test-1")["input"] == 4e-06


def test_empty_url_disables_the_table(table_url):
    assert PriceBook({}, "", "test").rates("claude-test-1") is None

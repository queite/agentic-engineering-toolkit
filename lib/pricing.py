"""Model prices for the usage reports.

Lookup order: `pricing_overrides` in config.json (USD per 1M tokens, matched by a
substring of the model id), then the public LiteLLM price table, downloaded at most
once a day and cached locally. A model found in neither is unpriced: callers get None
and report its tokens without a cost instead of guessing one.
"""

import json
import os
import re
import tempfile
import time
import urllib.request
from typing import Any, Dict, Optional

DEFAULT_PRICE_TABLE_URL = "https://raw.githubusercontent.com/BerriAI/litellm/main/model_prices_and_context_window.json"
_PROVIDER_PREFIXES = ("", "anthropic/", "gemini/", "openai/", "vertex_ai/")


def _cache_file(app: str) -> str:
    base = os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache")
    return os.path.join(base, app, "model-prices.json")


class PriceBook:
    def __init__(self, overrides: Dict[str, Dict[str, float]], url: str, app: str,
                 ttl_seconds: int = 86_400, timeout: float = 5.0):
        self.overrides = overrides or {}
        self.url = url
        self.cache = _cache_file(app)
        self.ttl = ttl_seconds
        self.timeout = timeout
        self._table: Optional[Dict[str, Any]] = None
        self.unpriced: set = set()

    def _load_table(self) -> Dict[str, Any]:
        if self._table is not None:
            return self._table
        if not self.url:
            self._table = {}
            return self._table
        fresh = os.path.isfile(self.cache) and time.time() - os.path.getmtime(self.cache) < self.ttl
        if not fresh:
            try:
                with urllib.request.urlopen(self.url, timeout=self.timeout) as resp:
                    data = resp.read()
                json.loads(data)
                os.makedirs(os.path.dirname(self.cache), exist_ok=True)
                fd, tmp = tempfile.mkstemp(dir=os.path.dirname(self.cache))
                with os.fdopen(fd, "wb") as f:
                    f.write(data)
                os.replace(tmp, self.cache)
            except (OSError, ValueError):
                pass  # offline or bad payload: fall back to the stale copy, if any
        try:
            with open(self.cache, encoding="utf-8") as f:
                self._table = json.load(f)
        except (OSError, ValueError):
            self._table = {}
        return self._table

    def rates(self, model: str) -> Optional[Dict[str, float]]:
        """USD per token for input, cache_write, cache_write_1h, cache_read and output."""
        low = (model or "").lower()
        for key, r in self.overrides.items():
            if key.lower() in low:
                cw = r.get("cache_write", 0.0)
                return {"input": r["input"] / 1e6, "output": r["output"] / 1e6, "cache_write": cw / 1e6,
                        "cache_write_1h": r.get("cache_write_1h", cw) / 1e6, "cache_read": r.get("cache_read", 0.0) / 1e6}
        table = self._load_table()
        # Runtimes append a release date or a reasoning-effort label to the base model id.
        base = re.sub(r"-(?:\d{8}|low|medium|high|xhigh|max|thinking)$", "", low)
        names = [low, base]
        for name in names:
            for prefix in _PROVIDER_PREFIXES:
                entry = table.get(prefix + name)
                if isinstance(entry, dict) and entry.get("input_cost_per_token") is not None:
                    cw = entry.get("cache_creation_input_token_cost") or 0.0
                    return {"input": entry["input_cost_per_token"], "output": entry.get("output_cost_per_token") or 0.0,
                            "cache_write": cw, "cache_write_1h": entry.get("cache_creation_input_token_cost_above_1hr") or cw,
                            "cache_read": entry.get("cache_read_input_token_cost") or 0.0}
        return None

    def cost(self, model: str, inp: int, cache_write: int, cache_read: int, out: int,
             cache_write_1h: int = 0) -> Optional[float]:
        """API-equivalent cost of one turn; cache_write_1h is the part of cache_write kept for 1h."""
        r = self.rates(model)
        if r is None:
            self.unpriced.add(model)
            return None
        return (inp * r["input"] + (cache_write - cache_write_1h) * r["cache_write"]
                + cache_write_1h * r["cache_write_1h"] + cache_read * r["cache_read"] + out * r["output"])

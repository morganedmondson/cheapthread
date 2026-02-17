from __future__ import annotations

import requests
from bs4 import BeautifulSoup


class BaseScraper:
    retailer_name: str = ""
    base_url: str = ""
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-GB,en;q=0.9",
    }
    timeout = 10

    def search(self, query: str) -> list[dict]:
        raise NotImplementedError

    def _get(self, url: str) -> BeautifulSoup | None:
        try:
            resp = requests.get(url, headers=self.headers, timeout=self.timeout)
            resp.raise_for_status()
            return BeautifulSoup(resp.text, "html.parser")
        except requests.RequestException:
            return None

    def _get_json(self, url: str, params: dict | None = None) -> dict | None:
        try:
            resp = requests.get(
                url, headers=self.headers, params=params, timeout=self.timeout
            )
            resp.raise_for_status()
            return resp.json()
        except (requests.RequestException, ValueError):
            return None

    @staticmethod
    def _parse_price(text: str) -> float | None:
        if not text:
            return None
        cleaned = text.replace("£", "").replace(",", "").strip()
        try:
            return float(cleaned)
        except ValueError:
            return None

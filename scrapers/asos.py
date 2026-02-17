import re
from urllib.parse import quote_plus

from .base import BaseScraper


class AsosScraper(BaseScraper):
    retailer_name = "ASOS"
    base_url = "https://www.asos.com"

    # ASOS search pages are JS-rendered, so we use their public search API
    search_api = "https://www.asos.com/api/product/search/v2/categories/0"

    def search(self, query: str) -> list[dict]:
        params = {
            "q": query,
            "store": "COM",
            "lang": "en-GB",
            "currency": "GBP",
            "rowlength": 4,
            "channel": "desktop-web",
            "country": "GB",
            "keyStoreDataversion": "mhabj6p-41",
            "limit": 20,
            "offset": 0,
        }
        headers = {
            **self.headers,
            "Referer": f"https://www.asos.com/search/?q={quote_plus(query)}",
        }

        try:
            import requests as req
            resp = req.get(
                self.search_api, headers=headers, params=params, timeout=self.timeout
            )
            resp.raise_for_status()
            data = resp.json()
        except Exception:
            return []

        results = []
        for product in data.get("products", []):
            price_obj = product.get("price", {})
            current = price_obj.get("current", {})
            price_val = current.get("value")
            if price_val is None:
                continue

            name = product.get("name", "")
            product_id = product.get("id", "")
            image_url = product.get("imageUrl", "")
            if image_url and not image_url.startswith("http"):
                image_url = "https://" + image_url

            product_url = f"{self.base_url}/prd/{product_id}" if product_id else ""

            results.append({
                "name": name,
                "price": float(price_val),
                "image_url": image_url,
                "product_url": product_url,
                "retailer": self.retailer_name,
            })

        return results

from urllib.parse import quote_plus

from .base import BaseScraper


class ZaraScraper(BaseScraper):
    retailer_name = "Zara"
    base_url = "https://www.zara.com"

    # Zara's internal search API (returns JSON)
    search_api = "https://www.zara.com/uk/en/category/0"

    def search(self, query: str) -> list[dict]:
        # Try the algolia-based search API that Zara uses internally
        api_url = "https://www.zara.com/uk/en/search"
        params = {"searchTerm": query, "ajax": "true"}

        headers = {
            **self.headers,
            "Referer": f"https://www.zara.com/uk/en/search?searchTerm={quote_plus(query)}",
            "Accept": "application/json",
        }

        try:
            import requests as req
            resp = req.get(api_url, headers=headers, params=params, timeout=self.timeout)
            resp.raise_for_status()
            data = resp.json()
        except Exception:
            # Fallback to HTML scraping
            return self._scrape_html(query)

        return self._parse_api_response(data)

    def _parse_api_response(self, data: dict) -> list[dict]:
        results = []

        # Navigate Zara's nested JSON structure
        product_groups = []
        for group in data.get("productGroups", []):
            for element in group.get("elements", []):
                commercial = element.get("commercialComponents", [])
                product_groups.extend(commercial)

        if not product_groups:
            # Alternative structure
            product_groups = data.get("products", data.get("items", []))

        for product in product_groups[:20]:
            name = product.get("name", product.get("title", ""))
            seo = product.get("seo", {})
            product_id = product.get("id", "")

            # Price extraction
            price_val = None
            price_info = product.get("price")
            if isinstance(price_info, (int, float)):
                price_val = price_info / 100  # Zara often stores prices in pence
            elif isinstance(price_info, str):
                price_val = self._parse_price(price_info)
            elif isinstance(price_info, dict):
                price_val = price_info.get("value") or price_info.get("current")
                if isinstance(price_val, (int, float)) and price_val > 1000:
                    price_val = price_val / 100

            if price_val is None:
                continue

            # Image
            image_url = ""
            xmedia = product.get("xmedia", product.get("images", []))
            if isinstance(xmedia, list) and xmedia:
                first = xmedia[0]
                if isinstance(first, dict):
                    image_url = first.get("url", first.get("src", ""))
                    if not image_url:
                        # Try nested path
                        xmedia_items = first.get("xmediaItems", [])
                        if xmedia_items:
                            image_url = xmedia_items[0].get("url", "")

            if image_url and not image_url.startswith("http"):
                image_url = f"https://static.zara.net{image_url}"

            # Product URL
            keyword = seo.get("keyword", "")
            seo_id = seo.get("seoProductId", product_id)
            if keyword and seo_id:
                product_url = f"https://www.zara.com/uk/en/{keyword}-p{seo_id}.html"
            elif product_id:
                product_url = f"https://www.zara.com/uk/en/-p{product_id}.html"
            else:
                product_url = ""

            results.append({
                "name": name,
                "price": float(price_val),
                "image_url": image_url,
                "product_url": product_url,
                "retailer": self.retailer_name,
            })

        return results

    def _scrape_html(self, query: str) -> list[dict]:
        url = f"https://www.zara.com/uk/en/search?searchTerm={quote_plus(query)}"
        soup = self._get(url)
        if not soup:
            return []

        results = []
        for item in soup.select(".product-grid-product, [data-productid]")[:20]:
            name_el = item.select_one(".product-grid-product-info__name, .name")
            price_el = item.select_one(".money-amount__main, .price")
            img_el = item.select_one("img")
            link_el = item.select_one("a")

            if not name_el or not price_el:
                continue

            name = name_el.get_text(strip=True)
            price_val = self._parse_price(price_el.get_text(strip=True))
            if price_val is None:
                continue

            image_url = ""
            if img_el:
                image_url = img_el.get("src", "") or img_el.get("data-src", "")

            product_url = ""
            if link_el and link_el.get("href"):
                href = link_el["href"]
                product_url = href if href.startswith("http") else f"https://www.zara.com{href}"

            results.append({
                "name": name,
                "price": price_val,
                "image_url": image_url,
                "product_url": product_url,
                "retailer": self.retailer_name,
            })

        return results

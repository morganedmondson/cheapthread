from urllib.parse import quote_plus

from .base import BaseScraper


class HmScraper(BaseScraper):
    retailer_name = "H&M"
    base_url = "https://www2.hm.com"

    # H&M uses a JSON API for search results
    search_api = "https://www2.hm.com/en_gb/search-results/_jcr_content/search.display.json"

    def search(self, query: str) -> list[dict]:
        params = {
            "q": query,
            "department": "",
            "sort": "ascPrice",
            "image-size": "small",
            "image": "stillLife",
            "offset": 0,
            "page-size": 20,
        }

        data = self._get_json(self.search_api, params=params)
        if not data:
            # Fallback: try scraping the HTML search page
            return self._scrape_html(query)

        results = []
        for product in data.get("products", []):
            price_text = product.get("price", "")
            price_val = self._parse_price(price_text)
            if price_val is None:
                # Try whitePrice or redPrice
                white = product.get("whitePrice", "")
                red = product.get("redPrice", "")
                price_val = self._parse_price(red) or self._parse_price(white)
            if price_val is None:
                continue

            name = product.get("title", "")
            link = product.get("link", "")
            product_url = f"https://www2.hm.com{link}" if link and not link.startswith("http") else link
            image_url = product.get("image", "")
            if image_url and not image_url.startswith("http"):
                image_url = f"https:{image_url}" if image_url.startswith("//") else f"https://www2.hm.com{image_url}"

            results.append({
                "name": name,
                "price": price_val,
                "image_url": image_url,
                "product_url": product_url,
                "retailer": self.retailer_name,
            })

        return results

    def _scrape_html(self, query: str) -> list[dict]:
        url = f"https://www2.hm.com/en_gb/search-results.html?q={quote_plus(query)}"
        soup = self._get(url)
        if not soup:
            return []

        results = []
        for item in soup.select("li.product-item")[:20]:
            name_el = item.select_one(".item-heading a, .product-item-headline")
            price_el = item.select_one(".item-price span, .price-value")
            img_el = item.select_one("img")
            link_el = item.select_one("a.item-link, a")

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
                product_url = href if href.startswith("http") else f"https://www2.hm.com{href}"

            results.append({
                "name": name,
                "price": price_val,
                "image_url": image_url,
                "product_url": product_url,
                "retailer": self.retailer_name,
            })

        return results

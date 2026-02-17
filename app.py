from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from fastapi import FastAPI, Query
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.requests import Request

from scrapers import AsosScraper, HmScraper, ZaraScraper

app = FastAPI(title="CheapThread")
app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")
templates = Jinja2Templates(directory=Path(__file__).parent / "templates")

SCRAPERS = [AsosScraper(), HmScraper(), ZaraScraper()]


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/api/search")
async def search(
    q: str = Query(..., min_length=1, description="Search query"),
    max_price: float = Query(None, ge=0, description="Maximum price in GBP"),
):
    results = []
    warnings = []

    def run_scraper(scraper):
        try:
            return scraper.retailer_name, scraper.search(q), None
        except Exception as e:
            return scraper.retailer_name, [], f"{scraper.retailer_name}: {e}"

    with ThreadPoolExecutor(max_workers=3) as executor:
        futures = [executor.submit(run_scraper, s) for s in SCRAPERS]
        for future in as_completed(futures):
            name, items, warning = future.result()
            results.extend(items)
            if warning:
                warnings.append(warning)

    if max_price is not None:
        results = [r for r in results if r["price"] <= max_price]

    results.sort(key=lambda r: r["price"])

    return {"results": results, "warnings": warnings, "count": len(results)}

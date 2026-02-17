const form = document.getElementById("search-form");
const queryInput = document.getElementById("query");
const maxPriceInput = document.getElementById("max-price");
const resultsGrid = document.getElementById("results");
const resultsInfo = document.getElementById("results-info");
const warningsDiv = document.getElementById("warnings");
const loadingDiv = document.getElementById("loading");
const searchBtn = document.getElementById("search-btn");

form.addEventListener("submit", async (e) => {
    e.preventDefault();

    const query = queryInput.value.trim();
    if (!query) return;

    // Build URL
    const params = new URLSearchParams({ q: query });
    const maxPrice = maxPriceInput.value;
    if (maxPrice) params.set("max_price", maxPrice);

    // UI: loading state
    resultsGrid.innerHTML = "";
    resultsInfo.hidden = true;
    warningsDiv.hidden = true;
    loadingDiv.hidden = false;
    searchBtn.disabled = true;
    searchBtn.textContent = "Searching...";

    try {
        const resp = await fetch(`/api/search?${params}`);
        const data = await resp.json();

        // Warnings
        if (data.warnings && data.warnings.length > 0) {
            warningsDiv.innerHTML = data.warnings
                .map((w) => `<div>${escapeHtml(w)}</div>`)
                .join("");
            warningsDiv.hidden = false;
        }

        // Results info
        resultsInfo.textContent = `${data.count} result${data.count !== 1 ? "s" : ""} found`;
        resultsInfo.hidden = false;

        // Render results
        if (data.results.length === 0) {
            resultsGrid.innerHTML = '<div class="no-results">No results found. Try a different search or increase your max price.</div>';
        } else {
            resultsGrid.innerHTML = data.results.map(productCard).join("");
        }
    } catch (err) {
        resultsGrid.innerHTML = `<div class="no-results">Something went wrong. Please try again.</div>`;
        resultsInfo.hidden = true;
    } finally {
        loadingDiv.hidden = true;
        searchBtn.disabled = false;
        searchBtn.textContent = "Search";
    }
});

function productCard(product) {
    const imgSrc = product.image_url || "";
    const imgTag = imgSrc
        ? `<img src="${escapeAttr(imgSrc)}" alt="${escapeAttr(product.name)}" loading="lazy" onerror="this.style.display='none'">`
        : `<div style="height:240px;background:#eee;"></div>`;

    return `
        <div class="product-card">
            ${imgTag}
            <div class="card-body">
                <div class="retailer-badge">${escapeHtml(product.retailer)}</div>
                <div class="product-name">${escapeHtml(product.name)}</div>
                <div class="product-price">&pound;${product.price.toFixed(2)}</div>
                ${product.product_url ? `<a href="${escapeAttr(product.product_url)}" target="_blank" rel="noopener" class="view-btn">View on site</a>` : ""}
            </div>
        </div>
    `;
}

function escapeHtml(str) {
    const div = document.createElement("div");
    div.textContent = str;
    return div.innerHTML;
}

function escapeAttr(str) {
    return str.replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/'/g, "&#39;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

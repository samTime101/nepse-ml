const statusEl = document.getElementById("status");
const statusText = document.getElementById("statusText");
const notice = document.getElementById("notice");
const refreshButton = document.getElementById("refreshButton");

const indexValue = document.getElementById("indexValue");
const indexChange = document.getElementById("indexChange");
const indexHigh = document.getElementById("indexHigh");
const indexLow = document.getElementById("indexLow");
const updatedAt = document.getElementById("updatedAt");

const summaryGrid = document.getElementById("summaryGrid");
const gainersList = document.getElementById("gainersList");
const losersList = document.getElementById("losersList");
const stockRows = document.getElementById("stockRows");
const stockCount = document.getElementById("stockCount");
const searchInput = document.getElementById("searchInput");
const emptyState = document.getElementById("emptyState");

const numberFormat = new Intl.NumberFormat("en-US", {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});
const compactFormat = new Intl.NumberFormat("en-US", {
  notation: "compact",
  maximumFractionDigits: 2,
});
const integerFormat = new Intl.NumberFormat("en-US");

let stocks = [];
let isLoading = false;

function setStatus(text, state) {
  statusText.textContent = text;
  statusEl.classList.toggle("is-live", state === "live");
  statusEl.classList.toggle("is-error", state === "error");
}

function showNotice(message) {
  notice.textContent = message;
  notice.hidden = false;
}

function hideNotice() {
  notice.hidden = true;
}

function formatPercent(value) {
  const number = Number(value) || 0;
  return `${number > 0 ? "+" : ""}${number.toFixed(2)}%`;
}

function formatCompact(value) {
  const number = Number(value) || 0;
  if (Math.abs(number) < 1000) return integerFormat.format(number);
  return compactFormat.format(number);
}

function formatTime(value) {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "—";
  return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
}

function cleanLabel(label) {
  return String(label || "")
    .replace(/^Total\s+/i, "")
    .replace(/\s*Rs:?$/i, "")
    .replace(/:$/, "")
    .trim();
}

function renderIndex(index) {
  indexValue.textContent = numberFormat.format(index.close || 0);

  const change = Number(index.change) || 0;
  const changePercent = Number(index.changePercent) || 0;
  indexChange.textContent = `${change > 0 ? "+" : ""}${numberFormat.format(change)} (${formatPercent(changePercent)})`;
  indexChange.className = `index-change ${change >= 0 ? "positive" : "negative"}`;

  indexHigh.textContent = numberFormat.format(index.high || 0);
  indexLow.textContent = numberFormat.format(index.low || 0);
}

function renderSummary(items) {
  summaryGrid.replaceChildren();

  const fragment = document.createDocumentFragment();
  items.forEach((item) => {
    const label = cleanLabel(item.label);
    const isMoney = /turnover|capitalization/i.test(item.label);
    const value = Number(item.value) || 0;

    const card = document.createElement("article");
    card.className = "summary-card";

    const labelEl = document.createElement("p");
    labelEl.className = "label";
    labelEl.textContent = label;

    const valueEl = document.createElement("p");
    valueEl.className = "value";
    valueEl.textContent = isMoney ? `Rs ${formatCompact(value)}` : formatCompact(value);

    card.append(labelEl, valueEl);
    fragment.append(card);
  });
  summaryGrid.append(fragment);
}

function renderMovers(list, items) {
  list.replaceChildren();

  if (!items.length) {
    const empty = document.createElement("li");
    empty.className = "empty";
    empty.textContent = "No data available.";
    list.append(empty);
    return;
  }

  const fragment = document.createDocumentFragment();
  items.slice(0, 5).forEach((item, index) => {
    const change = Number(item.percentageChange) || 0;

    const row = document.createElement("li");
    row.className = "mover";

    const rank = document.createElement("span");
    rank.className = "rank";
    rank.textContent = String(index + 1).padStart(2, "0");

    const name = document.createElement("div");
    name.className = "mover-name";

    const symbol = document.createElement("p");
    symbol.className = "mover-symbol";
    symbol.textContent = item.symbol || "—";

    const company = document.createElement("p");
    company.className = "mover-company";
    company.textContent = item.securityName || "";
    company.title = item.securityName || "";

    name.append(symbol, company);

    const price = document.createElement("span");
    price.className = "mover-price";
    price.textContent = numberFormat.format(Number(item.ltp) || 0);

    const badge = document.createElement("span");
    badge.className = `change-badge ${change >= 0 ? "positive" : "negative"}`;
    badge.textContent = formatPercent(change);

    row.append(rank, name, price, badge);
    fragment.append(row);
  });

  list.append(fragment);
}

function renderStocks() {
  const query = searchInput.value.trim().toLowerCase();
  const filtered = stocks.filter((stock) => {
    return (
      stock.symbol.toLowerCase().includes(query) ||
      stock.name.toLowerCase().includes(query)
    );
  });

  stockRows.replaceChildren();
  stockCount.textContent = `${filtered.length} shown`;
  emptyState.hidden = filtered.length > 0;

  const fragment = document.createDocumentFragment();
  filtered.forEach((stock) => {
    const change = Number(stock.changePercent) || 0;
    const row = document.createElement("tr");

    const symbol = document.createElement("td");
    symbol.className = "symbol";
    symbol.textContent = stock.symbol;

    const company = document.createElement("td");
    company.className = "company";
    company.textContent = stock.name;
    company.title = stock.name;

    const ltp = document.createElement("td");
    ltp.className = "num";
    ltp.textContent = numberFormat.format(Number(stock.ltp) || 0);

    const changeCell = document.createElement("td");
    changeCell.className = `num ${change >= 0 ? "positive" : "negative"}`;
    changeCell.textContent = formatPercent(change);

    const volume = document.createElement("td");
    volume.className = "num";
    volume.textContent = integerFormat.format(Number(stock.volume) || 0);

    row.append(symbol, company, ltp, changeCell, volume);
    fragment.append(row);
  });

  stockRows.append(fragment);
}

function render(data) {
  renderIndex(data.index || {});
  renderSummary(data.summary || []);
  renderMovers(gainersList, data.gainers || []);
  renderMovers(losersList, data.losers || []);
  stocks = data.stocks || [];
  renderStocks();
  updatedAt.textContent = formatTime(data.updatedAt);
}

async function loadDashboard() {
  if (isLoading) return;
  isLoading = true;
  refreshButton.disabled = true;
  setStatus("Refreshing…", "loading");

  try {
    const response = await fetch("/api/dashboard", { cache: "no-store" });
    if (!response.ok) {
      const body = await response.json().catch(() => ({}));
      throw new Error(body.detail || `Server returned ${response.status}`);
    }

    render(await response.json());
    hideNotice();
    setStatus("Live", "live");
  } catch (error) {
    setStatus("Connection lost", "error");
    showNotice(`Could not load market data. ${error.message}`);
  } finally {
    isLoading = false;
    refreshButton.disabled = false;
  }
}

searchInput.addEventListener("input", renderStocks);
refreshButton.addEventListener("click", loadDashboard);
document.addEventListener("visibilitychange", () => {
  if (!document.hidden) loadDashboard();
});

loadDashboard();
setInterval(loadDashboard, 30000);

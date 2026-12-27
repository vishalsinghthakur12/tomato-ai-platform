from fastapi import APIRouter
from fastapi.responses import HTMLResponse

router = APIRouter(tags=["Dashboard"])


@router.get("/dashboard", response_class=HTMLResponse)
def dashboard():
    return HTMLResponse("""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Tomato AI | Team Dashboard</title>

<style>
    body {
        margin: 0;
        padding: 24px;
        font-family: Arial, sans-serif;
        background: #f5f6fa;
        color: #202333;
    }

    h1 { margin-bottom: 5px; }
    .muted { color: #737887; }

    .topbar {
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 15px;
        margin-bottom: 24px;
    }

    input, button {
        padding: 11px;
        border: 1px solid #d5d8e0;
        border-radius: 7px;
        font-size: 14px;
    }

    input { min-width: 240px; }
    button {
        background: #d94b32;
        color: white;
        border: none;
        cursor: pointer;
    }

    button:hover { background: #b93b27; }

    .grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
        gap: 15px;
        margin-bottom: 24px;
    }

    .card, .panel {
        background: white;
        padding: 20px;
        border-radius: 12px;
        box-shadow: 0 2px 8px #0000000a;
    }

    .metric {
        font-size: 26px;
        font-weight: bold;
        margin-top: 12px;
        overflow-wrap: anywhere;
    }

    .panel { margin-bottom: 20px; overflow-x: auto; }

    table {
        width: 100%;
        border-collapse: collapse;
        min-width: 600px;
    }

    th, td {
        text-align: left;
        padding: 12px;
        border-bottom: 1px solid #eceef2;
        font-size: 13px;
    }

    th { color: #737887; }

    .status { font-weight: bold; }
    .error { color: #c0392b; }
    .success { color: #16834a; }

    #message {
        margin: 12px 0;
        color: #b93b27;
        min-height: 18px;
    }

    @media (max-width: 600px) {
        body { padding: 14px; }
        input { min-width: 180px; width: 100%; }
    }
</style>
</head>

<body>

<div class="topbar">
    <div>
        <h1>🍅 Tomato AI Dashboard</h1>
        <div class="muted">Team API usage and observability</div>
    </div>

    <div>
        <input id="apiKey" type="password"
               placeholder="Enter your team API key">
        <button onclick="loadDashboard()">Load Dashboard</button>
    </div>
</div>

<div id="message">Enter your team API key to load metrics.</div>

<div class="grid">
    <div class="card">
        <div class="muted">Total Requests</div>
        <div class="metric" id="totalRequests">—</div>
    </div>

    <div class="card">
        <div class="muted">Successful Requests</div>
        <div class="metric" id="successRequests">—</div>
    </div>

    <div class="card">
        <div class="muted">Failed Requests</div>
        <div class="metric" id="failedRequests">—</div>
    </div>

    <div class="card">
        <div class="muted">Average Latency</div>
        <div class="metric" id="avgLatency">—</div>
    </div>

    <div class="card">
        <div class="muted">p50 Latency</div>
        <div class="metric" id="p50Latency">—</div>
    </div>

    <div class="card">
        <div class="muted">p95 Latency</div>
        <div class="metric" id="p95Latency">—</div>
    </div>

    <div class="card">
        <div class="muted">Total Tokens</div>
        <div class="metric" id="totalTokens">—</div>
    </div>

    <div class="card">
        <div class="muted">Total Spend</div>
        <div class="metric" id="totalSpend">—</div>
    </div>

    <div class="card">
        <div class="muted">Cache Hit Rate</div>
        <div class="metric" id="cacheRate">—</div>
    </div>

    <div class="card">
        <div class="muted">Cache Hits</div>
        <div class="metric" id="cacheHits">—</div>
    </div>

    <div class="card">
        <div class="muted">Cache Misses</div>
        <div class="metric" id="cacheMisses">—</div>
    </div>

    <div class="card">
        <div class="muted">Fallback Requests</div>
        <div class="metric" id="fallbackCount">—</div>
    </div>
</div>

<div class="panel">
    <h2>Provider Performance</h2>
    <table>
        <thead>
            <tr>
                <th>Provider</th>
                <th>Requests</th>
                <th>Average Latency</th>
                <th>Tokens</th>
            </tr>
        </thead>
        <tbody id="providerRows">
            <tr><td colspan="4">No data loaded.</td></tr>
        </tbody>
    </table>
</div>

<div class="panel">
    <h2>Recent Request Traces</h2>
    <table>
        <thead>
            <tr>
                <th>Request ID</th>
                <th>Provider</th>
                <th>Model</th>
                <th>Status</th>
                <th>Tokens</th>
                <th>Cost (INR)</th>
                <th>Latency (ms)</th>
                <th>Cache</th>
                <th>Fallback</th>
            </tr>
        </thead>
        <tbody id="traceRows">
            <tr><td colspan="9">No data loaded.</td></tr>
        </tbody>
    </table>
</div>

<script>
function number(value) {
    return Number(value || 0).toLocaleString("en-IN");
}

function money(value) {
    return "₹" + Number(value || 0).toFixed(4);
}

function safe(value) {
    return String(value ?? "—").replace(/[&<>"']/g, char => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "'"
    })[char]);
}

async function apiGet(path, key) {
    const response = await fetch(path, {
        headers: { "X-API-Key": key }
    });

    if (!response.ok) {
        const message = await response.text();
        throw new Error("API " + response.status + ": " + message);
    }

    return response.json();
}

async function loadDashboard() {
    const key = document.getElementById("apiKey").value.trim();
    const message = document.getElementById("message");

    if (!key) {
        message.textContent = "Please enter your team API key.";
        return;
    }

    message.textContent = "Loading dashboard...";

    try {
        const [summary, traces, providers] = await Promise.all([
            apiGet("/api/observability/summary", key),
            apiGet("/api/observability/traces", key),
            apiGet("/api/observability/providers", key)
        ]);

        document.getElementById("totalRequests").textContent =
            number(summary.total_requests);

        document.getElementById("successRequests").textContent =
            number(summary.successful_requests);

        document.getElementById("failedRequests").textContent =
            number(summary.failed_requests);

        document.getElementById("avgLatency").textContent =
            number(summary.average_latency_ms) + " ms";

        document.getElementById("p50Latency").textContent =
            number(summary.p50_latency_ms) + " ms";

        document.getElementById("p95Latency").textContent =
            number(summary.p95_latency_ms) + " ms";

        document.getElementById("totalTokens").textContent =
            number(summary.total_tokens);

        document.getElementById("totalSpend").textContent =
            money(summary.total_spend_inr);

        document.getElementById("cacheRate").textContent =
            number(summary.cache_hit_rate_percent) + "%";

        document.getElementById("cacheHits").textContent =
            number(summary.cache_hits);

        document.getElementById("cacheMisses").textContent =
            number(summary.cache_misses);

        document.getElementById("fallbackCount").textContent =
            number(summary.fallback_count);

        const providerItems = Array.isArray(providers)
            ? providers
            : (providers.providers || []);

        document.getElementById("providerRows").innerHTML =
            providerItems.length
            ? providerItems.map(p => `
                <tr>
                    <td>${safe(p.provider)}</td>
                    <td>${number(p.requests)}</td>
                    <td>${number(p.average_latency_ms)} ms</td>
                    <td>${number(p.total_tokens)}</td>
                </tr>
            `).join("")
            : '<tr><td colspan="4">No provider data yet.</td></tr>';

        const traceItems = Array.isArray(traces)
            ? traces
            : (traces.traces || []);

        document.getElementById("traceRows").innerHTML =
            traceItems.length
            ? traceItems.map(t => `
                <tr>
                    <td>${safe(t.request_id)}</td>
                    <td>${safe(t.provider)}</td>
                    <td>${safe(t.actual_model)}</td>
                    <td class="status ${Number(t.status_code) < 400 ? "success" : "error"}">
                        ${safe(t.status_code)}
                    </td>
                    <td>${number(t.total_tokens)}</td>
                    <td>${money(t.cost_inr)}</td>
                    <td>${number(t.latency_ms)}</td>
                    <td>${t.cache_hit ? "Yes" : "No"}</td>
                    <td>${t.fallback_used ? "Yes" : "No"}</td>
                </tr>
            `).join("")
            : '<tr><td colspan="9">No request traces yet.</td></tr>';

        message.textContent = "Dashboard loaded successfully.";

    } catch (error) {
        message.textContent = error.message;
    }
}
</script>

</body>
</html>
""")

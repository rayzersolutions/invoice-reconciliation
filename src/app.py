import sys
from pathlib import Path
from flask import Flask, render_template_string

# Adiciona a raiz do projeto ao caminho de busca do Python
sys.path.insert(0, str(Path(__file__).parent.parent))
from src.reconciler import reconcile, load_data

app = Flask(__name__, static_folder="static")

BASE_DIR  = Path(__file__).parent.parent
INPUT_DIR = BASE_DIR / "data" / "input"


def get_results():
    """Loads CSVs and runs reconciliation."""
    invoices, payments = load_data(
        INPUT_DIR / "invoices.csv",
        INPUT_DIR / "payments.csv"
    )
    return reconcile(invoices, payments)


def fmt(value):
    """
    Formats a number in Brazilian standard: 9.999,99
    Returns '—' if value is None.
    Negative values are prefixed with a minus sign.
    """
    if value is None:
        return '—'
    formatted = f"{abs(value):,.2f}"
    formatted = formatted.replace(",", "X")
    formatted = formatted.replace(".", ",")
    formatted = formatted.replace("X", ".")
    return f"-{formatted}" if value < 0 else formatted


HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en" data-theme="dark">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Invoice & Payments Reconciliation</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=PT+Mono&display=swap" rel="stylesheet">

    <style>
        /* =================================================================
           THEME VARIABLES
           All colors defined here. Switching theme = switching variables.
           ================================================================= */
        :root[data-theme="dark"] {
            --bg-primary:    #13161f;
            --bg-secondary:  #1a1e2e;
            --bg-tertiary:   #111422;
            --bg-hover:      #1e2338;
            --border:        #252a3d;
            --border-strong: #3a4160;
            --text-primary:  #f1f5f9;
            --text-secondary:#cbd5e1;
            --text-muted:    #5a6480;
        }

        :root[data-theme="light"] {
            --bg-primary:    #f4f6fb;
            --bg-secondary:  #ffffff;
            --bg-tertiary:   #eef1f8;
            --bg-hover:      #f0f3fa;
            --border:        #dde3f0;
            --border-strong: #b0bcd8;
            --text-primary:  #0f172a;
            --text-secondary:#1e293b;
            --text-muted:    #7a8aaa;
        }

        /* Category palette — variations of #0044c3 only, no purple */
        :root {
            --cat-exact:      #34d399;
            --cat-tolerance:  #0044c3;
            --cat-divergence: #f87171;
            --cat-unpaid:     #fbbf24;
            --cat-orphan:     #0077ff;

            --cat-exact-bg:      #0d3326;
            --cat-tolerance-bg:  #001a4d;
            --cat-divergence-bg: #3b0d0d;
            --cat-unpaid-bg:     #3b2800;
            --cat-orphan-bg:     #002966;
        }

        * { margin: 0; padding: 0; box-sizing: border-box; }

        body {
            font-family: 'Inter', system-ui, sans-serif;
            background: var(--bg-primary);
            color: var(--text-secondary);
            min-height: 100vh;
            transition: background 0.2s, color 0.2s;
        }

        /* =================================================================
           HEADER
           ================================================================= */
        header {
            background: var(--bg-secondary);
            border-bottom: 1px solid var(--border);
            padding: 0 40px;
            height: 64px;
            display: flex;
            align-items: center;
            gap: 20px;
            overflow: hidden;
        }

        /* Logo area — fixed size, overflow contained */
        .logo-area {
            width: 200px;
            height: 48px;
            flex-shrink: 0;
            display: flex;
            align-items: center;
            overflow: hidden;
        }

        .logo-area img {
            max-width: 100%;
            max-height: 100%;
            width: auto;
            height: auto;
            object-fit: contain;
            object-position: left center;
            display: block;
        }

        .header-divider {
            width: 1px;
            height: 28px;
            background: var(--border);
            flex-shrink: 0;
        }

        .header-title {
            font-size: 0.9rem;
            font-weight: 600;
            color: var(--text-primary);
            white-space: nowrap;
        }

        .badge {
            background: #001a4d;
            color: #4d8fff;
            font-size: 0.68rem;
            padding: 3px 10px;
            border-radius: 20px;
            border: 1px solid #0044c3;
            font-weight: 600;
            letter-spacing: 0.06em;
            flex-shrink: 0;
        }

        .header-meta {
            font-size: 0.78rem;
            color: var(--text-muted);
            white-space: nowrap;
        }

        /* Theme toggle button — monochromatic, no accent color */
        .theme-btn {
            margin-left: auto;
            background: none;
            border: 1px solid var(--border-strong);
            color: var(--text-muted);
            width: 32px;
            height: 32px;
            border-radius: 6px;
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 0.9rem;
            flex-shrink: 0;
            transition: border-color 0.15s, color 0.15s;
        }

        .theme-btn:hover {
            border-color: var(--text-muted);
            color: var(--text-primary);
        }

        /* =================================================================
           MAIN CONTENT
           ================================================================= */
        main {
            max-width: 1280px;
            margin: 0 auto;
            padding: 28px 40px;
        }

        /* =================================================================
           SUMMARY CARDS
           ================================================================= */
        .summary-grid {
            display: grid;
            grid-template-columns: repeat(5, 1fr);
            gap: 14px;
            margin-bottom: 20px;
        }

        .summary-card {
            background: var(--bg-secondary);
            border: 1px solid var(--border);
            border-radius: 10px;
            padding: 18px 16px;
            text-align: center;
        }

        .summary-card .count {
            font-family: 'PT Mono', monospace;
            font-size: 2rem;
            font-weight: 700;
            line-height: 1;
            margin-bottom: 6px;
        }

        .summary-card .label {
            font-size: 0.69rem;
            color: var(--text-muted);
            text-transform: uppercase;
            letter-spacing: 0.08em;
        }

        .color-exact      { color: var(--cat-exact); }
        .color-tolerance  { color: var(--cat-tolerance); }
        .color-divergence { color: var(--cat-divergence); }
        .color-unpaid     { color: var(--cat-unpaid); }
        .color-orphan     { color: var(--cat-orphan); }

        .border-exact      { border-top: 3px solid var(--cat-exact); }
        .border-tolerance  { border-top: 3px solid var(--cat-tolerance); }
        .border-divergence { border-top: 3px solid var(--cat-divergence); }
        .border-unpaid     { border-top: 3px solid var(--cat-unpaid); }
        .border-orphan     { border-top: 3px solid var(--cat-orphan); }

        /* =================================================================
           PRECISION BAR
           ================================================================= */
        .precision-bar {
            background: var(--bg-secondary);
            border: 1px solid var(--border);
            border-radius: 10px;
            padding: 16px 24px;
            margin-bottom: 20px;
            display: flex;
            align-items: center;
            gap: 24px;
        }

        .precision-value {
            font-family: 'PT Mono', monospace;
            font-size: 1.7rem;
            font-weight: 700;
            color: var(--cat-exact);
        }

        .precision-label {
            font-size: 0.76rem;
            color: var(--text-muted);
        }

        .bar-track {
            flex: 1;
            height: 7px;
            background: var(--border);
            border-radius: 4px;
            overflow: hidden;
        }

        .bar-fill {
            height: 100%;
            background: linear-gradient(90deg, var(--cat-exact), var(--cat-orphan));
            border-radius: 4px;
        }

        /* =================================================================
           FILTER BUTTONS
           ================================================================= */
        .filters {
            display: flex;
            gap: 8px;
            margin-bottom: 14px;
            flex-wrap: wrap;
        }

        .filter-btn {
            background: var(--bg-secondary);
            border: 1px solid var(--border);
            color: var(--text-muted);
            padding: 6px 14px;
            border-radius: 6px;
            cursor: pointer;
            font-size: 0.77rem;
            font-family: 'Inter', sans-serif;
            transition: all 0.15s;
        }

        .filter-btn:hover, .filter-btn.active {
            background: var(--bg-hover);
            color: var(--text-primary);
            border-color: var(--border-strong);
        }

        /* =================================================================
           TABLE
           ================================================================= */
        .table-container {
            background: var(--bg-secondary);
            border: 1px solid var(--border);
            border-radius: 10px;
            overflow: hidden;
        }

        table {
            width: 100%;
            border-collapse: collapse;
            font-size: 0.82rem;
        }

        thead { background: var(--bg-tertiary); }

        th {
            padding: 10px 16px;
            text-align: left;
            font-size: 0.69rem;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            color: var(--text-muted);
            font-weight: 600;
            border-bottom: 1px solid var(--border);
            white-space: nowrap;
        }

        /* Numeric column headers aligned right */
        th.num { text-align: right; }

        td {
            padding: 10px 16px;
            border-bottom: 1px solid var(--border);
            vertical-align: middle;
            color: var(--text-secondary);
        }

        tr:last-child td { border-bottom: none; }
        tr:hover td { background: var(--bg-hover); }

        /* Monospaced + right-aligned for all numeric/id columns */
        .mono {
            font-family: 'PT Mono', monospace;
            font-size: 0.81rem;
            text-align: right;
            white-space: nowrap;
        }

        /* Invoice and Payment IDs: monospaced but left-aligned */
        .mono-left {
            font-family: 'PT Mono', monospace;
            font-size: 0.81rem;
            text-align: left;
            white-space: nowrap;
        }

        /* Category pill */
        .category-pill {
            display: inline-block;
            padding: 3px 10px;
            border-radius: 20px;
            font-size: 0.67rem;
            font-weight: 600;
            letter-spacing: 0.05em;
            white-space: nowrap;
        }

        .pill-MATCH_EXACT      { background: var(--cat-exact-bg);      color: var(--cat-exact); }
        .pill-MATCH_TOLERANCE  { background: var(--cat-tolerance-bg);  color: #4d8fff; }
        .pill-DIVERGENCE_VALUE { background: var(--cat-divergence-bg); color: var(--cat-divergence); }
        .pill-INVOICE_UNPAID   { background: var(--cat-unpaid-bg);     color: var(--cat-unpaid); }
        .pill-PAYMENT_ORPHAN   { background: var(--cat-orphan-bg);     color: var(--cat-orphan); }

        .evidence {
            font-size: 0.72rem;
            color: var(--text-muted);
            max-width: 340px;
            line-height: 1.45;
        }

        @media (max-width: 900px) {
            .summary-grid { grid-template-columns: repeat(3, 1fr); }
            main { padding: 20px; }
            header { padding: 0 20px; }
        }
    </style>
</head>
<body>

<header>
    <div class="logo-area">
        <img id="logo-img" src="/static/logo-dark.png" alt="Rayzer Solutions">
    </div>

    <div class="header-divider"></div>

    <span class="header-title">Invoice & Payments Reconciliation</span>
    <span class="badge">DEMO</span>
    <span class="header-meta">{{ total }} records processed</span>

    <button class="theme-btn" onclick="toggleTheme()" title="Toggle theme" id="theme-btn">☽</button>
</header>

<main>

    <div class="summary-grid">
        <div class="summary-card border-exact">
            <div class="count color-exact">{{ counts.MATCH_EXACT or 0 }}</div>
            <div class="label">Exact Match</div>
        </div>
        <div class="summary-card border-tolerance">
            <div class="count color-tolerance">{{ counts.MATCH_TOLERANCE or 0 }}</div>
            <div class="label">Tolerance Match</div>
        </div>
        <div class="summary-card border-divergence">
            <div class="count color-divergence">{{ counts.DIVERGENCE_VALUE or 0 }}</div>
            <div class="label">Divergence</div>
        </div>
        <div class="summary-card border-unpaid">
            <div class="count color-unpaid">{{ counts.INVOICE_UNPAID or 0 }}</div>
            <div class="label">Unpaid</div>
        </div>
        <div class="summary-card border-orphan">
            <div class="count color-orphan">{{ counts.PAYMENT_ORPHAN or 0 }}</div>
            <div class="label">Orphan Payment</div>
        </div>
    </div>

    <div class="precision-bar">
        <div>
            <div class="precision-value">{{ precision }}%</div>
            <div class="precision-label">Matching precision</div>
        </div>
        <div class="bar-track">
            <div class="bar-fill" style="width: {{ precision }}%"></div>
        </div>
    </div>

    <div class="filters">
        <button class="filter-btn active" onclick="filterTable('ALL', this)">All</button>
        <button class="filter-btn" onclick="filterTable('MATCH_EXACT', this)">Exact Match</button>
        <button class="filter-btn" onclick="filterTable('MATCH_TOLERANCE', this)">Tolerance Match</button>
        <button class="filter-btn" onclick="filterTable('DIVERGENCE_VALUE', this)">Divergence</button>
        <button class="filter-btn" onclick="filterTable('INVOICE_UNPAID', this)">Unpaid</button>
        <button class="filter-btn" onclick="filterTable('PAYMENT_ORPHAN', this)">Orphan Payment</button>
    </div>

    <div class="table-container">
        <table id="results-table">
            <thead>
                <tr>
                    <th>Invoice</th>
                    <th>Payment</th>
                    <th class="num">Invoice Amount</th>
                    <th class="num">Paid Amount</th>
                    <th class="num">Difference</th>
                    <th>Category</th>
                    <th>Evidence</th>
                </tr>
            </thead>
            <tbody>
                {% for row in results %}
                <tr data-category="{{ row.category }}">
                    <td class="mono-left">{{ row.invoice_id or '—' }}</td>
                    <td class="mono-left">{{ row.payment_id or '—' }}</td>
                    <td class="mono">{{ fmt(row.invoice_amount) }}</td>
                    <td class="mono">{{ fmt(row.paid_amount) }}</td>
                    <td class="mono">{{ fmt(row.difference) }}</td>
                    <td><span class="category-pill pill-{{ row.category }}">{{ row.category }}</span></td>
                    <td class="evidence">{{ row.evidence }}</td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
    </div>

</main>

<script>
    let currentTheme = 'dark';

    // Switches between dark and light theme.
    // Updates CSS variables, logo image and button icon.
    function toggleTheme() {
        currentTheme = currentTheme === 'dark' ? 'light' : 'dark';
        document.documentElement.setAttribute('data-theme', currentTheme);
        document.getElementById('logo-img').src =
            currentTheme === 'dark' ? '/static/logo-dark.png' : '/static/logo-light.png';
        document.getElementById('theme-btn').textContent =
            currentTheme === 'dark' ? '☽' : '○';
    }

    // Filters table rows by category.
    // Shows all rows when category is 'ALL'.
    function filterTable(category, btn) {
        document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        document.querySelectorAll('#results-table tbody tr').forEach(row => {
            row.style.display =
                (category === 'ALL' || row.dataset.category === category) ? '' : 'none';
        });
    }
</script>

</body>
</html>
"""


@app.route("/")
def index():
    """Main route — runs reconciliation and renders the interface."""
    results = get_results()

    counts = {}
    for r in results:
        cat = r["category"]
        counts[cat] = counts.get(cat, 0) + 1

    total     = len(results)
    matches   = counts.get("MATCH_EXACT", 0) + counts.get("MATCH_TOLERANCE", 0)
    precision = round(matches / total * 100, 1) if total > 0 else 0

    return render_template_string(
        HTML_TEMPLATE,
        results=results,
        counts=counts,
        total=total,
        precision=precision,
        fmt=fmt,
    )


if __name__ == "__main__":
    print("Server started at http://localhost:5000")
    app.run(debug=True, port=5000)
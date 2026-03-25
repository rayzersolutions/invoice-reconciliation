# Invoice & Payments Reconciliation

Automated reconciliation of invoices, payments and bank statements with traceable discrepancies and exportable evidence.

Built as a technical portfolio project targeting fintech and financial operations environments.

---

## What it does

- Matches invoices against payments using configurable keys and value tolerances
- Automatically categorizes each result with a full evidence string
- Exports audit-ready reports in CSV and JSON grouped by category

## Output categories

| Category | Description |
|---|---|
| `MATCH_EXACT` | Invoice and payment amounts are identical |
| `MATCH_TOLERANCE` | Difference is within the configured tolerance (default 2%) |
| `DIVERGENCE_VALUE` | Payment exists but amount is outside tolerance |
| `INVOICE_UNPAID` | Invoice with no corresponding payment |
| `PAYMENT_ORPHAN` | Payment with no corresponding invoice |

## Project structure
```
invoice-reconciliation/
├── src/
│   ├── generate_data.py   # generates synthetic test data (invoices + payments)
│   ├── reconciler.py      # core reconciliation engine
│   └── app.py             # Flask web interface
├── tests/
│   └── test_reconciler.py # 7 pytest unit tests covering all categories
├── data/
│   ├── input/             # input CSVs (gitignored)
│   └── output/            # generated reports (gitignored)
├── conftest.py
└── requirements.txt
```

## Stack

Python 3.12 · pandas · Flask · pytest

## Running locally
```bash
# Install dependencies
pip install -r requirements.txt

# Generate synthetic test data
python src/generate_data.py

# Run reconciliation (outputs CSV + JSON to data/output/)
python src/reconciler.py

# Launch web interface at http://localhost:5000
python src/app.py
```

## Running tests
```bash
pytest tests/ -v
```
```
7 passed in 0.52s
```

## Key technical decisions

**Configurable tolerance** — the `tolerance` parameter in `reconciler.py` is passed explicitly to every function call, making it easy to adjust per client or per reconciliation run without touching business logic.

**Evidence strings** — every result record includes a human-readable `evidence` field describing exactly why it was categorized as it was. This makes audit trails actionable without requiring access to the source code.

**Idempotent data generation** — `generate_data.py` uses a fixed random seed (`42`), so test data is always identical across machines and runs. This makes test results fully reproducible.

**Separation of concerns** — data generation, reconciliation logic, reporting and web interface are fully decoupled. Each module can be used independently.

---

*Part of the [Rayzer Solutions](https://solutions.rayzer.com.br) technical portfolio.*
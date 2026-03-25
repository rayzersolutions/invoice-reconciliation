from flask import Flask, render_template_string, jsonify
from pathlib import Path
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
# Adiciona a raiz do projeto ao caminho de busca do Python
# para que o módulo src.reconciler seja encontrado corretamente
from src.reconciler import reconcile, load_data

# =============================================================================
# CONFIGURAÇÃO DO SERVIDOR FLASK
# Flask é um framework que transforma seu script Python em um servidor web.
# Quando você rodar esse arquivo, ele vai iniciar um servidor local
# acessível pelo navegador em http://localhost:5000
# =============================================================================

app = Flask(__name__)

# Caminhos dos arquivos de dados relativos à raiz do projeto
BASE_DIR  = Path(__file__).parent.parent
INPUT_DIR = BASE_DIR / "data" / "input"


def get_results():
    """
    Carrega os dados e executa a conciliação.
    Essa função é chamada toda vez que a página é acessada,
    garantindo que os dados exibidos estão sempre atualizados.
    """
    invoices, payments = load_data(
        INPUT_DIR / "invoices.csv",
        INPUT_DIR / "payments.csv"
    )
    return reconcile(invoices, payments)


# =============================================================================
# TEMPLATE HTML
# O HTML da interface está definido aqui dentro do próprio Python.
# Em projetos maiores, isso ficaria em arquivos separados na pasta templates/.
# Para esse projeto demonstrativo, manter tudo em um arquivo é mais simples.
# =============================================================================

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Invoice & Payments Reconciliation</title>
    <style>
        /* Reset e base */
        * { margin: 0; padding: 0; box-sizing: border-box; }

        body {
            font-family: 'Segoe UI', system-ui, sans-serif;
            background: #0f1117;
            color: #e2e8f0;
            min-height: 100vh;
        }

        /* Cabeçalho */
        header {
            background: #1a1d2e;
            border-bottom: 1px solid #2d3148;
            padding: 20px 40px;
            display: flex;
            align-items: center;
            gap: 16px;
        }

        header h1 {
            font-size: 1.2rem;
            font-weight: 600;
            color: #f1f5f9;
        }

        header span {
            font-size: 0.8rem;
            color: #64748b;
        }

        .badge {
            background: #1e3a5f;
            color: #60a5fa;
            font-size: 0.7rem;
            padding: 3px 10px;
            border-radius: 20px;
            border: 1px solid #2d5a8e;
            font-weight: 600;
            letter-spacing: 0.05em;
        }

        /* Container principal */
        main {
            max-width: 1200px;
            margin: 0 auto;
            padding: 32px 40px;
        }

        /* Cards de resumo */
        .summary-grid {
            display: grid;
            grid-template-columns: repeat(5, 1fr);
            gap: 16px;
            margin-bottom: 32px;
        }

        .summary-card {
            background: #1a1d2e;
            border: 1px solid #2d3148;
            border-radius: 10px;
            padding: 20px;
            text-align: center;
        }

        .summary-card .count {
            font-size: 2rem;
            font-weight: 700;
            line-height: 1;
            margin-bottom: 6px;
        }

        .summary-card .label {
            font-size: 0.72rem;
            color: #64748b;
            text-transform: uppercase;
            letter-spacing: 0.08em;
        }

        /* Cores por categoria */
        .color-exact      { color: #34d399; }
        .color-tolerance  { color: #60a5fa; }
        .color-divergence { color: #f87171; }
        .color-unpaid     { color: #fbbf24; }
        .color-orphan     { color: #a78bfa; }

        .border-exact      { border-top: 3px solid #34d399; }
        .border-tolerance  { border-top: 3px solid #60a5fa; }
        .border-divergence { border-top: 3px solid #f87171; }
        .border-unpaid     { border-top: 3px solid #fbbf24; }
        .border-orphan     { border-top: 3px solid #a78bfa; }

        /* Filtros */
        .filters {
            display: flex;
            gap: 8px;
            margin-bottom: 20px;
            flex-wrap: wrap;
        }

        .filter-btn {
            background: #1a1d2e;
            border: 1px solid #2d3148;
            color: #94a3b8;
            padding: 7px 16px;
            border-radius: 6px;
            cursor: pointer;
            font-size: 0.8rem;
            transition: all 0.15s;
        }

        .filter-btn:hover, .filter-btn.active {
            background: #2d3148;
            color: #f1f5f9;
            border-color: #4a5568;
        }

        /* Tabela */
        .table-container {
            background: #1a1d2e;
            border: 1px solid #2d3148;
            border-radius: 10px;
            overflow: hidden;
        }

        table {
            width: 100%;
            border-collapse: collapse;
            font-size: 0.85rem;
        }

        thead {
            background: #13162a;
        }

        th {
            padding: 12px 16px;
            text-align: left;
            font-size: 0.72rem;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            color: #64748b;
            font-weight: 600;
            border-bottom: 1px solid #2d3148;
        }

        td {
            padding: 12px 16px;
            border-bottom: 1px solid #1e2235;
            vertical-align: top;
        }

        tr:last-child td { border-bottom: none; }

        tr:hover td { background: #1e2235; }

        /* Categoria pill */
        .category-pill {
            display: inline-block;
            padding: 3px 10px;
            border-radius: 20px;
            font-size: 0.7rem;
            font-weight: 600;
            letter-spacing: 0.05em;
        }

        .pill-MATCH_EXACT      { background: #0d3326; color: #34d399; }
        .pill-MATCH_TOLERANCE  { background: #0d2240; color: #60a5fa; }
        .pill-DIVERGENCE_VALUE { background: #3b0d0d; color: #f87171; }
        .pill-INVOICE_UNPAID   { background: #3b2800; color: #fbbf24; }
        .pill-PAYMENT_ORPHAN   { background: #1e1040; color: #a78bfa; }

        /* Evidência */
        .evidence {
            font-size: 0.75rem;
            color: #64748b;
            max-width: 380px;
            line-height: 1.4;
        }

        /* Precisão */
        .precision-bar {
            background: #13162a;
            border: 1px solid #2d3148;
            border-radius: 10px;
            padding: 20px 24px;
            margin-bottom: 24px;
            display: flex;
            align-items: center;
            gap: 24px;
        }

        .precision-value {
            font-size: 2rem;
            font-weight: 700;
            color: #34d399;
        }

        .precision-label {
            font-size: 0.8rem;
            color: #64748b;
        }

        .bar-track {
            flex: 1;
            height: 8px;
            background: #2d3148;
            border-radius: 4px;
            overflow: hidden;
        }

        .bar-fill {
            height: 100%;
            background: linear-gradient(90deg, #34d399, #60a5fa);
            border-radius: 4px;
            transition: width 0.6s ease;
        }

        /* Responsivo */
        @media (max-width: 900px) {
            .summary-grid { grid-template-columns: repeat(3, 1fr); }
            main { padding: 20px; }
        }
    </style>
</head>
<body>

<header>
    <h1>Invoice & Payments Reconciliation</h1>
    <span class="badge">DEMO</span>
    <span>{{ total }} registros processados</span>
</header>

<main>

    <!-- Cards de resumo por categoria -->
    <div class="summary-grid">
        <div class="summary-card border-exact">
            <div class="count color-exact">{{ counts.MATCH_EXACT or 0 }}</div>
            <div class="label">Match Exact</div>
        </div>
        <div class="summary-card border-tolerance">
            <div class="count color-tolerance">{{ counts.MATCH_TOLERANCE or 0 }}</div>
            <div class="label">Match Tolerance</div>
        </div>
        <div class="summary-card border-divergence">
            <div class="count color-divergence">{{ counts.DIVERGENCE_VALUE or 0 }}</div>
            <div class="label">Divergência</div>
        </div>
        <div class="summary-card border-unpaid">
            <div class="count color-unpaid">{{ counts.INVOICE_UNPAID or 0 }}</div>
            <div class="label">Não Paga</div>
        </div>
        <div class="summary-card border-orphan">
            <div class="count color-orphan">{{ counts.PAYMENT_ORPHAN or 0 }}</div>
            <div class="label">Órfão</div>
        </div>
    </div>

    <!-- Barra de precisão -->
    <div class="precision-bar">
        <div>
            <div class="precision-value">{{ precision }}%</div>
            <div class="precision-label">Precisão de matching</div>
        </div>
        <div class="bar-track">
            <div class="bar-fill" style="width: {{ precision }}%"></div>
        </div>
    </div>

    <!-- Filtros -->
    <div class="filters">
        <button class="filter-btn active" onclick="filterTable('ALL')">Todos</button>
        <button class="filter-btn" onclick="filterTable('MATCH_EXACT')">Match Exact</button>
        <button class="filter-btn" onclick="filterTable('MATCH_TOLERANCE')">Match Tolerance</button>
        <button class="filter-btn" onclick="filterTable('DIVERGENCE_VALUE')">Divergência</button>
        <button class="filter-btn" onclick="filterTable('INVOICE_UNPAID')">Não Paga</button>
        <button class="filter-btn" onclick="filterTable('PAYMENT_ORPHAN')">Órfão</button>
    </div>

    <!-- Tabela de resultados -->
    <div class="table-container">
        <table id="results-table">
            <thead>
                <tr>
                    <th>Invoice</th>
                    <th>Payment</th>
                    <th>Valor Fatura</th>
                    <th>Valor Pago</th>
                    <th>Diferença</th>
                    <th>Categoria</th>
                    <th>Evidência</th>
                </tr>
            </thead>
            <tbody>
                {% for row in results %}
                <tr data-category="{{ row.category }}">
                    <td>{{ row.invoice_id or '—' }}</td>
                    <td>{{ row.payment_id or '—' }}</td>
                    <td>{{ 'R$ {:,.2f}'.format(row.invoice_amount) if row.invoice_amount else '—' }}</td>
                    <td>{{ 'R$ {:,.2f}'.format(row.paid_amount) if row.paid_amount else '—' }}</td>
                    <td>{{ 'R$ {:,.2f}'.format(row.difference) if row.difference is not none else '—' }}</td>
                    <td><span class="category-pill pill-{{ row.category }}">{{ row.category }}</span></td>
                    <td class="evidence">{{ row.evidence }}</td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
    </div>

</main>

<script>
    // Filtra as linhas da tabela pela categoria clicada
    function filterTable(category) {
        // Atualiza o botão ativo
        document.querySelectorAll('.filter-btn').forEach(btn => btn.classList.remove('active'));
        event.target.classList.add('active');

        // Mostra ou esconde as linhas conforme a categoria
        document.querySelectorAll('#results-table tbody tr').forEach(row => {
            if (category === 'ALL' || row.dataset.category === category) {
                row.style.display = '';
            } else {
                row.style.display = 'none';
            }
        });
    }
</script>

</body>
</html>
"""


@app.route("/")
def index():
    """
    Rota principal — acessível em http://localhost:5000
    Executa a conciliação e renderiza a interface com os resultados.
    """
    results = get_results()

    # Conta quantos registros existem por categoria
    counts = {}
    for r in results:
        cat = r["category"]
        counts[cat] = counts.get(cat, 0) + 1

    # Calcula a precisão: matches válidos / total
    total   = len(results)
    matches = counts.get("MATCH_EXACT", 0) + counts.get("MATCH_TOLERANCE", 0)
    precision = round(matches / total * 100, 1) if total > 0 else 0

    return render_template_string(
        HTML_TEMPLATE,
        results=results,
        counts=counts,
        total=total,
        precision=precision,
    )


if __name__ == "__main__":
    # debug=True faz o servidor reiniciar automaticamente quando você salva o código.
    # Nunca use debug=True em produção — só em desenvolvimento local.
    print("Servidor iniciado em http://localhost:5000")
    app.run(debug=True, port=5000)
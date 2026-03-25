import pandas as pd
import json
from pathlib import Path
from datetime import datetime, timezone

# =============================================================================
# CONFIGURAÇÕES DO MOTOR DE CONCILIAÇÃO
# Altere esses valores para ajustar o comportamento do sistema
# sem precisar mexer no código interno das funções.
# =============================================================================

DEFAULT_TOLERANCE = 0.02  # tolerância de 2% na diferença de valor entre fatura e pagamento


# =============================================================================
# CATEGORIAS DE RESULTADO
# Cada registro processado recebe uma dessas categorias.
# Usamos constantes (variáveis em maiúsculo) para evitar erros de digitação
# ao comparar strings no código — se errar o nome, o Python avisa.
# =============================================================================

CAT_MATCH_EXACT        = "MATCH_EXACT"         # fatura e pagamento com valor idêntico
CAT_MATCH_TOLERANCE    = "MATCH_TOLERANCE"      # fatura e pagamento com diferença dentro da tolerância
CAT_DIVERGENCE_VALUE   = "DIVERGENCE_VALUE"     # pagamento existe mas valor está fora da tolerância
CAT_INVOICE_UNPAID     = "INVOICE_UNPAID"       # fatura sem nenhum pagamento correspondente
CAT_PAYMENT_ORPHAN     = "PAYMENT_ORPHAN"       # pagamento sem fatura correspondente


def load_data(invoices_path: Path, payments_path: Path):
    """
    Lê os arquivos CSV de faturas e pagamentos e retorna dois DataFrames.
    Especificamos encoding='utf-8-sig' para corrigir o problema de
    caracteres especiais (acentos) que apareceram nos dados gerados.
    """
    invoices = pd.read_csv(invoices_path, encoding="utf-8-sig")
    payments = pd.read_csv(payments_path, encoding="utf-8-sig")

    print(f"  Faturas carregadas:    {len(invoices)} registros")
    print(f"  Pagamentos carregados: {len(payments)} registros")

    return invoices, payments


def reconcile(invoices: pd.DataFrame, payments: pd.DataFrame, tolerance: float = DEFAULT_TOLERANCE):
    """
    Motor principal de conciliação.

    Recebe as tabelas de faturas e pagamentos e devolve uma lista de
    dicionários — cada um representando o resultado de um cruzamento.

    tolerance: diferença percentual máxima aceita entre valor da fatura
               e valor pago para considerar como match válido.
               Ex: 0.02 = até 2% de diferença é aceito.
    """
    results = []  # lista que vai acumular todos os resultados

    # Separamos pagamentos com referência de fatura dos pagamentos órfãos.
    # Os órfãos têm invoice_ref vazio (NaN no pandas).
    payments_with_ref = payments[payments["invoice_ref"].notna()].copy()
    payments_orphan   = payments[payments["invoice_ref"].isna()].copy()

    # Criamos um índice dos pagamentos por invoice_ref para busca rápida.
    # groupby agrupa os pagamentos pela coluna invoice_ref,
    # depois convertemos para dicionário: {invoice_id: [lista de pagamentos]}
    payments_index = payments_with_ref.groupby("invoice_ref")

    # Conjunto para rastrear quais invoice_ids já foram processados.
    # Usamos set() porque a busca em set é muito mais rápida que em lista.
    matched_invoices = set()

    # -------------------------------------------------------------------------
    # PASSO 1: percorre cada fatura e tenta encontrar pagamento correspondente
    # -------------------------------------------------------------------------
    for _, invoice in invoices.iterrows():
        invoice_id = invoice["invoice_id"]
        invoice_amount = invoice["amount"]

        if invoice_id not in payments_index.groups:
            # Nenhum pagamento encontrado para essa fatura
            results.append({
                "invoice_id":     invoice_id,
                "payment_id":     None,
                "invoice_amount": invoice_amount,
                "paid_amount":    None,
                "difference":     None,
                "diff_pct":       None,
                "category":       CAT_INVOICE_UNPAID,
                "evidence":       f"Fatura {invoice_id} de R${invoice_amount:.2f} sem pagamento registrado.",
                "processed_at":   datetime.now(timezone.utc).isoformat(),
            })
            continue  # passa para a próxima fatura

        # Pega todos os pagamentos referentes a essa fatura
        invoice_payments = payments_index.get_group(invoice_id)
        matched_invoices.add(invoice_id)

        for _, payment in invoice_payments.iterrows():
            paid_amount = payment["paid_amount"]
            difference  = round(paid_amount - invoice_amount, 2)
            # diferença absoluta em relação ao valor da fatura (ex: 0.05 = 5%)
            diff_pct    = round(abs(difference) / invoice_amount, 4)

            if difference == 0:
                category = CAT_MATCH_EXACT
                evidence = (
                    f"Pagamento {payment['payment_id']} de R${paid_amount:.2f} "
                    f"corresponde exatamente à fatura {invoice_id} de R${invoice_amount:.2f}."
                )
            elif diff_pct <= tolerance:
                category = CAT_MATCH_TOLERANCE
                evidence = (
                    f"Pagamento {payment['payment_id']} de R${paid_amount:.2f} "
                    f"difere R${abs(difference):.2f} ({diff_pct*100:.2f}%) da fatura {invoice_id} "
                    f"de R${invoice_amount:.2f}. Dentro da tolerância de {tolerance*100:.0f}%."
                )
            else:
                category = CAT_DIVERGENCE_VALUE
                evidence = (
                    f"DIVERGÊNCIA: Pagamento {payment['payment_id']} de R${paid_amount:.2f} "
                    f"difere R${abs(difference):.2f} ({diff_pct*100:.2f}%) da fatura {invoice_id} "
                    f"de R${invoice_amount:.2f}. Fora da tolerância de {tolerance*100:.0f}%."
                )

            results.append({
                "invoice_id":     invoice_id,
                "payment_id":     payment["payment_id"],
                "invoice_amount": invoice_amount,
                "paid_amount":    paid_amount,
                "difference":     difference,
                "diff_pct":       diff_pct,
                "category":       category,
                "evidence":       evidence,
                "processed_at":   datetime.now(timezone.utc).isoformat(),
            })

    # -------------------------------------------------------------------------
    # PASSO 2: registra pagamentos órfãos (sem fatura correspondente)
    # -------------------------------------------------------------------------
    for _, payment in payments_orphan.iterrows():
        results.append({
            "invoice_id":     None,
            "payment_id":     payment["payment_id"],
            "invoice_amount": None,
            "paid_amount":    payment["paid_amount"],
            "difference":     None,
            "diff_pct":       None,
            "category":       CAT_PAYMENT_ORPHAN,
            "evidence":       (
                f"Pagamento {payment['payment_id']} de R${payment['paid_amount']:.2f} "
                f"não possui fatura correspondente."
            ),
            "processed_at":   datetime.now(timezone.utc).isoformat(),
        })

    return results


def save_results(results: list, output_dir: Path):
    """
    Salva os resultados da conciliação em dois formatos:
    - CSV: fácil de abrir no Excel e analisar manualmente
    - JSON: formato estruturado para consumo por outros sistemas ou auditoria
    """
    output_dir.mkdir(parents=True, exist_ok=True)

    df = pd.DataFrame(results)

    # --- CSV ---
    csv_path = output_dir / "reconciliation_report.csv"
    df.to_csv(csv_path, index=False, encoding="utf-8-sig")
    # utf-8-sig garante que o Excel abre o arquivo com acentos corretamente

    # --- JSON ---
    # Agrupamos os resultados por categoria para facilitar auditoria
    json_path = output_dir / "reconciliation_report.json"
    grouped = {}
    for result in results:
        cat = result["category"]
        if cat not in grouped:
            grouped[cat] = []
        grouped[cat].append(result)

    # Adicionamos um sumário no topo do JSON com contagens por categoria
    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_records": len(results),
        "summary": {cat: len(items) for cat, items in grouped.items()},
        "details": grouped,
    }

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    # ensure_ascii=False preserva caracteres especiais (acentos) no JSON
    # indent=2 formata o JSON com recuo de 2 espaços — mais fácil de ler

    print(f"  Relatório CSV:  {csv_path}")
    print(f"  Relatório JSON: {json_path}")

    return df


def print_summary(df: pd.DataFrame):
    """
    Exibe um resumo dos resultados no terminal após a conciliação.
    """
    print("\n" + "="*50)
    print("  RESUMO DA CONCILIAÇÃO")
    print("="*50)

    # value_counts() conta quantos registros existem por categoria
    counts = df["category"].value_counts()

    for category, count in counts.items():
        print(f"  {category:<25} {count:>4} registros")

    print("="*50)
    total = len(df)
    matches = counts.get(CAT_MATCH_EXACT, 0) + counts.get(CAT_MATCH_TOLERANCE, 0)
    print(f"  Total processado:         {total:>4} registros")
    print(f"  Matches válidos:          {matches:>4} registros")
    print(f"  Precisão:                 {matches/total*100:.1f}%")
    print("="*50 + "\n")


if __name__ == "__main__":
    # Define caminhos relativos à raiz do projeto
    base_dir    = Path(__file__).parent.parent
    input_dir   = base_dir / "data" / "input"
    output_dir  = base_dir / "data" / "output"

    print("\nIniciando conciliação...")
    print("Carregando dados:")
    invoices, payments = load_data(
        input_dir / "invoices.csv",
        input_dir / "payments.csv"
    )

    print("Processando conciliação...")
    results = reconcile(invoices, payments)

    print("Salvando relatórios:")
    df = save_results(results, output_dir)

    print_summary(df)
    print("Concluido.")
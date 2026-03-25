import pytest
import pandas as pd
from src.reconciler import reconcile, CAT_MATCH_EXACT, CAT_MATCH_TOLERANCE, CAT_DIVERGENCE_VALUE, CAT_INVOICE_UNPAID, CAT_PAYMENT_ORPHAN

# =============================================================================
# HELPERS — funções auxiliares para criar dados de teste
# Em vez de repetir a criação de DataFrames em cada teste,
# centralizamos aqui. Se precisar mudar a estrutura, muda em um só lugar.
# =============================================================================

def make_invoice(invoice_id, amount):
    """Cria um DataFrame com uma única fatura."""
    return pd.DataFrame([{
        "invoice_id": invoice_id,
        "client_name": "Empresa Teste",
        "issue_date": "2026-01-01",
        "amount": amount,
        "currency": "BRL",
        "status": "pending",
    }])


def make_payment(payment_id, invoice_ref, paid_amount):
    """Cria um DataFrame com um único pagamento."""
    return pd.DataFrame([{
        "payment_id": payment_id,
        "invoice_ref": invoice_ref,
        "payment_date": "2026-01-15",
        "paid_amount": paid_amount,
        "currency": "BRL",
        "bank_ref": "BANCO123",
    }])


# =============================================================================
# TESTES
# Cada função que começa com "test_" é detectada e executada pelo pytest.
# Cada teste verifica um cenário específico e isolado.
# =============================================================================

def test_match_exact():
    """
    Cenário: fatura de R$1000 paga com exatamente R$1000.
    Esperado: categoria MATCH_EXACT.
    """
    invoices = make_invoice("INV-001", 1000.00)
    payments = make_payment("PAY-001", "INV-001", 1000.00)

    results = reconcile(invoices, payments, tolerance=0.02)

    # Deve haver exatamente 1 resultado
    assert len(results) == 1

    # A categoria deve ser MATCH_EXACT
    assert results[0]["category"] == CAT_MATCH_EXACT

    # A diferença deve ser zero
    assert results[0]["difference"] == 0


def test_match_within_tolerance():
    """
    Cenário: fatura de R$1000 paga com R$995 (diferença de 0.5%, dentro de 2%).
    Esperado: categoria MATCH_TOLERANCE.
    """
    invoices = make_invoice("INV-001", 1000.00)
    payments = make_payment("PAY-001", "INV-001", 995.00)

    results = reconcile(invoices, payments, tolerance=0.02)

    assert len(results) == 1
    assert results[0]["category"] == CAT_MATCH_TOLERANCE


def test_divergence_value_outside_tolerance():
    """
    Cenário: fatura de R$1000 paga com R$800 (diferença de 20%, fora de 2%).
    Esperado: categoria DIVERGENCE_VALUE.
    """
    invoices = make_invoice("INV-001", 1000.00)
    payments = make_payment("PAY-001", "INV-001", 800.00)

    results = reconcile(invoices, payments, tolerance=0.02)

    assert len(results) == 1
    assert results[0]["category"] == CAT_DIVERGENCE_VALUE


def test_invoice_unpaid():
    """
    Cenário: fatura existe mas não há nenhum pagamento correspondente.
    Esperado: categoria INVOICE_UNPAID.
    """
    invoices = make_invoice("INV-001", 1000.00)
    # DataFrame de pagamentos vazio — nenhum pagamento registrado
    payments = pd.DataFrame(columns=["payment_id", "invoice_ref", "payment_date", "paid_amount", "currency", "bank_ref"])

    results = reconcile(invoices, payments, tolerance=0.02)

    assert len(results) == 1
    assert results[0]["category"] == CAT_INVOICE_UNPAID


def test_payment_orphan():
    """
    Cenário: pagamento existe mas sem referência de fatura (invoice_ref vazio).
    Esperado: categoria PAYMENT_ORPHAN.
    """
    # DataFrame de faturas vazio — nenhuma fatura registrada
    invoices = pd.DataFrame(columns=["invoice_id", "client_name", "issue_date", "amount", "currency", "status"])

    payments = pd.DataFrame([{
        "payment_id": "PAY-ORPHAN-01",
        "invoice_ref": None,   # sem referência de fatura
        "payment_date": "2026-01-15",
        "paid_amount": 500.00,
        "currency": "BRL",
        "bank_ref": "BANCO123",
    }])

    results = reconcile(invoices, payments, tolerance=0.02)

    assert len(results) == 1
    assert results[0]["category"] == CAT_PAYMENT_ORPHAN


def test_tolerance_boundary():
    """
    Cenário: testa exatamente o limite da tolerância.
    Fatura de R$1000, tolerância de 2% = limite em R$980.
    Pagamento de R$980 deve ser MATCH_TOLERANCE.
    Pagamento de R$979 deve ser DIVERGENCE_VALUE.
    """
    invoices_boundary = make_invoice("INV-001", 1000.00)
    payments_boundary = make_payment("PAY-001", "INV-001", 980.00)
    results = reconcile(invoices_boundary, payments_boundary, tolerance=0.02)
    assert results[0]["category"] == CAT_MATCH_TOLERANCE

    invoices_outside = make_invoice("INV-002", 1000.00)
    payments_outside = make_payment("PAY-002", "INV-002", 979.00)
    results = reconcile(invoices_outside, payments_outside, tolerance=0.02)
    assert results[0]["category"] == CAT_DIVERGENCE_VALUE


def test_multiple_invoices():
    """
    Cenário: múltiplas faturas, cada uma com situação diferente.
    Verifica se o sistema processa todos os casos em conjunto corretamente.
    """
    invoices = pd.DataFrame([
        {"invoice_id": "INV-001", "client_name": "A", "issue_date": "2026-01-01", "amount": 1000.00, "currency": "BRL", "status": "pending"},
        {"invoice_id": "INV-002", "client_name": "B", "issue_date": "2026-01-01", "amount": 2000.00, "currency": "BRL", "status": "pending"},
        {"invoice_id": "INV-003", "client_name": "C", "issue_date": "2026-01-01", "amount": 3000.00, "currency": "BRL", "status": "pending"},
    ])

    payments = pd.DataFrame([
        {"payment_id": "PAY-001", "invoice_ref": "INV-001", "payment_date": "2026-01-15", "paid_amount": 1000.00, "currency": "BRL", "bank_ref": "B1"},
        {"payment_id": "PAY-002", "invoice_ref": "INV-002", "payment_date": "2026-01-15", "paid_amount": 500.00,  "currency": "BRL", "bank_ref": "B2"},
        # INV-003 sem pagamento
    ])

    results = reconcile(invoices, payments, tolerance=0.02)

    # Converte para DataFrame para facilitar a filtragem por categoria
    df = pd.DataFrame(results)

    assert len(df[df["category"] == CAT_MATCH_EXACT])      == 1
    assert len(df[df["category"] == CAT_DIVERGENCE_VALUE]) == 1
    assert len(df[df["category"] == CAT_INVOICE_UNPAID])   == 1
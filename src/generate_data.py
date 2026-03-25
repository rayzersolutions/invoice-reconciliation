import pandas as pd
import random
from faker import Faker
from pathlib import Path

# Inicializa o Faker em português do Brasil
fake = Faker("pt_BR")

# Semente fixa: garante que os dados gerados sejam sempre os mesmos.
# Isso é importante para testes — se os dados mudam a cada execução,
# fica impossível saber se um erro veio do código ou dos dados.
random.seed(42)
Faker.seed(42)

# Configurações gerais do gerador
TOTAL_INVOICES = 50
MATCH_RATE = 0.70
TOLERANCE = 0.02


def generate_invoices(total):
    # Gera uma lista de faturas fictícias
    records = []
    for i in range(total):
        records.append({
            "invoice_id": f"INV-{i+1:04d}",
            "client_name": fake.company(),
            "issue_date": fake.date_between(start_date="-90d", end_date="-1d").isoformat(),
            "amount": round(random.uniform(500, 50000), 2),
            "currency": "BRL",
            "status": "pending",
        })
    return pd.DataFrame(records)


def generate_payments(invoices, match_rate, tolerance):
    # Gera pagamentos baseados nas faturas
    # Alguns pagamentos terão valor exato, outros com pequena diferença,
    # outros com diferença grande (divergência real), e alguns sem fatura correspondente
    records = []
    for _, invoice in invoices.iterrows():
        if random.random() > match_rate:
            # Esta fatura não terá pagamento correspondente
            continue
        variation = random.choice(["exact", "within_tolerance", "outside_tolerance"])
        if variation == "exact":
            paid_amount = invoice["amount"]
        elif variation == "within_tolerance":
            # Valor pago dentro da tolerância permitida
            factor = random.uniform(1 - tolerance, 1 + tolerance)
            paid_amount = round(invoice["amount"] * factor, 2)
        else:
            # Valor pago fora da tolerância — divergência real
            factor = random.uniform(0.80, 0.95)
            paid_amount = round(invoice["amount"] * factor, 2)
        records.append({
            "payment_id": f"PAY-{len(records)+1:04d}",
            "invoice_ref": invoice["invoice_id"],
            "payment_date": fake.date_between(start_date="-60d", end_date="today").isoformat(),
            "paid_amount": paid_amount,
            "currency": "BRL",
            "bank_ref": fake.bothify("##??####??##"),
        })
    # Pagamentos órfãos: pagamentos sem fatura correspondente
    for i in range(5):
        records.append({
            "payment_id": f"PAY-ORPHAN-{i+1:02d}",
            "invoice_ref": None,
            "payment_date": fake.date_between(start_date="-30d", end_date="today").isoformat(),
            "paid_amount": round(random.uniform(500, 10000), 2),
            "currency": "BRL",
            "bank_ref": fake.bothify("##??####??##"),
        })
    return pd.DataFrame(records)


def save_data(invoices, payments, output_dir):
    # Salva os dados gerados como CSV na pasta data/input
    output_dir.mkdir(parents=True, exist_ok=True)
    invoices_path = output_dir / "invoices.csv"
    payments_path = output_dir / "payments.csv"
    invoices.to_csv(invoices_path, index=False)
    payments.to_csv(payments_path, index=False)
    print(f"Faturas geradas:    {len(invoices)} registros -> {invoices_path}")
    print(f"Pagamentos gerados: {len(payments)} registros -> {payments_path}")


if __name__ == "__main__":
    # Define o caminho de saída relativo à raiz do projeto
    output_dir = Path(__file__).parent.parent / "data" / "input"
    print("Gerando dados de teste...")
    invoices = generate_invoices(TOTAL_INVOICES)
    payments = generate_payments(invoices, MATCH_RATE, TOLERANCE)
    save_data(invoices, payments, output_dir)
    print("Concluido.")
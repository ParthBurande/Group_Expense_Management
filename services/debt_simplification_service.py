from __future__ import annotations


def simplify_debts(balances: list[dict]) -> list[dict]:
    debtors = sorted(
        [{**b, "amount": -int(b["balanceCents"])} for b in balances if int(b["balanceCents"]) < 0],
        key=lambda row: row["amount"],
        reverse=True,
    )
    creditors = sorted(
        [{**b, "amount": int(b["balanceCents"])} for b in balances if int(b["balanceCents"]) > 0],
        key=lambda row: row["amount"],
        reverse=True,
    )

    settlements: list[dict] = []
    debtor_index = 0
    creditor_index = 0

    while debtor_index < len(debtors) and creditor_index < len(creditors):
        debtor = debtors[debtor_index]
        creditor = creditors[creditor_index]
        amount = min(debtor["amount"], creditor["amount"])
        if amount > 0:
            settlements.append(
                {
                    "fromUserId": debtor["userId"],
                    "fromName": debtor["name"],
                    "toUserId": creditor["userId"],
                    "toName": creditor["name"],
                    "amountCents": amount,
                }
            )

        debtor["amount"] -= amount
        creditor["amount"] -= amount
        if debtor["amount"] == 0:
            debtor_index += 1
        if creditor["amount"] == 0:
            creditor_index += 1

    return settlements

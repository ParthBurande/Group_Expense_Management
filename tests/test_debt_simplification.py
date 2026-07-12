from services.debt_simplification_service import simplify_debts


def test_simplify_debts_preserves_balances():
    balances = [
        {"userId": "a", "name": "Asha", "balanceCents": 7000},
        {"userId": "b", "name": "Bala", "balanceCents": -3000},
        {"userId": "c", "name": "Chirag", "balanceCents": -4000},
    ]

    settlements = simplify_debts(balances)

    assert settlements == [
        {"fromUserId": "c", "fromName": "Chirag", "toUserId": "a", "toName": "Asha", "amountCents": 4000},
        {"fromUserId": "b", "fromName": "Bala", "toUserId": "a", "toName": "Asha", "amountCents": 3000},
    ]
    assert sum(s["amountCents"] for s in settlements) == 7000


def test_simplify_debts_returns_empty_when_settled():
    assert simplify_debts([{"userId": "a", "name": "Asha", "balanceCents": 0}]) == []

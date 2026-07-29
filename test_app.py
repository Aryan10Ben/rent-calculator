from api.models import db, Calculation, Roommate, Expense
from api.calc import calculate_splits
import os

print("Testing calc logic...")

roommates = [
    {'name': 'Alice', 'percentage': 40},
    {'name': 'Bob', 'percentage': 60}
]

expenses = [
    {'label': 'Rent', 'amount': 1000, 'split_equally': False},
    {'label': 'WiFi', 'amount': 100, 'split_equally': True},
]

try:
    res = calculate_splits(roommates, expenses, 'custom')
    print("Split Custom OK:", res['roommates']['Alice']['total'], res['roommates']['Bob']['total'])
    # Rent: Alice 400, Bob 600
    # WiFi: Alice 50, Bob 50 (equally)
    # Total Alice = 450
    # Total Bob = 650
    assert res['roommates']['Alice']['total'] == 450.0
    assert res['roommates']['Bob']['total'] == 650.0
except Exception as e:
    print("Error:", e)

"""Validated, deterministic allocation in integer minor units."""
from decimal import Decimal, InvalidOperation
from fractions import Fraction

MAX_AMOUNT = Decimal("1000000000")

def number(value, label, maximum=MAX_AMOUNT):
    if isinstance(value, bool):
        raise ValueError(f"{label} must be a number")
    raw=str(value)
    if len(raw)>64: raise ValueError(f"{label} is too long")
    try:
        result = Decimal(raw)
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(f"{label} must be a number") from None
    if not result.is_finite() or not 0 <= result <= maximum:
        raise ValueError(f"{label} is outside the allowed range")
    if not -6 <= result.as_tuple().exponent <= 9:
        raise ValueError(f"{label} has too many decimal places")
    return result

def money(value):
    amount = number(value, "Amount")
    cents = amount * 100
    if cents != cents.to_integral_value():
        raise ValueError("Amounts must have at most two decimal places")
    return int(cents)

def clean_name(value, label):
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > 100:
        raise ValueError(f"{label} must contain 1–100 characters")
    return value.strip()

def allocate(cents, weights):
    """Largest remainder with input-order tie breaking; every cent allocated."""
    weights = [Fraction(w) for w in weights]
    total = sum(weights)
    if total <= 0:
        raise ValueError("At least one share must be positive")
    quotas = [cents * w / total for w in weights]
    shares = [q.numerator // q.denominator for q in quotas]
    order = sorted(range(len(weights)), key=lambda i: (-(quotas[i] - shares[i]), i))
    for i in order[:cents - sum(shares)]:
        shares[i] += 1
    return shares

def calculate_splits(roommates_data, expenses_data, split_mode="equal"):
    if split_mode not in ("equal", "custom", "weighted"):
        raise ValueError("Unknown split mode")
    if not isinstance(roommates_data, list) or not 1 <= len(roommates_data) <= 100:
        raise ValueError("Provide 1–100 roommates")
    if not isinstance(expenses_data, list) or not 1 <= len(expenses_data) <= 200:
        raise ValueError("Provide 1–200 expenses")
    if any(not isinstance(r, dict) for r in roommates_data + expenses_data):
        raise ValueError("Roommates and expenses must be objects")
    names = [clean_name(r.get("name"), "Roommate name") for r in roommates_data]
    if len({n.casefold() for n in names}) != len(names):
        raise ValueError("Roommate names must be unique")
    if split_mode == "equal":
        weights = [Decimal(1)] * len(names)
    else:
        weights = [number(r.get("percentage"), "Share", Decimal(100) if split_mode == "custom" else MAX_AMOUNT) for r in roommates_data]
        if split_mode == "custom" and sum(weights) != 100:
            raise ValueError("Custom percentages must sum to 100")
    if sum(weights) <= 0:
        raise ValueError("At least one share must be positive")
    results = {n: {"total": 0, "breakdown": [], "percentage": float(Fraction(w) * 100 / sum(Fraction(x) for x in weights))} for n, w in zip(names, weights)}
    totals = [0] * len(names)
    total = 0
    for exp in expenses_data:
        cents = money(exp.get("amount"))
        label = clean_name(exp.get("label"), "Expense label")
        equal = exp.get("split_equally", False)
        if not isinstance(equal, bool):
            raise ValueError("split_equally must be a boolean")
        shares = allocate(cents, [1] * len(names) if equal else weights)
        total += cents
        for i, name in enumerate(names):
            totals[i] += shares[i]
            results[name]["breakdown"].append({"label": label, "amount": shares[i] / 100})
    for i, name in enumerate(names):
        results[name]["total"] = totals[i] / 100
    return {"roommates": results, "discrepancy": 0, "total_actual": total / 100}

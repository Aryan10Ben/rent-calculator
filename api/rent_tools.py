"""Transparent rent proration and flat-tariff electricity billing."""
from decimal import Decimal, ROUND_HALF_UP
try:
    from api.calc import allocate, money, number
except ImportError:
    from calc import allocate, money, number

def occupancy_shares(total, participants, inputs):
    if not isinstance(inputs, dict):
        raise ValueError("Provide occupancy details")
    period = inputs.get("period_days")
    if type(period) is not int or not 1 <= period <= 31:
        raise ValueError("Billing period must be 1–31 days")
    members = inputs.get("members")
    if not isinstance(members, dict) or set(members) != {str(p) for p in participants}:
        raise ValueError("Provide occupancy details for every selected participant")
    weights, details = [], {}
    for p in participants:
        item = members[str(p)]
        if not isinstance(item,dict):
            raise ValueError("Invalid occupancy details")
        days = item.get("days")
        if type(days) is not int or not 0 <= days <= period:
            raise ValueError("Occupied days must be within the billing period")
        weight = number(item.get("weight"), "Room weight", Decimal("10000"))
        if weight <= 0:
            raise ValueError("Room weight must be positive")
        weights.append(days * weight)
        details[str(p)] = {"days": days, "weight": str(weight)}
    return allocate(total, weights), {"period_days":period,"members":details}

def electricity_charge(inputs):
    if not isinstance(inputs,dict):
        raise ValueError("Provide meter details")
    previous = number(inputs.get("previous"), "Previous meter reading")
    current = number(inputs.get("current"), "Current meter reading")
    tariff = number(inputs.get("tariff"), "Unit tariff")
    fixed = money(inputs.get("fixed", "0"))
    if current < previous:
        raise ValueError("Current reading cannot be below previous reading")
    units = current - previous
    energy = int((units * tariff * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    total = energy + fixed
    if total <= 0 or total > money("1000000000"):
        raise ValueError("Electricity total must be positive and within the amount limit")
    return total, {"previous":str(previous),"current":str(current),"tariff":str(tariff),
                   "units":str(units),"energy_minor":energy,"fixed_minor":fixed}

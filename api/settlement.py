"""Exact balances and deterministic greedy settlement in integer paise."""
import heapq

def net_balances(member_ids, expenses, repayments):
    balances={i:{"paid":0,"share":0,"sent":0,"received":0,"net":0} for i in member_ids}
    for e in expenses:
        balances[e["payer_id"]]["paid"]+=e["amount_minor"]
        for i, amount in e["shares"].items():
            balances[int(i)]["share"]+=amount
    for p in repayments:
        balances[p["sender_id"]]["sent"]+=p["amount_minor"]
        balances[p["receiver_id"]]["received"]+=p["amount_minor"]
    for b in balances.values():
        b["net"]=b["paid"]-b["share"]+b["sent"]-b["received"]
    if sum(b["net"] for b in balances.values()) != 0:
        raise ValueError("Ledger does not reconcile")
    return balances

def suggest_transfers(balances):
    """Largest creditor/debtor matching, not necessarily globally minimal."""
    creditors=[(-b["net"],i) for i,b in balances.items() if b["net"]>0]
    debtors=[(b["net"],i) for i,b in balances.items() if b["net"]<0]
    heapq.heapify(creditors)
    heapq.heapify(debtors)
    result=[]
    while creditors and debtors:
        credit,receiver=heapq.heappop(creditors)
        debt,sender=heapq.heappop(debtors)
        amount=min(-credit,-debt)
        result.append({"sender_id":sender,"receiver_id":receiver,"amount_minor":amount})
        if credit+amount<0: heapq.heappush(creditors,(credit+amount,receiver))
        if debt+amount<0: heapq.heappush(debtors,(debt+amount,sender))
    if creditors or debtors:
        raise ValueError("Ledger does not reconcile")
    return result

import unittest
from api.calc import calculate_splits, money
from decimal import Decimal

class AllocationTests(unittest.TestCase):
    def calc(self, shares, amount, mode="custom", equal=False):
        return calculate_splits([{"name": str(i), "percentage": s} for i,s in enumerate(shares)], [{"label": "Rent", "amount": amount, "split_equally": equal}], mode)
    def test_rounding(self):
        r = self.calc([1,1,1], "100.00", "equal")
        self.assertEqual([v["total"] for v in r["roommates"].values()], [33.34,33.33,33.33])
        self.assertEqual(r["discrepancy"], 0)
    def test_zero_percent(self):
        r = self.calc([0,100], 100)
        self.assertEqual(r["roommates"]["0"]["total"], 0)
    def test_weights(self):
        self.assertEqual([v["total"] for v in self.calc([2,1,1], 100, "weighted")["roommates"].values()], [50,25,25])
    def test_equal_override(self):
        self.assertEqual(self.calc([0,100], 100, equal=True)["roommates"]["0"]["total"], 50)
    def test_invalid(self):
        for val in ["NaN", "Infinity", -1, "1.001", True]:
            with self.subTest(val=val), self.assertRaises(ValueError):
                money(val)
        for mode in ["fake", "custom"]:
            with self.assertRaises(ValueError):
                self.calc([0,0], 100, mode)
    def test_duplicate(self):
        with self.assertRaises(ValueError):
            calculate_splits([{"name":"A"},{"name":" a "}],[{"label":"Rent","amount":1}],"equal")
    def test_conservation(self):
        for n in range(1,20):
            for cents in (1,2,11,99,12345):
                r=self.calc(list(range(1,n+1)), str(Decimal(cents)/100), "weighted")
                self.assertEqual(sum(money(v["total"]) for v in r["roommates"].values()), cents)

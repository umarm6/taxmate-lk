from app.tax.calculator import calculate_tax, payment_schedule


def test_worked_example():
    assert calculate_tax(foreign_income_lkr=3_600_000)["total_tax"] == 180_000

def test_below_relief_is_zero():
    assert calculate_tax(foreign_income_lkr=1_800_000)["total_tax"] == 0

def test_expenses_reduce_tax():
    assert calculate_tax(foreign_income_lkr=3_600_000, expenses_lkr=800_000)["total_tax"] == 60_000

def test_not_remitted_costs_more():
    a = calculate_tax(foreign_income_lkr=7_200_000)["total_tax"]
    b = calculate_tax(foreign_income_lkr=7_200_000, remitted_via_sl_bank=False)["total_tax"]
    assert (a, b) == (720_000, 1_464_000)

def test_instalments_sum_to_total():
    s = payment_schedule(540_001, "2026/27")
    assert sum(i["amount"] for i in s["instalments"]) == 540_001
    assert s["return_due"] == "2027-11-30"

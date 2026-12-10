"""Tax rules as DATA. When a Budget changes the rules, edit this file — not the logic.

Year of assessment (YA) runs 1 April → 31 March.
⚠️ Learning project — not tax advice.
"""

# A band is (size_in_lkr, rate). size None = "everything above".
Band = tuple[int | None, float]

TAX_RULES: dict[str, dict] = {
    "2025/26": {
        "personal_relief": 1_800_000,
        # Normal progressive rates (salary, local business income...)
        "normal_bands": [(1_000_000, 0.06), (500_000, 0.18), (500_000, 0.24),
                         (500_000, 0.30), (None, 0.36)],
        # Service-export income: foreign currency, remitted via a Sri Lankan bank
        "export_bands": [(1_000_000, 0.06), (None, 0.15)],
    },
}
# Same rules this year; Budget 2027 proposals would start 1 April 2027
TAX_RULES["2026/27"] = TAX_RULES["2025/26"]

DEFAULT_YEAR = "2026/27"

# Illustrative exchange rates (LKR per 1 unit). Replace with a live CBSL feed later.
FX_TO_LKR: dict[str, float] = {
    "LKR": 1.0, "USD": 300.0, "EUR": 340.0, "GBP": 395.0,
    "AUD": 195.0, "SGD": 230.0, "INR": 3.5,
}

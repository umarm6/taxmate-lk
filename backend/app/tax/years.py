"""Year-of-assessment helpers. Sri Lanka's tax year runs 1 April → 31 March."""
import re
from datetime import date

YEAR_PATTERN = re.compile(r"^(\d{4})/(\d{2})$")      # e.g. "2026/27"


def year_of(d: date) -> str:
    """The year of assessment a date falls in: 2026-05-10 → '2026/27', 2027-02-01 → '2026/27'."""
    start = d.year if d.month >= 4 else d.year - 1
    return f"{start}/{str(start + 1)[2:]}"


def parse_year(year: str) -> int:
    """'2026/27' → 2026. Raises ValueError for bad formats like '2026' or '2026/28'."""
    m = YEAR_PATTERN.match(year)
    if not m or int(m.group(2)) != (int(m.group(1)) + 1) % 100:
        raise ValueError(f"Year must look like '2026/27', got {year!r}")
    return int(m.group(1))


def year_range(year: str) -> tuple[date, date]:
    """First and last day of a year of assessment."""
    start = parse_year(year)
    return date(start, 4, 1), date(start + 1, 3, 31)


def months_of(year: str) -> list[str]:
    """The 12 months of a year of assessment as 'YYYY-MM', April first."""
    start = parse_year(year)
    return [f"{start + (m < 4)}-{m:02d}" for m in [4, 5, 6, 7, 8, 9, 10, 11, 12, 1, 2, 3]]


def months_elapsed(year: str, today: date) -> int:
    """How many months of `year` have started by `today` (0–12). Used for projections."""
    first, last = year_range(year)
    if today < first:
        return 0
    if today > last:
        return 12
    return (today.year - first.year) * 12 + today.month - first.month + 1

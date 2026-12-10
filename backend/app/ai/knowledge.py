"""RAG: a tiny knowledge base of Sri Lankan tax notes + semantic search.

For ~15 short chunks we don't need a vector database — vectors live in memory
and we compare them with cosine similarity. (Swap in pgvector/Chroma when the
knowledge base grows to thousands of chunks.)

⚠️ Summaries written for a learning project from public sources. Not tax advice.
"""
import math
import threading

from app.ai.llm import EmbedFn

KNOWLEDGE_BASE: dict[str, str] = {
"income_tax_basics.md": """# Income tax basics for freelancers

## Year of assessment
Sri Lanka's tax year (year of assessment) runs from 1 April to 31 March.

## Personal relief
Resident individuals get a personal relief of Rs. 1,800,000 a year
(Rs. 150,000 a month) from the 2025/26 year of assessment.

## Normal tax rates
After relief: first Rs. 1,000,000 at 6%, next Rs. 500,000 at 18%,
next Rs. 500,000 at 24%, next Rs. 500,000 at 30%, balance at 36%.

## Service export (freelancer) income
Since 1 April 2025 (Inland Revenue (Amendment) Act No. 2 of 2025), income from
services provided to people outside Sri Lanka, paid in foreign currency and
remitted through a bank to Sri Lanka, is no longer exempt. After the personal
relief it is taxed at 6% on the first Rs. 1,000,000 and 15% on the balance — a
maximum rate of 15%.

## When the concession does not apply
If foreign earnings are not remitted through the Sri Lankan banking system,
normal rates of up to 36% can apply.
""",
"filing_and_payments.md": """# Registration, payments and filing

## TIN registration
Since 1 January 2024 every individual over 18 must obtain a Taxpayer
Identification Number (TIN) from the Inland Revenue Department (IRD).
A TIN is not the same as an income tax file: if your income is above the
Rs. 1,800,000 relief you must also activate the Individual Income Tax (IIT)
tax type on IRD e-Services so you can pay instalments and file a return.

## Quarterly instalments
Income tax is paid in four quarterly instalments, due on 15 August,
15 November, 15 February and 15 May. From 1 April 2026 instalments are based on
the previous year's taxable income, or on the current year's estimate if there
was no prior-year income or income is expected to fall.

## Statement of Estimated Tax (SET)
The Statement of Estimated Tax Payable (SET) was discontinued from 1 April 2026.

## Annual return
The annual income tax return is due by 30 November after the end of the year
of assessment.
""",
"expenses_and_credits.md": """# Expenses, credits and records

## Deductible expenses
Freelance income is business income, so expenses incurred in earning it can be
deducted — for example platform fees (Upwork, Fiverr), software subscriptions,
internet, co-working fees, and a reasonable share of home office costs.
Equipment like laptops is usually claimed through capital allowances over
several years, not all at once.

## Foreign tax credit
If tax was already paid abroad on the same income, a foreign tax credit may
reduce Sri Lankan tax, subject to conditions.

## Records to keep
Keep invoices, platform statements, bank remittance advices (showing the
foreign currency inward remittance) and expense receipts for each year.
""",
"vat_and_changes.md": """# VAT, SSCL and upcoming changes

## VAT and SSCL
The standard VAT rate is 18%. The Social Security Contribution Levy (SSCL)
is 2.5% of liable turnover. Budget 2026 proposed lowering the VAT/SSCL
registration threshold from Rs. 60 million to Rs. 36 million a year from
1 April 2026. Most individual freelancers earn well below this.

## Budget 2027 proposals
The 2027 Budget (presented 12 November 2026) proposes, from 1 April 2027,
raising personal relief from Rs. 1,800,000 to Rs. 1,950,000 (Rs. 162,500 a
month) and reintroducing a 12% band with wider slabs. These are proposals
until the Inland Revenue Act is amended — check the IRD for the final rules.
""",
}


def chunk_documents(docs: dict[str, str]) -> list[dict]:
    """Split each document on its '## ' headings: one topic per chunk."""
    chunks = []
    for source, text in docs.items():
        title = text.split("\n", 1)[0].lstrip("# ").strip()
        for section in text.split("\n## ")[1:]:
            heading, _, body = section.partition("\n")
            chunks.append({"source": source, "section": heading.strip(),
                           "text": f"{title} — {heading.strip()}\n{body.strip()}"})
    return chunks


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return dot / norm if norm else 0.0


class KnowledgeBase:
    """Embeds the chunks once (on the first search) and keeps them in memory."""

    def __init__(self, embed: EmbedFn, docs: dict[str, str] = KNOWLEDGE_BASE):
        self.embed = embed
        self.chunks = chunk_documents(docs)
        self.vectors: list[list[float]] | None = None
        self._lock = threading.Lock()               # two first requests at once → embed only once

    def _ensure_index(self) -> None:
        with self._lock:
            if self.vectors is None:
                self.vectors = self.embed([c["text"] for c in self.chunks])

    def search(self, query: str, k: int = 3) -> list[dict]:
        self._ensure_index()
        q = self.embed([query])[0]
        scored = sorted(zip(self.chunks, self.vectors), key=lambda cv: -cosine(q, cv[1]))
        return [{**chunk, "score": round(cosine(q, vec), 3)} for chunk, vec in scored[:k]]


_kb: KnowledgeBase | None = None


def get_knowledge_base() -> KnowledgeBase:
    """FastAPI dependency: one shared knowledge base per server process."""
    global _kb
    if _kb is None:
        from app.ai.llm import openrouter_embed
        _kb = KnowledgeBase(openrouter_embed)
    return _kb

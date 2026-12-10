"""Public tax endpoints (no login needed). Thin layer: validate → call calculator → return."""
from fastapi import APIRouter, HTTPException, Query

from app.tax.calculator import calculate_tax, convert_to_lkr, payment_schedule
from app.tax.rules import TAX_RULES
from app.tax.schemas import FxResponse, TaxEstimateRequest, TaxEstimateResponse, TaxRulesResponse

router = APIRouter(prefix="/api", tags=["tax"])


@router.post("/tax/estimate", response_model=TaxEstimateResponse)
def estimate_tax(body: TaxEstimateRequest):
    result = calculate_tax(**body.model_dump())          # request fields = function args
    result["schedule"] = payment_schedule(result["total_tax"], body.year)
    return result


@router.get("/tax/rules/{year:path}", response_model=TaxRulesResponse)
def get_rules(year: str):
    # {year:path} because "2026/27" contains a slash
    if year not in TAX_RULES:
        raise HTTPException(status_code=404, detail=f"No rules for {year}")
    return {"year": year, **TAX_RULES[year]}


@router.get("/fx/convert", response_model=FxResponse)
def fx_convert(amount: float = Query(gt=0), currency: str = Query(min_length=3, max_length=3)):
    result = convert_to_lkr(amount, currency)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result

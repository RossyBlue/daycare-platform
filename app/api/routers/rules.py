from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from app.api.schemas import FeeResponse, RatioRequest, RatioResponse
from app.domain.ratios import check_ratio
from app.domain.rules_loader import load_rules
from app.domain.subsidy import parent_fee

router = APIRouter(prefix="/rules", tags=["reglas"])


@router.get("/alberta")
def alberta_rules():
    return load_rules()


@router.post("/ratio", response_model=RatioResponse)
def ratio(req: RatioRequest):
    try:
        r = check_ratio(req.ages_months, req.educators, req.resting)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    return RatioResponse(**{**r.__dict__, "alerts": list(r.alerts)})


@router.get("/parent-fee", response_model=FeeResponse)
def fee(hours: Annotated[Decimal, Query(ge=0)]):
    return FeeResponse(**parent_fee(hours).__dict__)

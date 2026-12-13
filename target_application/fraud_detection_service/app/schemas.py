
from pydantic import BaseModel, Field
from typing import Optional


class FraudCheckRequest(BaseModel):
    order_id: str = Field(min_length=1)
    user_id: str = Field(min_length=1)
    total_amount: float = Field(gt=0)
    payment_method: str

    billing_country: Optional[str] = None
    shipping_country: Optional[str] = None

    account_age_days: Optional[int] = Field(default=None, ge=0)
    previous_chargebacks: Optional[int] = Field(default=None, ge=0)


class FraudCheckResponse(BaseModel):
    order_id: str
    risk_score: float
    decision: str
    reasons: list[str]

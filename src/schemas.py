from typing import Literal
from pydantic import BaseModel, Field


class ContractExtraction(BaseModel):
    term_months: int = Field(..., ge=1, description="Contract duration in months")
    annual_value_usd: float = Field(..., ge=0, description="Annual contract value in USD")
    termination_notice_days: int = Field(..., ge=0, description="Notice period in days to terminate")
    liability_cap_months: float = Field(..., ge=0, description="Liability cap expressed in months of fees")
    governing_law: str = Field(..., min_length=2, description="Governing jurisdiction or country")
    complexity_tier: Literal["standard", "complex"] = Field(
        default="standard",
        description="Whether the clause required nuanced legal interpretation",
    )

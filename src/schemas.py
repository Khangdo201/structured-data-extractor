from datetime import date, datetime
from decimal import Decimal
from typing import Literal
import re
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

class StrictModel(BaseModel):
    model_config = ConfigDict(extra='forbid')

class LineItem(StrictModel):
    description: str = Field(min_length=1)
    quantity: int = Field(gt=0, strict=True)
    unit_price: float = Field(gt=0, allow_inf_nan=False)
    line_total: float = Field(ge=0, allow_inf_nan=False)

    @model_validator(mode='after')
    def reconcile(self):
        if abs(Decimal(str(self.unit_price))*self.quantity-Decimal(str(self.line_total))) > Decimal('0.02'):
            raise ValueError('quantity times unit_price must equal line_total')
        return self

class InvoiceExtraction(StrictModel):
    invoice_number: str = Field(pattern=r'^[A-Za-z0-9][A-Za-z0-9 /_-]*$')
    vendor_name: str = Field(min_length=1)
    invoice_date: date
    line_items: list[LineItem] = Field(min_length=1)
    subtotal: float = Field(ge=0, allow_inf_nan=False)
    tax_amount: float = Field(ge=0, allow_inf_nan=False)
    total_amount: float = Field(ge=0, allow_inf_nan=False)
    currency: Literal['USD','EUR','GBP']

    @field_validator('invoice_date', mode='before')
    @classmethod
    def normalize_date(cls, v):
        if isinstance(v,str):
            v=re.sub(r'(?<=\d)(st|nd|rd|th)\b','',v).replace(' of ',' ')
            for fmt in ('%d %b, %Y','%d %B, %Y','%Y-%m-%d'):
                try: return datetime.strptime(v,fmt).date()
                except ValueError: pass
        return v

    @model_validator(mode='after')
    def reconcile(self):
        d=lambda x: Decimal(str(x))
        total=sum(d(i.line_total) for i in self.line_items)
        if abs(total-d(self.subtotal))>Decimal('0.02') or abs(total+d(self.tax_amount)-d(self.total_amount))>Decimal('0.02'):
            raise ValueError('line items, subtotal, tax and grand total do not reconcile')
        return self

class ExtractionResult(BaseModel):
    validated_data: InvoiceExtraction | None = None
    attempts_used: int
    error_log: list[str]
    prompts: list[str]
    execution_status: Literal['SUCCESS','REPAIRED_VIA_REFLECTION','REPAIRED_VIA_HEURISTIC','DLQ_FAILED']
    dlq_path: str | None = None

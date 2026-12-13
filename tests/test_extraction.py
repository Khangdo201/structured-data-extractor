import json
from pathlib import Path
import pytest
from pydantic import ValidationError
from src.schemas import InvoiceExtraction
from src.extractor import ingest_pdf, extract_with_retry

def good():
    return {'invoice_number':'INV-101','vendor_name':'Demo Supplies','invoice_date':'12th of Oct, 2026','line_items':[{'description':'Cable','quantity':2,'unit_price':10,'line_total':20}],'subtotal':20,'tax_amount':2,'total_amount':22,'currency':'USD'}

def test_golden_pdf(tmp_path):
    raw=ingest_pdf(Path('samples/invoice_messy.pdf').read_bytes()); assert 'INV-101' in raw
    r=extract_with_retry(raw,call=lambda _:json.dumps(good()),dlq_dir=tmp_path)
    assert r.execution_status=='SUCCESS' and r.attempts_used==1 and not r.error_log

def test_quantity():
    x=good(); x['line_items'][0]['quantity']=0
    with pytest.raises(ValidationError): InvoiceExtraction.model_validate(x)

def test_negative():
    with pytest.raises(ValidationError): InvoiceExtraction.model_validate({**good(),'total_amount':-1})

def test_reconciliation():
    with pytest.raises(ValidationError): InvoiceExtraction.model_validate({**good(),'total_amount':99})

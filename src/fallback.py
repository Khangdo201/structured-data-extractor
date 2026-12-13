import json
from pathlib import Path
from uuid import uuid4
from .schemas import InvoiceExtraction

def corrective_prompt(context, previous, error):
    return f'Correct the previous JSON using only the source. Never invent values.\nSOURCE:\n{context[:12000]}\nPREVIOUS:\n{previous[:6000]}\nVALIDATION ERRORS:\n{error[:4000]}'

def repair(payload):
    from json_repair import repair_json
    return InvoiceExtraction.model_validate_json(repair_json(payload))

def dead_letter(raw, payload, errors, directory='dlq'):
    path=Path(directory); path.mkdir(parents=True,exist_ok=True)
    target=path/f'{uuid4().hex}.json'
    target.write_text(json.dumps({'source':raw,'payload':payload,'errors':errors},indent=2),encoding='utf-8')
    return str(target)

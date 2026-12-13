import json
from pathlib import Path
from src.extractor import extract_with_retry
from tests.test_extraction import good

def test_reflection(tmp_path):
    bad=good(); del bad['currency']; replies=iter([json.dumps(bad),json.dumps(good())]); prompts=[]
    def call(p): prompts.append(p); return next(replies)
    r=extract_with_retry('invoice',call=call,dlq_dir=tmp_path,backoff=0)
    assert r.execution_status=='REPAIRED_VIA_REFLECTION' and r.attempts_used==2 and 'currency' in prompts[1]

def test_dlq(tmp_path):
    r=extract_with_retry('bad',call=lambda _:'nonsense',dlq_dir=tmp_path,backoff=0)
    assert r.execution_status=='DLQ_FAILED' and r.attempts_used==3 and Path(r.dlq_path).exists()

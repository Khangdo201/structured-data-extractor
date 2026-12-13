import sys, json, os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import streamlit as st
from dotenv import load_dotenv
from src.extractor import extract_with_retry, ingest_pdf, ingest_html, provider
load_dotenv()
try:
    if not os.getenv("OPENAI_API_KEY") and "OPENAI_API_KEY" in st.secrets:
        os.environ["OPENAI_API_KEY"] = st.secrets["OPENAI_API_KEY"]
except FileNotFoundError:
    pass
st.set_page_config(page_title='Invoice Extraction Lab',layout='wide')
st.title('Invoice Extraction & Validation')
st.caption('Structured outputs · Pydantic v2 · Reflection · Dead-letter queue')
file=st.file_uploader('Upload invoice',type=['pdf','html','txt'])
text=st.text_area('Or paste invoice text / HTML',height=160)
reflection=st.checkbox('Enable reflection self-correction',value=True)
mode=st.selectbox('Mode',['Live OpenAI extraction','Simulated reflection recovery','Simulated hard failure'])
run=st.button('Run extraction')
fail=st.button('Simulate Edge Case Failure')
if fail: mode='Simulated hard failure'
if run or fail:
    # Streamlit button state is checked via explicit mode below.
    try:
        raw=ingest_pdf(file.getvalue()) if file and file.name.endswith('.pdf') else (file.getvalue().decode('utf-8') if file else text)
        if '<' in raw: raw=ingest_html(raw)
        call=provider
        if mode=='Simulated reflection recovery':
            good={'invoice_number':'INV-101','vendor_name':'Demo Supplies','invoice_date':'2026-10-12','line_items':[{'description':'Cable','quantity':2,'unit_price':10,'line_total':20}],'subtotal':20,'tax_amount':2,'total_amount':22,'currency':'USD'}
            bad={**good,'total_amount':99}; responses=iter([json.dumps(bad),json.dumps(good)])
            call=lambda _:next(responses); raw='SIMULATION: Demo Supplies INV-101, 2026-10-12, 2 cables at $10, subtotal $20, tax $2, total $22 USD.'
        elif mode=='Simulated hard failure':
            call=lambda _:'irrecoverable nonsense'; raw='SIMULATION: unreadable invoice'
        if not raw.strip(): st.warning('Enter a document first.'); st.stop()
        with st.spinner('Extracting and validating…'):
            result=extract_with_retry(raw,reflection=reflection,call=call)
        st.session_state['result']=(raw,result)
    except Exception as exc: st.error(str(exc))
if 'result' in st.session_state:
    raw,r=st.session_state['result']; a,b=st.columns(2)
    a.subheader('Raw document'); a.text(raw)
    b.subheader('Validated JSON')
    if r.validated_data:
        b.success('Reconciliation passed'); b.json(r.validated_data.model_dump(mode='json'))
    else: b.error('DLQ: no validated record'); b.caption(r.dlq_path)
    st.metric('Attempts',r.attempts_used); st.write(r.execution_status)
    for i,p in enumerate(r.prompts):
        with st.expander(f'Attempt {i+1} — exact prompt'):
            st.code(p)
            if i<len(r.error_log): st.code(r.error_log[i])
    if r.error_log: st.subheader('Validation / fallback log'); st.write(r.error_log)

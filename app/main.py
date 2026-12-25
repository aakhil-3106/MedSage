import re
import base64
from pathlib import Path
import httpx
from fastapi import FastAPI, File, Form, UploadFile, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from .config import ROOT, MODEL, OLLAMA, TAVILY_KEY
from .knowledge import connect, documents, ingest_pdf, history, save_message
from .agent import agent

app=FastAPI(title='MedSage',version='1.0.0')
app.mount('/static',StaticFiles(directory=ROOT/'static'),name='static')

@app.get('/')
def home(): return FileResponse(ROOT/'templates'/'index.html')

@app.get('/api/health')
def health():
    try:
        with httpx.Client(timeout=3,trust_env=False) as client:
            r=client.get(OLLAMA+'/api/tags'); r.raise_for_status()
        models=[x.get('name',x.get('model','')) for x in r.json().get('models',[])]
        ready=MODEL in models
    except Exception: models=[]; ready=False
    return {'ready':ready,'model':MODEL,'models':models,'web_enabled':bool(TAVILY_KEY),'documents':documents()}

@app.post('/api/upload')
def upload(file:UploadFile=File(...)):
    raw=file.file.read(30*1024*1024+1)
    if len(raw)>30*1024*1024: raise HTTPException(413,'PDF exceeds 30 MB.')
    if not raw.startswith(b'%PDF'): raise HTTPException(400,'Choose a valid PDF.')
    try: return ingest_pdf(raw,file.filename or 'reference.pdf')
    except Exception as exc: raise HTTPException(400,str(exc)) from exc

def validate_session(session):
    if not re.fullmatch(r'[a-zA-Z0-9_-]{1,80}',session): raise HTTPException(400,'Invalid session ID.')

@app.get('/api/history/{session}')
def get_history(session:str):
    validate_session(session); return history(session,100)

@app.post('/api/chat')
def chat(question:str=Form(...), session:str=Form(...), allow_web:bool=Form(False), image:UploadFile|None=File(None)):
    validate_session(session)
    question=question.strip()
    if not question or len(question)>4000: raise HTTPException(400,'Enter a question of 1–4000 characters.')
    state={'question':question,'history':history(session),'allow_web':allow_web}
    if image:
        raw=image.file.read(6*1024*1024+1)
        if len(raw)>6*1024*1024 or not (raw.startswith(b'\xff\xd8\xff') or raw.startswith(b'\x89PNG\r\n\x1a\n') or (raw.startswith(b'RIFF') and raw[8:12]==b'WEBP')): raise HTTPException(400,'Use a JPEG, PNG or WebP image under 6 MB.')
        state['image']=base64.b64encode(raw).decode()
    try: result=agent.invoke(state)
    except RuntimeError as exc: raise HTTPException(503,str(exc)) from exc
    save_message(session,'user',question); save_message(session,'assistant',result['answer'])
    return {'answer':result['answer'],'sources':[{'number':i,**{k:v for k,v in s.items() if k!='text'}} for i,s in enumerate(result['sources'],1)],'path':result['path']}

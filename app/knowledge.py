import hashlib
import re
import sqlite3
import json
import math
import httpx
from contextlib import contextmanager
from pathlib import Path
import pymupdf
from .config import DB, EMBED_MODEL, OLLAMA

@contextmanager
def connect():
    db = sqlite3.connect(DB, timeout=20)
    db.row_factory = sqlite3.Row
    db.executescript('''CREATE TABLE IF NOT EXISTS documents(id TEXT PRIMARY KEY, name TEXT, pages INTEGER, chunks INTEGER);
    CREATE VIRTUAL TABLE IF NOT EXISTS passages USING fts5(doc_id UNINDEXED, name UNINDEXED, page UNINDEXED, text, tokenize='porter unicode61');
    CREATE TABLE IF NOT EXISTS vectors(doc_id TEXT, name TEXT, page INTEGER, text TEXT, model TEXT, vector TEXT);
    CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY, session TEXT, role TEXT, content TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP);''')
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

def ingest_pdf(raw: bytes, name: str):
    doc_id = hashlib.sha256(raw).hexdigest()
    name = Path(name).name
    chunks = []
    with pymupdf.open(stream=raw, filetype='pdf') as pdf:
        if pdf.is_encrypted: raise ValueError('Password-protected PDFs are not supported.')
        pages = len(pdf)
        if pages > 2000: raise ValueError('PDF exceeds 2,000 pages.')
        for i, page in enumerate(pdf):
            words = page.get_text().split()
            for j in range(0, len(words), 150):
                t = ' '.join(words[j:j+200])
                if len(t) > 30: chunks.append((doc_id, name, i+1, t))
                if j+200 >= len(words): break
    if not chunks: raise ValueError('No readable text found. Use a text-based or OCR-processed PDF.')
    vectors = []
    if EMBED_MODEL:
        for start in range(0,len(chunks),32):
            batch=chunks[start:start+32]
            for row,vector in zip(batch, embed([r[3] for r in batch]),strict=True):
                vectors.append((*row,EMBED_MODEL,json.dumps(vector)))
    with connect() as db:
        db.execute('DELETE FROM passages WHERE doc_id=?', (doc_id,))
        db.execute('DELETE FROM vectors WHERE doc_id=?', (doc_id,))
        db.executemany('INSERT INTO passages VALUES (?,?,?,?)', chunks)
        db.executemany('INSERT INTO vectors VALUES (?,?,?,?,?,?)',vectors)
        db.execute('INSERT OR REPLACE INTO documents VALUES (?,?,?,?)', (doc_id, name, pages, len(chunks)))
    return {'name': name, 'pages': pages, 'chunks': len(chunks)}

STOP = set('what is are the a an of to how do does and or in on for i my me you can tell about it with this that please'.split())

def embed(texts):
    with httpx.Client(timeout=120,trust_env=False) as client:
        result=client.post(OLLAMA+'/api/embed',json={'model':EMBED_MODEL,'input':texts})
        result.raise_for_status()
        return result.json()['embeddings']

def cosine(a,b):
    if len(a)!=len(b): return 0.0
    denominator=math.sqrt(sum(x*x for x in a)*sum(x*x for x in b))
    return sum(x*y for x,y in zip(a,b))/denominator if denominator else 0.0

def retrieve(question, limit=5):
    if EMBED_MODEL:
        try:
            with connect() as db: rows=db.execute('SELECT name,page,text,vector FROM vectors WHERE model=?',(EMBED_MODEL,)).fetchall()
            if rows:
                q=embed([question])[0]
                ranked=sorted(((cosine(q,json.loads(r['vector'])),r) for r in rows),key=lambda x:x[0],reverse=True)
                matches=[{'title':r['name'],'page':r['page'],'text':r['text'],'kind':'PDF'} for score,r in ranked[:limit] if score>0.25]
                if matches:return matches
        except (httpx.HTTPError,ValueError,KeyError): pass
    terms = list(dict.fromkeys(re.findall(r'\b[a-zA-Z0-9]{2,}\b', question.lower())))
    terms = [t for t in terms if t not in STOP][:30]
    if not terms: return []
    query = ' OR '.join('"'+term+'"' for term in terms)
    with connect() as db:
        rows = db.execute('SELECT name,page,text,bm25(passages) AS score FROM passages WHERE passages MATCH ? ORDER BY score LIMIT ?', (query, limit)).fetchall()
    return [{'title':r['name'],'page':int(r['page']),'text':r['text'],'kind':'PDF'} for r in rows]

def documents():
    with connect() as db: return [dict(r) for r in db.execute('SELECT name,pages,chunks FROM documents ORDER BY name')]

def history(session, limit=12):
    with connect() as db:
        rows = db.execute('SELECT role,content FROM messages WHERE session=? ORDER BY id DESC LIMIT ?', (session,limit)).fetchall()
    return [dict(r) for r in reversed(rows)]

def save_message(session, role, content):
    with connect() as db: db.execute('INSERT INTO messages(session,role,content) VALUES (?,?,?)',(session,role,content))

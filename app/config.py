import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / '.env')
DATA = ROOT / 'data'
DATA.mkdir(exist_ok=True)
DB = DATA / 'medsage.sqlite3'
MODEL = os.getenv('OLLAMA_MODEL', 'qwen3.5:9b')
EMBED_MODEL = os.getenv('OLLAMA_EMBED_MODEL', '').strip()
OLLAMA = 'http://127.0.0.1:11434'
TAVILY_KEY = os.getenv('TAVILY_API_KEY', '')

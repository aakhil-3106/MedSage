# MedSage — Local Edition

An original educational medical-information chatbot using Qwen3.5 9B locally through Ollama, FastAPI, LangGraph, SQLite, and a plain HTML/CSS/JS interface. No OpenAI or Pinecone account is required. This is not validated or intended for diagnosis or clinical use.

## Fresh installation

Install Python 3.11+ and Ollama, and download a compatible local model (the default is Qwen3.5 9B). In a terminal:

```bash
git clone https://github.com/aakhil-3106/MedSage.git
cd MedSage
python -m venv .venv
```

Activate the environment (`.venv\Scripts\activate` on Windows CMD, or `source .venv/bin/activate` on macOS/Linux), then:

```bash
python -m pip install -r requirements.txt
ollama pull qwen3.5:9b
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Start Ollama first if it is not already running. Open http://127.0.0.1:8000. For configuration, copy `.env.example` to `.env` and edit locally. Do not commit credentials or uploaded data. The included Windows CMD scripts are optional convenience launchers.

Run the simulated-model smoke test with `python -m unittest -v test_medsage`.

## Start on Windows using the existing Conda environment

Double-click `START_MEDSAGE.cmd`. It starts Ollama and the FastAPI server and opens http://127.0.0.1:8000. If your browser opens before the server starts, refresh it. If the model is missing, run `ollama pull qwen3.5:9b` from a normal terminal (large download). The existing Conda MedSage environment is reused. Stop the server with Ctrl+C in its console.

Manual startup: open Anaconda Prompt, activate `MedSage`, navigate to this folder, and run `python -m uvicorn app.main:app --host 127.0.0.1 --port 8000`. Ollama must already be running. Interactive API docs: http://127.0.0.1:8000/docs.

## Use

- Upload a text-based medical reference PDF you have permission to use. The server extracts and chunks pages, stores passages in a local SQLite full-text index, and retrieves matching passages with page references. No reference book is bundled. Lexical RAG works by default with only the existing Qwen model. For semantic vector retrieval, optionally run `ollama pull nomic-embed-text` and set `OLLAMA_EMBED_MODEL=nomic-embed-text` in `.env`, then restart and re-upload your reference PDFs to generate local embeddings. The vectors are stored in SQLite instead of Pinecone; if retrieval fails, lexical search remains available.
- LangGraph retrieves from the local index, routes to optional Tavily web search only when enabled and indicated by simple evidence-coverage heuristics, then prompts Qwen to produce an answer.
- Select image or camera to attach an image; Qwen can make non-diagnostic observations. Camera input availability depends on your browser/device. Voice input uses browser speech recognition (may send audio to the browser's provider); playback uses browser speech synthesis. Text and image processing stay local by default.
- Sessions are stored in SQLite under `data/medsage.sqlite3`. New conversation creates a new session; it does not erase prior data. To remove stored content, stop the server and delete the local database only if you intend to permanently remove references and conversations.
- Optional research: set `TAVILY_API_KEY` in `.env`, restart, and opt in for a question. The question is sent to Tavily only with opt-in. No web key is necessary for local operation. `OLLAMA_MODEL` defaults to `qwen3.5:9b`.

## Architecture

`Browser -> FastAPI -> LangGraph -> SQLite PDF retrieval -> optional Tavily -> Qwen (Ollama) -> response with source references`.

## Limitations

Educational prototype only. Retrieved matches are not proof of accuracy or clinical validity. Model output can hallucinate, miscite sources, omit urgent risks, or contain outdated information. Do not upload identifiable patient data. Localhost is not a substitute for a secure multi-user deployment. No paid service is required; optional online services have independent terms and costs.

## Inspiration

Inspired by [DSwithBappy's agentic medical chatbot tutorial](https://github.com/entbappy/Medical-Agentic-Chatbot); this Local Edition uses Ollama and SQLite instead of the tutorial's OpenAI and Pinecone stack.

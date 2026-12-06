# FastAPI Chat Starter

A ChatGPT-style chat app. A **FastAPI** backend streams replies from the OpenAI API, and a **Next.js** frontend gives you a familiar chat interface on top of it.

## Features

- **Streaming replies:** `POST /ask/streaming` sends the model's answer back token by token as plain text, so the UI shows text as it is generated.
- **Multi-turn conversations:** the full message history is sent with each request, so the model remembers earlier turns.
- **ChatGPT-style UI:** dark theme, sidebar with chat history, "New chat" and delete, auto-growing input box, and a stop button to cancel a reply mid-stream.
- **Local chat history:** conversations are saved in your browser's `localStorage`. Nothing is stored on the server.
- **Tested backend:** pytest suite that runs without an API key (the OpenAI client is faked).

## Tech Stack

| Layer    | Tools                                              |
| -------- | -------------------------------------------------- |
| Backend  | Python, FastAPI, Uvicorn, OpenAI SDK, python-dotenv |
| Frontend | Next.js (App Router), React, TypeScript, plain CSS  |
| Testing  | pytest, FastAPI TestClient                          |

## Project Structure

```
fastapi_starter/
├── backend/
│   ├── main.py                  # App factory (create_app), CORS, router setup
│   ├── app/
│   │   ├── openai_connect.py    # Standalone script to check your OpenAI key
│   │   ├── api/
│   │   │   ├── deps.py          # OpenAI client dependency
│   │   │   └── routes/          # root.py, health.py, ask.py
│   │   ├── core/
│   │   │   ├── config.py        # Settings loaded from environment / .env
│   │   │   └── utils.py         # Shared helpers
│   │   └── schemas/chat.py      # Request models (Message, AskRequest)
│   ├── tests/                   # test_root, test_health, test_utils, test_ask
│   ├── requirements.txt         # Runtime dependencies
│   ├── requirements-dev.txt     # Adds pytest and httpx
│   ├── pyproject.toml           # pytest configuration
│   └── .env                     # Your secrets (not committed)
├── frontend/
│   ├── app/                     # layout.tsx, page.tsx, globals.css
│   ├── components/              # Sidebar, Composer, Message
│   ├── lib/
│   │   ├── api.ts               # Streams the response from POST /ask/streaming
│   │   ├── useChats.ts          # Chat state, localStorage, streaming logic
│   │   └── types.ts
│   └── .env.local.example       # NEXT_PUBLIC_API_URL
├── .vscode/launch.json          # Run configurations
└── README.md
```

## Prerequisites

- Python 3.10 or newer
- Node.js 18.18 or newer
- An [OpenAI API key](https://platform.openai.com/api-keys)

## Getting Started

### 1. Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
```

Create `backend/.env`:

```
OPENAI_API_KEY=sk-...
```

Start the server:

```bash
uvicorn main:app --reload
```

The API is now at http://127.0.0.1:8000 (interactive docs at http://127.0.0.1:8000/docs).

### 2. Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:3000 and start chatting.

### Run from VS Code

[.vscode/launch.json](.vscode/launch.json) has four launch options, available from Run and Debug (Ctrl+Shift+D):

- **Backend Debugger: FastAPI**: the API with the debugger attached
- **Backend: OpenAI Connect Script**: runs `openai_connect.py` under the debugger to check your key
- **Frontend: Next.js**: the Next.js dev server
- **Full Stack: Backend + Frontend**: both at once

## Configuration

**Backend** (`backend/.env`):

| Variable         | Default                 | Description                                   |
| ---------------- | ----------------------- | --------------------------------------------- |
| `OPENAI_API_KEY` | none (required)         | Your OpenAI API key                           |
| `OPENAI_MODEL`   | `gpt-4o-mini`           | Model used for replies                        |
| `CORS_ORIGINS`   | `http://localhost:3000` | Comma-separated origins allowed to call the API |

**Frontend** (`frontend/.env.local`, copy from `.env.local.example`):

| Variable              | Default                 | Description          |
| --------------------- | ----------------------- | -------------------- |
| `NEXT_PUBLIC_API_URL` | `http://127.0.0.1:8000` | Where the API lives  |

## API Reference

| Method | Path      | Description                              |
| ------ | --------- | ---------------------------------------- |
| GET    | `/`       | Hello World message                      |
| GET    | `/health` | Health check with a UTC timestamp        |
| POST   | `/ask/streaming` | Stream a chat reply as plain text        |

### `POST /ask/streaming`

Request body:

```json
{
  "messages": [
    { "role": "user", "content": "What is the capital of France?" }
  ]
}
```

`role` is one of `system`, `user` or `assistant`, and at least one message is required. Try it from the command line (`-N` turns off curl's buffering so you see the stream):

```bash
curl -N -X POST http://127.0.0.1:8000/ask/streaming \
  -H "Content-Type: application/json" \
  -d '{"messages":[{"role":"user","content":"What is the capital of France?"}]}'
```

Error responses:

| Status | Meaning                                         |
| ------ | ----------------------------------------------- |
| 422    | Invalid request body (for example, no messages) |
| 502    | The OpenAI request failed                       |
| 503    | `OPENAI_API_KEY` is not configured              |

## Running Tests

```bash
cd backend
pytest
```

The tests replace the OpenAI client with a fake, so they need no API key and make no network calls.

## Troubleshooting

- **`npm : ... running scripts is disabled on this system` (Windows PowerShell):** PowerShell's execution policy is blocking `npm.ps1`. Run `npm.cmd run dev` instead, or allow local scripts once with `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
- **The chat shows an error about `OPENAI_API_KEY`:** check that `backend/.env` exists and contains your key, then restart the backend.
- **The browser reports a CORS or network error:** make sure the backend is running and that `CORS_ORIGINS` includes the address the frontend is served from.

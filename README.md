# WikiChat

A small web app for an LLM-Wiki "second brain" (Karpathy's method) on any subject:

- **Capture**: paste text, a URL or a file. It is saved unchanged in `sources/`, then an agent
  folds it into `wiki/` pages, citing the source on every paragraph.
- **Chat**: answers questions from the wiki only, citing `[[pages]]` and `[[source: …]]`. A good
  answer can be saved back into the wiki.
- **Wiki and Sources**: a browser with wiki links, callouts and backlinks.
- **Log**: every session that changed the wiki, with buttons for **Sync**, **Lint** and **Digest**.
- **Models**: pick the model for each role (chat, wiki jobs, fact-check) and test it.

The agents get only narrow tools (read, search and write wiki pages). They get no shell and
can't run code.

> **No login.** WikiChat has no users or passwords. Anyone who can reach the port can capture
> sources, chat and change models. Run it on localhost or a trusted network only, never on the
> public internet. Requests from other websites are refused, and only the host names in
> `ALLOWED_HOSTS` (localhost by default) are served; Docker publishes the port on 127.0.0.1 only.

## Contents

- [Where it started: a Claude Code vault](#where-it-started-a-claude-code-vault)
- [Run with Docker](#run-with-docker)
- [Run for development](#run-for-development)
- [A demo in five minutes](#a-demo-in-five-minutes)
- [Models](#models)
- [Architecture](#architecture)
- [Tests](#tests)

## Where it started: a Claude Code vault

The project began as a second brain run by Claude Code, kept in
[`second-brain-vault/`](second-brain-vault/). `CLAUDE.md` is the schema (grounding, a citation on
every paragraph, page format) and `.claude/skills/` holds the four operations: capture, sync,
lint and digest. Open the folder in Claude Code and run `/capture <url>`; open it in Obsidian to
browse the pages and the link graph.

That works, but the rules are only instructions the model may skip, the agent can touch any file
and run any command, and it needs Claude Code and a terminal. WikiChat keeps the same vault
layout and the same operations, and moves the rest into code: its own agents with narrow tools,
citation checks that reject an uncited page, one git commit per operation (or a rollback), and a
web UI that works with any model provider.

## Run with Docker

The image holds the backend and the built UI in one container.

```bash
cp .env.example .env    # set at least one model key, e.g. GROQ_API_KEY
docker compose up -d --build
# open http://localhost:8000
```

The vault and the app database live in Docker volumes (`vaults`, `appdb`) and survive
`down`/`up` and rebuilds.

| Task | Command |
|---|---|
| Logs | `docker compose logs -f app` |
| Update | `git pull && docker compose up -d --build` |
| Back up the vault | `docker run --rm -v wikichat_vaults:/v -v "$PWD":/b alpine tar czf /b/vaults.tgz -C /v .` (same with `wikichat_appdb`) |
| Use the Ollama desktop app on the host | `MODEL=ollama:<model>`; nothing else (see Models) |
| Run Ollama inside the stack | `docker compose --profile local-llm up -d`, then `OLLAMA_BASE_URL=http://ollama:11434/v1` |

Every setting comes from `.env` or the environment when the container starts; see
`.env.example`. Any secret can also be given as `<NAME>_FILE=/run/secrets/<file>`.

## Run for development

Prerequisites: Python 3.12+, Node 20+ and a model key (for example Groq, https://console.groq.com).

```bash
# 1. Config
cp .env.example .env           # set a model key

# 2. Backend
cd backend
python -m venv .venv
.venv/Scripts/pip install -e ".[dev]"        # .venv/bin/pip on Linux/macOS
.venv/Scripts/python -m uvicorn app.main:app --reload --port 8000

# 3. Frontend (second terminal)
cd frontend
npm install
npm run dev                    # http://localhost:5173 (proxies /api to :8000)
```

On first start the backend creates an **empty** vault in `vaults/default/` and gives it its own
git repo. `npm run build` puts the UI in `frontend/dist`, which the backend then serves itself
at http://localhost:8000.

## A demo in five minutes

`examples/` has three short documents (one in Vietnamese). None of them is loaded at startup,
so the wiki starts empty.

1. **Capture**: paste `examples/llm-wiki-method.md` and press Capture. Follow the job: the source
   is read in parts, then pages are written and linked.
2. **Wiki**: open the new pages, follow their `[[links]]` and see each paragraph's source.
3. **Chat**: ask "What are the four operations of the LLM Wiki?" The answer cites the pages, and
   the "Consulted" line shows which pages were looked up first.
4. Capture `examples/note-taking-methods.md`, then ask a question that needs both sources.
5. **Log**: run **Lint** (a health check) and **Digest** (the weekly recap).
6. **Models**: switch the chat model, press **Test**, and ask again.

## Models

A model is written `<provider>:<model-id>`. Each role can use its own model; an empty role
uses `MODEL` (the fact-checker falls back to the job model).

| Role | Setting | What it does | Suggested |
|---|---|---|---|
| Chat | `CHAT_MODEL` | Answers questions | Fast or cheap |
| Wiki jobs | `JOB_MODEL` | Capture, sync, lint, digest | The strongest model; its output is saved |
| Fact-check | `VERIFY_MODEL` | Checks new pages against the source | A *different* model from the writer |

A choice saved on the **Models** page applies to everyone and overrides `.env`; **Reset to
.env** undoes it. The keys themselves stay in `.env`.

| Provider | Example | Needs |
|---|---|---|
| Groq | `groq:openai/gpt-oss-120b` | `GROQ_API_KEY` |
| Claude | `anthropic:claude-sonnet-5-5` (alias `claude:`) | `ANTHROPIC_API_KEY` |
| Gemini, Google AI Studio | `google:gemini-2.5-flash` | `GOOGLE_API_KEY` |
| Gemini, Vertex AI | `google-cloud:gemini-2.5-flash` | `GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION`, Google credentials |
| OpenAI | `openai:gpt-5.2`, `openai-chat:gpt-5.2` | `OPENAI_API_KEY` |
| OpenRouter | `openrouter:anthropic/claude-sonnet-5-5` | `OPENROUTER_API_KEY` |
| Ollama (local) | `ollama:qwen3:14b` | Nothing; `OLLAMA_BASE_URL` to change the default |
| LM Studio (local) | `lmstudio:<model-id>` | Nothing; `LMSTUDIO_BASE_URL` to change the default |
| vLLM / llama.cpp | `vllm:<model-id>` | `VLLM_BASE_URL` |
| Any OpenAI-compatible server | `compat:<name>:<model-id>` | `COMPAT_<NAME>_BASE_URL`, optional `COMPAT_<NAME>_API_KEY` |
| Oxion AI | `oxion:<model-id>` | `OXION_API_KEY` |

**Local models.** The agents call tools and read long instructions: use Qwen3 14B or larger,
or Llama 3.1 8B or larger, and give Ollama a long context (`OLLAMA_CONTEXT_LENGTH=32768`).

Groq's free tier has tight per-minute token limits. Every tool result is capped at
`TOOL_OUTPUT_CHARS`, each agent's fixed prompt is kept small (checked by
`tests/test_prompt_budget.py`), and a rate-limit error shows up as a readable message.

## Architecture

```mermaid
flowchart LR
    subgraph Browser
        UI["React + Vite SPA<br/>Chat · Capture · Wiki · Sources · Log · Models"]
    end

    subgraph Backend["FastAPI backend (backend/app)"]
        API["api/<br/>REST + SSE"]
        Jobs["jobs/runner.py<br/>in-process job queue"]
        Chat["agents/chat.py<br/>chat agent (read-only)"]
        JobAgent["agents/jobs.py<br/>job agent (skill-driven)"]
        Verify["agents/verify.py<br/>fact-checker (no tools)"]
        Prompts["prompts/<br/>AGENTS.md + skills"]
        Tools["tools/agent_tools.py<br/>vault tools"]
        Vault["vault/store.py<br/>vault rules + git"]
        DB["db.py, chat_store.py<br/>SQLite"]
    end

    LLM[("Model provider<br/>Groq · Claude · Gemini · Ollama")]
    Disk[("vaults/default/<br/>Markdown + git")]

    UI -- "/api (JSON, SSE)" --> API
    API --> Chat
    API --> Jobs --> JobAgent
    JobAgent --> Verify
    Chat & JobAgent & Verify -.-> LLM
    Chat & JobAgent --> Tools --> Vault --> Disk
    Prompts -.-> Chat & JobAgent
    API --> Vault
    API --> DB
```

The backend is one Python process, and there is one vault (`DEFAULT_VAULT`).

| Module | Responsibility |
|---|---|
| [`api/`](backend/app/api/) | HTTP surface: `vaults.py` (config, health), `wiki.py` (pages, sources, index, log, history), `jobs.py` (capture, sync/lint/digest, job progress over SSE), `chat.py` (streaming chat and saved conversations), `models.py` (model per role), `origin.py` (refuses cross-site requests). |
| [`jobs/runner.py`](backend/app/jobs/runner.py) | Runs each job as an asyncio task and keeps its event log so the UI can follow or replay progress. |
| [`agents/jobs.py`](backend/app/agents/jobs.py) | Capture, sync, lint and digest: a code pre-step, the agent run with the skill as instructions, an optional fact-check with one revision, a code post-step, one commit. |
| [`agents/reader.py`](backend/app/agents/reader.py) | Code splits every captured source at its headings (skipping references, acknowledgements and similar), and a reader with no tools extracts findings from each part. Only quotes that appear verbatim are kept. |
| [`agents/chat.py`](backend/app/agents/chat.py) | The chat agent: short rules, plus `read_index`, `read_page` and `search_pages`. |
| [`knowledge/prefetch.py`](backend/app/knowledge/prefetch.py) | Before the model answers, looks up the wiki pages that match the question's words and gives their titles and summaries to the model for that turn. |
| [`knowledge/citations.py`](backend/app/knowledge/citations.py) | Checks every `[[page]]` and `[[source: …]]` in an answer and notes the ones that don't exist. |
| [`prompts/`](backend/app/prompts/) | `AGENTS.md` (the wiki rules: grounding first) and `skills/{capture,lint,digest}/SKILL.md`. |
| [`vault/store.py`](backend/app/vault/store.py) | Safe paths, create-only sources, page validation (frontmatter, known sources, a citation on every block), index and log editing, mechanical lint, git commit and rollback. |
| [`db.py`](backend/app/db.py), [`chat_store.py`](backend/app/chat_store.py) | `DATA_DIR/wikichat.db`: model choices and saved conversations. |
| [`llm.py`](backend/app/llm.py), [`config.py`](backend/app/config.py) | Model selection per role and settings from `.env`, re-read when the file changes. |
| [`frontend/src/`](frontend/src/) | React SPA. `api.ts` is the API client; `components/Markdown.tsx` renders `[[links]]`, `[[source: …]]` and callouts; `pages/` holds one component per tab. |

### Vault layout

A vault is a plain folder that Obsidian can open:

```
vaults/default/
├── .git/        one commit per job
├── index.md     every wiki page with a one-line description (## Pages, ## Recaps)
├── log.md       one entry per job, newest first
├── sources/     raw inputs, never edited: <date>-<slug>.md notes (+ original .pdf/.csv/... files)
└── wiki/        agent-written pages with frontmatter: title, summary, sources, last_updated
```

**A capture is all or nothing.** The source is written only inside the job, and every job ends
in exactly one commit. If any step fails (a provider error, no page written, a failed
fact-check), the vault goes back to the commit it had when the job started. **Retry** runs it
again from the staged source.

**Chat history.** Conversations are saved in `wikichat.db` and survive a restart. The model sees
the last `CHAT_KEEP_TURNS` turns as they were, and older turns as a running summary. The pages
looked up for a question are given for that turn only and aren't stored in the history.

## Tests

```bash
cd backend && .venv/Scripts/python -m pytest -q
cd frontend && npm run build
```

The tests run offline with scripted models and need no key.

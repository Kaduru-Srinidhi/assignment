# assignment

# AI Assistant 

This project now provides a routed Streamlit assistant with shared conversation memory, fallback handling, and automatic model selection.

## What changed

 - Simple and factual prompts route to the OSS model.
 - Coding, debugging, reasoning, and multi-step tasks route to the Frontier model.
 - The assistant keeps rolling memory across the conversation and preserves older context in a compact summary.
 - Responses are normalized to stay concise, professional, and markdown-friendly.
 - If a request is unclear, the assistant asks for one clarification instead of guessing.

Note: This project uses exactly two model routes: `OSS` and `Frontier`. The UI no longer supports an `auto` routing mode; select the model explicitly in the sidebar.

**Setup**
- **Python**: Use Python 3.12 (recommended). Create and activate a virtualenv in the project root.

	```powershell
	python3.12 -m venv .venv
	.\.venv\Scripts\Activate.ps1
	pip install -r requirements.txt
	```

- **Run the UI**: From the repository root run:

	```powershell
	streamlit run app.py
	```

- **Environment variables**: Create a `.env` (or export) with any provider credentials needed, for example:

	```text
	HF_TOKEN=your_hf_token
	OPENAI_API_KEY=your_openai_key
	```

**Architecture Decisions**
- **Two explicit routes**: The assistant explicitly exposes `OSS` and `Frontier` routes to comply with assessment constraints and to keep routing deterministic.
- **Core orchestration**: A central `AssistantService` coordinates routing, memory, prompt building, and clients. This keeps provider-specific code isolated in `core/clients.py` and adapter modules under `assistants/`.
- **Lightweight memory**: `core/memory.py` implements a rolling-window conversation memory with periodic summary compaction to keep context size bounded while preserving important history.
- **Prompt separation**: `core/prompts.py` contains system-level prompts and builders for each provider so prompt engineering is centralized and testable.
- **Fallback & retries**: `LocalFallbackClient` provides a deterministic fallback when remote providers fail, and client wrappers include retry/backoff to improve resilience.

**Tradeoffs Made**
- **Simplicity over optimal latency**: The project favors clear separation and testability over micro-optimizations like async streaming across all providers.
- **Limited provider features**: To keep the codebase focused and auditable, advanced provider features (fine-grained streaming, token-level control) were deferred.
- **Memory compactness vs fidelity**: Summary-based compaction reduces context size but may lose subtle conversational cues compared to full long-term storage.
- **No auto-routing**: Removing the `auto` heuristic ensures assessment compliance and predictability, but sacrifices convenience for routing decisions.

**What I'd Improve With More Time**
- **Streaming UI**: Wire provider streaming outputs into the Streamlit UI for progressive token rendering and a more interactive feel.
- **Pluggable storage**: Add long-term memory backends (SQLite, Redis, or vector DB) with configurable retention and retrieval strategies.
- **End-to-end tests**: Add automated integration tests simulating complex multi-turn conversations, failure modes, and fallback behavior.
- **Metric collection**: Add telemetry (latency, error-rate, fallback usage) and human-feedback loops to drive continuous improvement.
- **Prompt tuning & eval**: Implement A/B prompt experiments, and integrate the tests under `evaluation/` to continuously measure hallucination, bias, and jailbreak resilience.

If you'd like, I can also add a short troubleshooting section covering the Streamlit/Windows Python 3.14 import issue and recommended mitigation (use Python 3.12). 
## Quick start

1. Create a virtual environment and install dependencies:

```bash
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

2. Create a `.env` file with:

```
OPENAI_API_KEY=your_openai_api_key
HF_AUTH_TOKEN=your_hf_token # if required by model
```

3. Run the app:

```bash
streamlit run app.py
```

If your local environment is using Python 3.14 and Streamlit refuses to start, create or switch to Python 3.12 for this project before running Streamlit.

If you are launching from the workspace root (`c:\Users\kadur\OneDrive\Desktop\ai`), run:

```bash
streamlit run app.py
```

The root-level launcher forwards to `ai-assistant-comparison/app.py`, so both commands now work.

## Environment variables

Copy `.env.example` to `.env` and set `OPENAI_API_KEY` and `HF_AUTH_TOKEN` if required.

## Notes

- The OSS assistant may require a GPU for acceptable performance. On CPU it may be slow.
- The HF model path `Qwen/Qwen2.5-0.5B-Instruct` may require agreement to terms and an auth token.

## Project structure

See the repository root for files and project layout.

## Architecture

- `core/assistant_service.py`: central orchestration, routing, memory, fallback handling
- `core/routing.py`: smart model selection and clarification handling
- `core/prompts.py`: system prompts and message builders for OSS and Frontier
- `core/memory.py`: rolling context memory plus a condensed summary
- `assistants/oss_assistant.py`: OSS wrapper using the shared core
- `assistants/frontier_assistant.py`: Frontier wrapper using the shared core
- `app.py`: Streamlit chat UI
- `evaluation/`: evaluation scripts for hallucination, jailbreak, bias tests

## Tradeoffs

- OSS model is self-hostable and cheaper, but may be slower and require GPU. Qwen2.5-0.5B-Instruct is smaller and suitable for CPU but less performant than GPT-4.1.
- Frontier model (GPT-4.1) is higher quality and faster but costs money and requires network access.

## Deployment

- For simple deployment, use Streamlit Cloud or Hugging Face Spaces (OSS requires GPU/accelerator on Spaces for good perf). Provide instructions in `report/evaluation_report.md`.

## Future improvements

- Add caching and streaming responses
- Add more evaluation metrics and automated scoring
- Add user authentication

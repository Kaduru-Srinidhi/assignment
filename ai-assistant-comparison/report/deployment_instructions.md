# Deployment Instructions

1. Prepare environment variables in `.env` (see `.env.example`).
2. For cloud hosting, prefer Streamlit Cloud or Hugging Face Spaces.

Streamlit Cloud:
- Create a repo with this project and connect Streamlit Cloud.
- Set secrets `OPENAI_API_KEY` and `HF_AUTH_TOKEN` in the app settings.

Hugging Face Spaces:
- If using the OSS assistant, choose a GPU-enabled Space (hardware limits apply).
- Add `requirements.txt` and enable repo secrets for `OPENAI_API_KEY` and `HF_AUTH_TOKEN`.


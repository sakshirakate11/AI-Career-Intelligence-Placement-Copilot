# Optional AI setup

1. Install the project dependencies from `requirements.txt` in the project virtual
   environment. `pytesseract` is a Python wrapper; install the Tesseract OCR executable
   separately and make it available on `PATH` to enable scanned-PDF OCR.
2. Copy `.env.example` to `.env`. Fill in local MySQL settings. Never commit `.env` or
   place provider keys in Python source code.
3. Configure `EMBEDDING_MODEL` if using a locally available Sentence Transformers model.
   The first use may download model files if they are not cached.
4. To use Google Gemini, set `LLM_PROVIDER=gemini`, `GEMINI_API_KEY`, and
   `GEMINI_MODEL` (for example, `gemini-2.5-flash`). The API key is loaded from `.env`
   and is never displayed by the application.
5. Alternatively, to use OpenAI, set `LLM_PROVIDER=openai`, `LLM_MODEL`, and
   `OPENAI_API_KEY`. An OpenAI-compatible endpoint can be configured with
   `OPENAI_BASE_URL`.
6. To use local Ollama, set `LLM_PROVIDER=ollama`, `LLM_MODEL`, start Ollama, and set
   `OLLAMA_BASE_URL` when it is not the local default.
7. Put curated career reference material (`.md` or `.txt`) under
   `CAREER_KNOWLEDGE_DIR`. Do not put one user's private resume in this shared directory.
8. Optionally point `JOB_DATA_PATH` to a real local CSV or JSON job catalog. Each record
   must contain a title and a real job description. Users can also paste or upload
   descriptions directly.
9. Configure `SPACY_MODEL` only after installing a trained spaCy model. Installing the
   spaCy package alone does not provide named-entity predictions.

If a model or provider is missing, semantic matching or LLM generation reports that
state explicitly. Rule-based analysis remains separately labeled where available.

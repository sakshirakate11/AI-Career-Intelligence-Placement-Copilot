# AI and machine-learning implementation

## What is actually implemented

| Feature | Method | Interpretation |
|---|---|---|
| Resume text | PyMuPDF and python-docx | Extracts text from text-based PDF/DOCX documents. |
| Scanned PDF text | PyMuPDF rasterization + optional Tesseract OCR | Requires the `pytesseract` Python package and a separately installed Tesseract executable. OCR output must be reviewed. |
| Resume facts | Existing extraction rules, plus optional spaCy NER | Explicit resume text is the evidence; missing information is not filled in. `SPACY_MODEL` must name an installed trained spaCy model. |
| Soft skills | Exact phrase detection with the matching resume sentence | Evidence snippets are shown; this does not measure proficiency. |
| Semantic matching | Sentence Transformers `all-MiniLM-L6-v2` by default, with cosine similarity | Embeddings are computed locally. Similarity is not probability, job-fit certainty, or an employer ATS score. |
| Rule-based fit | Existing required/preferred skill, education, and experience rubric | Deterministic component displayed separately from semantic similarity. |
| Explainable ATS estimate | 50% semantic similarity + 30% rule-based fit + 20% resume rubric | A project estimate for the provided job description only; not a prediction of any employer's ATS result. |
| Skill gaps | Exact normalized matching; optional transformer similarity for related skills | A semantic related skill is displayed as a suggestion and never counted as an exact match. |
| Career Copilot | Sentence Transformers embeddings + LangChain text splitting + per-user ChromaDB retrieval + configured chat provider | Supports Google Gemini via `google-genai`, OpenAI, or Ollama. Gemini/OpenAI send retrieved context to a hosted provider; Ollama can run locally. If unavailable, no generated answer is claimed. |
| Roadmap/interview AI | Optional configured LLM prompts grounded in the current user's role, skills, gaps, and written answer | Supports the same configured providers. Suggestions and written-answer feedback are labeled as provider output. Spoken delivery is not evaluated. |
| Career readiness | Equal-weight mean of completed resume/job/skill/interview analysis scores | This is an explainable, untrained baseline, not a supervised ML prediction. |

## Models, data, and limitations

The default sentence-transformer model is configured by `EMBEDDING_MODEL`. If the model
is not present locally, Sentence Transformers may need to download it. Resume content
is not sent to the embedding model provider; embedding inference happens locally.

The optional spaCy NER model is configured by `SPACY_MODEL`. Installing spaCy does not
install a trained English model. Install and configure a model separately if named-entity
extraction is required. The existing deterministic extractors remain available.

The readiness feature deliberately has no trained classifier or persisted model artifact.
There is no labeled placement/readiness dataset in the project. Training on synthetic,
invented, or unlabeled records would not provide valid predictive evidence.

### Dataset requirement before supervised readiness training

Obtain a legally usable, documented dataset containing:

- A precise target label, for example a consistently defined placement outcome and time window.
- Candidate/profile features that were available before that outcome.
- A stable candidate identifier so repeated records can be grouped.
- Provenance, collection dates, consent/usage rights, missing-value definitions, and label rules.
- Enough independent candidate records in each label group for a leakage-safe holdout and cross-validation.

Remove direct identifiers. Split by candidate, not by row, to prevent the same candidate
appearing in train and test data. Fit preprocessing on training folds only. Compare a
majority-class baseline with Logistic Regression and Random Forest before considering a
more complex model. Report class balance, accuracy, precision, recall, F1, confusion
matrix, cross-validation results, and calibration where applicable. Do not publish a
score or claim generalization until these checks pass. XGBoost is not required unless a
valid dataset and baseline results justify it.

## RAG storage and privacy

Chroma collections are separated by authenticated user ID. Resume/profile chunks are
written only to that user's collection; queries are filtered by that ID and cannot
retrieve another user's collection. Shared knowledge files are read only from
`CAREER_KNOWLEDGE_DIR` (`.md` and `.txt` files).

Chroma persistence is local at `CHROMA_PERSIST_DIRECTORY`. Protect that directory and
the MySQL database as private user data. The selected LLM provider receives the question
and retrieved context when the user requests AI assistance. Gemini is configured with
`LLM_PROVIDER=gemini`, `GEMINI_API_KEY`, and `GEMINI_MODEL`; its API key is not logged or
shown in the UI. Use Ollama for local model inference; with Gemini or OpenAI, review
that provider's privacy and retention terms.

The MySQL `user_analysis_results` table remains the per-user persistence store for
profiles and feature histories. Every lookup/write is scoped by `user_id`. Authentication
and password-reset records remain in their existing SQLAlchemy tables.

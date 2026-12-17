# CivicSense AI

FastAPI + SQLite citizen-petition triage system. It includes a grouped synthetic English, Tamil, Hindi, and Telugu dataset; TF-IDF/Logistic Regression department and urgency models; an optional multilingual sentence-embedding duplicate matcher; an administration dashboard; and a read-only AI chat assistant.

## Run

Windows PowerShell:

```bash
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000.

## Rebuild the synthetic data and models

The checked-in dataset generator creates 396 synthetic records across six departments. All paraphrases and translated examples in a duplicate group stay together in a single train, validation, or held-out test split. Department and urgency models are English-first; when multilingual embeddings are enabled, embedding-based classifiers are also trained and multilingual classifier scores are reported separately rather than included in English metrics.

```bash
python -m ml.dataset
python -m ml.classifier
```

The trained model artifacts are written under `models/`. Rebuild them after changing the data or classifier code. Existing SQLite records remain in `civicsense.db`; generating the training CSV does not overwrite that database.

## Optional NVIDIA multilingual embeddings

The base app uses TF-IDF for duplicate matching. For local multilingual semantic matching, install the CUDA-enabled dependencies in the virtual environment, then tune the embedding threshold on the validation split and persist it in model metadata:

```powershell
python -m pip install -r requirements-embeddings-gpu.txt
$env:CIVICSENSE_EMBEDDING_BACKEND = "sentence-transformers"
python -m ml.classifier
Remove-Item Env:CIVICSENSE_EMBEDDING_BACKEND
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

The first model run downloads `paraphrase-multilingual-MiniLM-L12-v2`. The app uses CUDA when available and reports an error if embedding dependencies or a requested GPU are unavailable. Multilingual duplicate detection is evaluated on held-out Tamil, Hindi, and Telugu examples; the English-trained department classifier is also scored separately on those examples.

## AI provider (optional)

The local classifiers and dashboard do not require a language model. An OpenAI-compatible provider is used for summaries and chat when available; the assistant otherwise answers from local aggregate data. Complaint-ID lookups are served directly from SQLite. The summary provider receives the petition text, so use a provider approved for the data handled by your deployment.

PowerShell example for Ollama:

```powershell
$env:OPENAI_BASE_URL = "http://localhost:11434/v1"
$env:OPENAI_MODEL = "llama3.2"
$env:OPENAI_API_KEY = ""
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

## Evaluation and tests

The Evaluation page reports English held-out department/urgency metrics, separate multilingual classifier and duplicate-detection scores, a validation-tuned duplicate threshold, processing time, and error cases.

```bash
python -m unittest discover -s tests -v
```

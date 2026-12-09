# AI-Powered Threat Modeling and Security Test Case Generation System

Analyzes a web application or API-based system described in natural language. It extracts the components and data flows, identifies threats with STRIDE, writes security requirements mapped to OWASP ASVS 5.0 for those threats, and generates a Gherkin test scenario for each requirement. The chain is traceable end to end:

```
Component (C-01) → Threat (T-01) → Requirement (G-01) → Test case (TC-01)
```

The system only produces analysis and test cases. Attacking real systems, penetration testing, vulnerability scanning and exploitation are out of scope.

## How it works

```
React UI ──► FastAPI
              ├─ 1 System model extraction (components, flows, trust boundaries)
              │     fixed refusal for off-topic requests, 2-3 follow-up questions for incomplete descriptions
              ├─ 2 Threat generation
              │     STRIDE rule base: categories to examine per component type
              │     the model writes the concrete threat, CWE IDs are checked against the official list
              ├─ 3 Requirement generation, mapping to ASVS 5.0 items and validation
              ├─ 4 Gherkin test scenarios
              ├─ Traceability validator (broken references, threats without requirements/tests)
              ├─ Model layer (Anthropic SDK, model name from .env)
              └─ SQLite (analysis records)
```

- The system only deals with the security analysis of software systems. For an off-topic request no analysis is performed and a fixed reply is returned: "Sorry, I can only help with questions about the security threats of the analyzed system."
- The output of every stage is validated with a Pydantic schema. Invalid output is requested again with the error message, up to 2 times; if it still fails, the stage is reported as failed.
- If a component/STRIDE pair required by the rule base is not covered, the model is called once more for the missing pairs only. Pairs that remain uncovered are listed in the validation report.
- The CWE and ASVS IDs written by the model are looked up in the official lists under `backend/knowledge_base`. An ID that is not found is not saved.
- Results can be exported as JSON, Markdown or PDF (via browser print).

| Component type | STRIDE categories examined |
|---|---|
| actor | S, R |
| external_service | S, R, I |
| frontend | S, T, I, E |
| api, service, auth_provider | S, T, R, I, D, E |
| database, file_storage | T, R, I, D |
| message_queue | T, I, D |

## Setup

Requirements: Docker (with Docker Compose) and an Anthropic API key (https://console.anthropic.com).

```bash
git clone https://github.com/selin-karaman/ai-threat-modeling.git
cd ai-threat-modeling
cp .env.example .env
```

Fill in `ANTHROPIC_API_KEY` in the `.env` file. The model to use can be changed with `MODEL_NAME`.

If the knowledge base is missing from the repository or needs updating:

```bash
docker compose run --rm backend python scripts/fetch_knowledge_base.py
```

Run:

```bash
docker compose up --build
```

- UI: http://localhost:8080
- API docs (Swagger): http://localhost:8000/docs
- Status: http://localhost:8000/api/health

## Demo mode (without an API key)

Setting `DEMO_MODE=true` in `.env` disables model calls. For every system description a ready-made sample analysis (a profile application) is produced; the UI, storage, export and validation steps work as in the real flow. A text unrelated to software shows the off-topic refusal screen, and a description shorter than 60 characters shows the follow-up question screen. The knowledge base must be downloaded.

## Development without Docker

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example .env
uvicorn app.main:app --reload
```

```bash
cd frontend
npm install
npm run dev
```

The development UI opens at http://localhost:5173 and proxies `/api` requests to port 8000.

## API

| Method | Path | Description |
|---|---|---|
| GET | `/api/health` | Model, API key and knowledge base status |
| POST | `/api/analyses` | New analysis with `{"description": "..."}` |
| GET | `/api/analyses` | Past analyses |
| GET | `/api/analyses/{id}` | Analysis details |
| DELETE | `/api/analyses/{id}` | Delete an analysis |
| GET | `/api/analyses/{id}/export/markdown` | Markdown report |
| GET | `/api/analyses/{id}/export/json` | JSON output |
| GET | `/api/analyses/{id}/export/pdf` | PDF report |

## Tests

```bash
docker compose run --rm backend pytest
```

The tests do not call a real model; they exercise the whole pipeline, the schemas, the knowledge base, the traceability check, storage and export with a fake model client.

## Evaluation: OWASP Juice Shop

`backend/evaluation/juice_shop.md` is a natural-language description of OWASP Juice Shop. `juice_shop_reference.json` is a reference threat list prepared from the Juice Shop challenge categories. The script runs the pipeline on this description and compares the result with the reference list:

```bash
docker compose run --rm backend python -m evaluation.evaluate
docker compose run --rm backend python -m evaluation.evaluate --model <other-model-name>
```

Metrics: reference threat coverage rate, valid reference (CWE + ASVS) rate, rate of threats with a requirement and a test, number of uncovered STRIDE pairs, retry rate, duration and token usage. Results are written as JSON and Markdown to the `backend/evaluation/results` folder. To re-score a saved analysis, use `--from-json file.json`.

A reference threat counts as found if a generated threat shares a CWE ID with it, or shares a STRIDE category and a keyword match.

## Project structure

```
backend/
  app/
    schemas/       Pydantic schemas (system model, threat, requirement, test, analysis)
    llm/           Model client and schema-validated generation
    knowledge/     CWE/ASVS knowledge base and STRIDE rule base
    pipeline/      Prompts, stages, traceability, summary
    export/        Markdown report
    storage.py     SQLite records
    main.py        FastAPI application
  knowledge_base/  Official CWE and ASVS 5.0 lists
  evaluation/      Juice Shop evaluation
  scripts/         Knowledge base download script
  tests/
frontend/          React (Vite) UI
```

## Limitations

- Outputs are generated by a language model. Threats may be missing or wrong; results should be reviewed by an expert.
- The quality of the analysis depends on the level of detail in the system description.
- Reference validation checks that an ID exists in the official list. It does not check whether the ID actually fits the threat.
- The evaluation is limited to a single example system (Juice Shop) and a hand-prepared reference list.

# AI Data Query Assistant

A Streamlit app that translates plain-English questions about your data into runnable Python + SQL scripts, powered by an LLM of your choice.

The app reads business metadata from a dedicated **Meta_Data** PostgreSQL database, uses a two-stage LLM pipeline to map user questions to the correct tables and columns, and generates scripts that connect directly to your **Actual_Data** database to fetch results.

---

## Features

- Submit natural language queries — the LLM maps them to the correct tables and columns using business metadata and synonym matching
- **Two-stage metadata analysis**: a small prompt identifies relevant tables first, then a focused prompt extracts exact columns and joins — avoiding oversized LLM prompts
- **Automatic clarification**: identifies ambiguous queries (unspecified date ranges, unclear aggregation preferences) and requests targeted follow-up information before generating code — limit configurable via `config.py`
- **Additional instructions**: an optional per-query field allows you to provide additional context or constraints directly into the LLM prompt (e.g. "Use CTEs", "Assume Q1 2026", "Filter active records only")
- **Suggestion chips**: five example queries shown below the input box that populate the query field on click
- Generates ready-to-run Python scripts using `psycopg2` with cursor-based data fetching
- **Inline code editing**: After code generation, click "✏️ Edit code" to edit the Python script directly in the code tab before execution
- **💬 ChatGPT-like error analysis & conversation**: When query execution fails, the system provides:
  - **Root Cause**: One-sentence explanation of what went wrong
  - **What happened**: Plain-English explanation suitable for non-technical users
  - **How to fix it**: Actionable suggestions to resolve the issue
  - **Technical details**: Collapsible section with full error trace
  - **🤖 Fix with AI**: Automatically generate a corrected version of your code using AI
  - **💬 Ask about the error**: Interactive chat interface where you can ask follow-up questions about the error and get real-time AI assistance (like ChatGPT)
- Run the generated script in-app and preview results as a DataFrame with CSV download
- **Persistent conversation history**: every completed query is automatically saved to `session_history.json` and persists across page refreshes; individual or bulk deletion supported
- **Collapsible sidebar**: expands to show tables + history panel or collapses to a narrow icon rail
- Supports multiple LLM providers: **Anthropic Claude**, **Google Gemini**, **Groq**
- Schema loaded once at server startup and cached — no manual reload needed
- **Rotating log system**: logs written to `logs/app.log`, rotated at 5 MB with up to 10 backups retained

---

## Project Structure

```
.
├── app.py                # Streamlit UI — layout, session state, conversation history
├── orchestrator.py       # Coordinates the analysis → clarification → generation pipeline
├── metadata_analyzer.py  # Two-stage LLM pipeline: table selection then column/join mapping
├── clarifier.py          # Detects query ambiguity and generates follow-up questions
├── code_generator.py     # Generates the final Python + SQL script
├── error_analyzer.py     # LLM-based error analysis — provides ChatGPT-like explanations
├── error_conversation.py # Multi-turn error conversation — ChatGPT-like error debugging
├── llm_client.py         # Unified LLM client routing to Anthropic / Gemini / Groq
├── metadata_store.py     # Holds the three metadata DataFrames and formats LLM context
├── neon_connector.py     # Connects to Meta_Data DB and fetches the three metadata tables
├── neon_runner.py        # Executes the generated script against the data database
├── logger.py             # Centralised rotating log configuration
├── models.py             # Typed dataclasses used as DTOs across the pipeline
├── utils.py              # Shared helpers: JSON parsing, fence stripping
├── config.py             # Provider selection, model IDs, token limits, clarification cap
└── requirements.txt      # Python dependencies
```

---

## How It Works

### Databases

The app uses two separate PostgreSQL databases:

| Database | Role |
|----------|------|
| **Meta_Data** | Schema knowledge — three metadata tables describing the data model |
| **Actual_Data** | Business data — the tables the generated scripts query |

### Meta_Data tables

| Table | Purpose |
|-------|---------|
| `table_business_value` | High-level description of each data table — type, business value, outcomes, join keys, example questions |
| `relationship_metadata` | FK/join relationships between tables — exact join conditions, cardinality, business reason |
| `metadata_knowledge_base` | Column-level data dictionary — data type, business meaning, FK/PK flags, user-language synonyms, sample values, Fact/Dimension classification |

### Query pipeline

```
User question + optional additional instructions
        │
        ▼
[MetadataAnalyzer — Stage 1]   small prompt: table_business_value only
  → identifies relevant tables using table type, purpose, outcomes, and example questions
        │
        ▼
[MetadataAnalyzer — Stage 2]   focused prompt: metadata_knowledge_base + relationship_metadata
                                filtered to the selected tables only
  → returns exact columns, join conditions, and reasoning
        │
        ▼
[Clarifier]  checks for ambiguity (additional instructions treated as pre-answered context)
  → if unclear: surfaces follow-up questions to the user → loop back with answers
  → if clear:   proceeds
        │
        ▼
[CodeGenerator]  generates Python + SQL
  → uses psycopg2 cursor-based fetching (not pandas.read_sql_query)
  → DATABASE_URL placeholder is stripped and replaced at runtime by neon_runner
  → additional instructions + clarification answers injected into the prompt
        │
        ▼
Results shown: Python Code tab, Explanation tab, Metadata tab
  + "Run on Neon" — executes live against Actual_Data and previews the DataFrame
  + session automatically saved to conversation history
```

---

## Setup

### 1. Clone and install dependencies

```bash
git clone <repo-url>
cd project
python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Configure your LLM provider

Edit `config.py` and set `ACTIVE_PROVIDER`:

```python
ACTIVE_PROVIDER: Provider = Provider.GROQ  # or Provider.ANTHROPIC / Provider.GEMINI
```

Default model IDs (update in `config.py` as needed):

| Provider | Default model |
|----------|--------------|
| `GROQ` | `llama-3.3-70b-versatile` |
| `ANTHROPIC` | `claude-opus-4-5` |
| `GEMINI` | `gemini-2.5-flash` |

You can also adjust these defaults in `config.py`:

```python
MAX_CLARIFICATION_QUESTIONS: int = 3   # max follow-up questions the clarifier may ask
DEFAULT_MAX_TOKENS: int = 2000         # default token budget for LLM calls
```

### 3. Add secrets

A template is already provided at `.streamlit/example.secrets.toml`. Copy it and fill in your values:

```bash
cp .streamlit/example.secrets.toml .streamlit/secrets.toml
```

Then edit `.streamlit/secrets.toml` (gitignored — never commit this file):

```toml
# ── LLM API key (only the one matching ACTIVE_PROVIDER is required) ──────────
ANTHROPIC_API_KEY = "sk-ant-..."
GOOGLE_API_KEY    = "AIza..."
GROQ_API_KEY      = "gsk_..."

# ── Database connections ─────────────────────────────────────────────────────

# Schema knowledge database
NEON_META_CONNECTION_STRING = "postgresql://user:pass@host/Meta_Data?sslmode=require"

# Business data database — queried by generated scripts at runtime
NEON_DATA_CONNECTION_STRING = "postgresql://user:pass@host/Actual_Data?sslmode=require"
```

### 4. Run the app

```bash
streamlit run app.py
```

The schema is fetched from Meta_Data automatically on startup. No manual steps required.

---

## Usage

1. **Schema loads automatically** — on startup the app connects to Meta_Data, reads the three metadata tables, and shows the available tables in the sidebar.
2. **Ask a question** — type a plain-English question (e.g. *"Show headcount by department for Q1 2025"*), or click one of the **suggestion chips** below the input to populate a sample query.
3. **Provide instructions (optional)** — expand **Additional Instructions** to supply extra context such as *"Use CTEs"* or *"Assume fiscal year starts in April"*. These are forwarded to both the clarifier and the code generator.
4. **Answer clarifications** — if the query is ambiguous, the assistant requests up to `MAX_CLARIFICATION_QUESTIONS` targeted follow-up responses. Topics already addressed in the additional instructions are excluded automatically.
5. **Review the generated script** — the Python script appears in the **Python Code** tab alongside an **Explanation** tab and a **Metadata** tab showing tables and columns used.
6. **Edit the code (optional)** — click **✏️ Edit code** in the Python Code tab to edit the script inline. Click **✓ Save edits** to save your changes, or **↻ Reset to original** to revert.
7. **Execute on Neon** — click **Execute Query** to run the script against your Actual_Data database and preview results as a DataFrame. Results can be downloaded as CSV.
8. **Handle errors with AI assistance** — if execution fails, the system provides:
   - **🔴 Root Cause**: What went wrong
   - **📝 What happened**: Plain-English explanation
   - **💡 How to fix it**: Actionable suggestions
   - **🤖 Fix with AI**: Click to automatically generate corrected code (no manual editing needed!)
   - **▶️ Apply & Run**: Apply the AI-generated fix and immediately rerun the query
   - **💬 Chat with AI**: Interactive conversation box where you can:
     - Ask questions about the error (multi-line text area)
     - Receive follow-up questions from AI if clarification is needed
     - Continue the conversation naturally until the problem is solved
     - Get code suggestions and explanations in real-time
   - **Edit code** button to manually edit and make custom corrections
   - **Try again** button to retry with the same code
   - **Technical details** section for developers
9. **Conversation history** — browse all past sessions in the sidebar **History** section. Each session displays the original query, any clarification exchanges, the explanation, and the generated code, with a **Download script** button per entry. Use the checkboxes and **Delete selected** / **Delete all** buttons to manage history. History persists across page refreshes via `session_history.json`.
10. **Sidebar** — click **✕** to collapse the sidebar to a compact icon rail; click **☰** to expand it again. Use **New query** to reset the current conversation or **Clear history** to wipe all saved sessions.

---

## Meta_Data table schemas

### `table_business_value` — Table overview

| Column | Description |
|--------|-------------|
| `table_id` | Unique identifier for the table entry |
| `table_name` | Name of the data table |
| `table_type` | `Fact` or `Dimension` |
| `business_value` | Short label describing what the table represents |
| `possible_outcomes` | Analytical outcomes this table enables |
| `primary_key_column` | Primary key column of the table |
| `main_join_keys` | Columns commonly used to join this table to others |
| `example_user_questions` | A sample question this table answers — used by the LLM in stage-1 table selection |

### `relationship_metadata` — Table relationships

| Column | Description |
|--------|-------------|
| `relationship_id` | Unique identifier for the relationship |
| `source_table` | Table that holds the foreign key |
| `source_column` | Column on the source table used in the join |
| `target_table` | Table being referenced (usually holds the primary key) |
| `target_column` | Column on the target table used in the join |
| `relationship_type` | Cardinality (e.g. `many_to_one`, `one_to_many`) |
| `join_condition` | Exact SQL join expression (e.g. `a.dept_id = b.dept_id`) |
| `relationship_reason` | Why this relationship exists in business terms |

### `metadata_knowledge_base` — Column data dictionary

| Column | Description |
|--------|-------------|
| `metadata_id` | Unique identifier for the column entry |
| `table_name` | Table the column belongs to |
| `column_name` | Column name as it appears in the database |
| `data_type` | Data type (e.g. `integer`, `text`, `date`) |
| `sample_value` | Representative value from the column |
| `column_description` | Technical description |
| `business_meaning` | Plain-English meaning used in LLM prompts |
| `is_primary_key` | `Yes` / `No` |
| `is_foreign_key` | `Yes` / `No` |
| `related_table` | FK target table |
| `related_column` | FK target column |
| `possible_user_terms` | Comma-separated synonyms users might say (e.g. `"dept, department, cost center"`) |
| `fact_or_dimension` | Whether this column is a measurable fact or a descriptive dimension |

---

## Logging

All modules write structured logs to `logs/app.log` using Python's standard `logging` module.

- **Rotation**: log file rotates at 5 MB
- **Retention**: up to 10 backup files kept (`app.log.1` … `app.log.10`)
- **Format**: `YYYY-MM-DD HH:MM:SS | LEVEL | module | message`
- **Console**: log output also printed to the terminal during development

Log files are gitignored. To change the log level, edit `logger.py`.

---

## Dependencies

| Package | Purpose |
|---------|---------|
| `streamlit` | Web UI |
| `anthropic` | Claude API client |
| `google-genai` | Gemini API client |
| `groq` | Groq API client |
| `pandas` | DataFrame display and CSV export |
| `psycopg2-binary` | PostgreSQL driver (Meta_Data + Actual_Data connections) |
| `python-dotenv` | Local `.env` support |

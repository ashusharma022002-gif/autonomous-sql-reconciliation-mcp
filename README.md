# Autonomous SQL & Data Reconciliation Agent (MCP + LangGraph)

An agentic AI system built with **Model Context Protocol (MCP)**, **LangGraph**, **FastAPI**, and **QLoRA/PEFT** to automate natural-language Text-to-SQL generation, schema discovery, and cross-table data reconciliation with strict read-only SQL guardrails.

## Architecture

```text
+-------------------+       +------------------------+       +---------------------------+

|  Streamlit UI /   | ----> |  LangGraph StateGraph  | ----> |  Custom MCP Server        |
|  FastAPI Endpoint | <---- |  (ReAct + Self-Heal)   | <---- |  (Schema, SQL, Audit)     |
+-------------------+       +------------------------+       +---------------------------+
                                                                           |
                                                                           v
                                                             +---------------------------+

                                                             |  SQL Warehouse / SQLite   |
                                                             |  (Read-Only Guardrails)   |
                                                             +---------------------------+
```

## Key Features
* **Custom MCP Server (`mcp_server.py`):** Exposes standardized `list_tables_and_schemas`, `execute_validated_sql`, and `run_automated_reconciliation` tools over stdio transport.
* **LangGraph ReAct & Self-Correction Loop (`agent.py`):** Stateful agent workflow that inspects metadata, writes CTE reconciliation SQL, validates syntax, and self-corrects errors automatically.
* **Strict SQL Guardrails:** Blocks all mutating DDL/DML commands (`DROP`, `DELETE`, `UPDATE`, `INSERT`, `ALTER`, `TRUNCATE`) at the MCP execution layer.
* **FastAPI Microservice (`api.py`):** Production REST API with Pydantic request/response schemas and OpenAPI Swagger documentation.
* **QLoRA / PEFT Domain Adaptation (`finetune_sql_lora.py`):** 4-bit NF4 QLoRA training pipeline using Hugging Face `peft` and `trl` for domain-specific SQL generation.

## Quick Start

1. **Clone & Activate Virtual Environment**
   ```bash
   git clone https://github.com
   cd autonomous-sql-reconciliation-mcp
   python -m venv venv
   source venv/Scripts/activate  # Windows Git Bash
   pip install -r requirements.txt
   ```

2. **Configure Environment & Seed Sample Database**
   ```bash
   echo "GROQ_API_KEY=your_key_here" > .env
   python setup_db.py
   ```

3. **Launch Streamlit UI or FastAPI Server**
   ```bash
   streamlit run app.py
   # Or run FastAPI microservice:
   uvicorn api:app --reload
   ```
## Live Demo
![Streamlit Reconciliation UI - Overview](screenshot/Streamlit_app_1.png)
![Streamlit Reconciliation UI - Audit Summary](screenshot/Streamlit_app_2.png)
![Streamlit Reconciliation UI - Discrepancy Details](screenshot/Streamlit_app_3.png)

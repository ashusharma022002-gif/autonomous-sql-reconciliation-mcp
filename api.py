from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from agent import execute_reconciliation_agent

app = FastAPI(
    title="Autonomous SQL & Data Reconciliation Agent API",
    description="LangGraph + Model Context Protocol (MCP) service for automated SQL & Snowflake auditing.",
    version="1.0.0",
)

class QueryRequest(BaseModel):
    prompt: str = Field(..., example="Reconcile ORDERS_SOURCE and ORDERS_WAREHOUSE on ORDER_ID and ORDER_AMOUNT.")

class QueryResponse(BaseModel):
    answer: str
    tools_used: list[str]
    reasoning_steps: int

@app.get("/health")
async def health_check():
    return {"status": "healthy", "protocol": "MCP-v2", "orchestrator": "LangGraph"}

@app.post("/api/v1/reconcile", response_model=QueryResponse)
async def reconcile_data(request: QueryRequest):
    try:
        result = await execute_reconciliation_agent(request.prompt)
        return QueryResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

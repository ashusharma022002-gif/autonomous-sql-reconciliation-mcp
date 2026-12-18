import asyncio
import streamlit as st
from agent import execute_reconciliation_agent

st.set_page_config(page_title="MCP + LangGraph SQL Agent", page_icon="🔍", layout="wide")

st.title("Autonomous SQL & Data Reconciliation Agent")
st.markdown("**Architecture:** `Streamlit UI` → `LangGraph ReAct Agent` → `Model Context Protocol (MCP) Server` → `SQL Warehouse`")

with st.sidebar:
    st.header("System Controls")
    st.info("**Guardrails Active:** Read-only SQL enforcement (`SELECT` / `WITH` only). Destructive DDL/DML blocked at MCP layer.")
    sample = st.selectbox(
        "Quick Audit Templates:",
        [
            "Reconcile ORDERS_SOURCE and ORDERS_WAREHOUSE on ORDER_ID and ORDER_AMOUNT.",
            "Show total completed order revenue by REGION from ORDERS_SOURCE.",
            "Check if any COMPLETED orders in ORDERS_SOURCE are missing in ORDERS_WAREHOUSE.",
        ],
    )

query = st.text_area("Enter Natural Language SQL or Reconciliation Prompt:", value=sample, height=100)

if st.button("Execute Agent Workflow", type="primary"):
    with st.spinner("Running LangGraph reasoning & MCP tool calls..."):
        output = asyncio.run(execute_reconciliation_agent(query))
        col1, col2 = st.columns(2)
        col1.metric("Reasoning Steps", output["reasoning_steps"])
        col2.metric("MCP Tools Invoked", " → ".join(output["tools_used"]) or "None")
        st.divider()
        st.markdown(output["answer"])

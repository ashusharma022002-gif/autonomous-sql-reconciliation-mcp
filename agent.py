import os
import sys
import asyncio
from typing import Annotated, TypedDict
from dotenv import load_dotenv
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from langchain_groq import ChatGroq
from langchain_core.tools import StructuredTool
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

load_dotenv()

class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    steps: int

SYSTEM_PROMPT = """You are an Autonomous SQL & Data Reconciliation Agent connected to an enterprise warehouse via Model Context Protocol (MCP).
Follow this strict workflow:
1. Call `list_tables_and_schemas` ONCE to inspect table and column names.
2. Call `run_automated_reconciliation` (or `execute_validated_sql`) ONCE to fetch the query/reconciliation results.
3. Once you receive the JSON output, summarize the findings in Markdown. Do NOT call the same tool twice.
"""

async def execute_reconciliation_agent(user_query: str) -> dict:
    server_script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mcp_server.py")
    server_env = os.environ.copy()
    server_env["PYTHONUNBUFFERED"] = "1"

    server_params = StdioServerParameters(
        command=sys.executable,
        args=["-u", server_script],
        env=server_env,
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            discovered_tools = await session.list_tools()

            lc_tools = []
            for tool in discovered_tools.tools:
                async def _call_mcp(tool_name=tool.name, **kwargs):
                    res = await session.call_tool(tool_name, arguments=kwargs)
                    return "\n".join(
                        getattr(block, "text", str(block)) for block in res.content
                    )

                lc_tools.append(
                    StructuredTool.from_function(
                        coroutine=_call_mcp,
                        name=tool.name,
                        description=tool.description or "",
                        args_schema=tool.input_schema,
                    )
                )

            base_llm = ChatGroq(
                model="openai/gpt-oss-120b",
                temperature=0,
                api_key=os.getenv("GROQ_API_KEY"),
            )
            llm_with_tools = base_llm.bind_tools(lc_tools)

            def reasoning_node(state: AgentState):
                step = state.get("steps", 0) + 1
                # After tools have run (step >= 3), synthesize a clean final report without tool messages in context
                if step >= 3:
                    tool_outputs = [
                        f"[{m.name} output]:\n{m.content}"
                        for m in state["messages"]
                        if getattr(m, "type", "") == "tool"
                    ]
                    summary_prompt = (
                        f"User Request: {user_query}\n\n"
                        f"Database Audit Results:\n" + "\n\n".join(tool_outputs) + "\n\n"
                        "Write an executive-ready Markdown audit report summarizing these exact database findings. "
                        "Include a clear Markdown table of all rows/discrepancies and brief root-cause recommendations."
                    )
                    response = base_llm.invoke([HumanMessage(content=summary_prompt)])
                else:
                    response = llm_with_tools.invoke(state["messages"])
                return {"messages": [response], "steps": step}

            def should_continue(state: AgentState):
                last_msg = state["messages"][-1]
                if getattr(last_msg, "tool_calls", None):
                    return "tools"
                return END

            workflow = StateGraph(AgentState)
            workflow.add_node("agent", reasoning_node)
            workflow.add_node("tools", ToolNode(lc_tools))

            workflow.add_edge(START, "agent")
            workflow.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
            workflow.add_edge("tools", "agent")

            app = workflow.compile()

            final_state = await app.ainvoke(
                {
                    "messages": [
                        SystemMessage(content=SYSTEM_PROMPT),
                        HumanMessage(content=user_query),
                    ],
                    "steps": 0,
                }
            )

            tool_trace = [
                m.name for m in final_state["messages"] if getattr(m, "type", "") == "tool"
            ]

            return {
                "answer": final_state["messages"][-1].content,
                "tools_used": tool_trace,
                "reasoning_steps": final_state["steps"],
            }

if __name__ == "__main__":
    res = asyncio.run(
        execute_reconciliation_agent(
            "Reconcile ORDERS_SOURCE and ORDERS_WAREHOUSE on ORDER_ID and ORDER_AMOUNT."
        )
    )
    print("\nTools Used:", res["tools_used"])
    print("\nFinal Audit Report:\n", res["answer"])

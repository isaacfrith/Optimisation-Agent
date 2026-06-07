"""LangGraph StateGraph wiring using create_react_agent."""

import os
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver

from graph.state import OptimizationState
from tools.optimization_tools import analyze_data, run_optimization
from utils.observability import get_logger

logger = get_logger(__name__)

def build_optimization_graph():
    llm = ChatGoogleGenerativeAI(
        model=os.getenv("GEMINI_MODEL", "gemini-2.5-pro"),
        temperature=0
    )
    tools = [analyze_data, run_optimization]
    
    system_prompt = (
        "You are an expert Operations Research Optimization Agent. "
        "Your goal is to help the user solve optimization problems (scheduling, routing, assignment) using OR-Tools. "
        "Interact with the user to understand their problem. Ask for variables, constraints, and their objective. "
        "If they upload data, use analyze_data to inspect it. "
        "Once you have enough information, use run_optimization to formulate and solve the problem. "
        "After solving, present the results clearly to the user, and show them the formulation."
    )
    
    # We use create_react_agent with the custom OptimizationState
    # and a MemorySaver to keep track of chat history.
    memory = MemorySaver()
    app = create_react_agent(
        llm, 
        tools=tools, 
        prompt=system_prompt,
        state_schema=OptimizationState,
        checkpointer=memory
    )
    return app

# Singleton-like instance for Streamlit to use
optimization_app = build_optimization_graph()

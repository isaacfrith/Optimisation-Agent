"""Streamlit UI — Conversational Optimization Agent."""

import json
import uuid
import pandas as pd
import streamlit as st
from dotenv import load_dotenv
import sys
from pathlib import Path
from dotenv import load_dotenv

# Add 'src' to the Python path so it works in Hugging Face Spaces
sys.path.append(str(Path(__file__).resolve().parents[1]))

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from graph.builder import optimization_app
def _init_session() -> None:
    if "thread_id" not in st.session_state:
        st.session_state.thread_id = str(uuid.uuid4())
    if "raw_data" not in st.session_state:
        st.session_state.raw_data = []
    if "messages" not in st.session_state:
        st.session_state.messages = []

def extract_text(content) -> str:
    if isinstance(content, str):
        return content
    elif isinstance(content, list):
        texts = []
        for block in content:
            if isinstance(block, dict) and block.get("type") == "text":
                texts.append(block.get("text", ""))
            elif isinstance(block, str):
                texts.append(block)
        return "\n".join(texts)
    return str(content)

def main():
    st.set_page_config(
        page_title="Optimization Studio Chat",
        page_icon="🎯",
        layout="wide",
    )
    _init_session()

    st.title("Optimization Studio - Chat Agent")
    
    with st.sidebar:
        st.header("Data Upload")
        st.markdown("Upload data (CSV) if your problem requires it.")
        uploaded_file = st.file_uploader("Upload CSV", type=["csv"])
        if uploaded_file is not None:
            try:
                df = pd.read_csv(uploaded_file)
                st.session_state.raw_data = df.to_dict(orient="records")
                st.success(f"Loaded {len(st.session_state.raw_data)} rows.")
            except Exception as e:
                st.error(f"Error reading file: {e}")
        
        if st.button("Clear Chat"):
            st.session_state.thread_id = str(uuid.uuid4())
            st.session_state.messages = []
            st.rerun()

    config = {"configurable": {"thread_id": st.session_state.thread_id}}

    # Display chat history
    for msg in st.session_state.messages:
        if isinstance(msg, HumanMessage):
            with st.chat_message("user"):
                st.write(extract_text(msg.content))
        elif isinstance(msg, AIMessage):
            with st.chat_message("assistant"):
                text_to_show = extract_text(msg.content)
                if text_to_show.strip():
                    st.write(text_to_show)
                if msg.tool_calls:
                    for tc in msg.tool_calls:
                        with st.expander(f"Tool Call: {tc['name']}"):
                            st.json(tc["args"])
        elif isinstance(msg, ToolMessage):
            with st.chat_message("tool"):
                try:
                    data = json.loads(msg.content)
                    if "generated_code" in data:
                        st.success("Optimization Run Complete")
                        if "objective" in data and data["objective"] is not None:
                            st.metric("Objective", data["objective"])
                        with st.expander("Generated Python Code", expanded=False):
                            st.code(data["generated_code"], language="python")
                        with st.expander("Solver Log", expanded=False):
                            st.code(data["stdout"], language="text")
                    else:
                        st.json(data)
                except:
                    with st.expander("Tool Result"):
                        st.write(msg.content)

    if prompt := st.chat_input("Describe your optimization problem..."):
        # Display user input immediately
        st.session_state.messages.append(HumanMessage(content=prompt))
        with st.chat_message("user"):
            st.write(prompt)

        # Build state input for langgraph
        input_state = {
            "messages": [HumanMessage(content=prompt)],
            "raw_data": st.session_state.raw_data
        }

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                response = optimization_app.invoke(input_state, config)
                
                # We need to sync our session_state.messages with the final graph state
                # because the graph handles the appending of AI and Tool messages.
                # However, for Streamlit rendering, we just want to grab the new messages.
                new_messages = response["messages"][len(st.session_state.messages):]
                
                for msg in new_messages:
                    st.session_state.messages.append(msg)
                    if isinstance(msg, AIMessage):
                        text_to_show = extract_text(msg.content)
                        if text_to_show.strip():
                            st.write(text_to_show)
                        if msg.tool_calls:
                            for tc in msg.tool_calls:
                                with st.expander(f"Tool Call: {tc['name']}"):
                                    st.json(tc["args"])
                    elif isinstance(msg, ToolMessage):
                        try:
                            data = json.loads(msg.content)
                            if "generated_code" in data:
                                st.success("Optimization Run Complete")
                                if "objective" in data and data["objective"] is not None:
                                    st.metric("Objective", data["objective"])
                                with st.expander("Generated Python Code", expanded=False):
                                    st.code(data["generated_code"], language="python")
                                with st.expander("Solver Log", expanded=False):
                                    st.code(data["stdout"], language="text")
                            else:
                                st.json(data)
                        except:
                            with st.expander("Tool Result"):
                                st.write(msg.content)

if __name__ == "__main__":
    main()

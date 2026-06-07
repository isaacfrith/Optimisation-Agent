from dotenv import load_dotenv
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent / "src"))
load_dotenv(".env")

from src.graph.builder import optimization_app
from langchain_core.messages import HumanMessage

config = {"configurable": {"thread_id": "test_123"}}
print("Invoking turn 1...")
res = optimization_app.invoke({"messages": [HumanMessage(content="Hello!")], "raw_data": []}, config)
print(len(res["messages"]))

print("Invoking turn 2...")
res2 = optimization_app.invoke({"messages": [HumanMessage(content="How does it work?")], "raw_data": []}, config)
print(len(res2["messages"]))

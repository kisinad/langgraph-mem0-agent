"""
Basic Memory-Enabled Agent with LangGraph + Mem0
==============================================

This is the main implementation from the article showing how to build
a basic AI agent with persistent memory capabilities.

Features:
- State management with LangGraph
- Persistent memory with Mem0
- User isolation and memory retrieval
- Error handling and fallbacks

Usage:
    python basic_agent.py
"""

from typing import TypedDict, Annotated, Sequence
from langgraph.graph import StateGraph, END
from langchain_openai import ChatOpenAI  # or langchain_google_genai
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
import operator
from mem0 import MemoryClient
import os
from dotenv import load_dotenv

load_dotenv()

# Define the conversation state
class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], operator.add]
    user_id: str
    relevant_memories: list

# Initialize LLM
llm = ChatOpenAI(
    model="gpt-4o-mini",  # Updated to current model
    temperature=0.7
)

# Initialize Mem0 client
memory = MemoryClient(api_key=os.getenv("MEM0_API_KEY"))

def retrieve_memories(user_id: str, query: str, limit: int = 5) -> list:
    """Retrieve relevant memories from Mem0"""
    try:
        memories = memory.search(
            query=query,
            user_id=user_id,
            limit=limit
        )
        # Handle different response formats from Mem0
        if isinstance(memories, list):
            return [m.get("memory", m.get("text", "")) for m in memories]
        elif isinstance(memories, dict) and "results" in memories:
            return [m.get("memory", m.get("text", "")) for m in memories.get("results", [])]
        else:
            return []
    except Exception as e:
        print(f"Memory retrieval error: {e}")
        return []

def store_memory(user_id: str, messages: list):
    """Store conversation in Mem0"""
    try:
        # Extract the latest user-assistant exchange
        if len(messages) >= 2:
            conversation = f"User: {messages[-2].content}\nAssistant: {messages[-1].content}"
            memory.add(
                messages=[{"role": "user", "content": conversation}],
                user_id=user_id
            )
    except Exception as e:
        print(f"Memory storage error: {e}")

def chatbot_node(state: AgentState) -> AgentState:
    """Main chatbot logic with memory integration"""
    
    # Get the latest user message
    user_message = state["messages"][-1].content if state["messages"] else ""
    user_id = state["user_id"]
    
    print(f"\n============================================================")
    print(f"User ({user_id}): {user_message}")
    print(f"============================================================")
    
    # Retrieve relevant memories
    print(f"🔍 Retrieving memories for: '{user_message}'")
    relevant_memories = retrieve_memories(user_id, user_message)
    print(f"💭 Found {len(relevant_memories)} relevant memories")
    if relevant_memories:
        for i, mem in enumerate(relevant_memories, 1):
            print(f"   {i}. {mem[:60]}{'...' if len(mem) > 60 else ''}")
    
    # Build context-aware system prompt
    system_context = "You are a helpful AI assistant with memory of past conversations."
    if relevant_memories:
        memory_context = "\n".join([f"- {mem}" for mem in relevant_memories])
        system_context += f"\n\nRelevant memories:\n{memory_context}"
    
    # Generate response with memory context
    messages_with_context = [
        {"role": "system", "content": system_context}
    ] + [
        {"role": "user" if isinstance(m, HumanMessage) else "assistant", 
         "content": m.content}
        for m in state["messages"]
    ]
    
    print(f"🤖 Generating response with {len(relevant_memories)} memories as context")
    
    try:
        response = llm.invoke(messages_with_context)
        
        # Store the conversation in memory
        updated_messages = state["messages"] + [response]
        store_memory(user_id, updated_messages)
        print(f"💾 Stored memory for user {user_id}")
        
    except Exception as e:
        print(f"⚠️  LLM Error: {e}")
        # Fallback response when LLM fails
        fallback_msg = "I'm experiencing some technical difficulties, but I'm here to help! "
        if relevant_memories:
            fallback_msg += f"I remember our previous conversations about: {', '.join(relevant_memories[:2])}"
        response = AIMessage(content=fallback_msg)
    
    return {
        "messages": [response],
        "relevant_memories": relevant_memories
    }

# Create the graph
workflow = StateGraph(AgentState)

# Add the chatbot node
workflow.add_node("chatbot", chatbot_node)

# Set entry point
workflow.set_entry_point("chatbot")

# Add edge to end after chatbot responds
workflow.add_edge("chatbot", END)

# Compile the graph
app = workflow.compile()

def chat(user_id: str, message: str):
    """Send a message and get a response"""
    
    # Prepare initial state
    initial_state = {
        "messages": [HumanMessage(content=message)],
        "user_id": user_id,
        "relevant_memories": []
    }
    
    # Run the graph
    result = app.invoke(initial_state)
    
    # Extract response
    assistant_message = result["messages"][-1].content
    memories_used = result.get("relevant_memories", [])
    
    return {
        "response": assistant_message,
        "memories_used": memories_used
    }

# Example usage
if __name__ == "__main__":
    user_id = "user_123"
    
    print("=== Memory-Enabled AI Agent Demo ===\n")
    
    # First conversation
    print("User: Hi, I'm building a Python web app")
    response1 = chat(user_id, "Hi, I'm building a Python web app")
    print(f"Assistant: {response1['response']}\n")
    
    # Follow-up in same session
    print("User: What framework should I use?")
    response2 = chat(user_id, "What framework should I use?")
    print(f"Assistant: {response2['response']}")
    print(f"Memories used: {response2['memories_used']}\n")
    
    # Later conversation (agent remembers context)
    print("User: Can you remind me what I'm working on?")
    response3 = chat(user_id, "Can you remind me what I'm working on?")
    print(f"Assistant: {response3['response']}")
    print(f"Memories used: {response3['memories_used']}")
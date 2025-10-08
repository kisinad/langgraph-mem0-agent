"""
Demo Version: Memory-Enabled Agent with Mock Responses
=====================================================

This demo version shows how the memory system works without requiring
real API keys. It uses mock LLM responses to demonstrate the memory
functionality.
"""

from typing import TypedDict, Annotated, Sequence
from langgraph.graph import StateGraph, END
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

# Mock LLM class for demo purposes
class MockLLM:
    def invoke(self, messages):
        # Extract user message
        user_message = ""
        memories = []
        
        for msg in messages:
            if isinstance(msg, dict):
                if msg.get("role") == "user":
                    user_message = msg.get("content", "")
                elif msg.get("role") == "system":
                    content = msg.get("content", "")
                    if "Relevant memories:" in content:
                        # Extract memories from system message
                        lines = content.split("\n")
                        in_memories = False
                        for line in lines:
                            if "Relevant memories:" in line:
                                in_memories = True
                                continue
                            if in_memories and line.startswith("- "):
                                memories.append(line[2:])
        
        # Generate contextual responses based on user message and memories
        if "python web app" in user_message.lower():
            if not memories:
                response = "Great! Building a Python web app is exciting. What kind of web application are you planning to create? Are you considering any specific frameworks like Flask, Django, or FastAPI?"
            else:
                response = f"I remember you're working on a Python web app! Based on our previous discussion, I can help you with framework selection and implementation details."
        
        elif "framework" in user_message.lower():
            if any("python web app" in mem.lower() for mem in memories):
                response = "Since you mentioned you're building a Python web app, I'd recommend FastAPI for modern API development or Django for full-featured web applications. FastAPI is great for APIs with automatic documentation, while Django provides a complete web framework with admin interface, ORM, and more."
            else:
                response = "I can help you choose a framework! What type of application are you building?"
        
        elif "remind" in user_message.lower() or "working on" in user_message.lower():
            if memories:
                memory_summary = ". ".join(memories[:3])
                response = f"Based on our previous conversations, you're working on: {memory_summary}. How can I help you continue with this project?"
            else:
                response = "I don't have any previous context about what you're working on. Could you tell me about your current project?"
        
        else:
            if memories:
                response = f"I remember our previous discussions. How can I help you today with your ongoing work?"
            else:
                response = "Hello! How can I assist you today?"
        
        # Return mock AIMessage
        return AIMessage(content=response)

# Initialize Mock LLM and real Mem0 client
llm = MockLLM()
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
            print(f"💾 Stored memory for user {user_id}")
    except Exception as e:
        print(f"Memory storage error: {e}")

def chatbot_node(state: AgentState) -> AgentState:
    """Main chatbot logic with memory integration"""
    
    # Get the latest user message
    user_message = state["messages"][-1].content if state["messages"] else ""
    user_id = state["user_id"]
    
    print(f"🔍 Retrieving memories for: '{user_message}'")
    
    # Retrieve relevant memories
    relevant_memories = retrieve_memories(user_id, user_message)
    
    print(f"💭 Found {len(relevant_memories)} relevant memories")
    if relevant_memories:
        for i, mem in enumerate(relevant_memories[:3], 1):
            print(f"   {i}. {mem[:100]}...")
    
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
    response = llm.invoke(messages_with_context)
    
    # Store the conversation in memory
    updated_messages = state["messages"] + [response]
    store_memory(user_id, updated_messages)
    
    return {
        "messages": [response],
        "relevant_memories": relevant_memories
    }

# Create the graph
workflow = StateGraph(AgentState)
workflow.add_node("chatbot", chatbot_node)
workflow.set_entry_point("chatbot")
workflow.add_edge("chatbot", END)
app = workflow.compile()

def chat(user_id: str, message: str):
    """Send a message and get a response"""
    
    print(f"\n{'='*60}")
    print(f"User ({user_id}): {message}")
    print(f"{'='*60}")
    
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
    
    print(f"Assistant: {assistant_message}")
    print(f"📊 Memories used: {len(memories_used)}")
    
    return {
        "response": assistant_message,
        "memories_used": memories_used
    }

# Example usage
if __name__ == "__main__":
    print("🚀 Memory-Enabled AI Agent Demo (Mock Version)")
    print("=" * 60)
    print("This demo uses mock LLM responses to show memory functionality")
    print("Real memory storage/retrieval happens via Mem0")
    print("=" * 60)
    
    user_id = "demo_user_123"
    
    # First conversation
    response1 = chat(user_id, "Hi, I'm building a Python web app")
    
    # Follow-up in same session
    response2 = chat(user_id, "What framework should I use?")
    
    # Later conversation (agent remembers context)
    response3 = chat(user_id, "Can you remind me what I'm working on?")
    
    print(f"\n{'='*60}")
    print("🎉 Demo Complete!")
    print("="*60)
    print("Key Points Demonstrated:")
    print("1. ✅ Memory storage after each conversation")
    print("2. ✅ Memory retrieval based on semantic similarity")
    print("3. ✅ Context-aware responses using retrieved memories")
    print("4. ✅ LangGraph workflow orchestration")
    print("5. ✅ User isolation (each user_id has separate memories)")
    print("\nTo use with real LLM:")
    print("- Add valid OPENAI_API_KEY to .env file")
    print("- Run basic_agent.py instead of this demo")
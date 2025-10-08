"""
Demo Streaming Agent - Shows streaming responses with memory
===========================================================

This demonstrates streaming responses while maintaining memory context.
Uses mock streaming to simulate real-time response generation.
"""

import asyncio
from typing import AsyncGenerator, Dict, Any
from mem0 import MemoryClient
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()

class MockStreamingLLM:
    """Mock LLM that simulates streaming responses"""
    
    async def astream(self, messages):
        # Extract user message and context
        user_message = ""
        has_memories = False
        
        for msg in messages:
            if isinstance(msg, dict):
                if msg.get("role") == "user":
                    user_message = msg.get("content", "")
                elif msg.get("role") == "system" and "memories" in msg.get("content", "").lower():
                    has_memories = True
        
        # Generate appropriate response
        if "machine learning" in user_message.lower():
            if has_memories:
                response = "Based on our previous discussion about your Python machine learning project, I'd recommend focusing on scikit-learn for traditional ML algorithms and TensorFlow or PyTorch for deep learning. Since you're already familiar with Python, these libraries will integrate well with your existing workflow."
            else:
                response = "Machine learning with Python is a great choice! For beginners, I'd recommend starting with scikit-learn for traditional algorithms, pandas for data manipulation, and matplotlib for visualization. What specific type of ML problem are you trying to solve?"
        
        elif "libraries" in user_message.lower():
            if has_memories:
                response = "Given your machine learning project in Python, here are the essential libraries: NumPy for numerical computing, pandas for data handling, scikit-learn for ML algorithms, matplotlib/seaborn for visualization, and if you're doing deep learning, consider TensorFlow or PyTorch. Jupyter notebooks are also great for experimentation."
            else:
                response = "I can recommend libraries! What type of project are you working on? Different projects need different library stacks."
        
        else:
            response = "I'm here to help! What would you like to know?"
        
        # Simulate streaming by yielding chunks
        words = response.split()
        for i, word in enumerate(words):
            chunk = MockChunk(word + " ")
            await asyncio.sleep(0.1)  # Simulate network delay
            yield chunk
        
        # Final chunk to end stream
        yield MockChunk("")

class MockChunk:
    def __init__(self, content):
        self.content = content

class StreamingMemoryAgent:
    """Agent that streams responses while managing memory"""
    
    def __init__(self):
        self.memory = MemoryClient(api_key=os.getenv("MEM0_API_KEY"))
        self.llm = MockStreamingLLM()
    
    async def retrieve_memories_async(self, user_id: str, query: str, limit: int = 5) -> list:
        """Async memory retrieval"""
        try:
            memories = self.memory.search(
                query=query,
                user_id=user_id,
                limit=limit
            )
            # Handle different response formats
            if isinstance(memories, list):
                return [m.get("memory", m.get("text", "")) for m in memories]
            elif isinstance(memories, dict) and "results" in memories:
                return [m.get("memory", m.get("text", "")) for m in memories.get("results", [])]
            else:
                return []
        except Exception as e:
            print(f"Memory retrieval error: {e}")
            return []
    
    async def store_memory_async(self, user_id: str, user_message: str, assistant_response: str):
        """Async memory storage"""
        try:
            conversation = f"User: {user_message}\nAssistant: {assistant_response}"
            self.memory.add(
                messages=[{"role": "user", "content": conversation}],
                user_id=user_id
            )
            print(f"\n💾 Stored conversation for user {user_id}")
        except Exception as e:
            print(f"Memory storage error: {e}")
    
    async def chat_stream(self, user_id: str, message: str) -> AsyncGenerator[Dict[str, Any], None]:
        """Stream chat responses with memory context"""
        
        print(f"\n🔍 Retrieving memories for: '{message}'")
        
        # Retrieve memories
        memories = await self.retrieve_memories_async(user_id, message)
        
        print(f"💭 Found {len(memories)} relevant memories")
        if memories:
            for i, mem in enumerate(memories[:2], 1):
                print(f"   {i}. {mem[:60]}...")
        
        # Build context
        system_context = "You are a helpful AI assistant with memory of past conversations."
        if memories:
            memory_context = "\n".join([f"- {mem}" for mem in memories])
            system_context += f"\n\nRelevant memories:\n{memory_context}"
        
        # Prepare messages
        messages = [
            {"role": "system", "content": system_context},
            {"role": "user", "content": message}
        ]
        
        print(f"🤖 Streaming response with {len(memories)} memories as context...")
        print("Assistant: ", end="", flush=True)
        
        # Stream response
        full_response = ""
        async for chunk in self.llm.astream(messages):
            if chunk.content:
                full_response += chunk.content
                print(chunk.content, end="", flush=True)
                yield {
                    "type": "content",
                    "content": chunk.content,
                    "memories_used": len(memories)
                }
        
        print()  # New line after streaming
        
        # Store conversation after streaming completes
        await self.store_memory_async(user_id, message, full_response)
        
        # Send completion signal
        yield {
            "type": "complete",
            "full_response": full_response,
            "memories_used": len(memories),
            "timestamp": datetime.utcnow().isoformat()
        }

async def demo_streaming_agent():
    """Demonstrate streaming memory agent"""
    
    print("📡 Streaming Memory Agent Demo")
    print("=" * 60)
    print("This shows real-time streaming with memory context")
    print("=" * 60)
    
    agent = StreamingMemoryAgent()
    user_id = "streaming_demo_user"
    
    # First message
    print(f"\n{'='*60}")
    print("User: I'm working on a machine learning project with Python")
    print(f"{'='*60}")
    
    memories_used_1 = 0
    async for chunk in agent.chat_stream(user_id, "I'm working on a machine learning project with Python"):
        if chunk["type"] == "complete":
            memories_used_1 = chunk["memories_used"]
            print(f"📊 Memories used: {memories_used_1}")
    
    # Wait a moment
    await asyncio.sleep(1)
    
    # Second message (should reference previous context)
    print(f"\n{'='*60}")
    print("User: What libraries should I use?")
    print(f"{'='*60}")
    
    memories_used_2 = 0
    async for chunk in agent.chat_stream(user_id, "What libraries should I use?"):
        if chunk["type"] == "complete":
            memories_used_2 = chunk["memories_used"]
            print(f"📊 Memories used: {memories_used_2}")
    
    print(f"\n{'='*60}")
    print("🎉 Streaming Demo Complete!")
    print("="*60)
    print("Streaming Benefits Demonstrated:")
    print("1. ✅ Real-time response generation")
    print("2. ✅ Memory context maintained during streaming")
    print("3. ✅ Progressive response building")
    print("4. ✅ Non-blocking user experience")
    print("5. ✅ Memory storage after stream completion")
    print(f"\nMemory progression: {memories_used_1} → {memories_used_2} memories used")

if __name__ == "__main__":
    # Run the demo
    asyncio.run(demo_streaming_agent())
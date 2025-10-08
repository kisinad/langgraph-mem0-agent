"""
Advanced Features for Memory-Enabled Agents
==========================================

This module contains advanced features and production considerations
including multi-level memory, streaming, error handling, and monitoring.
"""

from mem0 import Memory, MemoryClient
from qdrant_client import QdrantClient
from typing import TypedDict, Annotated, Sequence
from langchain_core.messages import BaseMessage
from datetime import datetime
import json
import asyncio
import logging
import operator

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AdvancedAgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], operator.add]
    user_id: str
    session_id: str
    relevant_memories: list
    importance_score: float

# Custom exception for memory service errors
class MemoryServiceError(Exception):
    pass

def setup_qdrant_memory():
    """Configure Mem0 with Qdrant for production deployments"""
    
    # Initialize Qdrant client
    qdrant_client = QdrantClient(
        url="https://your-qdrant-instance.com",
        api_key="your-qdrant-api-key"
    )
    
    # Configure Mem0 with Qdrant
    config = {
        "vector_store": {
            "provider": "qdrant",
            "config": {
                "collection_name": "agent_memories",
                "client": qdrant_client,
                "embedding_model_dims": 1536  # Match your embedding model
            }
        }
    }
    
    return Memory.from_config(config)

def multi_level_memory_examples():
    """Examples of multi-level memory usage"""
    
    memory = MemoryClient()
    
    # User-level memory (personal preferences)
    memory.add(
        messages=[{"role": "user", "content": "I prefer dark mode"}],
        user_id="user_123"
    )
    
    # Session-level memory (temporary context)
    memory.add(
        messages=[{"role": "user", "content": "Currently debugging auth issue"}],
        user_id="user_123",
        session_id="session_456"
    )
    
    # Agent-level memory (system-wide learnings)
    memory.add(
        messages=[{"role": "system", "content": "Users often confuse JWT with OAuth"}],
        agent_id="support_agent"
    )

def cleanup_old_memories(memory: MemoryClient, user_id: str, days_old: int = 90):
    """Remove memories older than specified days"""
    memories = memory.get_all(user_id=user_id)
    
    # Filter and delete old memories
    for mem in memories:
        if is_older_than(mem, days_old):
            memory.delete(mem["id"])

def is_older_than(memory_item: dict, days: int) -> bool:
    """Check if memory is older than specified days"""
    # Implementation would check memory timestamp
    # This is a placeholder function
    return False

def add_important_memory(memory: MemoryClient, user_id: str, content: str, importance: float):
    """Add memory with importance metadata"""
    memory.add(
        messages=[{"role": "user", "content": content}],
        user_id=user_id,
        metadata={"importance": importance, "type": "preference"}
    )

def smart_search(memory: MemoryClient, user_id: str, query: str):
    """Combine semantic and metadata filtering"""
    return memory.search(
        query=query,
        user_id=user_id,
        filters={"importance": {"$gte": 0.7}}  # High importance only
    )

async def chatbot_node_streaming(state: AdvancedAgentState, llm, memory):
    """Streaming version for better UX"""
    
    user_message = state["messages"][-1].content if state["messages"] else ""
    user_id = state["user_id"]
    
    # Retrieve memories (same as before)
    try:
        memories = memory.search(
            query=user_message,
            user_id=user_id,
            limit=5
        )
        relevant_memories = [m.get("memory", "") for m in memories.get("results", [])]
    except Exception:
        relevant_memories = []
    
    # Build context
    system_context = "You are a helpful AI assistant with memory of past conversations."
    if relevant_memories:
        memory_context = "\n".join([f"- {mem}" for mem in relevant_memories])
        system_context += f"\n\nRelevant memories:\n{memory_context}"
    
    messages_with_context = [
        {"role": "system", "content": system_context}
    ] + [
        {"role": "user" if m.type == "human" else "assistant", "content": m.content}
        for m in state["messages"]
    ]
    
    # Stream the response
    full_response = ""
    async for chunk in llm.astream(messages_with_context):
        if chunk.content:
            full_response += chunk.content
            yield chunk.content
    
    # Store after streaming completes
    try:
        conversation = f"User: {user_message}\nAssistant: {full_response}"
        memory.add(
            messages=[{"role": "user", "content": conversation}],
            user_id=user_id
        )
    except Exception as e:
        logger.error(f"Memory storage error: {e}")

def robust_chat(memory: MemoryClient, llm, user_id: str, message: str, max_retries: int = 3):
    """Production-ready chat with fallbacks"""
    
    for attempt in range(max_retries):
        try:
            # Try with memory
            memories = memory.search(query=message, user_id=user_id, limit=5)
            relevant_memories = [m.get("memory", "") for m in memories.get("results", [])]
            
            # Generate response with context
            system_context = "You are a helpful AI assistant with memory of past conversations."
            if relevant_memories:
                memory_context = "\n".join([f"- {mem}" for mem in relevant_memories])
                system_context += f"\n\nRelevant memories:\n{memory_context}"
            
            response = llm.invoke([
                {"role": "system", "content": system_context},
                {"role": "user", "content": message}
            ])
            
            # Store conversation
            conversation = f"User: {message}\nAssistant: {response.content}"
            memory.add(
                messages=[{"role": "user", "content": conversation}],
                user_id=user_id
            )
            
            return response.content
            
        except MemoryServiceError:
            # Fallback: Continue without memory
            logger.warning(f"Memory service unavailable (attempt {attempt+1})")
            if attempt == max_retries - 1:
                # Generate without memory context
                response = llm.invoke([{"role": "user", "content": message}])
                return response.content
                
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            if attempt == max_retries - 1:
                raise

def log_memory_metrics(user_id: str, query: str, memories_found: int, latency: float):
    """Track memory system performance"""
    
    metrics = {
        "timestamp": datetime.utcnow().isoformat(),
        "user_id": user_id,
        "query": query,
        "memories_retrieved": memories_found,
        "latency_ms": latency * 1000,
        "cache_hit": memories_found > 0
    }
    
    # Send to your monitoring system
    logger.info(json.dumps(metrics))

# Example of monitoring usage
async def monitored_memory_retrieval(memory: MemoryClient, user_id: str, query: str):
    """Memory retrieval with performance monitoring"""
    
    start_time = datetime.utcnow()
    
    try:
        result = memory.search(query=query, user_id=user_id, limit=5)
        memories = result.get("results", [])
        
        end_time = datetime.utcnow()
        latency = (end_time - start_time).total_seconds()
        
        # Log metrics
        log_memory_metrics(user_id, query, len(memories), latency)
        
        return memories
        
    except Exception as e:
        end_time = datetime.utcnow()
        latency = (end_time - start_time).total_seconds()
        
        # Log error metrics
        log_memory_metrics(user_id, query, 0, latency)
        logger.error(f"Memory retrieval failed: {e}")
        
        return []

if __name__ == "__main__":
    print("Advanced Features Module - Import this in your main application")
    print("Features included:")
    print("- Multi-level memory management")
    print("- Streaming support")
    print("- Error handling and fallbacks")
    print("- Performance monitoring")
    print("- Qdrant integration")
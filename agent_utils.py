"""
Configuration and utility functions for memory-enabled agents
============================================================

This module provides common configuration, utility functions, and 
error handling for all agent implementations.
"""

import os
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class AgentConfig:
    """Configuration class for memory-enabled agents"""
    
    def __init__(self):
        self.openai_api_key = os.getenv("OPENAI_API_KEY")
        self.google_api_key = os.getenv("GOOGLE_API_KEY")
        self.mem0_api_key = os.getenv("MEM0_API_KEY")
        self.qdrant_url = os.getenv("QDRANT_URL")
        self.qdrant_api_key = os.getenv("QDRANT_API_KEY")
        
        # Default model configurations
        self.default_model = "gpt-4-turbo-preview"
        self.default_temperature = 0.7
        self.memory_limit = 10
        self.max_memory_age_days = 90
    
    def validate(self) -> bool:
        """Validate required configuration"""
        if not self.mem0_api_key:
            logger.error("MEM0_API_KEY is required")
            return False
        
        if not (self.openai_api_key or self.google_api_key):
            logger.error("Either OPENAI_API_KEY or GOOGLE_API_KEY is required")
            return False
        
        return True
    
    def get_llm_config(self) -> Dict[str, Any]:
        """Get LLM configuration based on available keys"""
        if self.openai_api_key:
            return {
                "provider": "openai",
                "model": self.default_model,
                "temperature": self.default_temperature
            }
        elif self.google_api_key:
            return {
                "provider": "google",
                "model": "gemini-pro",
                "temperature": self.default_temperature
            }
        else:
            raise ValueError("No LLM API key available")

class MemoryUtils:
    """Utility functions for memory management"""
    
    @staticmethod
    def format_memories(memories: List[Dict]) -> str:
        """Format memories for context injection"""
        if not memories:
            return "No previous context available."
        
        formatted = []
        for mem in memories:
            memory_text = mem.get("memory", "")
            if memory_text:
                formatted.append(f"- {memory_text}")
        
        return "\n".join(formatted)
    
    @staticmethod
    def clean_old_memories(memory_client, user_id: str, days_old: int = 90) -> int:
        """Clean up old memories (placeholder implementation)"""
        # This would need actual implementation based on Mem0 API capabilities
        logger.info(f"Cleaning memories older than {days_old} days for user {user_id}")
        return 0  # Return count of cleaned memories
    
    @staticmethod
    def calculate_importance_score(content: str, context: str = "") -> float:
        """Calculate importance score for memory (simple heuristic)"""
        # Simple scoring based on content length and keywords
        importance_keywords = [
            "important", "remember", "always", "never", "prefer", "hate", "love",
            "goal", "objective", "plan", "strategy", "decision", "choice"
        ]
        
        score = 0.5  # Base score
        
        # Length factor
        if len(content) > 100:
            score += 0.1
        
        # Keyword factor
        content_lower = content.lower()
        keyword_count = sum(1 for keyword in importance_keywords if keyword in content_lower)
        score += keyword_count * 0.1
        
        # Cap at 1.0
        return min(score, 1.0)

class ErrorHandler:
    """Error handling utilities for robust agent operation"""
    
    @staticmethod
    def handle_memory_error(func):
        """Decorator for graceful memory error handling"""
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                logger.error(f"Memory operation failed: {e}")
                return []  # Return empty list as fallback
        return wrapper
    
    @staticmethod
    def handle_llm_error(func):
        """Decorator for graceful LLM error handling"""
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                logger.error(f"LLM operation failed: {e}")
                return {"content": "I'm sorry, I'm having trouble processing your request right now."}
        return wrapper

class PerformanceMonitor:
    """Performance monitoring utilities"""
    
    def __init__(self):
        self.metrics = {
            "memory_retrievals": 0,
            "memory_stores": 0,
            "llm_calls": 0,
            "errors": 0,
            "total_latency": 0.0
        }
    
    def log_memory_retrieval(self, user_id: str, query: str, result_count: int, latency: float):
        """Log memory retrieval metrics"""
        self.metrics["memory_retrievals"] += 1
        self.metrics["total_latency"] += latency
        
        logger.info(f"Memory retrieval - User: {user_id}, Results: {result_count}, Latency: {latency:.3f}s")
    
    def log_memory_store(self, user_id: str, success: bool):
        """Log memory storage metrics"""
        self.metrics["memory_stores"] += 1
        if not success:
            self.metrics["errors"] += 1
        
        logger.info(f"Memory store - User: {user_id}, Success: {success}")
    
    def log_llm_call(self, model: str, tokens: Optional[int], latency: float):
        """Log LLM call metrics"""
        self.metrics["llm_calls"] += 1
        self.metrics["total_latency"] += latency
        
        logger.info(f"LLM call - Model: {model}, Tokens: {tokens}, Latency: {latency:.3f}s")
    
    def get_summary(self) -> Dict[str, Any]:
        """Get performance summary"""
        avg_latency = (
            self.metrics["total_latency"] / 
            max(self.metrics["memory_retrievals"] + self.metrics["llm_calls"], 1)
        )
        
        return {
            **self.metrics,
            "average_latency": avg_latency,
            "error_rate": self.metrics["errors"] / max(sum(self.metrics.values()), 1)
        }

def create_system_prompt(base_prompt: str, memories: List[str], user_context: str = "") -> str:
    """Create a comprehensive system prompt with memory context"""
    
    memory_section = ""
    if memories:
        memory_section = f"""
Relevant memories from past interactions:
{chr(10).join([f"- {mem}" for mem in memories])}
"""
    
    user_section = ""
    if user_context:
        user_section = f"""
Current user context:
{user_context}
"""
    
    return f"""{base_prompt}
{memory_section}
{user_section}
Remember to:
1. Reference relevant memories when appropriate
2. Maintain consistency with past interactions
3. Adapt to the user's established preferences
4. Provide helpful and contextually aware responses
"""

# Global instances
config = AgentConfig()
monitor = PerformanceMonitor()

# Example usage and testing
if __name__ == "__main__":
    print("=== Agent Utils Configuration ===\n")
    
    print("Configuration validation:", config.validate())
    print("LLM config:", config.get_llm_config())
    
    # Test memory formatting
    sample_memories = [
        {"memory": "User prefers FastAPI for web development"},
        {"memory": "User is working on a Python project"},
        {"memory": "User likes detailed explanations"}
    ]
    
    print("\nFormatted memories:")
    print(MemoryUtils.format_memories(sample_memories))
    
    # Test system prompt creation
    memories = ["User prefers FastAPI", "User likes detailed explanations"]
    prompt = create_system_prompt(
        "You are a helpful coding assistant.",
        memories,
        "User is asking about web frameworks"
    )
    
    print("\nGenerated system prompt:")
    print(prompt[:200] + "...")
    
    print("\nPerformance metrics:")
    print(monitor.get_summary())
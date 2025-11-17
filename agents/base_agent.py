#!/usr/bin/env python3
"""
Base Agent Interface and Abstract Classes
Defines the core contracts and patterns for all bug triage agents
"""

import asyncio
import logging
import time
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, Protocol
import os

logfilename = os.path.join("logs", "agents.log")

# Configure logging
logging.basicConfig(
    filename=logfilename,
    level=logging.INFO,  # Reduce logging to INFO and above to prevent log spam
    filemode="a",  # Change to append mode to avoid log truncation
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)
FileOutputHandler = logging.FileHandler(logfilename)

logger.addHandler(FileOutputHandler)


class AgentInterface(Protocol):
    """Protocol defining the contract for all bug triage agents"""
    
    async def process(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Process input data and return results"""
        ...


class BaseAgent(ABC):
    """
    Abstract base class for bug triage agents
    Implements the Strategy pattern with fallback capabilities
    """
    
    def __init__(self, name: str):
        self.name = name
        self.use_llm = True
        
    def _validate_input(self, data: Dict[str, Any]) -> None:
        """Validate input data - can be overridden by subclasses"""
        if not isinstance(data, dict):
            raise ValueError(f"{self.name}: Input must be a dictionary")
    
    async def _is_llm_available(self) -> bool:
        """Check if LLM service is available"""
        try:
            import ollama
            # Quick availability check with minimal resources
            response = ollama.chat(
                model="llama3.2:1b",
                messages=[{"role": "user", "content": "test"}],
                options={"num_predict": 1}
            )
            return True
        except Exception as e:
            logger.debug(f"{self.name}: LLM availability check failed: {e}")
            return False
        
    async def process(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Template method implementing fallback strategy
        Follows the Template Method pattern
        """
        try:
            # Validate input data
            self._validate_input(data)
            
            # Try primary LLM-based processing if enabled
            if self.use_llm and await self._is_llm_available():
                logger.info(f"{self.name}: Using LLM-based processing")
                return await self._process_with_llm(data)
            else:
                logger.warning(f"{self.name}: LLM unavailable, using rule-based fallback")
                return await self._process_with_rules(data)
                
        except Exception as e:
            logger.error(f"{self.name}: Primary processing failed: {e}")
            return await self._process_with_rules(data)
    
    @abstractmethod
    async def _process_with_llm(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Process using LLM - must be implemented by subclasses"""
        pass
    
    @abstractmethod
    async def _process_with_rules(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Rule-based fallback processing - must be implemented by subclasses"""
        pass
    
    def disable_llm(self) -> None:
        """Disable LLM usage, forcing rule-based processing"""
        self.use_llm = False
        
    def enable_llm(self) -> None:
        """Enable LLM usage"""
        self.use_llm = True


class ProcessingResult:
    """Value object for agent processing results"""
    
    def __init__(self, data: Dict[str, Any], processing_method: str, confidence: float = 1.0):
        self.data = data
        self.processing_method = processing_method
        self.confidence = confidence
        self.timestamp = time.time()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert result to dictionary"""
        result = self.data.copy()
        result.update({
            "processing_method": self.processing_method,
            "confidence": self.confidence,
            "processed_at": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(self.timestamp))
        })
        return result
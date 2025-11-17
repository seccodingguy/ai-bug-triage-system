#!/usr/bin/env python3
"""
Agent Factory - Creates and manages bug triage agents
Implements Factory Pattern and Dependency Injection
"""

import logging
from typing import Dict, Any, Optional

from .base_agent import BaseAgent
from .preprocessor import PreProcessor
from .feature_extractor import FeatureExtractor
from .severity_predictor import SeverityPredictor
from .engineer_matcher import EngineerMatcher
import os

logfilename = os.path.join("logs", "web_ui-agent_factory.log")

# Configure logging
logging.basicConfig(
    filename=logfilename,
    level=logging.DEBUG,  # Changed from DEBUG to INFO to prevent log spam
    filemode="w",
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)
FileOutputHandler = logging.FileHandler(logfilename)

logger.addHandler(FileOutputHandler)


class AgentFactory:
    """
    Factory class for creating bug triage agents
    Implements Factory Pattern and provides centralized agent management
    """
    
    _instance = None
    _agents_cache: Dict[str, BaseAgent] = {}
    
    def __new__(cls):
        """Singleton pattern implementation"""
        if cls._instance is None:
            cls._instance = super(AgentFactory, cls).__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not hasattr(self, '_initialized'):
            self._initialized = True
            self._agent_registry = {
                'preprocessor': PreProcessor,
                'feature_extractor': FeatureExtractor,
                'severity_predictor': SeverityPredictor,
                'engineer_matcher': EngineerMatcher
            }
    
    def create_agent(self, agent_type: str, use_cache: bool = True) -> BaseAgent:
        """
        Create an agent of the specified type
        
        Args:
            agent_type: Type of agent to create ('preprocessor', 'feature_extractor', etc.)
            use_cache: Whether to use cached instances (default: True)
            
        Returns:
            BaseAgent instance
            
        Raises:
            ValueError: If agent_type is not recognized
        """
        if agent_type not in self._agent_registry:
            available_types = list(self._agent_registry.keys())
            raise ValueError(f"Unknown agent type '{agent_type}'. Available types: {available_types}")
        
        # Return cached instance if requested and available
        if use_cache and agent_type in self._agents_cache:
            return self._agents_cache[agent_type]
        
        # Create new instance
        agent_class = self._agent_registry[agent_type]
        agent_instance = agent_class()
        
        # Cache the instance if caching is enabled
        if use_cache:
            self._agents_cache[agent_type] = agent_instance
        
        logger.info(f"Created agent: {agent_type}")
        return agent_instance
    
    def create_all_agents(self, use_cache: bool = True) -> Dict[str, BaseAgent]:
        """
        Create all available agents
        
        Args:
            use_cache: Whether to use cached instances
            
        Returns:
            Dictionary mapping agent types to agent instances
        """
        agents = {}
        for agent_type in self._agent_registry.keys():
            agents[agent_type] = self.create_agent(agent_type, use_cache)
        
        return agents
    
    def configure_agents(self, agents: Dict[str, BaseAgent], 
                        disable_llm: bool = False, **kwargs) -> None:
        """
        Configure multiple agents with common settings
        
        Args:
            agents: Dictionary of agents to configure
            disable_llm: Whether to disable LLM for all agents
            **kwargs: Additional configuration options
        """
        for agent_name, agent in agents.items():
            if disable_llm:
                agent.disable_llm()
                logger.info(f"Disabled LLM for agent: {agent_name}")
            
            # Apply any additional configuration
            for key, value in kwargs.items():
                if hasattr(agent, key):
                    setattr(agent, key, value)
                    logger.debug(f"Set {key}={value} for agent: {agent_name}")
    
    def get_agent_info(self, agent_type: str) -> Dict[str, Any]:
        """
        Get information about an agent type
        
        Args:
            agent_type: Type of agent to query
            
        Returns:
            Dictionary with agent information
        """
        if agent_type not in self._agent_registry:
            return {"error": f"Unknown agent type: {agent_type}"}
        
        agent_class = self._agent_registry[agent_type]
        
        return {
            "type": agent_type,
            "class": agent_class.__name__,
            "module": agent_class.__module__,
            "docstring": agent_class.__doc__,
            "cached": agent_type in self._agents_cache
        }
    
    def list_available_agents(self) -> list[str]:
        """
        List all available agent types
        
        Returns:
            List of available agent type names
        """
        return list(self._agent_registry.keys())
    
    def clear_cache(self, agent_type: Optional[str] = None) -> None:
        """
        Clear agent cache
        
        Args:
            agent_type: Specific agent type to clear, or None to clear all
        """
        if agent_type:
            if agent_type in self._agents_cache:
                del self._agents_cache[agent_type]
                logger.info(f"Cleared cache for agent: {agent_type}")
        else:
            self._agents_cache.clear()
            logger.info("Cleared all agent caches")
    
    def register_agent(self, agent_type: str, agent_class: type) -> None:
        """
        Register a new agent type (for extensibility)
        
        Args:
            agent_type: Name for the new agent type
            agent_class: Agent class that extends BaseAgent
        """
        if not issubclass(agent_class, BaseAgent):
            raise ValueError(f"Agent class must extend BaseAgent")
        
        self._agent_registry[agent_type] = agent_class
        logger.info(f"Registered new agent type: {agent_type}")


# Convenience function for common use cases
def create_bug_triage_agents(disable_llm: bool = False) -> Dict[str, BaseAgent]:
    """
    Convenience function to create all bug triage agents with common configuration
    
    Args:
        disable_llm: Whether to disable LLM processing (force rule-based fallback)
        
    Returns:
        Dictionary of configured agents ready for use
    """
    factory = AgentFactory()
    agents = factory.create_all_agents()
    
    if disable_llm:
        factory.configure_agents(agents, disable_llm=True)
    
    return agents


# Export the factory instance for global use
agent_factory = AgentFactory()
"""
Ollama Service - Handles communication with Ollama LLM server
Provides AI-powered text analysis and generation capabilities
"""

import asyncio
import logging
import requests
from typing import Dict, Any, Optional, List
from datetime import datetime
import os

logfilename = os.path.join("logs", "web_ui-ollama_service.log")

# Configure logging
logging.basicConfig(
    filename=logfilename,
    level=logging.INFO,  # Changed from DEBUG to INFO to prevent log spam
    filemode="a",
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)
FileOutputHandler = logging.FileHandler(logfilename)

logger.addHandler(FileOutputHandler)


class OllamaService:
    """Service for communicating with Ollama LLM server"""
    
    def __init__(self, config):
        self.config = config
        self.client = None
        self.available_models = []
        self.is_connected = False
    
    async def connect(self) -> bool:
        """Connect to Ollama server"""
        if not self.config.ollama.enabled:
            logger.info("Ollama is disabled in configuration")
            self.is_connected = False
            return False
        
        try:
            # Test connection by listing models using synchronous requests
            response = requests.get(
                f"{self.config.get_ollama_url()}/api/tags",
                timeout=self.config.ollama.timeout
            )
            
            if response.status_code == 200:
                data = response.json()
                self.available_models = [model["name"] for model in data.get("models", [])]
                self.is_connected = True
                logger.info(f"Connected to Ollama server with {len(self.available_models)} models")
                return True
            else:
                logger.error(f"Failed to connect to Ollama: HTTP {response.status_code}")
                self.is_connected = False
                return False
                
        except Exception as e:
            logger.error(f"Failed to connect to Ollama server: {e}")
            self.is_connected = False
            return False
    
    async def disconnect(self):
        """Disconnect from Ollama server"""
        self.client = None
        self.is_connected = False
        self.available_models = []
        logger.info("Disconnected from Ollama server")
    
    async def generate_text(self, prompt: str, model: Optional[str] = None, 
                          system_prompt: Optional[str] = None) -> Dict[str, Any]:
        """Generate text using Ollama"""
        if not self.is_connected:
            return {"success": False, "error": "Not connected to Ollama server"}
        
        try:
            model_name = model or self.config.ollama.model
            
            # Prepare the prompt
            full_prompt = prompt
            if system_prompt:
                full_prompt = f"System: {system_prompt}\n\nUser: {prompt}"
            
            payload = {
                "model": model_name,
                "prompt": full_prompt,
                "stream": False,
                "options": {
                    "temperature": 0.7,
                    "top_p": 0.9,
                    "max_tokens": 1000
                }
            }
            
            # Use requests in executor to avoid blocking
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: requests.post(
                    f"{self.config.get_ollama_url()}/api/generate",
                    json=payload,
                    timeout=self.config.ollama.timeout
                )
            )
            
            if response.status_code == 200:
                data = response.json()
                return {
                    "success": True,
                    "response": data.get("response", ""),
                    "model": model_name,
                    "tokens": data.get("eval_count", 0),
                    "timestamp": datetime.now().isoformat()
                }
            else:
                return {
                    "success": False,
                    "error": f"Ollama API error: HTTP {response.status_code}",
                    "timestamp": datetime.now().isoformat()
                }
                
        except Exception as e:
            logger.error(f"Ollama text generation failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
    
    async def analyze_bug_report(self, bug_report: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze a bug report using Ollama"""
        
        system_prompt = """You are an expert bug triager. Analyze the given bug report and provide:
1. Severity level (critical, high, medium, low)
2. Category classification
3. Affected components
4. Urgency assessment
5. Recommended engineer type
6. Key technical insights

Respond in a structured format with clear reasoning."""
        
        bug_text = f"""
Title: {bug_report.get('title', '')}
Description: {bug_report.get('description', '')}
Environment: {bug_report.get('environment', '')}
Tags: {', '.join(bug_report.get('tags', []))}
        """.strip()
        
        result = await self.generate_text(
            prompt=f"Analyze this bug report:\n\n{bug_text}",
            system_prompt=system_prompt
        )
        
        if result["success"]:
            # Parse the response to extract structured data
            analysis = self._parse_bug_analysis(result["response"])
            return {
                "success": True,
                "analysis": analysis,
                "raw_response": result["response"],
                "model_used": result["model"],
                "timestamp": result["timestamp"]
            }
        else:
            return result
    
    async def suggest_title_improvements(self, title: str) -> Dict[str, Any]:
        """Suggest improvements for bug report titles"""
        
        system_prompt = """You are a technical writing expert. Analyze the given bug report title and suggest improvements to make it more clear, specific, and actionable. Provide 3-5 alternative titles that are better structured."""
        
        result = await self.generate_text(
            prompt=f"Improve this bug report title: '{title}'",
            system_prompt=system_prompt
        )
        
        if result["success"]:
            suggestions = self._parse_title_suggestions(result["response"])
            return {
                "success": True,
                "original_title": title,
                "suggestions": suggestions,
                "raw_response": result["response"],
                "timestamp": result["timestamp"]
            }
        else:
            return result
    
    async def generate_reproduction_steps(self, bug_description: str) -> Dict[str, Any]:
        """Generate potential reproduction steps based on bug description"""
        
        system_prompt = """You are a QA engineer. Based on the bug description provided, generate clear, step-by-step reproduction steps that would help someone recreate this issue. Be specific and actionable."""
        
        result = await self.generate_text(
            prompt=f"Generate reproduction steps for this bug:\n\n{bug_description}",
            system_prompt=system_prompt
        )
        
        if result["success"]:
            steps = self._parse_reproduction_steps(result["response"])
            return {
                "success": True,
                "steps": steps,
                "raw_response": result["response"],
                "timestamp": result["timestamp"]
            }
        else:
            return result
    
    async def classify_bug_category(self, bug_text: str) -> Dict[str, Any]:
        """Classify bug into predefined categories"""
        
        categories = [
            "UI/Frontend", "Backend/API", "Database", "Performance", 
            "Security", "Network", "Integration", "Configuration", "Other"
        ]
        
        system_prompt = f"""You are a bug classification expert. Classify the given bug report into one of these categories: {', '.join(categories)}. 
        
Provide the category name and a brief explanation of why it fits that category."""
        
        result = await self.generate_text(
            prompt=f"Classify this bug report:\n\n{bug_text}",
            system_prompt=system_prompt
        )
        
        if result["success"]:
            classification = self._parse_classification(result["response"], categories)
            return {
                "success": True,
                "category": classification["category"],
                "confidence": classification["confidence"],
                "reasoning": classification["reasoning"],
                "raw_response": result["response"],
                "timestamp": result["timestamp"]
            }
        else:
            return result
    
    def _parse_bug_analysis(self, response: str) -> Dict[str, Any]:
        """Parse structured bug analysis from Ollama response"""
        analysis = {
            "severity": "medium",
            "category": "general",
            "components": ["unknown"],
            "urgency": "normal",
            "engineer_type": "general",
            "insights": []
        }
        
        response_lower = response.lower()
        
        # Extract severity
        if "critical" in response_lower:
            analysis["severity"] = "critical"
        elif "high" in response_lower:
            analysis["severity"] = "high"
        elif "low" in response_lower:
            analysis["severity"] = "low"
        
        # Extract category
        categories = ["ui", "backend", "database", "performance", "security", "network"]
        for cat in categories:
            if cat in response_lower:
                analysis["category"] = cat
                break
        
        # Extract components
        components = ["frontend", "backend", "database", "api", "auth", "payment", "network"]
        found_components = [comp for comp in components if comp in response_lower]
        if found_components:
            analysis["components"] = found_components
        
        # Simple insights extraction
        lines = response.split('\n')
        insights = [line.strip() for line in lines if line.strip() and len(line.strip()) > 20]
        analysis["insights"] = insights[:5]  # Limit to 5 insights
        
        return analysis
    
    def _parse_title_suggestions(self, response: str) -> List[str]:
        """Parse title suggestions from Ollama response"""
        suggestions = []
        lines = response.split('\n')
        
        for line in lines:
            line = line.strip()
            if line and (line.startswith('-') or line.startswith('*') or line.startswith('1.')):
                # Clean up the suggestion
                cleaned = line.lstrip('- *123456789.')
                if cleaned and len(cleaned) > 10:
                    suggestions.append(cleaned.strip())
        
        return suggestions[:5]  # Limit to 5 suggestions
    
    def _parse_reproduction_steps(self, response: str) -> List[str]:
        """Parse reproduction steps from Ollama response"""
        steps = []
        lines = response.split('\n')
        
        for line in lines:
            line = line.strip()
            if line and (line.startswith(tuple('123456789')) or line.startswith('-') or line.startswith('*')):
                # Clean up the step
                cleaned = line.lstrip('- *123456789.')
                if cleaned and len(cleaned) > 5:
                    steps.append(cleaned.strip())
        
        return steps
    
    def _parse_classification(self, response: str, categories: List[str]) -> Dict[str, Any]:
        """Parse classification from Ollama response"""
        response_lower = response.lower()
        
        # Find best matching category
        best_category = "Other"
        confidence = 0.5
        
        for category in categories:
            if category.lower() in response_lower:
                best_category = category
                confidence = 0.8
                break
        
        # Extract reasoning
        reasoning = "Classification based on content analysis"
        if "because" in response_lower or "reason" in response_lower:
            sentences = response.split('.')
            for sentence in sentences:
                if "because" in sentence.lower() or "reason" in sentence.lower():
                    reasoning = sentence.strip()
                    break
        
        return {
            "category": best_category,
            "confidence": confidence,
            "reasoning": reasoning
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform health check on Ollama service"""
        try:
            # Try to reconnect if not connected
            if not self.is_connected:
                logger.info("Ollama not connected, attempting to reconnect...")
                reconnect_success = await self.connect()
                if not reconnect_success:
                    return {
                        "healthy": False,
                        "message": "Cannot connect to Ollama server",
                        "timestamp": datetime.now().isoformat()
                    }
            
            # Simple test generation
            test_result = await self.generate_text("Say 'OK' if you're working correctly.")
            
            return {
                "healthy": test_result["success"],
                "message": "OK" if test_result["success"] else test_result.get("error", "Unknown error"),
                "available_models": self.available_models,
                "current_model": self.config.ollama.model,
                "server_url": self.config.get_ollama_url(),
                "test_result": test_result,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            return {
                "healthy": False,
                "message": f"Health check failed: {str(e)}",
                "timestamp": datetime.now().isoformat()
            }
    
    def get_status(self) -> Dict[str, Any]:
        """Get current Ollama service status"""
        return {
            "connected": self.is_connected,
            "enabled": self.config.ollama.enabled,
            "server_url": self.config.get_ollama_url(),
            "current_model": self.config.ollama.model,
            "available_models": self.available_models,
            "timeout": self.config.ollama.timeout,
            "timestamp": datetime.now().isoformat()
        }
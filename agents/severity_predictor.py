#!/usr/bin/env python3
"""
SeverityPredictor Agent - Predicts bug severity and priority
Implements Single Responsibility Principle
"""

import json
import logging
import time
from typing import Dict, Any

from .base_agent import BaseAgent
import os

logfilename = os.path.join("logs", "web_ui-severity_predictor.log")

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


class SeverityPredictor(BaseAgent):
    """
    SeverityPredictor agent for determining bug severity and priority levels
    Follows Single Responsibility Principle - only handles severity prediction
    """
    
    def __init__(self):
        super().__init__("SeverityPredictor")
        
        # Severity scoring weights
        self.severity_weights = {
            'error_count': 0.3,
            'complexity': 0.2,
            'urgency_indicators': 0.3,
            'component_impact': 0.2
        }
    
    def _validate_input(self, data: Dict[str, Any]) -> None:
        """Validate severity prediction input requirements"""
        super()._validate_input(data)
        
        # These fields should exist from previous processing steps
        expected_fields = ['complexity_score', 'error_patterns']
        for field in expected_fields:
            if field not in data:
                logger.warning(f"{self.name}: Missing expected field '{field}', will use defaults")
    
    async def _process_with_llm(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """LLM-based severity prediction with structured analysis"""
        try:
            import ollama
            
            prompt = f"""
            Predict bug severity and priority. Return only JSON:
            {{
                "severity": "critical|high|medium|low",
                "priority": "P0|P1|P2|P3",
                "reasoning": "explanation",
                "sla_hours": 24
            }}
            
            Features:
            Complexity: {data.get('complexity_score', 0)}
            Error Patterns: {data.get('error_patterns', [])}
            Components: {data.get('components_affected', [])}
            Severity Indicators: {data.get('severity_indicators', [])}
            """
            
            response = ollama.chat(
                model="llama3.2:1b",
                messages=[{"role": "user", "content": prompt}],
                options={"num_predict": 150, "temperature": 0.1}
            )
            
            content = response['message']['content']
            json_start = content.find('{')
            json_end = content.rfind('}') + 1
            
            if json_start >= 0 and json_end > json_start:
                result = json.loads(content[json_start:json_end])
                result.update({
                    "processing_method": "llm",
                    "confidence": 0.88,
                    "processed_at": time.strftime('%Y-%m-%dT%H:%M:%SZ')
                })
                return result
            else:
                raise ValueError("No valid JSON in LLM response")
                
        except Exception as e:
            logger.error(f"LLM severity prediction failed: {e}")
            return await self._process_with_rules(data)
    
    async def _process_with_rules(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Rule-based severity prediction with comprehensive scoring"""
        try:
            # Calculate severity score based on multiple factors
            severity_score = self._calculate_severity_score(data)
            
            # Map score to severity and priority
            severity, priority = self._map_score_to_severity(severity_score)
            
            # Generate reasoning
            reasoning = self._generate_reasoning(data, severity_score)
            
            # Calculate SLA hours based on severity
            sla_hours = self._calculate_sla_hours(severity)
            
            return {
                "severity": severity,
                "priority": priority,
                "reasoning": reasoning,
                "sla_hours": sla_hours,
                "severity_score": severity_score,
                "processing_method": "rules",
                "confidence": 0.8,
                "processed_at": time.strftime('%Y-%m-%dT%H:%M:%SZ')
            }
            
        except Exception as e:
            logger.error(f"Rule-based severity prediction failed: {e}")
            return {
                "severity": "medium",
                "priority": "P2",
                "reasoning": "Default assignment due to processing error",
                "sla_hours": 48,
                "severity_score": 0.5,
                "processing_method": "fallback",
                "confidence": 0.3,
                "processed_at": time.strftime('%Y-%m-%dT%H:%M:%SZ')
            }
    
    def _calculate_severity_score(self, data: Dict[str, Any]) -> float:
        """Calculate severity score based on weighted factors"""
        score = 0.0
        
        # Factor 1: Error patterns (more errors = higher severity)
        error_patterns = data.get('error_patterns', [])
        error_count = len(error_patterns) if error_patterns else 1
        error_score = min(error_count / 5.0, 1.0)  # Normalize to 0-1
        score += error_score * self.severity_weights['error_count']
        
        # Factor 2: Complexity score
        complexity = data.get('complexity_score', 0.5)
        score += complexity * self.severity_weights['complexity']
        
        # Factor 3: Urgency indicators
        urgency_score = self._calculate_urgency_score(data)
        score += urgency_score * self.severity_weights['urgency_indicators']
        
        # Factor 4: Component impact
        component_score = self._calculate_component_impact(data)
        score += component_score * self.severity_weights['component_impact']
        
        return min(score, 1.0)  # Cap at 1.0
    
    def _calculate_urgency_score(self, data: Dict[str, Any]) -> float:
        """Calculate urgency score based on severity indicators"""
        indicators = data.get('severity_indicators', [])
        
        urgency_mapping = {
            'critical': 1.0,
            'urgent': 0.9,
            'high': 0.7,
            'medium': 0.5,
            'low': 0.2
        }
        
        if not indicators:
            return 0.5  # Default medium urgency
        
        # Take the highest urgency indicator
        max_urgency = 0.0
        for indicator in indicators:
            if indicator in urgency_mapping:
                max_urgency = max(max_urgency, urgency_mapping[indicator])
        
        return max_urgency if max_urgency > 0 else 0.5
    
    def _calculate_component_impact(self, data: Dict[str, Any]) -> float:
        """Calculate impact score based on affected components"""
        components = data.get('components_affected', [])
        
        # Components with higher business impact
        high_impact_components = {'auth', 'database', 'payment', 'security'}
        medium_impact_components = {'backend', 'frontend', 'network'}
        
        if not components:
            return 0.3  # Low impact if unknown
        
        max_impact = 0.0
        for component in components:
            if component in high_impact_components:
                max_impact = max(max_impact, 0.9)
            elif component in medium_impact_components:
                max_impact = max(max_impact, 0.6)
            else:
                max_impact = max(max_impact, 0.3)
        
        # Additional impact for multiple components
        if len(components) > 2:
            max_impact = min(max_impact + 0.1, 1.0)
        
        return max_impact
    
    def _map_score_to_severity(self, score: float) -> tuple[str, str]:
        """Map severity score to severity level and priority"""
        if score >= 0.8:
            return "critical", "P0"
        elif score >= 0.6:
            return "high", "P1"
        elif score >= 0.4:
            return "medium", "P2"
        else:
            return "low", "P3"
    
    def _generate_reasoning(self, data: Dict[str, Any], score: float) -> str:
        """Generate human-readable reasoning for severity assignment"""
        factors = []
        
        complexity = data.get('complexity_score', 0)
        error_count = len(data.get('error_patterns', []))
        urgency_indicators = len(data.get('severity_indicators', []))
        component_count = len(data.get('components_affected', []))
        
        factors.append(f"complexity({complexity:.2f})")
        factors.append(f"errors({error_count})")
        factors.append(f"urgency({urgency_indicators})")
        factors.append(f"components({component_count})")
        
        return f"Score {score:.3f}: {' + '.join(factors)}"
    
    def _calculate_sla_hours(self, severity: str) -> int:
        """Calculate SLA hours based on severity level"""
        sla_mapping = {
            "critical": 4,   # 4 hours
            "high": 8,       # 8 hours  
            "medium": 24,    # 1 day
            "low": 72        # 3 days
        }
        
        return sla_mapping.get(severity, 24)
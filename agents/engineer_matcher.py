#!/usr/bin/env python3
"""
EngineerMatcher Agent - Matches bugs to appropriate engineers
Implements Single Responsibility Principle
"""

import json
import logging
import time
from typing import Dict, Any, List

from .base_agent import BaseAgent
import os
    
logfilename = os.path.join("logs", "web_ui-engineer_matcher.log")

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


class EngineerMatcher(BaseAgent):
    """
    EngineerMatcher agent for assigning bugs to appropriate engineers
    Follows Single Responsibility Principle - only handles engineer matching
    """
    
    def __init__(self):
        super().__init__("EngineerMatcher")
        
        # Engineer database with specialties
        self.engineer_database = {
            "alice@company.com": {
                "name": "Alice Smith",
                "specialties": ["frontend", "ui", "react", "javascript"],
                "languages": ["javascript", "typescript", "css"],
                "max_severity": "high",
                "current_workload": "medium"
            },
            "bob@company.com": {
                "name": "Bob Johnson", 
                "specialties": ["backend", "api", "database", "performance"],
                "languages": ["python", "java", "sql"],
                "max_severity": "critical",
                "current_workload": "low"
            },
            "charlie@company.com": {
                "name": "Charlie Brown",
                "specialties": ["devops", "infrastructure", "network", "security"],
                "languages": ["bash", "python", "go"],
                "max_severity": "critical", 
                "current_workload": "high"
            },
            "diana@company.com": {
                "name": "Diana Prince",
                "specialties": ["security", "auth", "encryption", "compliance"],
                "languages": ["java", "csharp", "python"],
                "max_severity": "critical",
                "current_workload": "medium"
            },
            "general-team@company.com": {
                "name": "General Team",
                "specialties": ["general", "triage", "coordination"],
                "languages": ["all"],
                "max_severity": "critical",
                "current_workload": "low"
            }
        }
    
    def _validate_input(self, data: Dict[str, Any]) -> None:
        """Validate engineer matching input requirements"""
        super()._validate_input(data)
        
        # These fields should exist from previous processing steps
        expected_fields = ['severity', 'components_affected']
        for field in expected_fields:
            if field not in data:
                logger.warning(f"{self.name}: Missing expected field '{field}', will use defaults")
    
    async def _process_with_llm(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """LLM-based engineer matching with context-aware selection"""
        try:
            import ollama
            
            engineers = json.dumps(self.engineer_database, indent=2)
            
            prompt = f"""
            Match this bug to the best engineer team. Return only JSON:
            {{
                "assigned_engineer": "team@company.com",
                "match_reasoning": "explanation",
                "escalation_path": ["level1@company.com", "level2@company.com"],
                "estimated_resolution_time": "4 hours"
            }}
            
            Available Engineers: {engineers}
            
            Bug Details:
            Severity: {data.get('severity', 'medium')}
            Components: {data.get('components_affected', [])}
            Languages: {data.get('programming_languages', [])}
            Frameworks: {data.get('frameworks', [])}
            """
            
            response = ollama.chat(
                model="llama3.2:1b",
                messages=[{"role": "user", "content": prompt}],
                options={"num_predict": 200, "temperature": 0.1}
            )
            
            content = response['message']['content']
            json_start = content.find('{')
            json_end = content.rfind('}') + 1
            
            if json_start >= 0 and json_end > json_start:
                result = json.loads(content[json_start:json_end])
                result.update({
                    "processing_method": "llm",
                    "match_confidence": 0.92,
                    "assigned_at": time.strftime('%Y-%m-%dT%H:%M:%SZ')
                })
                return result
            else:
                raise ValueError("No valid JSON in LLM response")
                
        except Exception as e:
            logger.error(f"LLM engineer matching failed: {e}")
            return await self._process_with_rules(data)
    
    async def _process_with_rules(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Rule-based engineer matching with comprehensive scoring"""
        try:
            severity = data.get('severity', 'medium')
            components = data.get('components_affected', [])
            languages = data.get('programming_languages', [])
            frameworks = data.get('frameworks', [])
            
            # Find best matching engineer
            best_match = self._find_best_engineer_match(
                severity, components, languages, frameworks
            )
            
            # Generate escalation path
            escalation_path = self._generate_escalation_path(best_match, severity)
            
            # Estimate resolution time
            estimated_time = self._estimate_resolution_time(severity, components)
            
            # Generate reasoning
            reasoning = self._generate_match_reasoning(
                best_match, severity, components, languages
            )
            
            return {
                "assigned_engineer": best_match,
                "match_reasoning": reasoning,
                "escalation_path": escalation_path,  
                "estimated_resolution_time": estimated_time,
                "processing_method": "rules",
                "match_confidence": 0.8,
                "assigned_at": time.strftime('%Y-%m-%dT%H:%M:%SZ')
            }
            
        except Exception as e:
            logger.error(f"Rule-based engineer matching failed: {e}")
            return {
                "assigned_engineer": "general-team@company.com",
                "match_reasoning": "Default assignment due to processing error",
                "escalation_path": ["general-team@company.com"],
                "estimated_resolution_time": "24 hours",
                "processing_method": "fallback",
                "match_confidence": 0.3,
                "assigned_at": time.strftime('%Y-%m-%dT%H:%M:%SZ')
            }
    
    def _find_best_engineer_match(self, severity: str, components: List[str], 
                                  languages: List[str], frameworks: List[str]) -> str:
        """Find the best engineer match based on multiple criteria"""
        
        best_engineer = "general-team@company.com"
        best_score = 0.0
        
        for engineer_email, engineer_info in self.engineer_database.items():
            score = self._calculate_engineer_score(
                engineer_info, severity, components, languages, frameworks
            )
            
            if score > best_score:
                best_score = score
                best_engineer = engineer_email
        
        return best_engineer
    
    def _calculate_engineer_score(self, engineer_info: Dict[str, Any], 
                                  severity: str, components: List[str],
                                  languages: List[str], frameworks: List[str]) -> float:
        """Calculate match score for an engineer based on multiple factors"""
        
        score = 0.0
        
        # Factor 1: Specialty match (40% weight)
        specialty_score = self._calculate_specialty_match(
            engineer_info['specialties'], components
        )
        score += specialty_score * 0.4
        
        # Factor 2: Language match (20% weight)
        language_score = self._calculate_language_match(
            engineer_info['languages'], languages
        )
        score += language_score * 0.2
        
        # Factor 3: Severity capability (20% weight)
        severity_score = self._calculate_severity_capability(
            engineer_info['max_severity'], severity
        )
        score += severity_score * 0.2
        
        # Factor 4: Workload consideration (20% weight)
        workload_score = self._calculate_workload_score(
            engineer_info['current_workload']
        )
        score += workload_score * 0.2
        
        return score
    
    def _calculate_specialty_match(self, engineer_specialties: List[str], 
                                   components: List[str]) -> float:
        """Calculate how well engineer specialties match required components"""
        if not components:
            return 0.5  # Default score for unknown components
        
        matches = 0
        for component in components:
            if component in engineer_specialties:
                matches += 1
        
        # Also check for general match
        if 'general' in engineer_specialties:
            matches += len(components) * 0.3  # Partial credit for general skills
        
        return min(matches / len(components), 1.0)
    
    def _calculate_language_match(self, engineer_languages: List[str], 
                                  required_languages: List[str]) -> float:
        """Calculate language skill match"""
        if not required_languages:
            return 0.7  # Default score when language is unknown
        
        if 'all' in engineer_languages:
            return 1.0  # General team handles all languages
        
        matches = 0
        for language in required_languages:
            if language in engineer_languages:
                matches += 1
        
        return matches / len(required_languages) if required_languages else 0.7
    
    def _calculate_severity_capability(self, max_severity: str, required_severity: str) -> float:
        """Calculate if engineer can handle the required severity level"""
        severity_levels = {
            'low': 1,
            'medium': 2, 
            'high': 3,
            'critical': 4
        }
        
        engineer_level = severity_levels.get(max_severity, 4)
        required_level = severity_levels.get(required_severity, 2)
        
        if engineer_level >= required_level:
            return 1.0  # Can handle this severity
        else:
            return 0.3  # Limited capability for this severity
    
    def _calculate_workload_score(self, workload: str) -> float:
        """Calculate availability score based on current workload"""
        workload_scores = {
            'low': 1.0,     # Most available
            'medium': 0.7,  # Moderately available
            'high': 0.3     # Least available
        }
        
        return workload_scores.get(workload, 0.5)
    
    def _generate_escalation_path(self, assigned_engineer: str, severity: str) -> List[str]:
        """Generate escalation path based on severity and assignment"""
        path = [assigned_engineer]
        
        # Add escalation levels based on severity
        if severity in ['critical', 'high']:
            path.append("general-team@company.com")
            if severity == 'critical':
                path.append("tech-lead@company.com")
        
        return path
    
    def _estimate_resolution_time(self, severity: str, components: List[str]) -> str:
        """Estimate resolution time based on severity and complexity"""
        base_times = {
            'critical': 4,
            'high': 8,
            'medium': 24,
            'low': 72
        }
        
        base_hours = base_times.get(severity, 24)
        
        # Adjust based on component complexity
        if len(components) > 2:
            base_hours *= 1.5
        
        if base_hours < 24:
            return f"{int(base_hours)} hours"
        else:
            days = int(base_hours / 24)
            return f"{days} days"
    
    def _generate_match_reasoning(self, engineer: str, severity: str, 
                                  components: List[str], languages: List[str]) -> str:
        """Generate human-readable reasoning for engineer assignment"""
        engineer_info = self.engineer_database.get(engineer, {})
        name = engineer_info.get('name', engineer)
        specialties = engineer_info.get('specialties', [])
        
        component_str = ', '.join(components) if components else 'general'
        specialty_str = ', '.join(specialties[:2]) if specialties else 'general'
        
        return f"Assigned to {name} based on {specialty_str} expertise for {component_str} components at {severity} severity"
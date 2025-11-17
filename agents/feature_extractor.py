#!/usr/bin/env python3
"""
FeatureExtractor Agent - Extracts technical features from preprocessed data
Implements Single Responsibility Principle
"""

import json
import logging
import re
import time
from typing import Dict, Any, List

from .base_agent import BaseAgent
import os

logfilename = os.path.join("logs", "web_ui-feature_extractor.log")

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


class FeatureExtractor(BaseAgent):
    """
    FeatureExtractor agent for extracting technical features from bug reports
    Follows Single Responsibility Principle - only handles feature extraction
    """
    
    def __init__(self):
        super().__init__("FeatureExtractor")
    
    def _validate_input(self, data: Dict[str, Any]) -> None:
        """Validate feature extraction input requirements"""
        super()._validate_input(data)
        
        if not data.get('cleaned_description'):
            raise ValueError(f"{self.name}: Missing cleaned_description field")
    
    async def _process_with_llm(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """LLM-based feature extraction with structured output"""
        try:
            import ollama
            
            prompt = f"""
            Extract technical features from this bug report. Return only JSON:
            {{
                "technical_entities": ["entity1", "entity2"],
                "error_patterns": ["pattern1", "pattern2"],
                "complexity_score": 0.8,
                "components_affected": ["component1"],
                "programming_languages": ["language1"],
                "frameworks": ["framework1"]
            }}
            
            Bug Report:
            {data.get('cleaned_description', '')}
            Keywords: {data.get('keywords', [])}
            """
            
            response = ollama.chat(
                model="llama3.2:1b",
                messages=[{"role": "user", "content": prompt}],
                options={"num_predict": 300, "temperature": 0.1}
            )
            
            content = response['message']['content']
            json_start = content.find('{')
            json_end = content.rfind('}') + 1
            
            if json_start >= 0 and json_end > json_start:
                result = json.loads(content[json_start:json_end])
                result.update({
                    "processing_method": "llm",
                    "confidence": 0.85,
                    "processed_at": time.strftime('%Y-%m-%dT%H:%M:%SZ')
                })
                return result
            else:
                raise ValueError("No valid JSON in LLM response")
                
        except Exception as e:
            logger.error(f"LLM feature extraction failed: {e}")
            return await self._process_with_rules(data)
    
    async def _process_with_rules(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Rule-based feature extraction with comprehensive pattern matching"""
        try:
            description = data.get('cleaned_description', '').lower()
            keywords = data.get('keywords', [])
            
            # Extract technical entities
            technical_entities = self._extract_technical_entities(description)
            
            # Extract error patterns
            error_patterns = self._extract_error_patterns(description)
            
            # Calculate complexity score
            complexity_score = self._calculate_complexity(description, error_patterns, technical_entities)
            
            # Identify components affected
            components_affected = self._identify_components(description, keywords)
            
            # Identify programming languages
            programming_languages = self._identify_languages(description)
            
            # Identify frameworks
            frameworks = self._identify_frameworks(description)
            
            return {
                "technical_entities": technical_entities,
                "error_patterns": error_patterns,
                "complexity_score": complexity_score,
                "components_affected": components_affected,
                "programming_languages": programming_languages,
                "frameworks": frameworks,
                "processing_method": "rules",
                "confidence": 0.75,
                "processed_at": time.strftime('%Y-%m-%dT%H:%M:%SZ')
            }
            
        except Exception as e:
            logger.error(f"Rule-based feature extraction failed: {e}")
            return {
                "technical_entities": [],
                "error_patterns": ["unknown"],
                "complexity_score": 0.5,
                "components_affected": ["unknown"],
                "programming_languages": [],
                "frameworks": [],
                "processing_method": "fallback",
                "confidence": 0.3,
                "processed_at": time.strftime('%Y-%m-%dT%H:%M:%SZ')
            }
    
    def _extract_technical_entities(self, text: str) -> List[str]:
        """Extract technical entities using pattern matching"""
        entities = []
        
        # Common technical patterns
        patterns = {
            'stack_trace': r'\b(stacktrace|stack trace|exception|error)\b',
            'http_status': r'\b(404|500|502|503|401|403)\b',
            'database_error': r'\b(connection refused|timeout|deadlock|constraint)\b',
            'memory_issue': r'\b(out of memory|memory leak|heap|garbage collection)\b',
            'network_issue': r'\b(connection|network|dns|ssl|certificate)\b'
        }
        
        for entity_type, pattern in patterns.items():
            if re.search(pattern, text):
                entities.append(entity_type)
        
        return entities
    
    def _extract_error_patterns(self, text: str) -> List[str]:
        """Extract error patterns from text"""
        patterns = []
        
        # Common error patterns
        error_patterns = {
            'null_pointer': r'\b(null|nullptr|nullpointer)\b',
            'index_error': r'\b(index|bounds|array)\b',
            'timeout': r'\b(timeout|timed out)\b',
            'connection_error': r'\b(connection|refused|reset)\b',
            'permission_error': r'\b(permission|access|denied|forbidden)\b',
            'resource_error': r'\b(resource|memory|disk|space)\b'
        }
        
        for pattern_name, regex in error_patterns.items():
            if re.search(regex, text):
                patterns.append(pattern_name)
        
        return patterns if patterns else ["generic_error"]
    
    def _calculate_complexity(self, text: str, error_patterns: List[str], entities: List[str]) -> float:
        """Calculate complexity score based on various factors"""
        base_score = 0.3
        
        # Add complexity based on text length
        length_factor = min(len(text) / 1000, 0.2)
        
        # Add complexity based on number of error patterns
        error_factor = min(len(error_patterns) * 0.1, 0.3)
        
        # Add complexity based on technical entities
        entity_factor = min(len(entities) * 0.1, 0.2)
        
        total_score = base_score + length_factor + error_factor + entity_factor
        return min(total_score, 1.0)
    
    def _identify_components(self, text: str, keywords: List[str]) -> List[str]:
        """Identify system components based on text and keywords"""
        components = []
        
        component_patterns = {
            'frontend': r'\b(frontend|ui|interface|client|browser|react|vue|angular)\b',
            'backend': r'\b(backend|server|api|service|microservice)\b',
            'database': r'\b(database|db|mysql|postgres|mongo|redis)\b',
            'network': r'\b(network|http|https|tcp|udp|dns)\b',
            'auth': r'\b(auth|authentication|authorization|login|oauth)\b',
            'cache': r'\b(cache|redis|memcache|caching)\b'
        }
        
        combined_text = text + ' ' + ' '.join(keywords)
        
        for component, pattern in component_patterns.items():
            if re.search(pattern, combined_text):
                components.append(component)
        
        return components if components else ["general"]
    
    def _identify_languages(self, text: str) -> List[str]:
        """Identify programming languages mentioned in text"""
        languages = []
        
        language_patterns = {
            'python': r'\b(python|py|django|flask|fastapi)\b',
            'javascript': r'\b(javascript|js|node|npm|yarn)\b',
            'java': r'\b(java|spring|maven|gradle)\b',
            'csharp': r'\b(c#|csharp|dotnet|asp\.net)\b',
            'php': r'\b(php|laravel|symfony)\b',
            'go': r'\b(golang|go)\b',
            'rust': r'\b(rust|cargo)\b',
            'ruby': r'\b(ruby|rails)\b'
        }
        
        for language, pattern in language_patterns.items():
            if re.search(pattern, text):
                languages.append(language)
        
        return languages
    
    def _identify_frameworks(self, text: str) -> List[str]:
        """Identify frameworks mentioned in text"""
        frameworks = []
        
        framework_patterns = {
            'react': r'\breact\b',
            'vue': r'\bvue\b',
            'angular': r'\bangular\b',
            'django': r'\bdjango\b',
            'flask': r'\bflask\b',
            'spring': r'\bspring\b',
            'express': r'\bexpress\b',
            'laravel': r'\blaravel\b'
        }
        
        for framework, pattern in framework_patterns.items():
            if re.search(pattern, text):
                frameworks.append(framework)
        
        return frameworks
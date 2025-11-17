#!/usr/bin/env python3
"""
PreProcessor Agent - Cleans and normalizes raw bug reports
Implements Single Responsibility Principle
"""

import json
import logging
import re
import time
from typing import Dict, Any

from .base_agent import BaseAgent
import os

logfilename = os.path.join("logs", "web_ui-preprocessor.log")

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


class PreProcessor(BaseAgent):
    """
    PreProcessor agent for cleaning and normalizing bug reports
    Follows Single Responsibility Principle - only handles preprocessing
    """
    
    def __init__(self):
        super().__init__("PreProcessor")
    
    def _validate_input(self, data: Dict[str, Any]) -> None:
        """Validate preprocessing input requirements"""
        super()._validate_input(data)
        
        required_fields = ["title", "description"]
        for field in required_fields:
            if field not in data:
                raise ValueError(f"{self.name}: Missing required field '{field}'")
    
    async def _process_with_llm(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """LLM-based preprocessing with structured prompting"""
        try:
            import ollama
            
            prompt = f"""
            Clean and normalize this bug report. Return only JSON:
            {{
                "cleaned_title": "normalized title",
                "cleaned_description": "cleaned description",
                "keywords": ["key", "words"],
                "severity_indicators": ["urgent", "critical"],
                "category": "ui|backend|database|performance|security"
            }}
            
            Bug Report:
            Title: {data.get('title', '')}
            Description: {data.get('description', '')}
            Tags: {data.get('tags', [])}
            """
            
            response = ollama.chat(
                model="llama3.2:1b",
                messages=[{"role": "user", "content": prompt}],
                options={"num_predict": 200, "temperature": 0.1}
            )
            
            content = response['message']['content']
            
            # Extract JSON from response
            json_start = content.find('{')
            json_end = content.rfind('}') + 1
            
            if json_start >= 0 and json_end > json_start:
                result = json.loads(content[json_start:json_end])
                result.update({
                    "processing_method": "llm",
                    "confidence": 0.9,
                    "processed_at": time.strftime('%Y-%m-%dT%H:%M:%SZ')
                })
                return result
            else:
                raise ValueError("No valid JSON in LLM response")
                
        except Exception as e:
            logger.error(f"LLM preprocessing failed: {e}")
            return await self._process_with_rules(data)
    
    async def _process_with_rules(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Rule-based preprocessing fallback with comprehensive text cleaning"""
        try:
            title = data.get('title', '').strip()
            description = data.get('description', '').strip()
            tags = data.get('tags', [])
            
            # Clean and normalize title
            cleaned_title = re.sub(r'\s+', ' ', title).strip()
            cleaned_title = re.sub(r'[^\w\s\-_\(\):\.]', '', cleaned_title)
            
            # Clean and normalize description
            cleaned_description = re.sub(r'\s+', ' ', description).strip()
            cleaned_description = re.sub(r'http[s]?://\S+', '[URL]', cleaned_description)
            cleaned_description = re.sub(r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b', '[IP]', cleaned_description)
            
            # Extract keywords using simple patterns
            keywords = []
            keyword_patterns = [
                r'\berror\b', r'\bfail\b', r'\bcrash\b', r'\bbug\b', r'\bissue\b',
                r'\bproblem\b', r'\bbroken\b', r'\bnot working\b', r'\bexception\b'
            ]
            
            text_to_search = (cleaned_title + ' ' + cleaned_description).lower()
            for pattern in keyword_patterns:
                if re.search(pattern, text_to_search):
                    keywords.append(pattern.strip('\\b'))
            
            # Add tags as keywords
            if isinstance(tags, list):
                keywords.extend([tag.lower() for tag in tags if isinstance(tag, str)])
            
            # Detect severity indicators
            severity_indicators = []
            severity_patterns = {
                'critical': r'\b(critical|urgent|emergency|down|outage)\b',
                'high': r'\b(high|important|blocking|major)\b',
                'medium': r'\b(medium|normal|moderate)\b',
                'low': r'\b(low|minor|trivial|cosmetic)\b'
            }
            
            for severity, pattern in severity_patterns.items():
                if re.search(pattern, text_to_search):
                    severity_indicators.append(severity)
            
            # Categorize based on content
            category = self._determine_category(text_to_search)
            
            return {
                "cleaned_title": cleaned_title,
                "cleaned_description": cleaned_description,
                "keywords": list(set(keywords)),  # Remove duplicates
                "severity_indicators": severity_indicators,
                "category": category,
                "processing_method": "rules",
                "confidence": 0.7,
                "processed_at": time.strftime('%Y-%m-%dT%H:%M:%SZ')
            }
            
        except Exception as e:
            logger.error(f"Rule-based preprocessing failed: {e}")
            # Return minimal safe result
            return {
                "cleaned_title": data.get('title', 'Untitled Bug Report'),
                "cleaned_description": data.get('description', 'No description provided'),
                "keywords": ["bug"],
                "severity_indicators": ["medium"],
                "category": "unknown",
                "processing_method": "fallback",
                "confidence": 0.3,
                "processed_at": time.strftime('%Y-%m-%dT%H:%M:%SZ')
            }
    
    def _determine_category(self, text: str) -> str:
        """Determine bug category based on text content"""
        category_patterns = {
            'ui': r'\b(ui|interface|button|click|display|render|css|html|frontend)\b',
            'backend': r'\b(api|server|backend|database|query|endpoint|service)\b',
            'database': r'\b(database|db|sql|query|table|connection|mysql|postgres)\b',
            'performance': r'\b(slow|performance|speed|timeout|lag|memory|cpu)\b',
            'security': r'\b(security|auth|login|permission|vulnerability|exploit)\b'
        }
        
        for category, pattern in category_patterns.items():
            if re.search(pattern, text):
                return category
        
        return "general"
"""
Bug Processor Service - Handles bug report processing workflows
Integrates with MCP, Ollama, and Jira services
"""

import asyncio
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime
from dataclasses import dataclass
import os

logfilename = os.path.join("logs", "web_ui-bug_processor.log")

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



@dataclass
class ProcessingResult:
    """Result of bug processing workflow"""
    success: bool
    bug_id: Optional[str]
    data: Optional[Dict[str, Any]]
    error: Optional[str]
    processing_time: float
    method: str  # 'mcp', 'direct', 'fallback'


class BugProcessorService:
    """Service for processing bug reports through various workflows"""
    
    def __init__(self, config):
        self.config = config
        self.processing_stats = {
            "total_processed": 0,
            "successful": 0,
            "failed": 0,
            "mcp_processed": 0,
            "direct_processed": 0,
            "average_processing_time": 0.0
        }
    
    async def process_bug_report(self, bug_report: Dict[str, Any], mcp_service=None) -> ProcessingResult:
        """Process a bug report through the available workflow"""
        start_time = datetime.now()
        
        try:
            # Try MCP processing first if available
            if mcp_service and mcp_service.is_connected:
                logger.info("Processing bug report via MCP service")
                result = await self._process_via_mcp(bug_report, mcp_service)
                if result.success:
                    self._update_stats("mcp", result.processing_time, True)
                    return result
                else:
                    logger.warning(f"MCP processing failed: {result.error}")
            
            # Fallback to direct processing
            logger.info("Processing bug report via direct workflow")
            result = await self._process_via_direct(bug_report)
            self._update_stats("direct", result.processing_time, result.success)
            return result
            
        except Exception as e:
            processing_time = (datetime.now() - start_time).total_seconds()
            logger.error(f"Bug processing failed: {e}")
            self._update_stats("failed", processing_time, False)
            
            return ProcessingResult(
                success=False,
                bug_id=None,
                data=None,
                error=str(e),
                processing_time=processing_time,
                method="error"
            )
    
    async def _process_via_mcp(self, bug_report: Dict[str, Any], mcp_service) -> ProcessingResult:
        """Process bug report via MCP service"""
        start_time = datetime.now()
        
        try:
            result = await mcp_service.process_bug_report_full(bug_report)
            processing_time = (datetime.now() - start_time).total_seconds()
            
            if result["success"]:
                return ProcessingResult(
                    success=True,
                    bug_id=result["data"]["bug_id"],
                    data=result["data"],
                    error=None,
                    processing_time=processing_time,
                    method="mcp"
                )
            else:
                return ProcessingResult(
                    success=False,
                    bug_id=None,
                    data=None,
                    error=result.get("error", "MCP processing failed"),
                    processing_time=processing_time,
                    method="mcp_failed"
                )
                
        except Exception as e:
            processing_time = (datetime.now() - start_time).total_seconds()
            return ProcessingResult(
                success=False,
                bug_id=None,
                data=None,
                error=f"MCP service error: {str(e)}",
                processing_time=processing_time,
                method="mcp_error"
            )
    
    async def _process_via_direct(self, bug_report: Dict[str, Any]) -> ProcessingResult:
        """Process bug report via direct workflow (fallback)"""
        start_time = datetime.now()
        
        try:
            # Generate bug ID
            bug_id = f"BUG-{abs(hash(bug_report.get('title', '')))}"
            
            # Simple preprocessing
            processed_data = await self._simple_preprocess(bug_report)
            
            # Simple feature extraction
            features = await self._simple_feature_extraction(processed_data)
            
            # Simple severity prediction
            severity_data = await self._simple_severity_prediction(features)
            
            # Simple engineer matching
            assignment_data = await self._simple_engineer_matching(severity_data)
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            result_data = {
                "bug_id": bug_id,
                "processing_method": "direct_fallback",
                "workflow_status": "completed",
                "processed_data": processed_data,
                "features": features,
                "severity": severity_data,
                "assignment": assignment_data,
                "confidence": 0.75,  # Lower confidence for direct processing
                "processed_at": datetime.now().isoformat()
            }
            
            return ProcessingResult(
                success=True,
                bug_id=bug_id,
                data=result_data,
                error=None,
                processing_time=processing_time,
                method="direct"
            )
            
        except Exception as e:
            processing_time = (datetime.now() - start_time).total_seconds()
            return ProcessingResult(
                success=False,
                bug_id=None,
                data=None,
                error=f"Direct processing error: {str(e)}",
                processing_time=processing_time,
                method="direct_error"
            )
    
    async def _simple_preprocess(self, bug_report: Dict[str, Any]) -> Dict[str, Any]:
        """Simple preprocessing without external dependencies"""
        title = bug_report.get("title", "").strip()
        description = bug_report.get("description", "").strip()
        tags = bug_report.get("tags", [])
        environment = bug_report.get("environment", "unknown")
        
        # Basic categorization
        text = f"{title} {description}".lower()
        category = "general"
        
        if any(word in text for word in ["crash", "segfault", "fatal"]):
            category = "crash"
        elif any(word in text for word in ["slow", "timeout", "performance"]):
            category = "performance"
        elif any(word in text for word in ["ui", "interface", "display"]):
            category = "ui"
        elif any(word in text for word in ["database", "db", "sql"]):
            category = "database"
        elif any(word in text for word in ["network", "connection", "api"]):
            category = "network"
        
        return {
            "cleaned_title": title,
            "cleaned_description": description[:500],
            "normalized_tags": [tag.lower().strip() for tag in tags if isinstance(tag, str)],
            "environment": environment,
            "category": category,
            "word_count": len(title.split()) + len(description.split()),
            "processing_method": "direct_simple",
            "confidence": 0.8,
            "status": "success",
            "processed_at": datetime.now().isoformat()
        }
    
    async def _simple_feature_extraction(self, processed_data: Dict[str, Any]) -> Dict[str, Any]:
        """Simple feature extraction"""
        title = processed_data.get("cleaned_title", "").lower()
        description = processed_data.get("cleaned_description", "").lower()
        text = f"{title} {description}"
        
        # Technical entities
        technical_terms = ["database", "server", "api", "frontend", "backend", "auth", "payment"]
        technical_entities = [term for term in technical_terms if term in text]
        
        # Error patterns
        error_patterns = []
        error_terms = ["error", "exception", "crash", "timeout", "fail", "bug"]
        for term in error_terms:
            if term in text:
                error_patterns.append(term)
        
        # Complexity calculation
        complexity_score = min(len(text) / 1000.0, 1.0)
        if processed_data.get("category") == "crash":
            complexity_score *= 1.3
        
        # Components
        component_map = {
            "database": ["database", "db", "sql"],
            "frontend": ["ui", "interface", "frontend", "display"],
            "backend": ["server", "api", "backend", "service"],
            "network": ["network", "connection", "http"],
            "auth": ["auth", "login", "password", "token"]
        }
        
        components = []
        for component, keywords in component_map.items():
            if any(keyword in text for keyword in keywords):
                components.append(component)
        
        if not components:
            components = ["general"]
        
        # Urgency indicators
        urgency_terms = ["urgent", "critical", "production", "outage", "down"]
        urgency_indicators = [term for term in urgency_terms if term in text]
        
        return {
            "technical_entities": technical_entities or ["general"],
            "error_patterns": error_patterns,
            "complexity_score": round(complexity_score, 3),
            "components_affected": components,
            "programming_languages": ["unknown"],
            "frameworks_detected": [],
            "urgency_indicators": urgency_indicators,
            "processing_method": "direct_simple",
            "confidence": 0.75,
            "status": "success",
            "extracted_at": datetime.now().isoformat()
        }
    
    async def _simple_severity_prediction(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Simple severity prediction"""
        complexity = features.get("complexity_score", 0.5)
        error_patterns = len(features.get("error_patterns", []))
        urgency_indicators = len(features.get("urgency_indicators", []))
        components = len(features.get("components_affected", []))
        
        # Simple scoring
        severity_score = (
            complexity * 0.3 +
            min(error_patterns / 3, 1.0) * 0.3 +
            min(urgency_indicators / 2, 1.0) * 0.25 +
            min(components / 3, 1.0) * 0.15
        )
        
        if severity_score >= 0.7:
            severity, priority, sla_hours = "critical", "P0", 4
        elif severity_score >= 0.5:
            severity, priority, sla_hours = "high", "P1", 8
        elif severity_score >= 0.3:
            severity, priority, sla_hours = "medium", "P2", 24
        else:
            severity, priority, sla_hours = "low", "P3", 72
        
        return {
            "severity": severity,
            "priority": priority,
            "severity_score": round(severity_score, 3),
            "sla_hours": sla_hours,
            "confidence": 0.7,
            "reasoning": f"Direct calculation: complexity({complexity:.2f}) + errors({error_patterns}) + urgency({urgency_indicators})",
            "escalation_required": severity in ["critical", "high"],
            "processing_method": "direct_simple",
            "status": "success",
            "predicted_at": datetime.now().isoformat()
        }
    
    async def _simple_engineer_matching(self, severity_data: Dict[str, Any]) -> Dict[str, Any]:
        """Simple engineer matching"""
        severity = severity_data.get("severity", "medium")
        priority = severity_data.get("priority", "P2")
        
        # Simple team assignment
        team_mapping = {
            "critical": ("senior-team@company.com", "Senior Engineering Team"),
            "high": ("core-team@company.com", "Core Team"),
            "medium": ("general-team@company.com", "General Team"),
            "low": ("junior-team@company.com", "Junior Team")
        }
        
        assigned_engineer, team = team_mapping.get(severity, team_mapping["medium"])
        
        # Escalation path
        escalation = ["team-lead@company.com"]
        if severity in ["critical", "high"]:
            escalation.extend(["engineering-manager@company.com"])
        
        return {
            "assigned_engineer": assigned_engineer,
            "team": team,
            "match_confidence": 0.7,
            "escalation_path": escalation,
            "estimated_resolution_time": f"{severity_data.get('sla_hours', 24)} hours",
            "requires_immediate_attention": severity == "critical",
            "processing_method": "direct_simple",
            "status": "success",
            "assigned_at": datetime.now().isoformat()
        }
    
    def _update_stats(self, method: str, processing_time: float, success: bool):
        """Update processing statistics"""
        self.processing_stats["total_processed"] += 1
        
        if success:
            self.processing_stats["successful"] += 1
        else:
            self.processing_stats["failed"] += 1
        
        if method == "mcp":
            self.processing_stats["mcp_processed"] += 1
        elif method == "direct":
            self.processing_stats["direct_processed"] += 1
        
        # Update average processing time
        total = self.processing_stats["total_processed"]
        current_avg = self.processing_stats["average_processing_time"]
        self.processing_stats["average_processing_time"] = (
            (current_avg * (total - 1) + processing_time) / total
        )
    
    def get_processing_stats(self) -> Dict[str, Any]:
        """Get current processing statistics"""
        total = self.processing_stats["total_processed"]
        if total == 0:
            return {**self.processing_stats, "success_rate": 0.0}
        
        return {
            **self.processing_stats,
            "success_rate": self.processing_stats["successful"] / total,
            "failure_rate": self.processing_stats["failed"] / total,
            "timestamp": datetime.now().isoformat()
        }
    
    async def validate_bug_report(self, bug_report: Dict[str, Any]) -> Dict[str, Any]:
        """Validate bug report before processing"""
        errors = []
        warnings = []
        
        # Required fields
        if not bug_report.get("title", "").strip():
            errors.append("Title is required")
        
        if not bug_report.get("description", "").strip():
            errors.append("Description is required")
        
        # Optional field validation
        title = bug_report.get("title", "")
        if len(title) > 200:
            warnings.append("Title is very long, consider shortening")
        
        description = bug_report.get("description", "")
        if len(description) < 20:
            warnings.append("Description is quite short, consider adding more details")
        
        if len(description) > 5000:
            warnings.append("Description is very long, consider breaking it down")
        
        # Environment validation
        environment = bug_report.get("environment", "")
        if not environment:
            warnings.append("Environment information is missing")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings,
            "suggestions": self._get_validation_suggestions(bug_report),
            "validated_at": datetime.now().isoformat()
        }
    
    def _get_validation_suggestions(self, bug_report: Dict[str, Any]) -> List[str]:
        """Get suggestions for improving bug report"""
        suggestions = []
        
        title = bug_report.get("title", "").lower()
        description = bug_report.get("description", "").lower()
        
        # Suggest adding reproduction steps
        if "reproduce" not in description and "steps" not in description:
            suggestions.append("Consider adding steps to reproduce the issue")
        
        # Suggest adding expected vs actual results
        if "expected" not in description and "actual" not in description:
            suggestions.append("Consider describing expected vs actual behavior")
        
        # Suggest adding environment details
        if not bug_report.get("environment"):
            suggestions.append("Add environment details (OS, browser, version, etc.)")
        
        # Suggest adding tags
        if not bug_report.get("tags"):
            suggestions.append("Add relevant tags to help with categorization")
        
        # Suggest urgency/priority if not specified
        if not any(word in title + " " + description for word in ["urgent", "critical", "high", "low"]):
            suggestions.append("Consider indicating the urgency or priority level")
        
        return suggestions
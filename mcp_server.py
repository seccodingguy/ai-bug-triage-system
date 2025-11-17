#!/usr/bin/env python3
"""
MCP Bug Triage Server - v1.21.1 Current Version
Properly implements MCP protocol with current API
"""

import asyncio
import json
import logging
import sys
from typing import Any, Dict, List, Sequence
import os

from mcp.server import Server, NotificationOptions
from mcp.server.models import InitializationOptions
from mcp.server.stdio import stdio_server
from mcp.types import (
    TextContent, 
    Tool, 
    CallToolResult,
    ListToolsResult
)

logfilename = os.path.join("logs", "mcp_server.log")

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

# Create the server
app = Server("bug-triage-current")

# Define available tools
TOOLS = [
    Tool(
        name="test_connection",
        description="Test MCP server connection and responsiveness",
        inputSchema={
            "type": "object",
            "properties": {
                "message": {
                    "type": "string",
                    "description": "Optional test message",
                    "default": "test"
                }
            },
            "required": []
        }
    ),
    Tool(
        name="preprocess_bug_report",
        description="Clean and preprocess a raw bug report for analysis",
        inputSchema={
            "type": "object",
            "properties": {
                "bug_report": {
                    "type": "object",
                    "description": "Raw bug report data with title, description, tags, etc.",
                    "properties": {
                        "title": {"type": "string"},
                        "description": {"type": "string"},
                        "tags": {"type": "array", "items": {"type": "string"}},
                        "environment": {"type": "string"}
                    },
                    "required": ["title", "description"]
                }
            },
            "required": ["bug_report"]
        }
    ),
    Tool(
        name="extract_features",
        description="Extract technical features and patterns from preprocessed bug data",
        inputSchema={
            "type": "object",
            "properties": {
                "processed_data": {
                    "type": "object",
                    "description": "Preprocessed bug report data"
                }
            },
            "required": ["processed_data"]
        }
    ),
    Tool(
        name="predict_severity",
        description="Predict bug severity level and priority based on extracted features",
        inputSchema={
            "type": "object",
            "properties": {
                "features": {
                    "type": "object", 
                    "description": "Extracted technical features"
                }
            },
            "required": ["features"]
        }
    ),
    Tool(
        name="match_engineer",
        description="Match bug to appropriate engineer based on severity and expertise",
        inputSchema={
            "type": "object",
            "properties": {
                "severity_data": {
                    "type": "object",
                    "description": "Bug severity and priority information"
                }
            },
            "required": ["severity_data"]
        }
    )
]

@app.list_tools()
async def handle_list_tools() -> ListToolsResult:
    """Handle tools/list requests"""
    logger.info(f"📋 Listing {len(TOOLS)} available tools")
    return ListToolsResult(tools=TOOLS)

@app.call_tool()
async def handle_call_tool(name: str, arguments: dict) -> CallToolResult:
    """Handle tools/call requests"""
    logger.info(f"🔧 Tool called: {name}")
    logger.info(f"📝 Arguments: {arguments}")
    
    try:
        if name == "test_connection":
            message = arguments.get("message", "test")
            result = {
                "status": "success",
                "message": f"✅ MCP Server Connection Test: {message}",
                "server_name": "bug-triage-current",
                "mcp_version": "v1.21.1",
                "protocol_working": True,
                "timestamp": "2025-11-16T11:10:00Z"
            }
            
        elif name == "preprocess_bug_report":
            bug_report = arguments.get("bug_report", {})
            
            # Preprocessing logic
            cleaned_title = bug_report.get("title", "").strip()
            cleaned_desc = bug_report.get("description", "").strip()
            tags = bug_report.get("tags", [])
            environment = bug_report.get("environment", "unknown")
            
            # Categorize bug
            category = _categorize_bug_report(cleaned_title, cleaned_desc)
            
            result = {
                "cleaned_title": cleaned_title,
                "cleaned_description": cleaned_desc[:500],  # Truncate long descriptions
                "normalized_tags": [tag.lower().strip() for tag in tags if tag.strip()],
                "environment": environment,
                "category": category,
                "word_count": len(cleaned_title.split()) + len(cleaned_desc.split()),
                "processing_method": "mcp_v1.21.1",
                "confidence": 0.9,
                "status": "success",
                "processed_at": "2025-11-16T11:10:00Z"
            }
            
        elif name == "extract_features":
            processed_data = arguments.get("processed_data", {})
            
            title = processed_data.get("cleaned_title", "").lower()
            desc = processed_data.get("cleaned_description", "").lower()
            category = processed_data.get("category", "general")
            text = f"{title} {desc}"
            
            # Feature extraction
            result = {
                "technical_entities": _extract_technical_entities(text),
                "error_patterns": _extract_error_patterns(text),
                "complexity_score": _calculate_complexity(text, category),
                "components_affected": _identify_components(text),
                "programming_languages": _detect_programming_languages(text),
                "frameworks_detected": _detect_frameworks(text),
                "urgency_indicators": _detect_urgency(text),
                "processing_method": "mcp_v1.21.1",
                "confidence": 0.85,
                "status": "success",
                "extracted_at": "2025-11-16T11:10:00Z"
            }
            
        elif name == "predict_severity":
            features = arguments.get("features", {})
            
            complexity = features.get("complexity_score", 0.5)
            error_patterns = len(features.get("error_patterns", []))
            urgency_indicators = len(features.get("urgency_indicators", []))
            components = len(features.get("components_affected", []))
            
            # Severity calculation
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
                
            result = {
                "severity": severity,
                "priority": priority,
                "severity_score": round(severity_score, 3),
                "sla_hours": sla_hours,
                "confidence": 0.88,
                "reasoning": f"Score {severity_score:.3f}: complexity({complexity:.2f}) + errors({error_patterns}) + urgency({urgency_indicators}) + components({components})",
                "escalation_required": severity in ["critical", "high"],
                "processing_method": "mcp_v1.21.1",
                "status": "success",
                "predicted_at": "2025-11-16T11:10:00Z"
            }
            
        elif name == "match_engineer":
            severity_data = arguments.get("severity_data", {})
            
            severity = severity_data.get("severity", "medium")
            priority = severity_data.get("priority", "P2")
            components = severity_data.get("components_affected", ["general"])
            
            # Engineer matching logic
            if "database" in str(components).lower():
                assigned_engineer = "database-team@company.com"
                team = "Database Team"
            elif "frontend" in str(components).lower() or "ui" in str(components).lower():
                assigned_engineer = "frontend-team@company.com" 
                team = "Frontend Team"
            elif "backend" in str(components).lower() or "api" in str(components).lower():
                assigned_engineer = "backend-team@company.com"
                team = "Backend Team"
            else:
                assigned_engineer = "general-team@company.com"
                team = "General Team"
                
            # Escalation path
            escalation = ["team-lead@company.com"]
            if severity in ["critical", "high"]:
                escalation.extend(["engineering-manager@company.com", "cto@company.com"])
                
            result = {
                "assigned_engineer": assigned_engineer,
                "team": team,
                "match_confidence": 0.85,
                "escalation_path": escalation,
                "estimated_resolution_time": f"{severity_data.get('sla_hours', 24)} hours",
                "requires_immediate_attention": severity == "critical",
                "processing_method": "mcp_v1.21.1",
                "status": "success",
                "assigned_at": "2025-11-16T11:10:00Z"
            }
            
        else:
            # Unknown tool
            result = {
                "error": f"Unknown tool: {name}",
                "available_tools": [tool.name for tool in TOOLS],
                "status": "failed"
            }
            
        # Return result wrapped in TextContent
        content = [TextContent(type="text", text=json.dumps(result, indent=2))]
        logger.info(f"✅ Tool {name} completed successfully")
        return CallToolResult(content=content)
        
    except Exception as e:
        logger.error(f"❌ Tool {name} failed: {e}", exc_info=True)
        error_result = {
            "error": f"Tool execution failed: {str(e)}",
            "tool_name": name,
            "status": "failed"
        }
        content = [TextContent(type="text", text=json.dumps(error_result, indent=2))]
        return CallToolResult(content=content)

# Helper functions for bug analysis
def _categorize_bug_report(title: str, description: str) -> str:
    """Categorize bug based on title and description"""
    text = f"{title} {description}".lower()
    
    if any(word in text for word in ["crash", "segfault", "core dump", "fatal"]):
        return "crash"
    elif any(word in text for word in ["slow", "timeout", "performance", "lag"]):
        return "performance"
    elif any(word in text for word in ["database", "db", "sql", "query"]):
        return "database"
    elif any(word in text for word in ["ui", "interface", "button", "display", "frontend"]):
        return "ui"
    elif any(word in text for word in ["network", "connection", "socket", "http"]):
        return "network"
    elif any(word in text for word in ["security", "vulnerability", "exploit", "auth"]):
        return "security"
    else:
        return "general"

def _extract_technical_entities(text: str) -> List[str]:
    """Extract technical entities from text"""
    entities = set()
    technical_terms = [
        "database", "server", "client", "api", "endpoint", "service",
        "frontend", "backend", "middleware", "cache", "queue",
        "network", "socket", "http", "https", "tcp", "udp",
        "authentication", "authorization", "session", "token"
    ]
    
    for term in technical_terms:
        if term in text:
            entities.add(term)
    
    return list(entities) or ["general"]

def _extract_error_patterns(text: str) -> List[str]:
    """Extract error patterns from text"""
    patterns = set()
    error_indicators = [
        "error", "exception", "crash", "fail", "timeout", "bug",
        "issue", "problem", "broken", "not working", "doesn't work"
    ]
    
    for indicator in error_indicators:
        if indicator in text:
            patterns.add(indicator)
    
    return list(patterns)

def _calculate_complexity(text: str, category: str) -> float:
    """Calculate complexity score based on text analysis"""
    base_score = len(text) / 1000.0  # Base on text length
    
    # Category-based adjustments
    category_multipliers = {
        "crash": 1.3,
        "security": 1.2,
        "database": 1.1,
        "performance": 1.0,
        "ui": 0.8,
        "general": 0.9
    }
    
    multiplier = category_multipliers.get(category, 1.0)
    complexity = min(base_score * multiplier, 1.0)
    
    return round(complexity, 3)

def _identify_components(text: str) -> List[str]:
    """Identify affected system components"""
    components = set()
    component_keywords = {
        "database": ["database", "db", "sql", "mysql", "postgres", "mongodb"],
        "frontend": ["frontend", "ui", "interface", "react", "vue", "angular"],
        "backend": ["backend", "server", "api", "service", "microservice"],
        "network": ["network", "connection", "socket", "http", "tcp", "dns"],
        "auth": ["authentication", "authorization", "login", "session", "token"],
        "cache": ["cache", "redis", "memcached", "caching"],
        "queue": ["queue", "kafka", "rabbitmq", "messaging"]
    }
    
    for component, keywords in component_keywords.items():
        if any(keyword in text for keyword in keywords):
            components.add(component)
    
    return list(components) or ["general"]

def _detect_programming_languages(text: str) -> List[str]:
    """Detect programming languages mentioned in text"""
    languages = set()
    lang_indicators = {
        "python": ["python", ".py", "django", "flask", "fastapi"],
        "javascript": ["javascript", "js", "node", "npm", "react", "vue"],
        "java": ["java", ".java", "spring", "maven", "gradle"],
        "csharp": ["c#", "csharp", ".net", "dotnet"],
        "go": ["golang", "go", ".go"],
        "rust": ["rust", ".rs", "cargo"],
        "sql": ["sql", "mysql", "postgres", "sqlite"]
    }
    
    for lang, indicators in lang_indicators.items():
        if any(indicator in text for indicator in indicators):
            languages.add(lang)
    
    return list(languages) or ["unknown"]

def _detect_frameworks(text: str) -> List[str]:
    """Detect frameworks mentioned in text"""
    frameworks = set()
    framework_keywords = [
        "react", "vue", "angular", "django", "flask", "fastapi",
        "spring", "express", "rails", "laravel", "symfony"
    ]
    
    for framework in framework_keywords:
        if framework in text:
            frameworks.add(framework)
    
    return list(frameworks)

def _detect_urgency(text: str) -> List[str]:
    """Detect urgency indicators in text"""
    urgency_indicators = set()
    urgent_keywords = [
        "urgent", "critical", "production", "outage", "down",
        "broken", "emergency", "asap", "immediate", "blocking"
    ]
    
    for keyword in urgent_keywords:
        if keyword in text:
            urgency_indicators.add(keyword)
    
    return list(urgency_indicators)

async def main():
    """Run the MCP server"""
    try:
        logger.info("🚀 Starting MCP Bug Triage Server v1.21.1")
        logger.info(f"🛠️  Available tools: {[tool.name for tool in TOOLS]}")
        
        async with stdio_server() as (read_stream, write_stream):
            logger.info("📡 Stdio server initialized")
            
            # Get server capabilities
            capabilities = app.get_capabilities(
                notification_options=NotificationOptions(),
                experimental_capabilities={}
            )
            
            logger.info(f"⚙️  Server capabilities: {capabilities}")
            logger.info("🎯 Server ready for client connections!")
            
            # Create initialization options
            init_options = InitializationOptions(
                server_name="bug-triage-current",
                server_version="1.21.1",
                capabilities=capabilities
            )
            
            # Run the server
            await app.run(read_stream, write_stream, init_options)
            
    except Exception as e:
        logger.error(f"❌ Server failed: {e}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())
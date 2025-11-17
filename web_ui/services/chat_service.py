"""
Chat Service - Natural Language Processing for Bug Triage
Handles chat interactions with LLM integration
"""

import asyncio
import json
import logging
import httpx
import re
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
from dataclasses import dataclass
import os

logfilename = os.path.join("logs", "web_ui-chat_service.log")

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
class ChatMessage:
    """Represents a chat message"""
    role: str  # 'user', 'assistant', 'system'
    content: str
    timestamp: datetime
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class ChatSession:
    """Represents a chat session"""
    session_id: str
    messages: List[ChatMessage]
    created_at: datetime
    updated_at: datetime
    context: Optional[Dict[str, Any]] = None


class ChatService:
    """Service for handling chat interactions and NLP processing"""
    
    def __init__(self, config, services: Optional[Dict[str, Any]] = None):
        self.config = config
        self.services = services or {}
        self.sessions: Dict[str, ChatSession] = {}
        self.intent_patterns = self._initialize_intent_patterns()
    
    def _initialize_intent_patterns(self) -> Dict[str, List[str]]:
        """Initialize intent recognition patterns"""
        return {
            "submit_bug": [
                r"submit.*bug",
                r"report.*bug",
                r"create.*ticket",
                r"file.*issue",
                r"new.*bug.*report"
            ],
            "check_status": [
                r"status.*bug",
                r"check.*progress",
                r"what.*status",
                r"bug.*progress",
                r"track.*issue"
            ],
            "get_help": [
                r"help",
                r"how.*to",
                r"what.*can.*you.*do",
                r"commands",
                r"instructions"
            ],
            "search_bugs": [
                r"search.*bug",
                r"find.*issue",
                r"look.*for",
                r"query.*bug"
            ],
            "configure": [
                r"configure",
                r"settings",
                r"setup.*ollama",
                r"setup.*jira",
                r"change.*config"
            ],
            "analyze_text": [
                r"analyze.*this",
                r"what.*is.*this",
                r"classify.*this",
                r"severity.*of"
            ],
            "log_monitor": [
                r"log.*monitor",
                r"summarize.*issues?",
                r"top.*issues?",
                r"recent.*issues?",
                r"draft.*issues?",
                r"what.*issues?.*(?:found|detected|identified)",
                r"show.*(?:me )?(?:the )?issues?",
                r"list.*issues?"
            ]
        }
    
    def create_session(self, session_id: str) -> ChatSession:
        """Create a new chat session"""
        session = ChatSession(
            session_id=session_id,
            messages=[],
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        
        # Add system message
        system_msg = ChatMessage(
            role="system",
            content="""You are a Bug Triage Assistant. You can help with:
            
🐛 **Bug Report Management**
- Submit new bug reports
- Check bug status and progress
- Search existing issues
- Analyze bug severity and classification

⚙️ **Configuration**
- Configure Ollama server settings
- Set up Jira integration
- Manage system preferences

🔍 **Analysis & Insights**
- Analyze bug reports and classify them
- Predict severity levels
- Suggest engineer assignments
- Extract technical information

Just describe what you'd like to do in natural language, and I'll help you accomplish it!""",
            timestamp=datetime.now()
        )
        
        session.messages.append(system_msg)
        self.sessions[session_id] = session
        
        return session
    
    def get_session(self, session_id: str) -> Optional[ChatSession]:
        """Get existing chat session"""
        return self.sessions.get(session_id)
    
    def add_message(self, session_id: str, role: str, content: str, metadata: Dict[str, Any] = None) -> ChatMessage:
        """Add message to chat session"""
        session = self.get_session(session_id)
        if not session:
            session = self.create_session(session_id)
        
        message = ChatMessage(
            role=role,
            content=content,
            timestamp=datetime.now(),
            metadata=metadata or {}
        )
        
        session.messages.append(message)
        session.updated_at = datetime.now()
        
        # Maintain history limit
        if len(session.messages) > self.config.ui_settings.chat_history_limit:
            # Keep system message and recent messages
            system_msgs = [msg for msg in session.messages if msg.role == "system"]
            recent_msgs = session.messages[-(self.config.ui_settings.chat_history_limit - len(system_msgs)):] 
            session.messages = system_msgs + [msg for msg in recent_msgs if msg.role != "system"]
        
        return message
    
    def recognize_intent(self, user_input: str) -> Tuple[str, float]:
        """Recognize user intent from input text"""
        user_input_lower = user_input.lower()
        
        best_intent = "general"
        best_score = 0.0
        
        for intent, patterns in self.intent_patterns.items():
            for pattern in patterns:
                if re.search(pattern, user_input_lower):
                    # Simple scoring based on pattern match quality
                    score = len(re.findall(pattern, user_input_lower)) * 0.8
                    if score > best_score:
                        best_intent = intent
                        best_score = score
        
        return best_intent, best_score
    
    def extract_entities(self, user_input: str) -> Dict[str, List[str]]:
        """Extract entities from user input"""
        entities = {
            "bug_ids": [],
            "severity_levels": [],
            "components": [],
            "engineers": [],
            "dates": []
        }
        
        # Bug IDs (BUG-123, ISSUE-456, etc.)
        bug_id_pattern = r'\b(?:BUG|ISSUE|TICKET)-\d+\b'
        entities["bug_ids"] = re.findall(bug_id_pattern, user_input, re.IGNORECASE)
        
        # Severity levels
        severity_pattern = r'\b(?:critical|high|medium|low|urgent|blocker)\b'
        entities["severity_levels"] = re.findall(severity_pattern, user_input, re.IGNORECASE)
        
        # Technical components
        component_pattern = r'\b(?:database|api|frontend|backend|ui|auth|payment|network)\b'
        entities["components"] = re.findall(component_pattern, user_input, re.IGNORECASE)
        
        # Email addresses (potential engineer mentions)
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        entities["engineers"] = re.findall(email_pattern, user_input)
        
        # Simple date patterns
        date_pattern = r'\b(?:today|tomorrow|yesterday|\d{1,2}/\d{1,2}/\d{4}|\d{4}-\d{2}-\d{2})\b'
        entities["dates"] = re.findall(date_pattern, user_input, re.IGNORECASE)
        
        return entities
    
    async def process_user_input(self, session_id: str, user_input: str) -> Dict[str, Any]:
        """Process user input and generate response"""
        # Add user message to session
        self.add_message(session_id, "user", user_input)
        
        # Recognize intent and extract entities
        intent, confidence = self.recognize_intent(user_input)
        entities = self.extract_entities(user_input)
        
        # Generate response based on intent
        response = await self._generate_response(session_id, intent, entities, user_input)
        
        # Add assistant response to session
        self.add_message(session_id, "assistant", response["content"], response.get("metadata"))
        
        return {
            "intent": intent,
            "confidence": confidence,
            "entities": entities,
            "response": response,
            "timestamp": datetime.now().isoformat()
        }
    
    async def _generate_response(self, session_id: str, intent: str, entities: Dict[str, List[str]], user_input: str) -> Dict[str, Any]:
        """Generate response based on recognized intent"""
        
        if intent == "submit_bug":
            return await self._handle_submit_bug_intent(entities, user_input)
        
        elif intent == "check_status":
            return await self._handle_check_status_intent(entities, user_input)
        
        elif intent == "get_help":
            return self._handle_help_intent()
        
        elif intent == "search_bugs":
            return await self._handle_search_bugs_intent(entities, user_input)
        
        elif intent == "configure":
            return self._handle_configure_intent(entities, user_input)
        
        elif intent == "analyze_text":
            return await self._handle_analyze_text_intent(user_input)
        
        elif intent == "log_monitor":
            return await self._handle_log_monitor_intent(user_input)
        
        else:
            return await self._handle_general_intent(user_input)
    
    async def _handle_submit_bug_intent(self, entities: Dict[str, List[str]], user_input: str) -> Dict[str, Any]:
        """Handle bug submission intent"""
        
        # Extract bug information from user input
        bug_info = self._extract_bug_info_from_text(user_input)
        
        if bug_info["title"] or bug_info["description"]:
            return {
                "content": """I can help you submit a bug report! I've extracted some information from your message:

📋 **Extracted Information:**
""" + (f"• **Title:** {bug_info['title']}\n" if bug_info['title'] else "") + \
(f"• **Description:** {bug_info['description'][:200]}{'...' if len(bug_info['description']) > 200 else ''}\n" if bug_info['description'] else "") + \
(f"• **Severity:** {', '.join(entities['severity_levels'])}\n" if entities['severity_levels'] else "") + \
(f"• **Components:** {', '.join(entities['components'])}\n" if entities['components'] else "") + \
"""
🚀 **Next Steps:**
1. Go to the **Bug Report** page to submit this formally
2. I can help fill in the details based on what you've told me
3. Or continue chatting to provide more details

Would you like me to guide you through the bug submission process?""",
                "metadata": {
                    "action": "bug_submission",
                    "extracted_info": bug_info,
                    "entities": entities
                }
            }
        else:
            return {
                "content": """I'd be happy to help you submit a bug report! 

To get started, please provide:
• A brief title describing the issue
• Description of what's happening
• Steps to reproduce (if applicable)
• What you expected vs. what actually happened

You can describe it in natural language, and I'll help organize the information for submission.""",
                "metadata": {"action": "bug_submission_prompt"}
            }
    
    async def _handle_check_status_intent(self, entities: Dict[str, List[str]], user_input: str) -> Dict[str, Any]:
        """Handle status check intent"""
        
        if entities["bug_ids"]:
            bug_ids = entities["bug_ids"]
            return {
                "content": f"""I'll help you check the status of these bugs: {', '.join(bug_ids)}

📊 **Status Check Options:**
1. **Dashboard View** - See all bugs in a visual dashboard
2. **Individual Lookup** - Get detailed status for specific bugs
3. **Search & Filter** - Find bugs by criteria

Since I don't have direct access to the bug database in chat mode, please:
• Visit the **Dashboard** page for a comprehensive view
• Or use the **Bug Report** page to search for specific issues

Would you like me to guide you to the right page?""",
                "metadata": {
                    "action": "status_check",
                    "bug_ids": bug_ids
                }
            }
        else:
            return {
                "content": """I can help you check bug status! 

🔍 **What to Check:**
• Provide a bug ID (like BUG-123 or ISSUE-456)
• Or describe the bug you're looking for
• Or visit the **Dashboard** for an overview of all bugs

What specific bug or issue would you like to check on?""",
                "metadata": {"action": "status_check_prompt"}
            }
    
    def _handle_help_intent(self) -> Dict[str, Any]:
        """Handle help request"""
        return {
            "content": """# 🤖 Bug Triage Assistant Help

I can help you with various tasks:

## 🐛 **Bug Management**
- **"Submit a bug report"** - Guide you through reporting issues
- **"Check status of BUG-123"** - Look up specific bug status
- **"Search for payment bugs"** - Find issues by keyword

## ⚙️ **Configuration** 
- **"Configure Ollama"** - Set up AI model settings
- **"Setup Jira integration"** - Connect to Jira for ticket creation
- **"Change settings"** - Modify system preferences

## 🔍 **Analysis**
- **"Analyze this bug report"** - Get AI insights on severity/classification
- **"What severity is this?"** - Classify issue importance
- **"Who should handle this?"** - Get engineer assignment suggestions

## 📊 **Navigation**
- **Dashboard** - View all bugs and system status
- **Bug Report** - Submit new issues or search existing ones
- **Configuration** - Manage system settings

Just ask me anything in natural language! I'll understand and help you accomplish your goal.""",
            "metadata": {"action": "help"}
        }
    
    async def _handle_search_bugs_intent(self, entities: Dict[str, List[str]], user_input: str) -> Dict[str, Any]:
        """Handle bug search intent"""
        search_terms = []
        
        # Extract search terms
        if entities["components"]:
            search_terms.extend(entities["components"])
        if entities["severity_levels"]:
            search_terms.extend(entities["severity_levels"])
        
        # Extract other potential search terms
        words = user_input.lower().split()
        technical_terms = ["crash", "error", "timeout", "login", "payment", "database", "api", "ui", "performance"]
        for word in words:
            if word in technical_terms and word not in search_terms:
                search_terms.append(word)
        
        search_query = " ".join(search_terms) if search_terms else "all bugs"
        
        return {
            "content": f"""🔍 **Bug Search**

I'll help you search for bugs related to: **{search_query}**

**Search Options:**
1. **Dashboard** - Use the search and filter features
2. **Bug Report Page** - Advanced search capabilities  
3. **AI Analysis** - I can analyze patterns if you describe what you're looking for

**Suggested Search Terms:**
• **Components:** {', '.join(entities['components']) if entities['components'] else 'frontend, backend, database, api'}
• **Severity:** {', '.join(entities['severity_levels']) if entities['severity_levels'] else 'critical, high, medium, low'}

Would you like me to guide you to the search interface, or do you want to refine your search criteria first?""",
            "metadata": {
                "action": "search_bugs",
                "search_terms": search_terms,
                "entities": entities
            }
        }
    
    def _handle_configure_intent(self, entities: Dict[str, List[str]], user_input: str) -> Dict[str, Any]:
        """Handle configuration intent"""
        config_type = None
        
        if "ollama" in user_input.lower():
            config_type = "ollama"
        elif "jira" in user_input.lower():
            config_type = "jira"
        elif "redis" in user_input.lower():
            config_type = "redis"
        
        if config_type:
            return {
                "content": f"""⚙️ **{config_type.title()} Configuration**

I'll help you configure {config_type.title()}! 

**Configuration Options:**
• **Go to Configuration Page** - Interactive setup forms
• **Chat-based Setup** - I can guide you through the process here
• **Import/Export** - Share configurations between environments

**What {config_type.title()} settings do you need help with?**
{'• Server URL, username, API token, project settings' if config_type == 'jira' else ''}
{'• Host, port, model selection, timeout settings' if config_type == 'ollama' else ''}
{'• Host, port, database, authentication' if config_type == 'redis' else ''}

Visit the **Configuration** page for the easiest setup experience!""",
                "metadata": {
                    "action": "configure",
                    "config_type": config_type
                }
            }
        else:
            return {
                "content": """⚙️ **System Configuration**

I can help you configure various system components:

**Available Configurations:**
• **Ollama Server** - AI model settings and connection
• **Jira Integration** - Connect to Jira for ticket management  
• **Redis** - Data storage and caching configuration
• **UI Settings** - Interface preferences and behavior

**Quick Setup:**
Visit the **Configuration** page for interactive setup forms, or tell me specifically what you'd like to configure (e.g., "setup Ollama" or "configure Jira").

What would you like to configure?""",
                "metadata": {"action": "configure_general"}
            }
    
    async def _handle_log_monitor_intent(self, user_input: str) -> Dict[str, Any]:
        """Handle log monitor and issue summarization queries"""
        try:
            # Get log monitor service
            log_monitor = self.services.get('log_monitor')
            
            if not log_monitor:
                return {
                    "content": """⚠️ Log Monitor service is not currently available.

The Log Monitor tracks errors and issues from application logs. Please check:
• Service Status in the sidebar
• Configuration page to ensure proper setup
• System logs for any initialization errors

Alternatively, you can view Draft Issues directly on the Dashboard page.""",
                    "metadata": {"action": "log_monitor_unavailable"}
                }
            
            # Get issues from the datastore
            try:
                from web_ui.models.database import DraftIssueDatabase
                db = DraftIssueDatabase()
                
                # Get all draft issues
                all_issues = db.get_draft_issues(limit=1000)  # Get up to 1000 issues
                
                if not all_issues:
                    return {
                        "content": """📊 **Log Monitor Summary**

✅ No issues detected yet!

The Log Monitor is running and watching your application logs. It will automatically:
• Detect errors and exceptions
• Create draft issues for review
• Group similar issues together
• Suggest severity levels and assignments

Check back later or visit the **Draft Issues** page for real-time updates.""",
                        "metadata": {"action": "log_monitor_empty"}
                    }
                
                # Sort by severity and recent activity
                from web_ui.models.chroma_datastore import IssueSeverity, IssueStatus
                
                # Convert to list if it's a tuple
                if isinstance(all_issues, tuple):
                    issue_list = all_issues[0] if len(all_issues) > 0 else []
                elif isinstance(all_issues, list) and len(all_issues) > 0 and isinstance(all_issues[0], tuple):
                    # If it's a list of tuples (issue, score), extract just issues
                    issue_list = [item[0] if isinstance(item, tuple) else item for item in all_issues]
                else:
                    issue_list = all_issues
                
                # Group by severity
                severity_counts = {}
                status_counts = {}
                recent_issues = []
                
                for issue in issue_list:
                    # Count by severity
                    sev = str(issue.severity.value if hasattr(issue.severity, 'value') else issue.severity)
                    severity_counts[sev] = severity_counts.get(sev, 0) + 1
                    
                    # Count by status
                    status = str(issue.status.value if hasattr(issue.status, 'value') else issue.status)
                    status_counts[status] = status_counts.get(status, 0) + 1
                    
                    # Collect recent issues (top 5)
                    if len(recent_issues) < 5:
                        recent_issues.append(issue)
                
                # Build response
                total = len(issue_list)
                
                response_parts = [
                    "# 📊 Log Monitor Summary\n",
                    f"**Total Issues Detected:** {total}\n\n",
                    "## Severity Breakdown\n"
                ]
                
                for severity in ["Critical", "High", "Major", "Medium", "Low", "Minor"]:
                    count = severity_counts.get(severity, 0)
                    if count > 0:
                        icon = "🔴" if severity in ["Critical", "High"] else "🟡" if severity == "Major" else "🟢"
                        response_parts.append(f"• {icon} **{severity}:** {count} issue{'s' if count != 1 else ''}\n")
                
                response_parts.append("\n## Status Overview\n")
                for status, count in status_counts.items():
                    response_parts.append(f"• **{status}:** {count}\n")
                
                if recent_issues:
                    response_parts.append("\n## Recent Issues (Top 5)\n")
                    for i, issue in enumerate(recent_issues, 1):
                        sev_icon = "🔴" if str(issue.severity.value if hasattr(issue.severity, 'value') else issue.severity) in ["Critical", "High"] else "🟡"
                        response_parts.append(
                            f"**{i}. {issue.title}**\n"
                            f"   {sev_icon} Severity: {issue.severity.value if hasattr(issue.severity, 'value') else issue.severity} | "
                            f"Status: {issue.status.value if hasattr(issue.status, 'value') else issue.status}\n"
                            f"   First seen: {issue.first_seen[:19] if len(issue.first_seen) > 19 else issue.first_seen}\n\n"
                        )
                
                response_parts.append("\n---\n")
                response_parts.append("💡 **Tip:** Visit the **Draft Issues** page to view all details and take action on these issues.")
                
                return {
                    "content": "".join(response_parts),
                    "metadata": {
                        "action": "log_monitor_summary",
                        "total_issues": total,
                        "severity_counts": severity_counts,
                        "status_counts": status_counts
                    }
                }
                
            except Exception as e:
                logger.error(f"Error fetching log monitor data: {e}")
                return {
                    "content": f"""⚠️ I encountered an error while fetching log monitor data:

`{str(e)}`

Please try:
• Visiting the **Draft Issues** page directly
• Checking the system logs for details
• Ensuring the database is accessible""",
                    "metadata": {"action": "log_monitor_error", "error": str(e)}
                }
                
        except Exception as e:
            logger.error(f"Error in log monitor intent handler: {e}")
            return {
                "content": f"Sorry, I encountered an unexpected error: {str(e)}",
                "metadata": {"action": "error", "error": str(e)}
            }
    
    async def _handle_analyze_text_intent(self, user_input: str) -> Dict[str, Any]:
        """Handle text analysis intent"""
        
        # Try to extract the text to analyze
        analyze_markers = ["analyze this:", "classify this:", "what is this:", "severity of:"]
        text_to_analyze = user_input
        
        for marker in analyze_markers:
            if marker in user_input.lower():
                text_to_analyze = user_input.lower().split(marker, 1)[-1].strip()
                break
        
        # Simple analysis without calling external services
        analysis = self._perform_simple_analysis(text_to_analyze)
        
        return {
            "content": f"""🔍 **Text Analysis Results**

**Analyzed Text:** {text_to_analyze[:200]}{'...' if len(text_to_analyze) > 200 else ''}

**Quick Analysis:**
• **Likely Category:** {analysis['category']}
• **Estimated Severity:** {analysis['severity']}
• **Key Components:** {', '.join(analysis['components'])}
• **Urgency Indicators:** {', '.join(analysis['urgency']) if analysis['urgency'] else 'None detected'}

**🚀 For Complete Analysis:**
Submit this as a bug report for full AI-powered analysis including:
• Detailed severity prediction
• Engineer assignment recommendations
• Component impact assessment
• Processing workflow execution

Would you like to submit this for complete analysis?""",
            "metadata": {
                "action": "analyze_text",
                "analysis": analysis,
                "original_text": text_to_analyze
            }
        }
    
    async def _handle_general_intent(self, user_input: str) -> Dict[str, Any]:
        """Handle general conversation"""
        
        # Use Ollama if available for more sophisticated responses
        if self.config.ollama.enabled:
            try:
                ollama_response = await self._query_ollama(user_input)
                return {
                    "content": ollama_response,
                    "metadata": {"source": "ollama"}
                }
            except Exception as e:
                logger.warning(f"Ollama query failed: {e}")
        
        # Fallback to rule-based response
        keywords_help = ["help", "what", "how", "can", "do"]
        if any(word in user_input.lower() for word in keywords_help):
            return {
                "content": """I'm here to help with bug triage and management! 

**I can assist with:**
• Submitting and tracking bug reports
• Analyzing bug severity and classification  
• Configuring system settings (Ollama, Jira, etc.)
• Searching and managing existing issues

**Try asking:**
• "Submit a bug report about login issues"
• "Check status of BUG-123"
• "Configure Ollama settings"
• "Search for database bugs"

What would you like to do?""",
                "metadata": {"action": "general_help"}
            }
        else:
            return {
                "content": """I understand you're asking about something, but I'm not sure exactly what you need help with.

**I specialize in:**
🐛 Bug report management and analysis
⚙️ System configuration (Ollama, Jira, Redis)
🔍 Searching and tracking issues
📊 Bug severity analysis and classification

Could you rephrase your question or let me know what specific task you'd like help with?""",
                "metadata": {"action": "clarification_needed"}
            }
    
    def _extract_bug_info_from_text(self, text: str) -> Dict[str, str]:
        """Extract bug information from natural language text"""
        
        # Simple extraction patterns
        title_patterns = [
            r"bug[:\s]+(.+?)(?:\.|$)",
            r"issue[:\s]+(.+?)(?:\.|$)",
            r"problem[:\s]+(.+?)(?:\.|$)"
        ]
        
        description_text = text
        title = ""
        
        # Try to extract title
        for pattern in title_patterns:
            match = re.search(pattern, text.lower())
            if match:
                title = match.group(1).strip()
                break
        
        # If no specific title found, use first sentence
        if not title:
            sentences = text.split('.')
            if sentences:
                title = sentences[0].strip()[:100]
        
        return {
            "title": title,
            "description": description_text,
            "extracted_at": datetime.now().isoformat()
        }
    
    def _perform_simple_analysis(self, text: str) -> Dict[str, Any]:
        """Perform simple rule-based analysis"""
        text_lower = text.lower()
        
        # Category detection
        category_keywords = {
            "crash": ["crash", "segfault", "core dump", "fatal", "abort"],
            "performance": ["slow", "timeout", "lag", "performance", "hang"],
            "ui": ["button", "display", "interface", "ui", "frontend", "visual"],
            "database": ["database", "db", "sql", "query", "table"],
            "network": ["network", "connection", "socket", "http", "api"],
            "security": ["security", "auth", "login", "password", "token"]
        }
        
        category = "general"
        for cat, keywords in category_keywords.items():
            if any(keyword in text_lower for keyword in keywords):
                category = cat
                break
        
        # Severity detection
        severity_keywords = {
            "critical": ["critical", "production", "outage", "down", "urgent"],
            "high": ["high", "important", "blocking", "severe"],
            "medium": ["medium", "moderate"],
            "low": ["low", "minor", "cosmetic", "enhancement"]
        }
        
        severity = "medium"
        for sev, keywords in severity_keywords.items():
            if any(keyword in text_lower for keyword in keywords):
                severity = sev
                break
        
        # Component detection
        components = []
        component_keywords = ["database", "frontend", "backend", "api", "ui", "auth", "payment", "network"]
        for comp in component_keywords:
            if comp in text_lower:
                components.append(comp)
        
        # Urgency indicators
        urgency_keywords = ["urgent", "asap", "immediate", "emergency", "production"]
        urgency = [word for word in urgency_keywords if word in text_lower]
        
        return {
            "category": category,
            "severity": severity,
            "components": components or ["general"],
            "urgency": urgency
        }
    
    async def _query_ollama(self, prompt: str) -> str:
        """Query Ollama for sophisticated responses"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.config.get_ollama_url()}/api/generate",
                    json={
                        "model": self.config.ollama.model,
                        "prompt": f"You are a helpful bug triage assistant. User question: {prompt}",
                        "stream": False
                    },
                    timeout=self.config.ollama.timeout
                )
                
                if response.status_code == 200:
                    result = response.json()
                    return result.get("response", "I'm sorry, I couldn't process that request.")
                else:
                    return "I'm currently unable to access the AI model. Please try again later."
                    
        except Exception as e:
            logger.error(f"Ollama query failed: {e}")
            return "I'm having trouble connecting to the AI model right now."
    
    def get_session_history(self, session_id: str) -> List[Dict[str, Any]]:
        """Get chat history for a session"""
        session = self.get_session(session_id)
        if not session:
            return []
        
        return [
            {
                "role": msg.role,
                "content": msg.content,
                "timestamp": msg.timestamp.isoformat(),
                "metadata": msg.metadata or {}
            }
            for msg in session.messages
        ]
    
    def clear_session(self, session_id: str) -> bool:
        """Clear chat session history"""
        if session_id in self.sessions:
            del self.sessions[session_id]
            return True
        return False
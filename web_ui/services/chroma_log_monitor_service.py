"""
Enhanced Log Monitor Service with Chroma DB Integration
Real-time log monitoring with semantic error detection and vector-based similarity search
"""

import os
import re
import time
import json
import hashlib
import logging
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Set, Tuple, Any
from dataclasses import dataclass
from pathlib import Path
from threading import Thread, Event
from queue import Queue, Empty

# Watchdog imports for file monitoring
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

# Internal imports
from web_ui.models.chroma_datastore import ChromaDataStore, DraftIssue, ErrorContext, RootCauseAnalysis, AuditLog
from web_ui.models.chroma_datastore import IssuePriority, IssueSeverity, IssueStatus
from web_ui.services.ollama_service import OllamaService
from web_ui.services.mcp_service import MCPService
from web_ui.config.app_config import LogMonitorConfig, OllamaConfig, MCPConfig
import os

logfilename = os.path.join("logs", "web_ui-chroma_log_monitor_service.log")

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


@dataclass
class LogEvent:
    """Represents a detected log event"""
    timestamp: datetime
    level: str
    message: str
    file_path: str
    line_number: Optional[int] = None
    context: Optional[Dict[str, Any]] = None
    hash_signature: str = ""
    
    def __post_init__(self):
        if not self.hash_signature:
            # Create unique hash for deduplication
            content = f"{self.level}:{self.message}:{self.file_path}"
            self.hash_signature = hashlib.md5(content.encode()).hexdigest()


@dataclass
class DeduplicationEntry:
    """Track seen errors for deduplication"""
    first_seen: datetime
    last_seen: datetime
    count: int
    log_event: LogEvent


class EnhancedErrorTriageAgent:
    """AI-powered error analysis with semantic similarity search using Chroma DB"""
    
    def __init__(self, ollama_service: OllamaService, mcp_service: MCPService, datastore: ChromaDataStore):
        self.ollama_service = ollama_service
        self.mcp_service = mcp_service
        self.datastore = datastore
        self.error_patterns = self._load_error_patterns()
        
    def _load_error_patterns(self) -> Dict[str, Dict[str, Any]]:
        """Load known error patterns for classification"""
        return {
            "database_connection": {
                "patterns": [
                    r"connection.*refused",
                    r"database.*not.*found",
                    r"connection.*timeout",
                    r"sqlalchemy.*error"
                ],
                "severity": "high",
                "category": "database",
                "common_causes": ["Database service down", "Network issues", "Authentication problems"]
            },
            "memory_error": {
                "patterns": [
                    r"out.*of.*memory",
                    r"memory.*error",
                    r"allocation.*failed"
                ],
                "severity": "critical",
                "category": "system",
                "common_causes": ["Memory leak", "Insufficient resources", "Large data processing"]
            },
            "file_not_found": {
                "patterns": [
                    r"file.*not.*found",
                    r"no.*such.*file",
                    r"path.*does.*not.*exist"
                ],
                "severity": "medium",
                "category": "filesystem",
                "common_causes": ["Missing configuration", "Deployment issue", "Path misconfiguration"]
            },
            "permission_denied": {
                "patterns": [
                    r"permission.*denied",
                    r"access.*denied",
                    r"forbidden"
                ],
                "severity": "medium",
                "category": "security",
                "common_causes": ["File permissions", "User access rights", "Security configuration"]
            },
            "api_error": {
                "patterns": [
                    r"http.*error.*[45]\d\d",
                    r"api.*timeout",
                    r"request.*failed"
                ],
                "severity": "high",
                "category": "integration",
                "common_causes": ["External service down", "API rate limiting", "Authentication issues"]
            }
        }
    
    async def analyze_error(self, log_event: LogEvent) -> Tuple[ErrorContext, RootCauseAnalysis]:
        """Perform comprehensive error analysis with semantic similarity search"""
        
        # Extract error information
        error_context = ErrorContext(
            timestamp=log_event.timestamp.isoformat(),
            log_file=log_event.file_path,
            line_number=log_event.line_number or 0,
            log_level=log_event.level,
            message=log_event.message,
            stack_trace=self._extract_stack_trace(log_event),
            preceding_lines=[],
            following_lines=[]
        )
        
        # Find similar errors using semantic search
        similar_errors = self.datastore.find_similar_errors(error_context, limit=5)
        
        # Get root cause suggestions from past analyses
        rca_suggestions = self.datastore.get_root_cause_suggestions(log_event.message, limit=3)
        
        # Perform AI-powered root cause analysis with similarity context
        root_cause_analysis = await self._perform_enhanced_root_cause_analysis(
            log_event, error_context, similar_errors, rca_suggestions
        )
        
        return error_context, root_cause_analysis
    
    def _extract_stack_trace(self, log_event: LogEvent) -> Optional[str]:
        """Extract stack trace if present"""
        stack_patterns = [
            r"Traceback.*:",
            r"Stack trace:",
            r"at.*\(.*:\d+\)"
        ]
        
        for pattern in stack_patterns:
            if re.search(pattern, log_event.message, re.IGNORECASE | re.DOTALL):
                return log_event.message
        
        return None
    
    async def _perform_enhanced_root_cause_analysis(self, log_event: LogEvent, error_context: ErrorContext, 
                                                  similar_errors: List[Tuple[int, float]], 
                                                  rca_suggestions: List[Tuple[RootCauseAnalysis, float]]) -> RootCauseAnalysis:
        """Enhanced root cause analysis using AI and semantic similarity"""
        
        # Build context from similar errors
        similar_context = ""
        if similar_errors:
            similar_context = "\\n\\nSimilar past errors:\\n"
            for issue_id, similarity_score in similar_errors[:3]:
                if similarity_score > 0.7:  # High similarity threshold
                    similar_issue = self.datastore.get_draft_issue(issue_id)
                    if similar_issue and similar_issue.root_cause_analysis:
                        similar_context += f"- Issue #{issue_id} (similarity: {similarity_score:.2f}): {similar_issue.root_cause_analysis.likely_cause}\\n"
        
        # Build context from RCA suggestions
        rca_context = ""
        if rca_suggestions:
            rca_context = "\\n\\nRelevant past root cause analyses:\\n"
            for rca, similarity_score in rca_suggestions[:2]:
                if similarity_score > 0.6:
                    rca_context += f"- Likely cause (confidence: {rca.confidence_score:.2f}): {rca.likely_cause}\\n"
                    if rca.suggested_fix:
                        rca_context += f"  Suggested fix: {rca.suggested_fix}\\n"
        
        # Enhanced analysis prompt with similarity context
        analysis_prompt = f"""
        Analyze this error and provide enhanced root cause analysis using historical context:
        
        Error Details:
        - Message: {log_event.message}
        - File: {log_event.file_path}
        - Level: {log_event.level}
        - Timestamp: {log_event.timestamp}
        
        {similar_context}
        {rca_context}
        
        Based on the error details and similar past incidents, provide:
        1. Most likely root cause (be specific)
        2. Confidence level (0.0-1.0) based on similarity to past cases
        3. Suggested immediate fix (actionable steps)
        4. Affected components (system parts that might be impacted)
        5. Similar issues patterns (if any recurring themes)
        
        Format as JSON with keys: likely_cause, confidence_score, suggested_fix, affected_components, similar_issues_patterns
        """
        
        try:
            # Get AI analysis
            ai_response = await self.ollama_service.generate_text(analysis_prompt, "llama3.2")
            
            # Parse AI response
            ai_analysis = self._parse_ai_analysis(ai_response.get("response", ""))
            
            # Enhance confidence score based on similarity matches
            base_confidence = ai_analysis.get("confidence_score", 0.5)
            similarity_bonus = 0.0
            
            if similar_errors:
                # Boost confidence if we have high-similarity matches
                max_similarity = max(score for _, score in similar_errors[:3])
                similarity_bonus = min(0.3, max_similarity * 0.3)
            
            enhanced_confidence = min(1.0, base_confidence + similarity_bonus)
            
            # Collect affected components from similar issues
            affected_components = set(ai_analysis.get("affected_components", []))
            for issue_id, score in similar_errors[:2]:
                if score > 0.7:
                    similar_issue = self.datastore.get_draft_issue(issue_id)
                    if similar_issue and similar_issue.root_cause_analysis:
                        affected_components.update(similar_issue.root_cause_analysis.affected_components)
            
            return RootCauseAnalysis(
                likely_cause=ai_analysis.get("likely_cause", "Analysis based on similar incidents"),
                confidence_score=enhanced_confidence,
                suggested_fix=ai_analysis.get("suggested_fix", "Review similar cases and apply proven solutions"),
                affected_components=list(affected_components),
                similar_issues=[f"Issue #{issue_id}" for issue_id, score in similar_errors[:3] if score > 0.6]
            )
            
        except Exception as e:
            logger.error(f"Enhanced AI analysis failed: {e}")
            
            # Fallback: use pattern matching and similarity data
            return self._fallback_analysis(log_event, similar_errors, rca_suggestions)
    
    def _fallback_analysis(self, log_event: LogEvent, similar_errors: List[Tuple[int, float]], 
                          rca_suggestions: List[Tuple[RootCauseAnalysis, float]]) -> RootCauseAnalysis:
        """Fallback analysis using pattern matching and similarity data"""
        
        # Pattern-based analysis
        likely_cause = "Unknown error - requires manual investigation"
        confidence = 0.3
        suggested_fix = "Manual investigation required"
        affected_components = []
        
        # Check against known patterns
        for pattern_name, pattern_info in self.error_patterns.items():
            for pattern in pattern_info["patterns"]:
                if re.search(pattern, log_event.message, re.IGNORECASE):
                    likely_cause = f"{pattern_info['category'].title()} issue - {pattern_info['common_causes'][0]}"
                    confidence = 0.6
                    suggested_fix = f"Check {pattern_info['category']} configuration and service status"
                    affected_components = [pattern_info['category']]
                    break
        
        # Enhance with similarity data
        if rca_suggestions and rca_suggestions[0][1] > 0.7:
            best_rca, similarity_score = rca_suggestions[0]
            likely_cause = f"Similar to past case: {best_rca.likely_cause}"
            confidence = min(1.0, confidence + similarity_score * 0.3)
            if best_rca.suggested_fix:
                suggested_fix = best_rca.suggested_fix
        
        return RootCauseAnalysis(
            likely_cause=likely_cause,
            confidence_score=confidence,
            suggested_fix=suggested_fix,
            affected_components=affected_components,
            similar_issues=[f"Issue #{issue_id}" for issue_id, score in similar_errors[:3] if score > 0.5]
        )
    
    def _parse_ai_analysis(self, ai_response: str) -> Dict[str, Any]:
        """Parse AI analysis response"""
        try:
            # Try to extract JSON from response
            json_start = ai_response.find('{')
            json_end = ai_response.rfind('}') + 1
            
            if json_start >= 0 and json_end > json_start:
                json_str = ai_response[json_start:json_end]
                return json.loads(json_str)
            else:
                # Fallback parsing
                return {
                    "likely_cause": ai_response[:200],
                    "confidence_score": 0.5,
                    "suggested_fix": "Review error details",
                    "affected_components": [],
                    "similar_issues_patterns": []
                }
        except Exception as e:
            logger.warning(f"Failed to parse AI analysis: {e}")
            return {
                "likely_cause": "Parsing failed",
                "confidence_score": 0.1,
                "suggested_fix": "Manual analysis required",
                "affected_components": [],
                "similar_issues_patterns": []
            }
    
    def calculate_priority_severity(self, error_context: ErrorContext, root_cause_analysis: RootCauseAnalysis) -> Tuple[IssuePriority, IssueSeverity]:
        """Calculate recommended priority and severity with enhanced logic"""
        
        # Base severity on error level and confidence
        severity_score = 0
        
        # Log level scoring
        level_scores = {
            "CRITICAL": 10,
            "FATAL": 10,
            "ERROR": 7,
            "WARN": 4,
            "WARNING": 4,
            "INFO": 2
        }
        
        severity_score += level_scores.get(error_context.log_level.upper(), 3)
        
        # Confidence adjustment (higher confidence = higher severity)
        confidence_adjustment = root_cause_analysis.confidence_score
        severity_score = int(severity_score * (0.7 + confidence_adjustment * 0.3))
        
        # Similarity bonus (if we have similar past issues, it's likely more severe)
        if root_cause_analysis.similar_issues:
            severity_score += min(2, len(root_cause_analysis.similar_issues))
        
        # Map to severity and priority levels
        if severity_score >= 12:
            severity = IssueSeverity.BLOCKER
            priority = IssuePriority.CRITICAL
        elif severity_score >= 9:
            severity = IssueSeverity.CRITICAL
            priority = IssuePriority.HIGH
        elif severity_score >= 6:
            severity = IssueSeverity.MAJOR
            priority = IssuePriority.MEDIUM
        elif severity_score >= 3:
            severity = IssueSeverity.MINOR
            priority = IssuePriority.LOW
        else:
            severity = IssueSeverity.TRIVIAL
            priority = IssuePriority.LOW
        
        return priority, severity


class LogFileMonitor(FileSystemEventHandler):
    """Monitor log files for changes and detect errors"""
    
    def __init__(self, log_monitor_service):
        self.log_monitor = log_monitor_service
        
    def on_modified(self, event):
        """Handle file modification events"""
        if event.is_directory:
            return
            
        file_path = event.src_path
        
        # Check if file matches monitoring patterns
        if self.log_monitor._should_monitor_file(file_path):
            self.log_monitor.event_queue.put(('file_modified', file_path))
    
    def on_created(self, event):
        """Handle file creation events"""
        if event.is_directory:
            return
            
        file_path = event.src_path
        
        if self.log_monitor._should_monitor_file(file_path):
            self.log_monitor.event_queue.put(('file_created', file_path))


class ChromaLogMonitorService:
    """Enhanced log monitoring service with Chroma DB vector search capabilities"""
    
    def __init__(self, config_path: Optional[str] = None, chroma_db_path: str = "chroma_data"):
        # Initialize config with default values
        self.config = LogMonitorConfig()
        
        # Initialize Chroma DB datastore
        self.datastore = ChromaDataStore(chroma_db_path)
        
        # Create service configs
        self.ollama_service = OllamaService(OllamaConfig())
        self.mcp_service = MCPService(MCPConfig())
        self.triage_agent = EnhancedErrorTriageAgent(self.ollama_service, self.mcp_service, self.datastore)
        
        # Service state
        self.is_running = False
        self.stop_event = Event()
        self.event_queue = Queue()
        self.observer = Observer()
        self.monitor_thread = None
        
        # Deduplication tracking (still needed for real-time processing)
        self.seen_errors: Dict[str, DeduplicationEntry] = {}
        self.dedup_cleanup_interval = 3600  # 1 hour
        self.last_dedup_cleanup = time.time()
        
        # File monitoring state
        self.file_positions = {}
        self.monitored_files = set()
        
        logger.info("Enhanced Chroma Log Monitor Service initialized")
    
    def start(self):
        """Start the enhanced log monitoring service"""
        if self.is_running:
            logger.warning("Enhanced Log Monitor Service already running")
            return
        
        logger.info("Starting Enhanced Log Monitor Service with Chroma DB...")
        
        try:
            # Start file system observer
            self._setup_file_monitoring()
            
            # Start monitoring thread
            self.monitor_thread = Thread(target=self._monitoring_loop, daemon=True)
            self.monitor_thread.start()
            
            self.is_running = True
            logger.info("Enhanced Log Monitor Service started successfully")
            
        except Exception as e:
            logger.error(f"Failed to start Enhanced Log Monitor Service: {e}")
            raise
    
    def stop(self):
        """Stop the log monitoring service"""
        if not self.is_running:
            return
        
        logger.info("Stopping Enhanced Log Monitor Service...")
        
        self.stop_event.set()
        self.is_running = False
        
        # Stop file system observer
        if self.observer.is_alive():
            self.observer.stop()
            self.observer.join()
        
        # Wait for monitoring thread
        if self.monitor_thread and self.monitor_thread.is_alive():
            self.monitor_thread.join(timeout=5)
        
        logger.info("Enhanced Log Monitor Service stopped")
    
    def _setup_file_monitoring(self):
        """Set up file system monitoring"""
        event_handler = LogFileMonitor(self)
        
        # Monitor each configured directory
        for directory in self.config.log_directories:
            if os.path.exists(directory):
                self.observer.schedule(event_handler, directory, recursive=True)
                logger.info(f"Monitoring directory: {directory}")
            else:
                logger.warning(f"Monitor directory does not exist: {directory}")
        
        self.observer.start()
        
        # Initial scan of existing files
        self._initial_file_scan()
    
    def _initial_file_scan(self):
        """Perform initial scan of existing log files"""
        for directory in self.config.log_directories:
            if not os.path.exists(directory):
                continue
                
            for root, dirs, files in os.walk(directory):
                for file in files:
                    file_path = os.path.join(root, file)
                    if self._should_monitor_file(file_path):
                        self.monitored_files.add(file_path)
                        # Initialize file position to end (only monitor new content)
                        try:
                            file_size = os.path.getsize(file_path)
                            self.file_positions[file_path] = file_size
                        except OSError:
                            self.file_positions[file_path] = 0
    
    def _should_monitor_file(self, file_path: str) -> bool:
        """Check if file should be monitored based on patterns"""
        file_name = os.path.basename(file_path)
        
        # Check include patterns
        for pattern in self.config.log_patterns:
            if re.search(pattern.replace('*', '.*'), file_name, re.IGNORECASE):
                return True
        
        return False
    
    def _monitoring_loop(self):
        """Main monitoring loop"""
        logger.info("Enhanced monitoring loop started")
        
        while not self.stop_event.is_set():
            try:
                # Process file system events
                self._process_events()
                
                # Periodic deduplication cleanup
                self._cleanup_deduplication_cache()
                
                # Brief sleep to prevent high CPU usage
                time.sleep(0.1)
                
            except Exception as e:
                logger.error(f"Error in enhanced monitoring loop: {e}")
                time.sleep(1)
    
    def _process_events(self):
        """Process file system events from queue"""
        try:
            while True:
                try:
                    event_type, file_path = self.event_queue.get_nowait()
                    
                    if event_type in ['file_modified', 'file_created']:
                        self._process_file_changes(file_path)
                    
                    self.event_queue.task_done()
                    
                except Empty:
                    break
                    
        except Exception as e:
            logger.error(f"Error processing events: {e}")
    
    def _process_file_changes(self, file_path: str):
        """Process changes in a log file"""
        try:
            # Get current file size
            current_size = os.path.getsize(file_path)
            last_position = self.file_positions.get(file_path, 0)
            
            # Check if file was truncated or rotated
            if current_size < last_position:
                last_position = 0
            
            # Read new content
            if current_size > last_position:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    f.seek(last_position)
                    new_content = f.read()
                    
                    # Update position
                    self.file_positions[file_path] = current_size
                    
                    # Process new log entries
                    self._process_log_content_sync(file_path, new_content)
                    
        except (OSError, IOError) as e:
            logger.warning(f"Failed to read file {file_path}: {e}")
    
    def _process_log_content_sync(self, file_path: str, content: str):
        """Synchronous wrapper for processing log content"""
        try:
            asyncio.run(self._process_log_content(file_path, content))
        except Exception as e:
            logger.error(f"Error processing log content: {e}")
    
    async def _process_log_content(self, file_path: str, content: str):
        """Process log content and detect errors with semantic analysis"""
        lines = content.strip().split('\n')
        
        for line_num, line in enumerate(lines, 1):
            if not line.strip():
                continue
            
            # Parse log entry
            log_event = self._parse_log_entry(line, file_path, line_num)
            
            if log_event and self._is_error_level(log_event.level):
                # Check deduplication (still needed for real-time processing)
                if self._should_process_error(log_event):
                    await self._handle_error_event(log_event)
    
    def _parse_log_entry(self, line: str, file_path: str, line_num: int) -> Optional[LogEvent]:
        """Parse a log entry into structured format"""
        
        # Common log patterns
        patterns = [
            # Standard format: timestamp level message
            r'(\d{4}-\d{2}-\d{2}[T\s]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?)\s+(\w+)\s+(.+)',
            # Python logging: level:logger:message
            r'(\w+):([^:]+):(.+)',
            # Simple format: [level] message
            r'\[(\w+)\]\s*(.+)',
            # Syslog format
            r'(\w+\s+\d+\s+\d{2}:\d{2}:\d{2})\s+\w+\s+(\w+):\s*(.+)'
        ]
        
        for pattern in patterns:
            match = re.match(pattern, line.strip())
            if match:
                groups = match.groups()
                
                if len(groups) == 3:
                    timestamp_str, level, message = groups
                    try:
                        timestamp = self._parse_timestamp(timestamp_str)
                    except:
                        timestamp = datetime.now()
                elif len(groups) == 2:
                    level, message = groups
                    timestamp = datetime.now()
                else:
                    continue
                
                return LogEvent(
                    timestamp=timestamp,
                    level=level.upper(),
                    message=message.strip(),
                    file_path=file_path,
                    line_number=line_num
                )
        
        # If no pattern matches, check if line contains error keywords
        error_keywords = ['error', 'exception', 'failed', 'critical', 'fatal']
        if any(keyword in line.lower() for keyword in error_keywords):
            return LogEvent(
                timestamp=datetime.now(),
                level="ERROR",
                message=line.strip(),
                file_path=file_path,
                line_number=line_num
            )
        
        return None
    
    def _parse_timestamp(self, timestamp_str: str) -> datetime:
        """Parse timestamp string into datetime object"""
        formats = [
            '%Y-%m-%d %H:%M:%S.%f',
            '%Y-%m-%d %H:%M:%S',
            '%Y-%m-%dT%H:%M:%S.%fZ',
            '%Y-%m-%dT%H:%M:%SZ',
            '%Y-%m-%dT%H:%M:%S.%f',
            '%Y-%m-%dT%H:%M:%S',
            '%b %d %H:%M:%S',
        ]
        
        for fmt in formats:
            try:
                return datetime.strptime(timestamp_str, fmt)
            except ValueError:
                continue
        
        return datetime.now()
    
    def _is_error_level(self, level: str) -> bool:
        """Check if log level indicates an error"""
        error_levels = {'ERROR', 'CRITICAL', 'FATAL', 'EXCEPTION'}
        return level.upper() in error_levels
    
    def _should_process_error(self, log_event: LogEvent) -> bool:
        """Check if error should be processed (deduplication logic)"""
        hash_key = log_event.hash_signature
        current_time = datetime.now()
        
        if hash_key in self.seen_errors:
            dedup_entry = self.seen_errors[hash_key]
            
            # Check if within deduplication window
            time_diff = (current_time - dedup_entry.last_seen).total_seconds()
            
            if time_diff < self.config.deduplication_window:
                # Update existing entry
                dedup_entry.last_seen = current_time
                dedup_entry.count += 1
                return False  # Skip processing
            else:
                # Outside window, process again
                dedup_entry.last_seen = current_time
                dedup_entry.count += 1
                return True
        else:
            # New error, add to tracking
            self.seen_errors[hash_key] = DeduplicationEntry(
                first_seen=current_time,
                last_seen=current_time,
                count=1,
                log_event=log_event
            )
            return True
    
    def _cleanup_deduplication_cache(self):
        """Clean up old entries from deduplication cache"""
        current_time = time.time()
        
        if current_time - self.last_dedup_cleanup > self.dedup_cleanup_interval:
            cutoff_time = datetime.now() - timedelta(seconds=self.config.deduplication_window * 2)
            
            # Remove old entries
            keys_to_remove = []
            for key, entry in self.seen_errors.items():
                if entry.last_seen < cutoff_time:
                    keys_to_remove.append(key)
            
            for key in keys_to_remove:
                del self.seen_errors[key]
            
            self.last_dedup_cleanup = current_time
            
            if keys_to_remove:
                logger.debug(f"Cleaned up {len(keys_to_remove)} old deduplication entries")
    
    async def _handle_error_event(self, log_event: LogEvent):
        """Handle detected error event with enhanced semantic analysis"""
        try:
            logger.info(f"Processing error with semantic analysis from {log_event.file_path}: {log_event.message[:100]}")
            
            # Perform enhanced error analysis with similarity search
            error_context, root_cause_analysis = await self.triage_agent.analyze_error(log_event)
            
            # Calculate priority and severity
            priority, severity = self.triage_agent.calculate_priority_severity(error_context, root_cause_analysis)
            
            # Create draft issue
            draft_issue = DraftIssue(
                error_hash=log_event.hash_signature,
                title=self._generate_issue_title(log_event, error_context),
                description=self._generate_enhanced_issue_description(log_event, error_context, root_cause_analysis),
                priority=priority,
                severity=severity,
                status=IssueStatus.DRAFT,
                error_context=error_context,
                root_cause_analysis=root_cause_analysis,
                first_seen=log_event.timestamp.isoformat(),
                last_seen=log_event.timestamp.isoformat(),
                created_at=datetime.now().isoformat(),
                updated_at=datetime.now().isoformat()
            )
            
            # Save to Chroma DB (with vector embeddings)
            issue_id = self.datastore.create_draft_issue(draft_issue)
            
            # Trigger alert
            await self._trigger_enhanced_alert(draft_issue, str(issue_id))
            
            logger.info(f"Created draft issue {issue_id} with semantic analysis: {log_event.message[:50]}...")
            
        except Exception as e:
            logger.error(f"Failed to handle error event: {e}")
    
    def _generate_issue_title(self, log_event: LogEvent, error_context: ErrorContext) -> str:
        """Generate concise issue title"""
        file_name = os.path.basename(log_event.file_path)
        
        # Truncate message for title
        message_snippet = log_event.message[:50].strip()
        if len(log_event.message) > 50:
            message_snippet += "..."
        
        return f"{log_event.level} in {file_name}: {message_snippet}"
    
    def _generate_enhanced_issue_description(self, log_event: LogEvent, error_context: ErrorContext, 
                                           root_cause_analysis: RootCauseAnalysis) -> str:
        """Generate detailed issue description with similarity insights"""
        
        # Base description
        description = f"""
## Error Summary
**Level:** {log_event.level}
**Timestamp:** {log_event.timestamp.strftime('%Y-%m-%d %H:%M:%S')}
**File:** {log_event.file_path}
**Line:** {log_event.line_number or 'N/A'}

## Error Details
**Message:** {log_event.message}

## Enhanced Root Cause Analysis
**Likely Cause:** {root_cause_analysis.likely_cause}
**Confidence Score:** {root_cause_analysis.confidence_score:.2f}

## Suggested Fix
{root_cause_analysis.suggested_fix or 'No specific fix suggested'}

## Affected Components
{', '.join(root_cause_analysis.affected_components) if root_cause_analysis.affected_components else 'Unknown'}
"""
        
        # Add similar issues section if available
        if root_cause_analysis.similar_issues:
            description += f"""
## Similar Past Issues
{chr(10).join(f'- {issue}' for issue in root_cause_analysis.similar_issues)}
"""
        
        # Add technical details
        description += f"""
## Stack Trace
{error_context.stack_trace or 'No stack trace available'}

## Environment Information
- Log File: {log_event.file_path}
- Log Level: {log_event.level}
- Detection Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
- Hash Signature: {log_event.hash_signature}
- Semantic Analysis: Enabled with vector similarity matching
"""
        
        return description.strip()
    
    async def _trigger_enhanced_alert(self, draft_issue: DraftIssue, issue_id: str):
        """Trigger enhanced alert with similarity context"""
        try:
            alert_message = f"ENHANCED ALERT: New issue created - ID: {issue_id}, Title: {draft_issue.title}"
            
            # Add similarity context to alert
            if draft_issue.root_cause_analysis and draft_issue.root_cause_analysis.similar_issues:
                alert_message += f" | Similar to: {', '.join(draft_issue.root_cause_analysis.similar_issues[:2])}"
            
            logger.info(alert_message)
            
            # Future: Enhanced notifications with similarity insights
            
        except Exception as e:
            logger.error(f"Failed to trigger enhanced alert: {e}")
    
    async def connect(self) -> bool:
        """Connect and start the enhanced log monitoring service"""
        try:
            self.start()
            return True
        except Exception as e:
            logger.error(f"Failed to connect enhanced log monitor service: {e}")
            return False
    
    def get_service_status(self) -> Dict[str, Any]:
        """Get current service status with Chroma DB stats"""
        chroma_stats = self.datastore.get_statistics()
        
        return {
            "is_running": self.is_running,
            "monitored_directories": self.config.log_directories,
            "monitored_files_count": len(self.monitored_files),
            "deduplication_entries": len(self.seen_errors),
            "queue_size": self.event_queue.qsize(),
            "file_positions_tracked": len(self.file_positions),
            "chroma_stats": chroma_stats,
            "vector_search_enabled": True,
            "embedding_model": "all-MiniLM-L6-v2"
        }
    
    def search_similar_issues(self, query: str, limit: int = 10) -> List[Tuple[DraftIssue, float]]:
        """Search for similar issues using semantic similarity"""
        return self.datastore.search_draft_issues(query, limit)
    
    def get_root_cause_insights(self, error_description: str, limit: int = 5) -> List[Tuple[RootCauseAnalysis, float]]:
        """Get root cause insights based on past analyses"""
        return self.datastore.get_root_cause_suggestions(error_description, limit)


# Global service instance
_chroma_log_monitor_service = None

def get_chroma_log_monitor_service() -> ChromaLogMonitorService:
    """Get global enhanced log monitor service instance"""
    global _chroma_log_monitor_service
    if _chroma_log_monitor_service is None:
        _chroma_log_monitor_service = ChromaLogMonitorService()
    return _chroma_log_monitor_service
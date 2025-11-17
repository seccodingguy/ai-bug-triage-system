"""
JSON-based Data Store for Log Monitoring and Draft Issues
Replaces SQLite database with JSON file persistence
"""

import json
import logging
import time
import threading
import hashlib
import shutil
import fcntl
import errno
import re
from typing import Dict, Any, List, Optional, Union
from datetime import datetime, timedelta
from pathlib import Path
from dataclasses import dataclass, asdict
from enum import Enum
from collections import defaultdict
import os
import contextlib

logfilename = os.path.join("logs", "json_datastore.log")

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


def serialize_for_json(obj: Any) -> Any:
    """Convert objects to JSON-serializable format"""
    if isinstance(obj, Enum):
        return obj.value
    elif isinstance(obj, dict):
        return {k: serialize_for_json(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [serialize_for_json(item) for item in obj]
    elif hasattr(obj, '__dict__'):
        return serialize_for_json(asdict(obj) if hasattr(obj, '__dataclass_fields__') else obj.__dict__)
    else:
        return obj


class IssuePriority(Enum):
    """Issue priority levels"""
    CRITICAL = "Critical"
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


class IssueSeverity(Enum):
    """Issue severity levels"""
    BLOCKER = "Blocker"
    CRITICAL = "Critical"
    MAJOR = "Major"
    MINOR = "Minor"
    TRIVIAL = "Trivial"


class IssueStatus(Enum):
    """Draft issue status"""
    DRAFT = "Draft"
    REVIEWED = "Reviewed"
    APPROVED = "Approved"
    REJECTED = "Rejected"
    SUBMITTED = "Submitted"
    SYNCED = "Synced"


@dataclass
class ErrorContext:
    """Error context information"""
    timestamp: str
    log_file: str
    line_number: int
    log_level: str
    message: str
    stack_trace: Optional[str] = None
    preceding_lines: List[str] = None
    following_lines: List[str] = None
    
    def __post_init__(self):
        if self.preceding_lines is None:
            self.preceding_lines = []
        if self.following_lines is None:
            self.following_lines = []


@dataclass
class RootCauseAnalysis:
    """Root cause analysis results"""
    likely_cause: str
    confidence_score: float
    suggested_fix: Optional[str] = None
    affected_components: List[str] = None
    similar_issues: List[str] = None
    
    def __post_init__(self):
        if self.affected_components is None:
            self.affected_components = []
        if self.similar_issues is None:
            self.similar_issues = []


@dataclass
class DraftIssue:
    """Draft Jira issue model"""
    id: Optional[int] = None
    error_hash: str = ""
    title: str = ""
    description: str = ""
    priority: IssuePriority = IssuePriority.MEDIUM
    severity: IssueSeverity = IssueSeverity.MAJOR
    status: IssueStatus = IssueStatus.DRAFT
    labels: List[str] = None
    components: List[str] = None
    error_context: Optional[ErrorContext] = None
    root_cause_analysis: Optional[RootCauseAnalysis] = None
    occurrence_count: int = 1
    first_seen: str = ""
    last_seen: str = ""
    created_at: str = ""
    updated_at: str = ""
    created_by: str = "log-monitor-agent"
    assignee: Optional[str] = None
    reporter: str = "system"
    environment: str = "production"
    jira_issue_key: Optional[str] = None
    
    def __post_init__(self):
        if self.labels is None:
            self.labels = []
        if self.components is None:
            self.components = []
        if not self.created_at:
            self.created_at = datetime.now().isoformat()
        if not self.updated_at:
            self.updated_at = self.created_at
        if not self.first_seen:
            self.first_seen = self.created_at
        if not self.last_seen:
            self.last_seen = self.created_at


@dataclass
class AuditLog:
    """Audit log entry"""
    id: Optional[int] = None
    draft_issue_id: int = 0
    action: str = ""
    user: str = "system"
    timestamp: str = ""
    old_values: Optional[Dict[str, Any]] = None
    new_values: Optional[Dict[str, Any]] = None
    notes: Optional[str] = None
    
    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now().isoformat()


class JSONDataStore:
    """JSON-based data store for draft issues and audit logs"""
    
    def __init__(self, data_dir: str = "json_data"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(exist_ok=True)
        
        # Data file paths
        self.issues_file = self.data_dir / "draft_issues.json"
        self.audit_file = self.data_dir / "audit_logs.json"
        self.metadata_file = self.data_dir / "metadata.json"
        
        # Thread safety with per-file locks
        self._locks = defaultdict(lambda: threading.RLock())
        self._global_lock = threading.RLock()
        
        # File operation tracking
        self._active_operations = defaultdict(int)
        
        # Auto-incrementing IDs
        self._next_issue_id = 1
        self._next_audit_id = 1
        
        # Initialize data files
        self._init_data_files()
        
        logger.debug(f"JSON Data Store initialized: {self.data_dir}")
    
    @contextlib.contextmanager
    def _file_lock(self, file_path: Path, operation: str = "read"):
        """Context manager for file locking"""
        lock_file = Path(str(file_path) + ".lock")
        lock_acquired = False
        file_handle = None
        
        try:
            # Get thread-level lock first
            thread_lock = self._locks[str(file_path)]
            thread_lock.acquire()
            
            # Track active operations
            with self._global_lock:
                self._active_operations[str(file_path)] += 1
            
            # Acquire file-level lock
            try:
                lock_file.parent.mkdir(parents=True, exist_ok=True)
                file_handle = open(lock_file, 'w')
                
                # Use exclusive lock for write operations, shared for read
                lock_type = fcntl.LOCK_EX if operation == "write" else fcntl.LOCK_SH
                
                # Non-blocking lock with timeout
                max_wait = 30  # 30 seconds timeout
                wait_time = 0
                
                while wait_time < max_wait:
                    try:
                        fcntl.flock(file_handle.fileno(), lock_type | fcntl.LOCK_NB)
                        lock_acquired = True
                        break
                    except IOError as e:
                        if e.errno in (errno.EAGAIN, errno.EACCES):
                            time.sleep(0.1)
                            wait_time += 0.1
                        else:
                            raise
                
                if not lock_acquired:
                    raise TimeoutError(f"Could not acquire {operation} lock for {file_path} within {max_wait}s")
                
                logger.debug(f"Acquired {operation} lock for {file_path}")
                yield
                
            except Exception as e:
                logger.error(f"Failed to acquire file lock for {file_path}: {e}")
                # Continue without file lock but with thread lock
                yield
                
        finally:
            # Release file lock
            if file_handle and lock_acquired:
                try:
                    fcntl.flock(file_handle.fileno(), fcntl.LOCK_UN)
                    file_handle.close()
                    logger.debug(f"Released {operation} lock for {file_path}")
                except Exception as e:
                    logger.warning(f"Error releasing file lock: {e}")
            
            # Clean up lock file
            try:
                if lock_file.exists():
                    lock_file.unlink()
            except Exception:
                pass
            
            # Update operation tracking
            with self._global_lock:
                self._active_operations[str(file_path)] -= 1
                if self._active_operations[str(file_path)] <= 0:
                    del self._active_operations[str(file_path)]
            
            # Release thread lock
            thread_lock.release()
    
    def _init_data_files(self):
        """Initialize JSON data files if they don't exist"""
        try:
            # Initialize issues file
            if not self.issues_file.exists():
                self._save_json(self.issues_file, {"issues": {}, "next_id": 1})
            
            # Initialize audit logs file
            if not self.audit_file.exists():
                self._save_json(self.audit_file, {"audit_logs": {}, "next_id": 1})
            
            # Initialize metadata file
            if not self.metadata_file.exists():
                self._save_json(self.metadata_file, {
                    "created_at": datetime.now().isoformat(),
                    "version": "1.0",
                    "total_issues": 0,
                    "total_audit_logs": 0
                })
            
            # Load next IDs
            self._load_next_ids()
            
            logger.debug("JSON data files initialized")
            
        except Exception as e:
            logger.error(f"Failed to initialize JSON data files: {e}")
            raise
    
    def _load_next_ids(self):
        """Load next available IDs from data files"""
        try:
            issues_data = self._load_json(self.issues_file)
            self._next_issue_id = issues_data.get("next_id", 1)
            
            audit_data = self._load_json(self.audit_file)
            self._next_audit_id = audit_data.get("next_id", 1)
            
        except Exception as e:
            logger.warning(f"Failed to load next IDs, using defaults: {e}")
            self._next_issue_id = 1
            self._next_audit_id = 1
    
    def _load_json(self, file_path: Path) -> Dict[str, Any]:
        """Load JSON data from file with comprehensive error handling and file locking"""
        def _load_operation():
            with self._file_lock(file_path, "read"):
                return self._perform_load(file_path)
        
        try:
            return self._execute_with_retry(_load_operation)
        except Exception as e:
            logger.error(f"Failed to load {file_path} after retries: {e}")
            return self._try_backup_recovery(file_path)
    
    def _perform_load(self, file_path: Path) -> Dict[str, Any]:
        """Perform the actual load operation"""
        max_attempts = 3
        
        for attempt in range(max_attempts):
            try:
                if not file_path.exists():
                    logger.debug(f"File {file_path} does not exist, returning empty dict")
                    return {}
                
                # Check file size and permissions
                try:
                    stat_info = file_path.stat()
                    if stat_info.st_size == 0:
                        logger.warning(f"File {file_path} is empty")
                        return self._handle_empty_file(file_path)
                    
                    if stat_info.st_size > 50 * 1024 * 1024:  # 50MB limit
                        logger.warning(f"File {file_path} is very large ({stat_info.st_size} bytes)")
                        
                except OSError as e:
                    logger.error(f"Cannot access file {file_path}: {e}")
                    return self._try_backup_recovery(file_path)
                
                # Read and validate JSON
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    
                # Pre-validate content
                if not content.strip():
                    logger.warning(f"File {file_path} contains only whitespace")
                    return self._handle_empty_file(file_path)
                
                # Check for common corruption indicators
                if self._detect_corruption(content):
                    logger.error(f"Corruption detected in {file_path}")
                    return self._handle_corrupted_file(file_path)
                
                # Parse JSON with validation
                try:
                    data = json.loads(content)
                    
                    # Validate structure
                    if not self._validate_json_structure(file_path, data):
                        logger.error(f"Invalid JSON structure in {file_path}")
                        return self._handle_invalid_structure(file_path)
                    
                    return data
                    
                except json.JSONDecodeError as e:
                    logger.error(f"JSON decode error in {file_path} at line {e.lineno}, col {e.colno}: {e.msg}")
                    
                    if attempt < max_attempts - 1:
                        # Try to auto-repair simple issues
                        repaired_content = self._try_auto_repair(content)
                        if repaired_content and repaired_content != content:
                            try:
                                data = json.loads(repaired_content)
                                logger.info(f"Auto-repaired JSON in {file_path}")
                                # Save the repaired version
                                backup_path = Path(str(file_path) + f".corrupted.{int(time.time())}")
                                shutil.copy2(file_path, backup_path)
                                with open(file_path, 'w', encoding='utf-8') as f:
                                    f.write(repaired_content)
                                return data
                            except json.JSONDecodeError:
                                pass
                        
                        time.sleep(0.1 * (attempt + 1))
                        continue
                    
                    return self._handle_corrupted_file(file_path)
                    
            except Exception as e:
                logger.error(f"Unexpected error loading {file_path} (attempt {attempt + 1}): {e}")
                if attempt < max_attempts - 1:
                    time.sleep(0.1 * (attempt + 1))
                    continue
                break
        
        # All attempts failed, try backup recovery
        return self._try_backup_recovery(file_path)
    
    def _detect_corruption(self, content: str) -> bool:
        """Detect common signs of JSON corruption"""
        corruption_indicators = [
            # Multiple root objects
            re.compile(r'}\s*{'),
            # Unescaped control characters in strings
            re.compile(r'"[^"]*[\x00-\x1f][^"]*"'),
            # Malformed numbers
            re.compile(r':\s*[0-9]+[a-zA-Z]'),
            # Incomplete strings at end
            re.compile(r'"[^"]*$'),
        ]
        
        for indicator in corruption_indicators:
            if indicator.search(content):
                return True
        
        return False
    
    def _try_auto_repair(self, content: str) -> Optional[str]:
        """Attempt simple auto-repairs on JSON content"""
        try:
            # Remove trailing commas
            content = re.sub(r',\s*([}\]])', r'\1', content)
            
            # Fix common control character issues
            content = content.replace('\n', '\\n').replace('\r', '\\r').replace('\t', '\\t')
            
            # Try to truncate at the last valid closing brace
            last_brace = content.rfind('}')
            if last_brace > 0:
                test_content = content[:last_brace + 1]
                try:
                    json.loads(test_content)
                    return test_content
                except json.JSONDecodeError:
                    pass
            
            return content
            
        except Exception:
            return None
    
    def _validate_json_structure(self, file_path: Path, data: Dict[str, Any]) -> bool:
        """Validate expected JSON structure for different file types"""
        file_name = file_path.name
        
        try:
            if "draft_issues" in file_name:
                return isinstance(data.get("issues"), dict) and isinstance(data.get("next_id"), int)
            elif "audit_logs" in file_name:
                return isinstance(data.get("audit_logs"), dict) and isinstance(data.get("next_id"), int)
            elif "metadata" in file_name:
                return "created_at" in data or "version" in data
            else:
                return isinstance(data, dict)
                
        except Exception:
            return False
    
    def _handle_empty_file(self, file_path: Path) -> Dict[str, Any]:
        """Handle empty file by restoring from backup or creating minimal structure"""
        # Try backup first
        backup_data = self._try_backup_recovery(file_path)
        if backup_data:
            return backup_data
        
        # Create minimal structure
        from json_recovery_utility import JSONRecoveryUtility
        recovery = JSONRecoveryUtility()
        minimal_data = recovery._create_minimal_structure(file_path)
        
        if minimal_data:
            logger.info(f"Creating minimal structure for empty file: {file_path}")
            try:
                self._save_json(file_path, minimal_data, create_backup=False)
            except Exception as e:
                logger.error(f"Failed to save minimal structure: {e}")
            return minimal_data
        
        return {}
    
    def _handle_corrupted_file(self, file_path: Path) -> Dict[str, Any]:
        """Handle corrupted file using recovery utility"""
        logger.error(f"Attempting recovery for corrupted file: {file_path}")
        
        try:
            from json_recovery_utility import JSONRecoveryUtility
            recovery = JSONRecoveryUtility()
            
            if recovery.recover_json_file(file_path, use_backup=True):
                # Try loading the recovered file
                with open(file_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            
        except Exception as e:
            logger.error(f"Recovery failed for {file_path}: {e}")
        
        # Create minimal structure as fallback
        return self._handle_empty_file(file_path)
    
    def _handle_invalid_structure(self, file_path: Path) -> Dict[str, Any]:
        """Handle file with invalid structure"""
        logger.error(f"Invalid structure in {file_path}, attempting to reconstruct")
        return self._handle_corrupted_file(file_path)
    
    def _try_backup_recovery(self, file_path: Path) -> Dict[str, Any]:
        """Try to recover data from backup file"""
        backup_path = Path(str(file_path) + ".backup")
        
        if backup_path.exists():
            try:
                with open(backup_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    
                if self._validate_json_structure(backup_path, data):
                    logger.info(f"Successfully loaded backup data from {backup_path}")
                    return data
                else:
                    logger.warning(f"Backup file {backup_path} has invalid structure")
                    
            except Exception as e:
                logger.error(f"Failed to load backup from {backup_path}: {e}")
        
        return {}
    
    def _save_json(self, file_path: Path, data: Dict[str, Any], create_backup: bool = True):
        """Save JSON data to file with robust atomic operations and file locking"""
        def _save_operation():
            with self._file_lock(file_path, "write"):
                return self._perform_save(file_path, data, create_backup)
        
        return self._execute_with_retry(_save_operation)
    
    def _perform_save(self, file_path: Path, data: Dict[str, Any], create_backup: bool = True):
        """Perform the actual save operation"""
        max_attempts = 3
        
        for attempt in range(max_attempts):
            try:
                # Ensure parent directory exists
                file_path.parent.mkdir(parents=True, exist_ok=True)
                
                # Create backup of existing file
                if create_backup and file_path.exists():
                    backup_path = Path(str(file_path) + ".backup")
                    try:
                        shutil.copy2(file_path, backup_path)
                    except (IOError, OSError) as e:
                        logger.warning(f"Failed to create backup for {file_path}: {e}")
                
                # Write to temporary file with unique suffix to avoid conflicts
                import uuid
                temp_path = Path(str(file_path) + f".tmp.{uuid.uuid4().hex[:8]}")
                
                # Write data with proper error handling
                with open(temp_path, 'w', encoding='utf-8') as f:
                    json.dump(data, f, indent=2, default=serialize_for_json, ensure_ascii=False)
                    f.flush()  # Ensure data is written to disk
                    os.fsync(f.fileno())  # Force write to storage
                
                # Verify the written file is valid JSON
                try:
                    with open(temp_path, 'r', encoding='utf-8') as f:
                        json.load(f)
                except json.JSONDecodeError as e:
                    logger.error(f"Invalid JSON written to {temp_path}: {e}")
                    temp_path.unlink(missing_ok=True)
                    if attempt == max_attempts - 1:
                        raise
                    continue
                
                # Atomic rename (works on Unix-like systems)
                if os.name == 'nt':  # Windows
                    # On Windows, need to remove target first
                    if file_path.exists():
                        file_path.unlink()
                    temp_path.rename(file_path)
                else:  # Unix-like systems
                    temp_path.replace(file_path)
                
                # Set appropriate permissions
                try:
                    file_path.chmod(0o644)
                except (OSError, IOError):
                    pass  # Ignore permission errors
                
                logger.debug(f"Successfully saved JSON to {file_path}")
                return
                
            except Exception as e:
                logger.error(f"Failed to save JSON to {file_path} (attempt {attempt + 1}/{max_attempts}): {e}")
                
                # Clean up temporary file if it exists
                try:
                    if 'temp_path' in locals() and temp_path.exists():
                        temp_path.unlink()
                except Exception:
                    pass
                
                if attempt == max_attempts - 1:
                    raise
                
                # Wait before retry with exponential backoff
                time.sleep(0.1 * (2 ** attempt))
    
    def _execute_with_retry(self, operation_func, *args, max_retries: int = 3, **kwargs):
        """Execute operation with retry logic and enhanced error handling"""
        last_exception = None
        
        for attempt in range(max_retries):
            try:
                return operation_func(*args, **kwargs)
            except (IOError, OSError, TimeoutError) as e:
                last_exception = e
                logger.warning(f"Operation failed on attempt {attempt + 1}/{max_retries}: {e}")
                
                if attempt < max_retries - 1:
                    # Exponential backoff with jitter
                    base_delay = 0.1 * (2 ** attempt)
                    jitter = base_delay * 0.1 * (hash(str(e)) % 10)
                    delay = base_delay + jitter
                    time.sleep(delay)
                    continue
                
                # Log final failure
                logger.error(f"Operation failed after {max_retries} attempts: {e}")
                raise
            except Exception as e:
                # For unexpected errors, don't retry
                logger.error(f"Unexpected error in operation: {e}")
                raise
        
        # This should never be reached, but just in case
        if last_exception:
            raise last_exception
    
    def create_draft_issue(self, draft_issue: DraftIssue) -> int:
        """Create a new draft issue"""
        def _create_issue():
            with self._global_lock:
                # Load current data
                issues_data = self._load_json(self.issues_file)
                
                # Check for duplicate by error_hash
                if draft_issue.error_hash:
                    for issue_id, issue_data in issues_data.get("issues", {}).items():
                        if issue_data.get("error_hash") == draft_issue.error_hash:
                            return self._handle_duplicate_issue(draft_issue)
                
                # Assign new ID
                issue_id = self._next_issue_id
                self._next_issue_id += 1
                draft_issue.id = issue_id
                
                # Convert to JSON-serializable format
                issue_data = serialize_for_json(asdict(draft_issue))
                
                # Save to data
                if "issues" not in issues_data:
                    issues_data["issues"] = {}
                issues_data["issues"][str(issue_id)] = issue_data
                issues_data["next_id"] = self._next_issue_id
                
                # Save to file
                self._save_json(self.issues_file, issues_data)
                
                # Create audit log
                self._create_audit_log(issue_id, "CREATED", "system", new_values=asdict(draft_issue))
                
                # Update metadata
                self._update_metadata({"total_issues": len(issues_data["issues"])})
                
                logger.info(f"Created draft issue {issue_id}: {draft_issue.title}")
                return issue_id
        
        try:
            return self._execute_with_retry(_create_issue)
        except Exception as e:
            logger.error(f"Failed to create draft issue: {e}")
            raise
    
    def _handle_duplicate_issue(self, draft_issue: DraftIssue) -> int:
        """Update existing issue with duplicate error"""
        try:
            with self._global_lock:
                issues_data = self._load_json(self.issues_file)
                
                # Find existing issue by error_hash
                for issue_id, issue_data in issues_data.get("issues", {}).items():
                    if issue_data.get("error_hash") == draft_issue.error_hash:
                        old_count = issue_data.get("occurrence_count", 1)
                        new_count = old_count + 1
                        
                        # Update occurrence count and last_seen
                        issue_data["occurrence_count"] = new_count
                        issue_data["last_seen"] = draft_issue.last_seen
                        issue_data["updated_at"] = datetime.now().isoformat()
                        
                        # Save updated data
                        self._save_json(self.issues_file, issues_data)
                        
                        # Create audit log
                        self._create_audit_log(int(issue_id), "DUPLICATE_DETECTED", "system",
                                             old_values={"occurrence_count": old_count},
                                             new_values={"occurrence_count": new_count},
                                             notes="Duplicate error detected, count incremented")
                        
                        logger.info(f"Updated duplicate issue {issue_id}, count: {new_count}")
                        return int(issue_id)
                
                # If not found, create new issue
                return self.create_draft_issue(draft_issue)
                
        except Exception as e:
            logger.error(f"Failed to update duplicate issue: {e}")
            raise
    
    def get_draft_issue(self, issue_id: int) -> Optional[DraftIssue]:
        """Get a single draft issue by ID"""
        try:
            issues_data = self._load_json(self.issues_file)
            issue_data = issues_data.get("issues", {}).get(str(issue_id))
            
            if issue_data:
                return self._dict_to_draft_issue(issue_data)
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to get draft issue {issue_id}: {e}")
            return None
    
    def get_draft_issues(self, status: Optional[IssueStatus] = None, 
                        priority: Optional[IssuePriority] = None,
                        limit: int = 100, offset: int = 0) -> List[DraftIssue]:
        """Get draft issues with optional filtering"""
        try:
            issues_data = self._load_json(self.issues_file)
            issues = []
            
            for issue_data in issues_data.get("issues", {}).values():
                # Apply filters
                if status and issue_data.get("status") != status.value:
                    continue
                if priority and issue_data.get("priority") != priority.value:
                    continue
                
                issue = self._dict_to_draft_issue(issue_data)
                if issue:
                    issues.append(issue)
            
            # Sort by creation date (newest first)
            issues.sort(key=lambda x: x.created_at, reverse=True)
            
            # Apply pagination
            return issues[offset:offset + limit]
            
        except Exception as e:
            logger.error(f"Failed to get draft issues: {e}")
            return []
    
    def search_draft_issues(self, query: str, limit: int = 50) -> List[DraftIssue]:
        """Search draft issues by title, description, or error message"""
        try:
            issues_data = self._load_json(self.issues_file)
            results = []
            query_lower = query.lower()
            
            for issue_data in issues_data.get("issues", {}).values():
                # Search in title, description, and error message
                searchable_text = " ".join([
                    issue_data.get("title", ""),
                    issue_data.get("description", ""),
                    issue_data.get("error_context", {}).get("message", "") if issue_data.get("error_context") else ""
                ]).lower()
                
                if query_lower in searchable_text:
                    issue = self._dict_to_draft_issue(issue_data)
                    if issue:
                        results.append(issue)
            
            # Sort by relevance and creation date
            results.sort(key=lambda x: x.created_at, reverse=True)
            
            return results[:limit]
            
        except Exception as e:
            logger.error(f"Failed to search draft issues: {e}")
            return []
    
    def update_draft_issue(self, issue_id: int, updates: Dict[str, Any], 
                          user: str = "system") -> bool:
        """Update an existing draft issue"""
        try:
            with self._global_lock:
                issues_data = self._load_json(self.issues_file)
                issue_key = str(issue_id)
                
                if issue_key not in issues_data.get("issues", {}):
                    logger.error(f"Draft issue {issue_id} not found")
                    return False
                
                issue_data = issues_data["issues"][issue_key]
                old_values = dict(issue_data)
                
                # Apply updates
                for key, value in updates.items():
                    if hasattr(DraftIssue, key):
                        issue_data[key] = serialize_for_json(value)
                
                # Update timestamp
                issue_data["updated_at"] = datetime.now().isoformat()
                
                # Save updated data
                self._save_json(self.issues_file, issues_data)
                
                # Create audit log
                self._create_audit_log(issue_id, "UPDATED", user,
                                     old_values=old_values,
                                     new_values=issue_data)
                
                logger.info(f"Updated draft issue {issue_id}")
                return True
                
        except Exception as e:
            logger.error(f"Failed to update draft issue {issue_id}: {e}")
            return False
    
    def delete_draft_issue(self, issue_id: int, user: str = "system") -> bool:
        """Delete a draft issue"""
        try:
            with self._global_lock:
                issues_data = self._load_json(self.issues_file)
                issue_key = str(issue_id)
                
                if issue_key not in issues_data.get("issues", {}):
                    logger.error(f"Draft issue {issue_id} not found")
                    return False
                
                # Store issue data for audit
                issue_data = issues_data["issues"][issue_key]
                
                # Remove issue
                del issues_data["issues"][issue_key]
                
                # Save updated data
                self._save_json(self.issues_file, issues_data)
                
                # Create audit log
                self._create_audit_log(issue_id, "DELETED", user,
                                     old_values=issue_data)
                
                # Update metadata
                self._update_metadata({"total_issues": len(issues_data["issues"])})
                
                logger.info(f"Deleted draft issue {issue_id}")
                return True
                
        except Exception as e:
            logger.error(f"Failed to delete draft issue {issue_id}: {e}")
            return False
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get database statistics"""
        try:
            issues_data = self._load_json(self.issues_file)
            issues = issues_data.get("issues", {})
            
            # Count by status
            by_status = defaultdict(int)
            by_priority = defaultdict(int)
            created_last_24h = 0
            most_common_titles = defaultdict(int)
            
            cutoff_time = datetime.now() - timedelta(hours=24)
            
            for issue_data in issues.values():
                # Count by status
                status = issue_data.get("status", "Unknown")
                by_status[status] += 1
                
                # Count by priority
                priority = issue_data.get("priority", "Unknown")
                by_priority[priority] += 1
                
                # Count recent issues
                created_at = issue_data.get("created_at", "")
                if created_at:
                    try:
                        issue_time = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
                        if issue_time > cutoff_time:
                            created_last_24h += 1
                    except ValueError:
                        pass
                
                # Count common titles
                title = issue_data.get("title", "")[:50]  # Truncate for grouping
                if title:
                    most_common_titles[title] += 1
            
            # Get top 10 most common issues
            most_common = sorted(most_common_titles.items(), key=lambda x: x[1], reverse=True)[:10]
            
            return {
                "by_status": dict(by_status),
                "by_priority": dict(by_priority),
                "created_last_24h": created_last_24h,
                "most_common": most_common
            }
            
        except Exception as e:
            logger.error(f"Failed to get statistics: {e}")
            return {}
    
    def _create_audit_log(self, draft_issue_id: int, action: str, user: str,
                         old_values: Optional[Dict[str, Any]] = None,
                         new_values: Optional[Dict[str, Any]] = None,
                         notes: Optional[str] = None):
        """Create an audit log entry"""
        try:
            with self._global_lock:
                audit_data = self._load_json(self.audit_file)
                
                # Create audit log entry
                audit_id = self._next_audit_id
                self._next_audit_id += 1
                
                audit_entry = {
                    "id": audit_id,
                    "draft_issue_id": draft_issue_id,
                    "action": action,
                    "user": user,
                    "timestamp": datetime.now().isoformat(),
                    "old_values": serialize_for_json(old_values) if old_values else None,
                    "new_values": serialize_for_json(new_values) if new_values else None,
                    "notes": notes
                }
                
                # Save to data
                if "audit_logs" not in audit_data:
                    audit_data["audit_logs"] = {}
                audit_data["audit_logs"][str(audit_id)] = audit_entry
                audit_data["next_id"] = self._next_audit_id
                
                # Save to file
                self._save_json(self.audit_file, audit_data)
                
                # Update metadata
                self._update_metadata({"total_audit_logs": len(audit_data["audit_logs"])})
                
        except Exception as e:
            logger.error(f"Failed to create audit log: {e}")
    
    def get_audit_logs(self, draft_issue_id: int) -> List[AuditLog]:
        """Get audit logs for a specific draft issue"""
        try:
            audit_data = self._load_json(self.audit_file)
            logs = []
            
            for log_data in audit_data.get("audit_logs", {}).values():
                if log_data.get("draft_issue_id") == draft_issue_id:
                    audit_log = AuditLog(
                        id=log_data.get("id"),
                        draft_issue_id=log_data.get("draft_issue_id"),
                        action=log_data.get("action"),
                        user=log_data.get("user"),
                        timestamp=log_data.get("timestamp"),
                        old_values=log_data.get("old_values"),
                        new_values=log_data.get("new_values"),
                        notes=log_data.get("notes")
                    )
                    logs.append(audit_log)
            
            # Sort by timestamp
            logs.sort(key=lambda x: x.timestamp, reverse=True)
            return logs
            
        except Exception as e:
            logger.error(f"Failed to get audit logs for issue {draft_issue_id}: {e}")
            return []
    
    def _dict_to_draft_issue(self, issue_data: Dict[str, Any]) -> Optional[DraftIssue]:
        """Convert dictionary to DraftIssue object"""
        try:
            # Convert error_context if present
            error_context = None
            if issue_data.get("error_context"):
                ec_data = issue_data["error_context"]
                error_context = ErrorContext(
                    timestamp=ec_data.get("timestamp", ""),
                    log_file=ec_data.get("log_file", ""),
                    line_number=ec_data.get("line_number", 0),
                    log_level=ec_data.get("log_level", ""),
                    message=ec_data.get("message", ""),
                    stack_trace=ec_data.get("stack_trace"),
                    preceding_lines=ec_data.get("preceding_lines", []),
                    following_lines=ec_data.get("following_lines", [])
                )
            
            # Convert root_cause_analysis if present
            root_cause_analysis = None
            if issue_data.get("root_cause_analysis"):
                rca_data = issue_data["root_cause_analysis"]
                root_cause_analysis = RootCauseAnalysis(
                    likely_cause=rca_data.get("likely_cause", ""),
                    confidence_score=rca_data.get("confidence_score", 0.0),
                    suggested_fix=rca_data.get("suggested_fix"),
                    affected_components=rca_data.get("affected_components", []),
                    similar_issues=rca_data.get("similar_issues", [])
                )
            
            # Create DraftIssue
            return DraftIssue(
                id=issue_data.get("id"),
                error_hash=issue_data.get("error_hash", ""),
                title=issue_data.get("title", ""),
                description=issue_data.get("description", ""),
                priority=IssuePriority(issue_data.get("priority", IssuePriority.MEDIUM.value)),
                severity=IssueSeverity(issue_data.get("severity", IssueSeverity.MAJOR.value)),
                status=IssueStatus(issue_data.get("status", IssueStatus.DRAFT.value)),
                labels=issue_data.get("labels", []),
                components=issue_data.get("components", []),
                error_context=error_context,
                root_cause_analysis=root_cause_analysis,
                occurrence_count=issue_data.get("occurrence_count", 1),
                first_seen=issue_data.get("first_seen", ""),
                last_seen=issue_data.get("last_seen", ""),
                created_at=issue_data.get("created_at", ""),
                updated_at=issue_data.get("updated_at", ""),
                created_by=issue_data.get("created_by", "log-monitor-agent"),
                assignee=issue_data.get("assignee"),
                reporter=issue_data.get("reporter", "system"),
                environment=issue_data.get("environment", "production"),
                jira_issue_key=issue_data.get("jira_issue_key")
            )
            
        except Exception as e:
            logger.error(f"Failed to convert dict to DraftIssue: {e}")
            return None
    
    def _update_metadata(self, updates: Dict[str, Any]):
        """Update metadata file"""
        try:
            metadata = self._load_json(self.metadata_file)
            metadata.update(updates)
            metadata["last_updated"] = datetime.now().isoformat()
            self._save_json(self.metadata_file, metadata, create_backup=False)
        except Exception as e:
            logger.warning(f"Failed to update metadata: {e}")


# Create alias for backward compatibility
DraftIssueDatabase = JSONDataStore
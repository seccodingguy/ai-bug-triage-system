"""
Chroma DB-based Data Store for Log Monitoring and Draft Issues
Replaces JSON file persistence with Chroma vector database
"""

import json
import logging
import time
import hashlib
import asyncio
from typing import Dict, Any, List, Optional, Union, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from pathlib import Path
import uuid
import os

# Chroma imports
import chromadb
from chromadb.config import Settings
from chromadb.utils import embedding_functions

# Import existing models for compatibility
from .json_datastore import (
    IssuePriority, IssueSeverity, IssueStatus,
    ErrorContext, RootCauseAnalysis, DraftIssue, AuditLog,
    serialize_for_json
)

# Configure logging
logfilename = os.path.join("logs", "web_ui-chroma_datastore.log")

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


def serialize_for_chroma(obj: Any) -> Any:
    """
    Convert objects to ChromaDB-compatible metadata format.
    ChromaDB only supports str, int, float, bool, or None as metadata values.
    Lists and nested dicts are converted to JSON strings.
    """
    from enum import Enum
    
    if obj is None:
        return None
    elif isinstance(obj, (str, int, float, bool)):
        return obj
    elif isinstance(obj, Enum):
        return obj.value
    elif isinstance(obj, (list, dict)):
        # Convert lists and dicts to JSON strings for ChromaDB compatibility
        return json.dumps(serialize_for_json(obj))
    elif hasattr(obj, '__dict__'):
        # Convert objects to JSON strings
        return json.dumps(serialize_for_json(asdict(obj) if hasattr(obj, '__dataclass_fields__') else obj.__dict__))
    else:
        return str(obj)


def serialize_dict_for_chroma(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Serialize a dictionary for ChromaDB metadata.
    Converts all values to ChromaDB-compatible types.
    """
    result = {}
    for key, value in data.items():
        serialized_value = serialize_for_chroma(value)
        # Skip None values as they can cause MetadataValue extraction errors
        if serialized_value is not None:
            result[key] = serialized_value
    return result


class ChromaDataStore:
    """Chroma DB-based data store for draft issues and audit logs with vector search capabilities"""
    
    def __init__(self, db_path: str = "chroma_data", embedding_model: str = "all-MiniLM-L6-v2"):
        self.db_path = Path(db_path)
        self.db_path.mkdir(exist_ok=True)
        
        # Initialize Chroma client
        self.client = chromadb.PersistentClient(
            path=str(self.db_path),
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )
        
        # Initialize embedding function
        self.embedding_function = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name=embedding_model
        )
        
        # Create collections
        self._init_collections()
        
        # Auto-incrementing IDs
        self._next_issue_id = self._get_next_issue_id()
        self._next_audit_id = self._get_next_audit_id()
        
        logger.info(f"Chroma Data Store initialized at {self.db_path}")
    
    def _init_collections(self):
        """Initialize Chroma collections for different data types"""
        try:
            # Draft Issues Collection
            self.issues_collection = self.client.get_or_create_collection(
                name="draft_issues",
                embedding_function=self.embedding_function,
                metadata={
                    "description": "Log monitoring draft issues with error contexts",
                    "created_at": datetime.now().isoformat()
                }
            )
            
            # Audit Logs Collection
            self.audit_collection = self.client.get_or_create_collection(
                name="audit_logs",
                embedding_function=self.embedding_function,
                metadata={
                    "description": "Audit trail for draft issue changes",
                    "created_at": datetime.now().isoformat()
                }
            )
            
            # Error Context Collection (for semantic search of similar errors)
            self.error_context_collection = self.client.get_or_create_collection(
                name="error_contexts",
                embedding_function=self.embedding_function,
                metadata={
                    "description": "Error contexts for semantic similarity search",
                    "created_at": datetime.now().isoformat()
                }
            )
            
            # Root Cause Analysis Collection
            self.rca_collection = self.client.get_or_create_collection(
                name="root_cause_analysis",
                embedding_function=self.embedding_function,
                metadata={
                    "description": "Root cause analysis results for knowledge base",
                    "created_at": datetime.now().isoformat()
                }
            )
            
            logger.debug("Chroma collections initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Chroma collections: {e}")
            raise
    
    def _get_next_issue_id(self) -> int:
        """Get next available issue ID"""
        try:
            # Get all issues and find the maximum ID
            results = self.issues_collection.get()
            if not results['ids']:
                return 1
            
            max_id = 0
            for doc_id in results['ids']:
                try:
                    issue_id = int(doc_id.split('_')[1])  # Format: issue_123
                    max_id = max(max_id, issue_id)
                except (ValueError, IndexError):
                    continue
            
            return max_id + 1
            
        except Exception as e:
            logger.warning(f"Failed to get next issue ID: {e}")
            return 1
    
    def _get_next_audit_id(self) -> int:
        """Get next available audit ID"""
        try:
            results = self.audit_collection.get()
            if not results['ids']:
                return 1
            
            max_id = 0
            for doc_id in results['ids']:
                try:
                    audit_id = int(doc_id.split('_')[1])  # Format: audit_123
                    max_id = max(max_id, audit_id)
                except (ValueError, IndexError):
                    continue
            
            return max_id + 1
            
        except Exception as e:
            logger.warning(f"Failed to get next audit ID: {e}")
            return 1
    
    def create_draft_issue(self, draft_issue: DraftIssue) -> int:
        """Create a new draft issue with vector embeddings"""
        try:
            # Check for duplicates by error_hash
            if draft_issue.error_hash:
                existing_issue_id = self._find_duplicate_issue(draft_issue.error_hash)
                if existing_issue_id:
                    return self._handle_duplicate_issue(draft_issue, existing_issue_id)
            
            # Assign new ID
            issue_id = self._next_issue_id
            self._next_issue_id += 1
            draft_issue.id = issue_id
            
            # Create document ID
            doc_id = f"issue_{issue_id}"
            
            # Prepare document for embedding
            searchable_text = self._create_searchable_text(draft_issue)
            
            # Convert to JSON-serializable format
            issue_data = serialize_for_json(asdict(draft_issue))
            
            # Prepare metadata (Chroma only supports str, int, float, bool, or None)
            metadata = {
                "doc_type": "draft_issue",
                "issue_id": str(issue_id),
                "error_hash": draft_issue.error_hash,
                "title": draft_issue.title,
                "description": draft_issue.description,
                "priority": draft_issue.priority.value,
                "severity": draft_issue.severity.value,
                "status": draft_issue.status.value,
                "created_at": draft_issue.created_at,
                "updated_at": draft_issue.updated_at,
                "occurrence_count": str(draft_issue.occurrence_count),
                "first_seen": draft_issue.first_seen,
                "last_seen": draft_issue.last_seen,
                "created_by": draft_issue.created_by,
                "reporter": draft_issue.reporter,
                "environment": draft_issue.environment,
                "assignee": draft_issue.assignee or "",
                "jira_issue_key": draft_issue.jira_issue_key or "",
                # Serialize complex objects as JSON strings
                "labels": json.dumps(draft_issue.labels) if draft_issue.labels else "[]",
                "components": json.dumps(draft_issue.components) if draft_issue.components else "[]",
                "error_context": json.dumps(serialize_for_json(asdict(draft_issue.error_context))) if draft_issue.error_context else "",
                "root_cause_analysis": json.dumps(serialize_for_json(asdict(draft_issue.root_cause_analysis))) if draft_issue.root_cause_analysis else ""
            }
            
            # Add to issues collection
            self.issues_collection.add(
                ids=[doc_id],
                documents=[searchable_text],
                metadatas=[metadata]
            )
            
            # Add error context to separate collection for similarity search
            if draft_issue.error_context:
                self._add_error_context(issue_id, draft_issue.error_context)
            
            # Add root cause analysis to knowledge base
            if draft_issue.root_cause_analysis:
                self._add_root_cause_analysis(issue_id, draft_issue.root_cause_analysis)
            
            # Create audit log
            self._create_audit_log(issue_id, "CREATED", "system", new_values=asdict(draft_issue))
            
            logger.info(f"Created draft issue {issue_id}: {draft_issue.title}")
            return issue_id
            
        except Exception as e:
            logger.error(f"Failed to create draft issue: {e}")
            raise
    
    def _create_searchable_text(self, draft_issue: DraftIssue) -> str:
        """Create searchable text from draft issue for embedding"""
        text_parts = [
            draft_issue.title,
            draft_issue.description
        ]
        
        # Add error context message
        if draft_issue.error_context:
            text_parts.extend([
                draft_issue.error_context.message,
                draft_issue.error_context.log_file,
                draft_issue.error_context.log_level
            ])
        
        # Add root cause analysis
        if draft_issue.root_cause_analysis:
            text_parts.extend([
                draft_issue.root_cause_analysis.likely_cause,
                draft_issue.root_cause_analysis.suggested_fix or ""
            ])
        
        # Add labels and components
        text_parts.extend(draft_issue.labels)
        text_parts.extend(draft_issue.components)
        
        return " ".join(filter(None, text_parts))
    
    def _find_duplicate_issue(self, error_hash: str) -> Optional[int]:
        """Find existing issue with same error hash"""
        try:
            results = self.issues_collection.get(
                where={"error_hash": error_hash}
            )
            
            if results['ids']:
                # Extract issue ID from first match
                doc_id = results['ids'][0]
                return int(doc_id.split('_')[1])
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to find duplicate issue: {e}")
            return None
    
    def _handle_duplicate_issue(self, draft_issue: DraftIssue, existing_issue_id: int) -> int:
        """Update existing issue with duplicate error"""
        try:
            doc_id = f"issue_{existing_issue_id}"
            
            # Get existing issue
            results = self.issues_collection.get(ids=[doc_id])
            if not results['metadatas']:
                logger.error(f"Existing issue {existing_issue_id} not found")
                return self.create_draft_issue(draft_issue)
            
            existing_metadata = results['metadatas'][0]
            old_count = self._safe_get_int(existing_metadata, 'occurrence_count', 1)
            new_count = old_count + 1
            
            # Update metadata
            updates = {
                "occurrence_count": str(new_count),
                "last_seen": draft_issue.last_seen,
                "updated_at": datetime.now().isoformat()
            }
            
            # Update the document
            self.issues_collection.update(
                ids=[doc_id],
                metadatas=[{**existing_metadata, **updates}]
            )
            
            # Create audit log
            self._create_audit_log(
                existing_issue_id, "DUPLICATE_DETECTED", "system",
                old_values={"occurrence_count": old_count},
                new_values={"occurrence_count": new_count},
                notes="Duplicate error detected, count incremented"
            )
            
            logger.info(f"Updated duplicate issue {existing_issue_id}, count: {new_count}")
            return existing_issue_id
            
        except Exception as e:
            logger.error(f"Failed to handle duplicate issue: {e}")
            return self.create_draft_issue(draft_issue)
    
    def _add_error_context(self, issue_id: int, error_context: ErrorContext):
        """Add error context to separate collection for similarity search"""
        try:
            doc_id = f"error_context_{issue_id}"
            
            # Create searchable text from error context
            context_text = " ".join(filter(None, [
                error_context.message,
                error_context.log_file,
                error_context.log_level,
                error_context.stack_trace or ""
            ]))
            
            context_metadata = serialize_dict_for_chroma(asdict(error_context))
            context_metadata.update({
                "doc_type": "error_context",
                "issue_id": str(issue_id),
                "timestamp": error_context.timestamp
            })
            
            self.error_context_collection.add(
                ids=[doc_id],
                documents=[context_text],
                metadatas=[context_metadata]
            )
            
        except Exception as e:
            logger.error(f"Failed to add error context: {e}")
    
    def _add_root_cause_analysis(self, issue_id: int, rca: RootCauseAnalysis):
        """Add root cause analysis to knowledge base collection"""
        try:
            doc_id = f"rca_{issue_id}"
            
            # Create searchable text from RCA
            rca_text = " ".join(filter(None, [
                rca.likely_cause,
                rca.suggested_fix or "",
                " ".join(rca.affected_components),
                " ".join(rca.similar_issues)
            ]))
            
            rca_metadata = serialize_dict_for_chroma(asdict(rca))
            rca_metadata.update({
                "doc_type": "root_cause_analysis",
                "issue_id": str(issue_id),
                "confidence_score": str(rca.confidence_score)
            })
            
            self.rca_collection.add(
                ids=[doc_id],
                documents=[rca_text],
                metadatas=[rca_metadata]
            )
            
        except Exception as e:
            logger.error(f"Failed to add root cause analysis: {e}")
    
    def get_draft_issue(self, issue_id: int) -> Optional[DraftIssue]:
        """Get a single draft issue by ID"""
        try:
            doc_id = f"issue_{issue_id}"
            results = self.issues_collection.get(ids=[doc_id])
            
            if not results['metadatas']:
                return None
            
            return self._metadata_to_draft_issue(results['metadatas'][0])
            
        except Exception as e:
            logger.error(f"Failed to get draft issue {issue_id}: {e}")
            return None
    
    def get_draft_issues(self, status: Optional[IssueStatus] = None, 
                        priority: Optional[IssuePriority] = None,
                        limit: int = 100, offset: int = 0) -> List[DraftIssue]:
        """Get draft issues with optional filtering"""
        try:
            # Build where conditions
            conditions = [{"doc_type": {"$eq": "draft_issue"}}]
            
            # Add filters
            if status:
                conditions.append({"status": {"$eq": status.value}})
            if priority:
                conditions.append({"priority": {"$eq": priority.value}})
            
            # Build where clause - use $and if multiple conditions
            if len(conditions) == 1:
                where_clause = conditions[0]
            else:
                where_clause = {"$and": conditions}
            
            # Get results
            results = self.issues_collection.get(
                where=where_clause,
                limit=limit,
                offset=offset
            )
            
            issues = []
            for metadata in results['metadatas']:
                issue = self._metadata_to_draft_issue(metadata)
                if issue:
                    issues.append(issue)
            
            # Sort by creation date (Chroma doesn't support ordering)
            issues.sort(key=lambda x: x.created_at, reverse=True)
            
            return issues
            
        except Exception as e:
            logger.error(f"Failed to get draft issues: {e}")
            return []
    
    def search_draft_issues(self, query: str, limit: int = 50) -> List[Tuple[DraftIssue, float]]:
        """Search draft issues using vector similarity"""
        try:
            # Perform semantic search
            results = self.issues_collection.query(
                query_texts=[query],
                n_results=limit,
                where={"doc_type": "draft_issue"}
            )
            
            issues_with_scores = []
            
            if results['metadatas'] and results['distances']:
                for metadata, distance in zip(results['metadatas'][0], results['distances'][0]):
                    issue = self._metadata_to_draft_issue(metadata)
                    if issue:
                        # Convert distance to similarity score (0-1, higher is better)
                        similarity_score = max(0, 1 - distance)
                        issues_with_scores.append((issue, similarity_score))
            
            # Sort by similarity score
            issues_with_scores.sort(key=lambda x: x[1], reverse=True)
            
            return issues_with_scores
            
        except Exception as e:
            logger.error(f"Failed to search draft issues: {e}")
            return []
    
    def find_similar_errors(self, error_context: ErrorContext, limit: int = 10) -> List[Tuple[int, float]]:
        """Find similar errors using error context embedding"""
        try:
            # Create query text from error context
            query_text = " ".join(filter(None, [
                error_context.message,
                error_context.log_file,
                error_context.log_level
            ]))
            
            # Search error contexts
            results = self.error_context_collection.query(
                query_texts=[query_text],
                n_results=limit
            )
            
            similar_errors = []
            
            if results['metadatas'] and results['distances']:
                for metadata, distance in zip(results['metadatas'][0], results['distances'][0]):
                    issue_id = int(metadata['issue_id'])
                    similarity_score = max(0, 1 - distance)
                    similar_errors.append((issue_id, similarity_score))
            
            return similar_errors
            
        except Exception as e:
            logger.error(f"Failed to find similar errors: {e}")
            return []
    
    def get_root_cause_suggestions(self, error_description: str, limit: int = 5) -> List[Tuple[RootCauseAnalysis, float]]:
        """Get root cause suggestions based on similar past analyses"""
        try:
            results = self.rca_collection.query(
                query_texts=[error_description],
                n_results=limit
            )
            
            suggestions = []
            
            if results['metadatas'] and results['distances']:
                for metadata, distance in zip(results['metadatas'][0], results['distances'][0]):
                    rca = self._metadata_to_rca(metadata)
                    if rca:
                        similarity_score = max(0, 1 - distance)
                        suggestions.append((rca, similarity_score))
            
            return suggestions
            
        except Exception as e:
            logger.error(f"Failed to get root cause suggestions: {e}")
            return []
    
    def update_draft_issue(self, issue_id: int, updates: Dict[str, Any], 
                          user: str = "system") -> bool:
        """Update an existing draft issue"""
        try:
            doc_id = f"issue_{issue_id}"
            
            # Get existing issue
            results = self.issues_collection.get(ids=[doc_id])
            if not results['metadatas']:
                logger.error(f"Draft issue {issue_id} not found")
                return False
            
            existing_metadata = results['metadatas'][0]
            old_values = dict(existing_metadata)
            
            # Apply updates
            new_metadata = dict(existing_metadata)
            for key, value in updates.items():
                if hasattr(DraftIssue, key):
                    serialized_value = serialize_for_json(value)
                    new_metadata[key] = str(serialized_value) if not isinstance(serialized_value, str) else serialized_value
            
            # Update timestamp
            new_metadata["updated_at"] = datetime.now().isoformat()
            
            # Update the document
            self.issues_collection.update(
                ids=[doc_id],
                metadatas=[new_metadata]
            )
            
            # Create audit log
            self._create_audit_log(issue_id, "UPDATED", user,
                                 old_values=old_values,
                                 new_values=new_metadata)
            
            logger.info(f"Updated draft issue {issue_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to update draft issue {issue_id}: {e}")
            return False
    
    def delete_draft_issue(self, issue_id: int, user: str = "system") -> bool:
        """Delete a draft issue and related records"""
        try:
            doc_id = f"issue_{issue_id}"
            
            # Get existing issue for audit
            results = self.issues_collection.get(ids=[doc_id])
            if not results['metadatas']:
                logger.error(f"Draft issue {issue_id} not found")
                return False
            
            issue_metadata = results['metadatas'][0]
            
            # Delete from all collections
            self.issues_collection.delete(ids=[doc_id])
            
            # Delete related error context
            error_context_id = f"error_context_{issue_id}"
            try:
                self.error_context_collection.delete(ids=[error_context_id])
            except:
                pass  # May not exist
            
            # Delete related RCA
            rca_id = f"rca_{issue_id}"
            try:
                self.rca_collection.delete(ids=[rca_id])
            except:
                pass  # May not exist
            
            # Create audit log
            self._create_audit_log(issue_id, "DELETED", user, old_values=issue_metadata)
            
            logger.info(f"Deleted draft issue {issue_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to delete draft issue {issue_id}: {e}")
            return False
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get database statistics"""
        try:
            # Get all issues
            results = self.issues_collection.get(where={"doc_type": "draft_issue"})
            
            if not results['metadatas']:
                return {
                    "by_status": {},
                    "by_priority": {},
                    "created_last_24h": 0,
                    "most_common": []
                }
            
            # Process statistics
            from collections import defaultdict
            by_status = defaultdict(int)
            by_priority = defaultdict(int)
            created_last_24h = 0
            most_common_titles = defaultdict(int)
            
            cutoff_time = datetime.now() - timedelta(hours=24)
            
            for metadata in results['metadatas']:
                # Count by status and priority
                by_status[metadata.get("status", "Unknown")] += 1
                by_priority[metadata.get("priority", "Unknown")] += 1
                
                # Count recent issues
                created_at = metadata.get("created_at", "")
                if created_at:
                    try:
                        issue_time = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
                        if issue_time > cutoff_time:
                            created_last_24h += 1
                    except ValueError:
                        pass
                
                # Count common titles
                title = metadata.get("title", "")[:50]
                if title:
                    most_common_titles[title] += 1
            
            # Get top 10 most common issues
            most_common = sorted(most_common_titles.items(), key=lambda x: x[1], reverse=True)[:10]
            
            return {
                "by_status": dict(by_status),
                "by_priority": dict(by_priority),
                "created_last_24h": created_last_24h,
                "most_common": most_common,
                "total_issues": len(results['metadatas']),
                "total_error_contexts": len(self.error_context_collection.get()['ids']),
                "total_rca_entries": len(self.rca_collection.get()['ids'])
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
            audit_id = self._next_audit_id
            self._next_audit_id += 1
            
            audit_entry = {
                "id": str(audit_id),
                "draft_issue_id": str(draft_issue_id),
                "action": action,
                "user": user,
                "timestamp": datetime.now().isoformat(),
                "doc_type": "audit_log"
            }
            
            # Add optional fields only if they have values (avoid None)
            if old_values:
                audit_entry["old_values"] = json.dumps(serialize_for_json(old_values))
            if new_values:
                audit_entry["new_values"] = json.dumps(serialize_for_json(new_values))
            if notes:
                audit_entry["notes"] = notes
            
            # Create document text for embedding
            doc_text = f"{action} {user} {notes or ''}"
            
            doc_id = f"audit_{audit_id}"
            
            self.audit_collection.add(
                ids=[doc_id],
                documents=[doc_text],
                metadatas=[audit_entry]
            )
            
        except Exception as e:
            logger.error(f"Failed to create audit log: {e}")
    
    def get_audit_logs(self, draft_issue_id: int) -> List[AuditLog]:
        """Get audit logs for a specific draft issue"""
        try:
            results = self.audit_collection.get(
                where={
                    "$and": [
                        {"doc_type": {"$eq": "audit_log"}},
                        {"draft_issue_id": {"$eq": str(draft_issue_id)}}
                    ]
                }
            )
            
            logs = []
            for metadata in results['metadatas']:
                try:
                    old_values = json.loads(metadata['old_values']) if metadata.get('old_values') else None
                    new_values = json.loads(metadata['new_values']) if metadata.get('new_values') else None
                    
                    audit_log = AuditLog(
                        id=int(metadata['id']),
                        draft_issue_id=int(metadata['draft_issue_id']),
                        action=metadata['action'],
                        user=metadata['user'],
                        timestamp=metadata['timestamp'],
                        old_values=old_values,
                        new_values=new_values,
                        notes=metadata.get('notes')
                    )
                    logs.append(audit_log)
                    
                except (ValueError, KeyError) as e:
                    logger.warning(f"Failed to parse audit log: {e}")
                    continue
            
            # Sort by timestamp
            logs.sort(key=lambda x: x.timestamp, reverse=True)
            return logs
            
        except Exception as e:
            logger.error(f"Failed to get audit logs for issue {draft_issue_id}: {e}")
            return []
    
    def _safe_get_str(self, metadata: Any, key: str, default: str = "") -> str:
        """Safely get string value from metadata"""
        try:
            value = metadata.get(key, default)
            return str(value) if value is not None else default
        except (AttributeError, TypeError):
            return default
    
    def _safe_get_int(self, metadata: Any, key: str, default: int = 0) -> int:
        """Safely get integer value from metadata"""
        try:
            value = metadata.get(key, default)
            return int(value) if value is not None else default
        except (ValueError, TypeError, AttributeError):
            return default
    
    def _metadata_to_draft_issue(self, metadata: Any) -> Optional[DraftIssue]:
        """Convert Chroma metadata to DraftIssue object"""
        try:
            # Handle error_context
            error_context = None
            ec_str = self._safe_get_str(metadata, "error_context")
            if ec_str:
                try:
                    ec_data = json.loads(ec_str)
                    error_context = ErrorContext(
                        timestamp=ec_data.get("timestamp", ""),
                        log_file=ec_data.get("log_file", ""),
                        line_number=int(ec_data.get("line_number", 0)),
                        log_level=ec_data.get("log_level", ""),
                        message=ec_data.get("message", ""),
                        stack_trace=ec_data.get("stack_trace"),
                        preceding_lines=ec_data.get("preceding_lines", []),
                        following_lines=ec_data.get("following_lines", [])
                    )
                except (json.JSONDecodeError, KeyError, ValueError):
                    pass
            
            # Handle root_cause_analysis
            root_cause_analysis = None
            rca_str = self._safe_get_str(metadata, "root_cause_analysis")
            if rca_str:
                try:
                    rca_data = json.loads(rca_str)
                    root_cause_analysis = RootCauseAnalysis(
                        likely_cause=rca_data.get("likely_cause", ""),
                        confidence_score=float(rca_data.get("confidence_score", 0.0)),
                        suggested_fix=rca_data.get("suggested_fix"),
                        affected_components=rca_data.get("affected_components", []),
                        similar_issues=rca_data.get("similar_issues", [])
                    )
                except (json.JSONDecodeError, KeyError, ValueError):
                    pass
            
            # Handle lists
            labels = []
            labels_str = self._safe_get_str(metadata, "labels", "[]")
            try:
                labels = json.loads(labels_str) if labels_str else []
            except json.JSONDecodeError:
                pass
            
            components = []
            components_str = self._safe_get_str(metadata, "components", "[]")
            try:
                components = json.loads(components_str) if components_str else []
            except json.JSONDecodeError:
                pass
            
            return DraftIssue(
                id=self._safe_get_int(metadata, "issue_id", self._safe_get_int(metadata, "id", 0)),
                error_hash=self._safe_get_str(metadata, "error_hash"),
                title=self._safe_get_str(metadata, "title"),
                description=self._safe_get_str(metadata, "description"),
                priority=IssuePriority(self._safe_get_str(metadata, "priority", IssuePriority.MEDIUM.value)),
                severity=IssueSeverity(self._safe_get_str(metadata, "severity", IssueSeverity.MAJOR.value)),
                status=IssueStatus(self._safe_get_str(metadata, "status", IssueStatus.DRAFT.value)),
                labels=labels,
                components=components,
                error_context=error_context,
                root_cause_analysis=root_cause_analysis,
                occurrence_count=self._safe_get_int(metadata, "occurrence_count", 1),
                first_seen=self._safe_get_str(metadata, "first_seen"),
                last_seen=self._safe_get_str(metadata, "last_seen"),
                created_at=self._safe_get_str(metadata, "created_at"),
                updated_at=self._safe_get_str(metadata, "updated_at"),
                created_by=self._safe_get_str(metadata, "created_by", "log-monitor-agent"),
                assignee=self._safe_get_str(metadata, "assignee") or None,
                reporter=self._safe_get_str(metadata, "reporter", "system"),
                environment=self._safe_get_str(metadata, "environment", "production"),
                jira_issue_key=self._safe_get_str(metadata, "jira_issue_key") or None
            )
            
        except Exception as e:
            logger.error(f"Failed to convert metadata to DraftIssue: {e}")
            return None
    
    def _metadata_to_rca(self, metadata: Dict[str, Any]) -> Optional[RootCauseAnalysis]:
        """Convert metadata to RootCauseAnalysis object"""
        try:
            return RootCauseAnalysis(
                likely_cause=metadata.get("likely_cause", ""),
                confidence_score=float(metadata.get("confidence_score", 0.0)),
                suggested_fix=metadata.get("suggested_fix"),
                affected_components=json.loads(metadata.get("affected_components", "[]")) if isinstance(metadata.get("affected_components"), str) else metadata.get("affected_components", []),
                similar_issues=json.loads(metadata.get("similar_issues", "[]")) if isinstance(metadata.get("similar_issues"), str) else metadata.get("similar_issues", [])
            )
        except Exception as e:
            logger.error(f"Failed to convert metadata to RootCauseAnalysis: {e}")
            return None
    
    def reset_database(self):
        """Reset all collections (for testing/development)"""
        try:
            self.client.reset()
            self._init_collections()
            self._next_issue_id = 1
            self._next_audit_id = 1
            logger.info("Database reset successfully")
        except Exception as e:
            logger.error(f"Failed to reset database: {e}")
            raise


# Create alias for backward compatibility
ChromaDraftIssueDatabase = ChromaDataStore
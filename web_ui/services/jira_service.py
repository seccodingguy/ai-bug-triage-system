"""
Jira Service - Handles integration with Jira for ticket management
Provides bug report synchronization and ticket creation
"""

import asyncio
import logging
import httpx
import base64
from typing import Dict, Any, Optional, List
from datetime import datetime
import os

logfilename = os.path.join("logs", "web_ui-jira_service.log")

# Configure logging
logging.basicConfig(
    filename=logfilename,
    level=logging.DEBUG,  # Changed from DEBUG to INFO to prevent log spam
    filemode="a",  # Changed from "w" to "a" to append instead of overwrite
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)
FileOutputHandler = logging.FileHandler(logfilename)

logger.addHandler(FileOutputHandler)



class JiraService:
    """Service for integrating with Jira"""
    
    def __init__(self, config):
        self.config = config
        self.client = None
        self.is_connected = False
        self.project_info = {}
    
    async def connect(self) -> bool:
        """Connect to Jira server"""
        if not self.config.jira.enabled:
            logger.info("Jira integration is disabled in configuration")
            return False
        
        if not all([self.config.jira.server_url, self.config.jira.username, self.config.jira.api_token]):
            logger.error("Jira configuration is incomplete")
            return False
        
        try:
            # Create auth header
            auth_string = f"{self.config.jira.username}:{self.config.jira.api_token}"
            auth_bytes = auth_string.encode('utf-8')
            auth_header = base64.b64encode(auth_bytes).decode('utf-8')
            
            headers = {
                "Authorization": f"Basic {auth_header}",
                "Content-Type": "application/json",
                "Accept": "application/json"
            }
            
            self.client = httpx.AsyncClient(headers=headers, timeout=30.0)
            
            # Test connection by getting user info
            response = await self.client.get(f"{self.config.jira.server_url}/rest/api/2/myself")
            
            if response.status_code == 200:
                user_info = response.json()
                logger.info(f"Connected to Jira as {user_info.get('displayName', 'Unknown')}")
                
                # Get project info if project key is configured
                if self.config.jira.project_key:
                    await self._load_project_info()
                
                self.is_connected = True
                return True
            else:
                logger.error(f"Failed to connect to Jira: HTTP {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"Failed to connect to Jira: {e}")
            if self.client:
                await self.client.aclose()
                self.client = None
            return False
    
    async def disconnect(self):
        """Disconnect from Jira"""
        if self.client:
            await self.client.aclose()
            self.client = None
        self.is_connected = False
        self.project_info = {}
        logger.info("Disconnected from Jira")
    
    async def _load_project_info(self):
        """Load project information including available issue types"""
        try:
            response = await self.client.get(
                f"{self.config.jira.server_url}/rest/api/2/project/{self.config.jira.project_key}"
            )
            
            if response.status_code == 200:
                self.project_info = response.json()
                logger.info(f"Loaded project info for {self.project_info.get('name', 'Unknown')}")
                
                # Log available issue types for debugging
                if 'issueTypes' in self.project_info:
                    issue_types = [it['name'] for it in self.project_info['issueTypes']]
                    logger.info(f"Available issue types in project: {issue_types}")
                    
            else:
                logger.info(f"Could not load project info for key '{self.config.jira.project_key}': HTTP {response.status_code}")
                logger.info("This is not a critical error - Jira connection is still functional")
                
        except Exception as e:
            logger.info(f"Failed to load project info: {e} - Jira connection is still functional")
    
    def _get_valid_issue_type(self, issue_type_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Get a valid issue type for ticket creation
        
        Args:
            issue_type_id: Optional specific issue type ID to use
        
        Returns the issue type configuration with either name or ID.
        If issue_type_id provided, uses that. Otherwise, prefers the configured 
        issue_type, falls back to first available Bug-like type.
        """
        # If specific issue type ID provided, use it
        if issue_type_id:
            logger.info(f"Using provided issue type ID: {issue_type_id}")
            return {"id": issue_type_id}
        
        if not self.project_info or 'issueTypes' not in self.project_info:
            # No project info, use configured name and hope it works
            logger.warning("No project info available, using configured issue type")
            return {"name": self.config.jira.issue_type}
        
        issue_types = self.project_info['issueTypes']
        configured_type = self.config.jira.issue_type
        
        # Try exact match (case-sensitive)
        for it in issue_types:
            if it['name'] == configured_type:
                logger.info(f"Found exact match for issue type: {configured_type}")
                return {"id": it['id']}
        
        # Try case-insensitive match
        for it in issue_types:
            if it['name'].lower() == configured_type.lower():
                logger.info(f"Found case-insensitive match for issue type: {it['name']} (configured: {configured_type})")
                return {"id": it['id']}
        
        # Try to find Bug-like types
        bug_keywords = ['bug', 'defect', 'error', 'issue']
        for keyword in bug_keywords:
            for it in issue_types:
                if keyword in it['name'].lower():
                    logger.warning(f"Configured issue type '{configured_type}' not found. Using '{it['name']}' instead")
                    return {"id": it['id']}
        
        # Last resort: use first non-subtask issue type
        for it in issue_types:
            if not it.get('subtask', False):
                logger.warning(f"No Bug-like issue type found. Using first available: '{it['name']}'")
                return {"id": it['id']}
        
        # If all else fails, use configured name
        logger.error(f"Could not find any valid issue type. Available types: {[it['name'] for it in issue_types]}")
        return {"name": configured_type}
    
    async def create_ticket(self, bug_report: Dict[str, Any], processing_result: Dict[str, Any] = None, 
                           issue_type_id: Optional[str] = None) -> Dict[str, Any]:
        """Create a Jira ticket from a bug report
        
        Args:
            bug_report: Bug report data
            processing_result: Optional processing results
            issue_type_id: Optional specific Jira issue type ID to use
        """
        if not self.is_connected:
            return {"success": False, "error": "Not connected to Jira"}
        
        try:
            # Map severity to Jira priority
            severity = processing_result.get("severity", {}).get("severity", "medium") if processing_result else "medium"
            priority_name = self.config.jira.priority_mapping.get(severity, "Medium")
            
            # Prepare ticket data
            title = bug_report.get("title", "Untitled Bug Report")
            description = self._format_description(bug_report, processing_result)
            
            # Get priority ID
            priority_id = await self._get_priority_id(priority_name)
            
            # Get valid issue type (with fallback logic or use provided ID)
            issue_type = self._get_valid_issue_type(issue_type_id)
            
            issue_data = {
                "fields": {
                    "project": {"key": self.config.jira.project_key},
                    "summary": title,
                    "description": description,
                    "issuetype": issue_type,
                }
            }
            
            # Add priority if found
            if priority_id:
                issue_data["fields"]["priority"] = {"id": priority_id}
            
            # Add labels if available
            labels = []
            if bug_report.get("tags"):
                labels.extend([tag.replace(" ", "_") for tag in bug_report["tags"]])
            if processing_result:
                labels.append(f"auto_severity_{severity}")
                labels.append("auto_processed")
            
            if labels:
                issue_data["fields"]["labels"] = labels
            
            # Create the issue
            response = await self.client.post(
                f"{self.config.jira.server_url}/rest/api/2/issue",
                json=issue_data
            )
            
            if response.status_code == 201:
                ticket_data = response.json()
                ticket_key = ticket_data["key"]
                
                logger.info(f"Created Jira ticket: {ticket_key}")
                
                return {
                    "success": True,
                    "ticket_key": ticket_key,
                    "ticket_url": f"{self.config.jira.server_url}/browse/{ticket_key}",
                    "ticket_id": ticket_data["id"],
                    "created_at": datetime.now().isoformat()
                }
            else:
                error_msg = f"Failed to create Jira ticket: HTTP {response.status_code}"
                try:
                    error_details = response.json()
                    error_msg += f"ERROR - {error_details}"
                    logger.error(error_msg)
                except:
                    pass
                
                return {"success": False, "error": error_msg}
                
        except Exception as e:
            logger.error(f"Failed to create Jira ticket: {e}")
            return {"success": False, "error": str(e)}
    
    async def update_ticket(self, ticket_key: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        """Update an existing Jira ticket"""
        if not self.is_connected:
            return {"success": False, "error": "Not connected to Jira"}
        
        try:
            # Prepare update data
            update_data = {"fields": {}}
            
            if "status" in updates:
                # For status updates, we need to use transitions
                return await self._transition_ticket(ticket_key, updates["status"])
            
            if "priority" in updates:
                priority_id = await self._get_priority_id(updates["priority"])
                if priority_id:
                    update_data["fields"]["priority"] = {"id": priority_id}
            
            if "assignee" in updates:
                update_data["fields"]["assignee"] = {"name": updates["assignee"]}
            
            if "labels" in updates:
                update_data["fields"]["labels"] = updates["labels"]
            
            if "description" in updates:
                update_data["fields"]["description"] = updates["description"]
            
            # Update the issue
            response = await self.client.put(
                f"{self.config.jira.server_url}/rest/api/2/issue/{ticket_key}",
                json=update_data
            )
            
            if response.status_code == 204:
                return {
                    "success": True,
                    "ticket_key": ticket_key,
                    "updated_at": datetime.now().isoformat()
                }
            else:
                return {
                    "success": False,
                    "error": f"Failed to update ticket: HTTP {response.status_code}"
                }
                
        except Exception as e:
            logger.error(f"Failed to update Jira ticket: {e}")
            return {"success": False, "error": str(e)}
    
    async def get_ticket_status(self, ticket_key: str) -> Dict[str, Any]:
        """Get the current status of a Jira ticket"""
        if not self.is_connected:
            return {"success": False, "error": "Not connected to Jira"}
        
        try:
            response = await self.client.get(
                f"{self.config.jira.server_url}/rest/api/2/issue/{ticket_key}"
            )
            
            if response.status_code == 200:
                ticket_data = response.json()
                fields = ticket_data["fields"]
                
                return {
                    "success": True,
                    "ticket_key": ticket_key,
                    "status": fields["status"]["name"],
                    "priority": fields.get("priority", {}).get("name", "Unknown"),
                    "assignee": fields.get("assignee", {}).get("displayName", "Unassigned"),
                    "summary": fields["summary"],
                    "created": fields["created"],
                    "updated": fields["updated"],
                    "url": f"{self.config.jira.server_url}/browse/{ticket_key}"
                }
            else:
                return {
                    "success": False,
                    "error": f"Failed to get ticket status: HTTP {response.status_code}"
                }
                
        except Exception as e:
            logger.error(f"Failed to get Jira ticket status: {e}")
            return {"success": False, "error": str(e)}
    
    async def search_tickets(self, query: str, max_results: int = 50) -> Dict[str, Any]:
        """Search for Jira tickets"""
        if not self.is_connected:
            return {"success": False, "error": "Not connected to Jira"}
        
        try:
            # Build JQL query
            jql = f'project = "{self.config.jira.project_key}" AND text ~ "{query}"'
            
            params = {
                "jql": jql,
                "maxResults": max_results,
                "fields": "key,summary,status,priority,assignee,created,updated"
            }
            
            response = await self.client.get(
                f"{self.config.jira.server_url}/rest/api/2/search",
                params=params
            )
            
            if response.status_code == 200:
                data = response.json()
                issues = []
                
                for issue in data.get("issues", []):
                    fields = issue["fields"]
                    issues.append({
                        "key": issue["key"],
                        "summary": fields["summary"],
                        "status": fields["status"]["name"],
                        "priority": fields.get("priority", {}).get("name", "Unknown"),
                        "assignee": fields.get("assignee", {}).get("displayName", "Unassigned"),
                        "created": fields["created"],
                        "updated": fields["updated"],
                        "url": f"{self.config.jira.server_url}/browse/{issue['key']}"
                    })
                
                return {
                    "success": True,
                    "query": query,
                    "total": data.get("total", 0),
                    "issues": issues
                }
            else:
                return {
                    "success": False,
                    "error": f"Failed to search tickets: HTTP {response.status_code}"
                }
                
        except Exception as e:
            logger.error(f"Failed to search Jira tickets: {e}")
            return {"success": False, "error": str(e)}
    
    def _format_description(self, bug_report: Dict[str, Any], processing_result: Dict[str, Any] = None) -> str:
        """Format bug report for Jira description"""
        
        description_parts = []
        
        # Original description
        if bug_report.get("description"):
            description_parts.append("h3. Description")
            description_parts.append(bug_report["description"])
            description_parts.append("")
        
        # Environment
        if bug_report.get("environment"):
            description_parts.append("h3. Environment")
            description_parts.append(bug_report["environment"])
            description_parts.append("")
        
        # Steps to reproduce
        if bug_report.get("steps"):
            description_parts.append("h3. Steps to Reproduce")
            if isinstance(bug_report["steps"], list):
                for i, step in enumerate(bug_report["steps"], 1):
                    description_parts.append(f"{i}. {step}")
            else:
                description_parts.append(bug_report["steps"])
            description_parts.append("")
        
        # Expected vs actual
        if bug_report.get("expected"):
            description_parts.append("h3. Expected Result")
            description_parts.append(bug_report["expected"])
            description_parts.append("")
        
        if bug_report.get("actual"):
            description_parts.append("h3. Actual Result")
            description_parts.append(bug_report["actual"])
            description_parts.append("")
        
        # AI Analysis (if available)
        if processing_result:
            description_parts.append("h3. AI Analysis")
            
            severity_data = processing_result.get("severity", {})
            if severity_data:
                description_parts.append(f"*Predicted Severity:* {severity_data.get('severity', 'Unknown').title()}")
                description_parts.append(f"*Priority:* {severity_data.get('priority', 'Unknown')}")
                description_parts.append(f"*Confidence:* {severity_data.get('confidence', 0):.2f}")
                
                if severity_data.get("reasoning"):
                    description_parts.append(f"*Reasoning:* {severity_data['reasoning']}")
            
            assignment_data = processing_result.get("assignment", {})
            if assignment_data:
                description_parts.append(f"*Recommended Team:* {assignment_data.get('team', 'Unknown')}")
                description_parts.append(f"*Estimated Resolution:* {assignment_data.get('estimated_resolution_time', 'Unknown')}")
            
            description_parts.append("")
            description_parts.append(f"_Auto-processed on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}_")
        
        return "\n".join(description_parts)
    
    async def _get_priority_id(self, priority_name: str) -> Optional[str]:
        """Get Jira priority ID by name"""
        try:
            response = await self.client.get(f"{self.config.jira.server_url}/rest/api/2/priority")
            
            if response.status_code == 200:
                priorities = response.json()
                for priority in priorities:
                    if priority["name"].lower() == priority_name.lower():
                        return priority["id"]
            
            return None
            
        except Exception as e:
            logger.warning(f"Failed to get priority ID: {e}")
            return None
    
    async def _transition_ticket(self, ticket_key: str, new_status: str) -> Dict[str, Any]:
        """Transition a ticket to a new status"""
        try:
            # Get available transitions
            response = await self.client.get(
                f"{self.config.jira.server_url}/rest/api/2/issue/{ticket_key}/transitions"
            )
            
            if response.status_code != 200:
                return {"success": False, "error": "Failed to get transitions"}
            
            transitions = response.json()["transitions"]
            
            # Find matching transition
            transition_id = None
            for transition in transitions:
                if transition["to"]["name"].lower() == new_status.lower():
                    transition_id = transition["id"]
                    break
            
            if not transition_id:
                return {"success": False, "error": f"No transition found to status: {new_status}"}
            
            # Execute transition
            response = await self.client.post(
                f"{self.config.jira.server_url}/rest/api/2/issue/{ticket_key}/transitions",
                json={"transition": {"id": transition_id}}
            )
            
            if response.status_code == 204:
                return {"success": True, "ticket_key": ticket_key, "new_status": new_status}
            else:
                return {"success": False, "error": f"Failed to transition ticket: HTTP {response.status_code}"}
                
        except Exception as e:
            logger.error(f"Failed to transition ticket: {e}")
            return {"success": False, "error": str(e)}
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform health check on Jira service"""
        if not self.is_connected:
            return {
                "healthy": False,
                "message": "Not connected to Jira",
                "timestamp": datetime.now().isoformat()
            }
        
        try:
            # Test connection by getting server info
            response = await self.client.get(f"{self.config.jira.server_url}/rest/api/2/serverInfo")
            
            if response.status_code == 200:
                server_info = response.json()
                return {
                    "healthy": True,
                    "message": "OK",
                    "server_title": server_info.get("serverTitle", "Unknown"),
                    "version": server_info.get("version", "Unknown"),
                    "project_key": self.config.jira.project_key,
                    "project_name": self.project_info.get("name", "Unknown"),
                    "timestamp": datetime.now().isoformat()
                }
            else:
                return {
                    "healthy": False,
                    "message": f"Server responded with HTTP {response.status_code}",
                    "timestamp": datetime.now().isoformat()
                }
                
        except Exception as e:
            return {
                "healthy": False,
                "message": f"Health check failed: {str(e)}",
                "timestamp": datetime.now().isoformat()
            }
    
    def get_status(self) -> Dict[str, Any]:
        """Get current Jira service status"""
        return {
            "connected": self.is_connected,
            "enabled": self.config.jira.enabled,
            "server_url": self.config.jira.server_url,
            "username": self.config.jira.username,
            "project_key": self.config.jira.project_key,
            "project_name": self.project_info.get("name", "Unknown"),
            "auto_create_tickets": self.config.jira.auto_create_tickets,
            "timestamp": datetime.now().isoformat()
        }
    
    def get_available_issue_types(self) -> List[Dict[str, str]]:
        """Get available issue types from the connected Jira project
        
        Returns a list of dicts with 'id', 'name', and 'description' keys.
        Returns empty list if not connected or project info not loaded.
        """
        if not self.is_connected or not self.project_info:
            logger.warning("Cannot get issue types: not connected or project info not loaded")
            return []
        
        if 'issueTypes' not in self.project_info:
            logger.warning("Project info does not contain issue types")
            return []
        
        issue_types = []
        for it in self.project_info['issueTypes']:
            # Skip subtask types for draft issue creation
            if not it.get('subtask', False):
                issue_types.append({
                    'id': it['id'],
                    'name': it['name'],
                    'description': it.get('description', '')
                })
        
        return issue_types
    
    def create_ticket_sync(self, bug_report: Dict[str, Any], processing_result: Dict[str, Any] = None, 
                          issue_type_id: Optional[str] = None) -> Dict[str, Any]:
        """Synchronous wrapper for create_ticket - safe to call from Streamlit
        
        This method handles the event loop management to avoid 'Event loop is closed' errors.
        It temporarily reconnects the client if needed to work with the current event loop.
        
        Args:
            bug_report: Bug report data
            processing_result: Optional processing results
            issue_type_id: Optional specific Jira issue type ID to use
        """
        import asyncio
        import httpx
        import base64
        import traceback
        
        logger.info(f"create_ticket_sync called for bug_report: {bug_report.get('title', 'Unknown')}")
        if issue_type_id:
            logger.info(f"Using issue type ID: {issue_type_id}")
        
        if not self.is_connected:
            logger.error("Jira service not connected")
            return {"success": False, "error": "Not connected to Jira"}
        
        # Create a new event loop for this operation
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        try:
            # Save the old client
            old_client = self.client
            logger.debug("Saved old client")
            
            # Create auth header
            auth_string = f"{self.config.jira.username}:{self.config.jira.api_token}"
            auth_bytes = auth_string.encode('utf-8')
            auth_header = base64.b64encode(auth_bytes).decode('utf-8')
            
            headers = {
                "Authorization": f"Basic {auth_header}",
                "Content-Type": "application/json",
                "Accept": "application/json"
            }
            
            # Create a new client in this event loop
            logger.debug("Creating new httpx client")
            self.client = httpx.AsyncClient(headers=headers, timeout=30.0)
            
            # Run the async create_ticket method
            logger.info("Calling async create_ticket method")
            result = loop.run_until_complete(self.create_ticket(bug_report, processing_result, issue_type_id))
            logger.info(f"create_ticket returned: success={result.get('success')}, error={result.get('error', 'None')}")
            
            # Close the temporary client
            logger.debug("Closing temporary client")
            loop.run_until_complete(self.client.aclose())
            
            # Restore the old client
            self.client = old_client
            logger.debug("Restored old client")
            
            return result
            
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP Status Error in create_ticket_sync: {e.response.status_code} - {e.response.text}")
            logger.error(f"Request URL: {e.request.url}")
            return {"success": False, "error": f"HTTP {e.response.status_code}: {e.response.text[:200]}"}
        except httpx.RequestError as e:
            logger.error(f"HTTP Request Error in create_ticket_sync: {e}")
            return {"success": False, "error": f"Request error: {str(e)}"}
        except Exception as e:
            logger.error(f"Error in create_ticket_sync: {e}")
            logger.error(f"Traceback: {traceback.format_exc()}")
            return {"success": False, "error": str(e)}
        finally:
            # Close the loop
            logger.debug("Closing event loop")
            loop.close()
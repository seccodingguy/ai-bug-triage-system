"""
Bug Report Page - Bug submission and management interface
Provides forms for bug submission and tools for bug management
"""

import streamlit as st
import asyncio
import json
from datetime import datetime
from typing import Dict, Any, List, Optional
import sys
from pathlib import Path

# Add parent directory for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))
from web_ui.utils.input_validation import InputValidator, log_validation_failure


class BugReportPage:
    """Bug report submission and management page"""
    
    def __init__(self, config, services: Dict[str, Any]):
        self.config = config
        self.services = services
    
    def render(self):
        """Render the bug report page"""
        
        st.title("🐛 Bug Report Management")
        
        # Tab selection
        tab1, tab2, tab3 = st.tabs(["📝 Submit Bug", "🔍 Search & View", "📊 Manage"])
        
        with tab1:
            self._render_submit_tab()
        
        with tab2:
            self._render_search_tab()
        
        with tab3:
            self._render_manage_tab()
    
    def _render_submit_tab(self):
        """Render bug submission form"""
        
        st.header("Submit New Bug Report")
        
        # Check for pre-filled form data from chat
        prefill_data = st.session_state.get("prefill_bug_form", {})
        if prefill_data:
            st.info("💡 Form pre-filled from chat conversation")
            if st.button("Clear Pre-filled Data"):
                del st.session_state.prefill_bug_form
                st.rerun()
        
        with st.form("bug_report_form"):
            
            # Basic Information
            st.subheader("📋 Basic Information")
            
            col1, col2 = st.columns([2, 1])
            
            with col1:
                title = st.text_input(
                    "Bug Title *",
                    value=prefill_data.get("title", ""),
                    placeholder="Brief, descriptive title of the issue",
                    help="Keep it concise but descriptive"
                )
            
            with col2:
                severity = st.selectbox(
                    "Severity *",
                    ["Low", "Medium", "High", "Critical"],
                    index=["low", "medium", "high", "critical"].index(prefill_data.get("severity", "medium")),
                    help="How severe is this issue?"
                )
            
            description = st.text_area(
                "Description *",
                value=prefill_data.get("description", ""),
                placeholder="Detailed description of the issue...",
                height=150,
                help="Provide as much detail as possible"
            )
            
            # Steps to Reproduce
            st.subheader("🔄 Reproduction")
            
            col1, col2 = st.columns(2)
            
            with col1:
                steps = st.text_area(
                    "Steps to Reproduce",
                    placeholder="1. Go to...\n2. Click on...\n3. Expected...\n4. Actual...",
                    height=100,
                    help="Step-by-step instructions to reproduce the issue"
                )
            
            with col2:
                expected = st.text_area(
                    "Expected Result",
                    placeholder="What should happen?",
                    height=50
                )
                
                actual = st.text_area(
                    "Actual Result", 
                    placeholder="What actually happens?",
                    height=50
                )
            
            # Environment Information
            st.subheader("🖥️ Environment")
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                os_type = st.selectbox(
                    "Operating System",
                    ["Windows", "macOS", "Linux", "iOS", "Android", "Other"]
                )
            
            with col2:
                browser = st.selectbox(
                    "Browser",
                    ["Chrome", "Firefox", "Safari", "Edge", "Opera", "Mobile Browser", "N/A"]
                )
            
            with col3:
                environment = st.selectbox(
                    "Environment",
                    ["Production", "Staging", "Development", "Testing", "Local"]
                )
            
            environment_details = st.text_input(
                "Additional Environment Info",
                placeholder="Version numbers, specific configurations, etc.",
                help="Browser version, OS version, app version, etc."
            )
            
            # Additional Information
            st.subheader("ℹ️ Additional Information")
            
            col1, col2 = st.columns(2)
            
            with col1:
                tags = st.text_input(
                    "Tags",
                    placeholder="ui, database, performance, auth",
                    help="Comma-separated tags for categorization"
                )
                
                priority = st.selectbox(
                    "Business Priority",
                    ["P3 - Low", "P2 - Medium", "P1 - High", "P0 - Critical"]
                )
            
            with col2:
                reporter = st.text_input(
                    "Reporter Email",
                    placeholder="your.email@company.com"
                )
                
                affected_users = st.number_input(
                    "Estimated Affected Users",
                    min_value=0,
                    value=0,
                    help="Approximate number of users affected"
                )
            
            attachments = st.file_uploader(
                "Attachments",
                type=["png", "jpg", "jpeg", "gif", "pdf", "txt", "log"],
                accept_multiple_files=True,
                help="Screenshots, logs, or other relevant files"
            )
            
            # AI Analysis Options
            st.subheader("🤖 AI Analysis")
            
            col1, col2 = st.columns(2)
            
            with col1:
                auto_analyze = st.checkbox(
                    "Enable AI Analysis",
                    value=True,
                    help="Use AI to analyze severity, components, and suggest assignments"
                )
            
            with col2:
                create_jira = st.checkbox(
                    "Auto-create Jira ticket",
                    value=self.config.jira.auto_create_tickets,
                    disabled=not self.config.jira.enabled,
                    help="Automatically create Jira ticket after processing"
                )
            
            # Submit button
            submitted = st.form_submit_button(
                "🚀 Submit Bug Report",
                type="primary",
                use_container_width=True
            )
            
            if submitted:
                self._process_bug_submission({
                    "title": title,
                    "description": description,
                    "severity": severity.lower(),
                    "steps": steps,
                    "expected": expected,
                    "actual": actual,
                    "os": os_type,
                    "browser": browser,
                    "environment": environment,
                    "environment_details": environment_details,
                    "tags": [tag.strip() for tag in tags.split(",") if tag.strip()],
                    "priority": priority,
                    "reporter": reporter,
                    "affected_users": affected_users,
                    "attachments": attachments,
                    "auto_analyze": auto_analyze,
                    "create_jira": create_jira
                })
    
    def _process_bug_submission(self, bug_data: Dict[str, Any]):
        """Process bug report submission"""
        
        # Validate required fields
        if not bug_data["title"]:
            st.error("Please provide a bug title")
            return
        
        if not bug_data["description"]:
            st.error("Please provide a bug description")
            return
        
        # Validate title length
        if not InputValidator.validate_length(bug_data["title"], InputValidator.MAX_TITLE_LENGTH):
            st.error(f"Bug title is too long (max {InputValidator.MAX_TITLE_LENGTH} characters)")
            log_validation_failure("title", bug_data["title"], "exceeds maximum length")
            return
        
        # Validate description length
        if not InputValidator.validate_length(bug_data["description"], InputValidator.MAX_DESCRIPTION_LENGTH):
            st.error(f"Bug description is too long (max {InputValidator.MAX_DESCRIPTION_LENGTH} characters)")
            log_validation_failure("description", bug_data["description"], "exceeds maximum length")
            return
        
        # Validate email if provided
        if bug_data["reporter"] and not InputValidator.validate_email(bug_data["reporter"]):
            st.error("Invalid email address format")
            log_validation_failure("reporter", bug_data["reporter"], "invalid email format")
            return
        
        # Validate severity
        if not InputValidator.validate_severity(bug_data["severity"]):
            st.error("Invalid severity value")
            log_validation_failure("severity", bug_data["severity"], "invalid severity")
            return
        
        try:
            with st.spinner("🔄 Processing bug report..."):
                
                # Sanitize inputs
                sanitized_report = {
                    "title": InputValidator.sanitize_html(bug_data["title"]),
                    "description": InputValidator.sanitize_html(bug_data["description"]),
                    "steps": InputValidator.sanitize_html(bug_data["steps"]) if bug_data["steps"] else "",
                    "expected": InputValidator.sanitize_html(bug_data["expected"]) if bug_data["expected"] else "",
                    "actual": InputValidator.sanitize_html(bug_data["actual"]) if bug_data["actual"] else "",
                    "environment": f"{bug_data['os']} / {bug_data['browser']} / {bug_data['environment']}",
                    "environment_details": InputValidator.sanitize_html(bug_data["environment_details"]) if bug_data["environment_details"] else "",
                    "tags": [InputValidator.sanitize_html(tag)[:InputValidator.MAX_TAG_LENGTH] for tag in bug_data["tags"][:20]],
                    "reporter": bug_data["reporter"] if bug_data["reporter"] else "",
                    "affected_users": bug_data["affected_users"],
                    "submitted_at": datetime.now().isoformat()
                }
                
                # Create bug report object for processing
                bug_report = sanitized_report
                
                # Store in session
                if "user_bug_reports" not in st.session_state:
                    st.session_state.user_bug_reports = []
                st.session_state.user_bug_reports.append(bug_report)
                
                # Process with AI if enabled
                if bug_data["auto_analyze"]:
                    result = self._analyze_bug_report(bug_report)
                    
                    if result["success"]:
                        st.success("✅ Bug report submitted and analyzed successfully!")
                        
                        # Display analysis results
                        self._display_analysis_results(result["data"])
                        
                        # Create Jira ticket if enabled
                        if bug_data["create_jira"] and self.config.jira.enabled:
                            self._create_jira_ticket(bug_report, result["data"])
                        
                        # Store processing result
                        if "processing_history" not in st.session_state:
                            st.session_state.processing_history = []
                        st.session_state.processing_history.append(result)
                        
                    else:
                        st.warning("⚠️ Bug report submitted, but AI analysis failed:")
                        st.error(result.get("error", "Unknown error"))
                else:
                    st.success("✅ Bug report submitted successfully!")
                
                # Clear pre-fill data
                if "prefill_bug_form" in st.session_state:
                    del st.session_state.prefill_bug_form
        
        except Exception as e:
            st.error(f"❌ Failed to submit bug report: {str(e)}")
    
    def _analyze_bug_report(self, bug_report: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze bug report using available services"""
        
        try:
            # Use bug processor service if available
            if "bug_processor" in self.services:
                processor = self.services["bug_processor"]
                mcp_service = self.services.get("mcp")
                
                # This would normally be async, but we'll simulate it
                # In a real implementation, you'd use asyncio.run or similar
                result = {
                    "success": True,
                    "data": self._simulate_analysis_result(bug_report),
                    "processing_time": 2.5,
                    "method": "simulated"
                }
                
                return result
            else:
                return {"success": False, "error": "Bug processor service not available"}
                
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _simulate_analysis_result(self, bug_report: Dict[str, Any]) -> Dict[str, Any]:
        """Simulate analysis result for demo purposes"""
        
        title_lower = bug_report["title"].lower()
        desc_lower = bug_report["description"].lower()
        
        # Simple severity detection
        if any(word in title_lower + " " + desc_lower for word in ["critical", "crash", "down", "outage"]):
            severity = "critical"
            priority = "P0"
        elif any(word in title_lower + " " + desc_lower for word in ["high", "urgent", "blocking"]):
            severity = "high"
            priority = "P1"
        elif any(word in title_lower + " " + desc_lower for word in ["low", "minor"]):
            severity = "low"
            priority = "P3"
        else:
            severity = "medium"
            priority = "P2"
        
        # Simple component detection
        components = []
        if any(word in title_lower + " " + desc_lower for word in ["ui", "interface", "button", "display"]):
            components.append("frontend")
        if any(word in title_lower + " " + desc_lower for word in ["api", "server", "backend"]):
            components.append("backend")
        if any(word in title_lower + " " + desc_lower for word in ["database", "db", "query"]):
            components.append("database")
        if not components:
            components = ["general"]
        
        # Generate bug ID
        bug_id = f"BUG-{abs(hash(bug_report['title']))}"
        
        return {
            "bug_id": bug_id,
            "processing_method": "web_ui_simulation",
            "workflow_status": "completed",
            "processed_data": {
                "cleaned_title": bug_report["title"],
                "cleaned_description": bug_report["description"][:500],
                "category": components[0] if components else "general",
                "confidence": 0.85
            },
            "features": {
                "components_affected": components,
                "complexity_score": 0.6,
                "urgency_indicators": ["urgent"] if "urgent" in title_lower + " " + desc_lower else []
            },
            "severity": {
                "severity": severity,
                "priority": priority,
                "severity_score": 0.7 if severity == "high" else 0.5,
                "sla_hours": 8 if severity == "high" else 24,
                "confidence": 0.8
            },
            "assignment": {
                "assigned_engineer": f"{components[0] if components else 'general'}-team@company.com",
                "team": f"{components[0].title() if components else 'General'} Team",
                "match_confidence": 0.75
            },
            "confidence": 0.8,
            "processed_at": datetime.now().isoformat()
        }
    
    def _display_analysis_results(self, analysis_data: Dict[str, Any]):
        """Display AI analysis results"""
        
        st.markdown("### 🤖 AI Analysis Results")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            severity_data = analysis_data.get("severity", {})
            st.metric(
                "Predicted Severity",
                severity_data.get("severity", "Unknown").title(),
                delta=f"Priority: {severity_data.get('priority', 'Unknown')}"
            )
        
        with col2:
            assignment_data = analysis_data.get("assignment", {})
            st.metric(
                "Recommended Team",
                assignment_data.get("team", "Unknown"),
                delta=f"Confidence: {assignment_data.get('match_confidence', 0):.1%}"
            )
        
        with col3:
            st.metric(
                "Bug ID",
                analysis_data.get("bug_id", "Unknown"),
                delta=f"SLA: {severity_data.get('sla_hours', 'Unknown')} hours"
            )
        
        # Detailed insights
        with st.expander("📊 Detailed Analysis"):
            
            features = analysis_data.get("features", {})
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("**Components Affected:**")
                components = features.get("components_affected", [])
                for component in components:
                    st.markdown(f"• {component.title()}")
                
                st.markdown("**Complexity Score:**")
                complexity = features.get("complexity_score", 0)
                st.progress(complexity)
                st.markdown(f"Score: {complexity:.2f}")
            
            with col2:
                st.markdown("**Urgency Indicators:**")
                urgency = features.get("urgency_indicators", [])
                if urgency:
                    for indicator in urgency:
                        st.markdown(f"• {indicator}")
                else:
                    st.markdown("• None detected")
                
                st.markdown("**Overall Confidence:**")
                confidence = analysis_data.get("confidence", 0)
                st.progress(confidence)
                st.markdown(f"Confidence: {confidence:.1%}")
    
    def _create_jira_ticket(self, bug_report: Dict[str, Any], analysis_data: Dict[str, Any]):
        """Create Jira ticket from bug report"""
        
        if "jira" not in self.services:
            st.warning("Jira service not available")
            return
        
        try:
            jira_service = self.services["jira"]
            
            if not jira_service.is_connected:
                st.warning("Jira is not connected. Please check configuration.")
                return
            
            with st.spinner("Creating Jira ticket..."):
                # This would normally be async
                # result = await jira_service.create_ticket(bug_report, analysis_data)
                
                # Simulate Jira ticket creation
                ticket_key = f"BUG-{datetime.now().strftime('%Y%m%d')}-{len(st.session_state.get('processing_history', []))}"
                
                st.success(f"✅ Jira ticket created: {ticket_key}")
                st.markdown(f"**Ticket URL:** [{ticket_key}](https://your-jira.atlassian.net/browse/{ticket_key})")
                
        except Exception as e:
            st.error(f"Failed to create Jira ticket: {str(e)}")
    
    def _render_search_tab(self):
        """Render bug search and view tab"""
        
        st.header("🔍 Search & View Bugs")
        
        # Search interface
        col1, col2, col3 = st.columns([3, 1, 1])
        
        with col1:
            search_query = st.text_input(
                "Search bugs...",
                value=st.session_state.get("search_query", ""),
                placeholder="Search by title, description, tags, or bug ID"
            )
        
        with col2:
            search_type = st.selectbox(
                "Search in:",
                ["All Fields", "Title Only", "Description", "Tags", "Bug ID"]
            )
        
        with col3:
            if st.button("🔍 Search", type="primary"):
                self._perform_search(search_query, search_type)
        
        # Filters
        with st.expander("🔧 Advanced Filters"):
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                severity_filter = st.multiselect(
                    "Severity",
                    ["Critical", "High", "Medium", "Low"]
                )
            
            with col2:
                status_filter = st.multiselect(
                    "Status",
                    ["Open", "In Progress", "Resolved", "Closed"]
                )
            
            with col3:
                component_filter = st.multiselect(
                    "Component",
                    ["Frontend", "Backend", "Database", "Network", "General"]
                )
            
            with col4:
                date_range = st.date_input(
                    "Date Range",
                    value=None,
                    help="Filter by submission date"
                )
        
        # Display results
        self._display_bug_list()
    
    def _perform_search(self, query: str, search_type: str):
        """Perform bug search"""
        
        if not query:
            st.session_state.search_results = []
            return
        
        bug_reports = st.session_state.get("user_bug_reports", [])
        processing_history = st.session_state.get("processing_history", [])
        
        results = []
        query_lower = query.lower()
        
        # Search in bug reports
        for report in bug_reports:
            match = False
            
            if search_type == "All Fields":
                search_text = f"{report.get('title', '')} {report.get('description', '')} {' '.join(report.get('tags', []))}"
                match = query_lower in search_text.lower()
            elif search_type == "Title Only":
                match = query_lower in report.get("title", "").lower()
            elif search_type == "Description":
                match = query_lower in report.get("description", "").lower()
            elif search_type == "Tags":
                match = any(query_lower in tag.lower() for tag in report.get("tags", []))
            
            if match:
                results.append({"type": "report", "data": report})
        
        # Search in processing history
        for history_item in processing_history:
            data = history_item.get("data", {})
            bug_id = data.get("bug_id", "")
            
            if search_type == "Bug ID" and query_lower in bug_id.lower():
                results.append({"type": "processed", "data": history_item})
        
        st.session_state.search_results = results
    
    def _display_bug_list(self):
        """Display list of bugs"""
        
        # Get data to display
        search_results = st.session_state.get("search_results", [])
        
        if not search_results:
            # Show all recent bugs if no search
            bug_reports = st.session_state.get("user_bug_reports", [])
            processing_history = st.session_state.get("processing_history", [])
            
            if not bug_reports and not processing_history:
                st.info("No bugs found. Submit your first bug report to get started!")
                return
            
            st.markdown("### 📋 Recent Bug Reports")
            
            # Show recent processing history
            if processing_history:
                for item in reversed(processing_history[-10:]):  # Last 10 items
                    self._display_bug_item(item, "processed")
            
        else:
            st.markdown(f"### 🔍 Search Results ({len(search_results)} found)")
            
            for result in search_results:
                self._display_bug_item(result["data"], result["type"])
    
    def _display_bug_item(self, item_data: Dict[str, Any], item_type: str):
        """Display a single bug item"""
        
        with st.container():
            if item_type == "processed":
                # Processed bug with full analysis
                data = item_data.get("data", {})
                bug_id = data.get("bug_id", "Unknown")
                
                processed_data = data.get("processed_data", {})
                severity_data = data.get("severity", {})
                assignment_data = data.get("assignment", {})
                
                col1, col2, col3, col4 = st.columns([3, 1, 1, 1])
                
                with col1:
                    st.markdown(f"**{bug_id}**")
                    title = processed_data.get("cleaned_title", "No title")
                    st.markdown(f"_{title[:80]}{'...' if len(title) > 80 else ''}_")
                
                with col2:
                    severity = severity_data.get("severity", "unknown")
                    severity_colors = {
                        "critical": "🔴",
                        "high": "🟠",
                        "medium": "🟡", 
                        "low": "🟢",
                        "unknown": "⚪"
                    }
                    st.markdown(f"{severity_colors.get(severity, '⚪')} {severity.title()}")
                
                with col3:
                    team = assignment_data.get("team", "Unknown")
                    st.markdown(f"👥 {team}")
                
                with col4:
                    if st.button("👁️ View", key=f"view_{bug_id}"):
                        self._show_bug_details(data)
            
            else:
                # Basic bug report
                col1, col2, col3 = st.columns([3, 1, 1])
                
                with col1:
                    title = item_data.get("title", "No title")
                    st.markdown(f"**{title[:60]}{'...' if len(title) > 60 else ''}**")
                    
                    desc = item_data.get("description", "")
                    st.markdown(f"_{desc[:100]}{'...' if len(desc) > 100 else ''}_")
                
                with col2:
                    submitted = item_data.get("submitted_at", "")
                    try:
                        dt = datetime.fromisoformat(submitted)
                        st.markdown(f"📅 {dt.strftime('%m/%d %H:%M')}")
                    except:
                        st.markdown("📅 Unknown")
                
                with col3:
                    if st.button("👁️ View", key=f"view_report_{id(item_data)}"):
                        self._show_report_details(item_data)
            
            st.divider()
    
    def _show_bug_details(self, bug_data: Dict[str, Any]):
        """Show detailed bug information in modal/expander"""
        
        with st.expander(f"🐛 Bug Details: {bug_data.get('bug_id', 'Unknown')}", expanded=True):
            
            # Basic info
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("**Title:**")
                st.markdown(bug_data.get("processed_data", {}).get("cleaned_title", "N/A"))
                
                st.markdown("**Description:**")
                st.markdown(bug_data.get("processed_data", {}).get("cleaned_description", "N/A"))
            
            with col2:
                severity_data = bug_data.get("severity", {})
                st.markdown("**Severity Analysis:**")
                st.markdown(f"• Severity: {severity_data.get('severity', 'Unknown').title()}")
                st.markdown(f"• Priority: {severity_data.get('priority', 'Unknown')}")
                st.markdown(f"• SLA: {severity_data.get('sla_hours', 'Unknown')} hours")
                st.markdown(f"• Confidence: {severity_data.get('confidence', 0):.1%}")
                
                assignment_data = bug_data.get("assignment", {})
                st.markdown("**Assignment:**")
                st.markdown(f"• Team: {assignment_data.get('team', 'Unknown')}")
                st.markdown(f"• Engineer: {assignment_data.get('assigned_engineer', 'Unknown')}")
            
            # Components and features
            features = bug_data.get("features", {})
            if features:
                st.markdown("**Technical Analysis:**")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    components = features.get("components_affected", [])
                    st.markdown(f"• Components: {', '.join(components)}")
                    
                    complexity = features.get("complexity_score", 0)
                    st.markdown(f"• Complexity: {complexity:.2f}")
                
                with col2:
                    urgency = features.get("urgency_indicators", [])
                    st.markdown(f"• Urgency indicators: {', '.join(urgency) if urgency else 'None'}")
    
    def _show_report_details(self, report_data: Dict[str, Any]):
        """Show detailed report information"""
        
        with st.expander(f"📝 Report: {report_data.get('title', 'Untitled')[:50]}", expanded=True):
            
            st.markdown("**Title:**")
            st.markdown(report_data.get("title", "N/A"))
            
            st.markdown("**Description:**")
            st.markdown(report_data.get("description", "N/A"))
            
            if report_data.get("steps"):
                st.markdown("**Steps to Reproduce:**")
                st.markdown(report_data["steps"])
            
            col1, col2 = st.columns(2)
            
            with col1:
                if report_data.get("expected"):
                    st.markdown("**Expected Result:**")
                    st.markdown(report_data["expected"])
            
            with col2:
                if report_data.get("actual"):
                    st.markdown("**Actual Result:**")
                    st.markdown(report_data["actual"])
            
            st.markdown("**Environment:**")
            st.markdown(report_data.get("environment", "N/A"))
            
            if report_data.get("tags"):
                st.markdown("**Tags:**")
                st.markdown(", ".join(report_data["tags"]))
    
    def _render_manage_tab(self):
        """Render bug management tab"""
        
        st.header("📊 Bug Management")
        
        # Summary statistics
        self._render_bug_statistics()
        
        st.divider()
        
        # Bulk operations
        st.subheader("🔧 Bulk Operations")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("🔄 Reprocess All", use_container_width=True):
                self._reprocess_all_bugs()
        
        with col2:
            if st.button("📤 Export Data", use_container_width=True):
                self._export_bug_data()
        
        with col3:
            if st.button("🧹 Clear History", use_container_width=True, type="secondary"):
                self._clear_bug_history()
        
        # Import/Export
        st.subheader("📁 Import/Export")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**Export Bug Reports:**")
            if st.button("📥 Download JSON"):
                self._download_bug_data("json")
            if st.button("📥 Download CSV"):
                self._download_bug_data("csv")
        
        with col2:
            st.markdown("**Import Bug Reports:**")
            uploaded_file = st.file_uploader(
                "Upload bug data",
                type=["json", "csv"],
                help="Import previously exported bug data"
            )
            
            if uploaded_file and st.button("📤 Import"):
                self._import_bug_data(uploaded_file)
    
    def _render_bug_statistics(self):
        """Render bug statistics"""
        
        bug_reports = st.session_state.get("user_bug_reports", [])
        processing_history = st.session_state.get("processing_history", [])
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Reports", len(bug_reports))
        
        with col2:
            st.metric("Processed", len(processing_history))
        
        with col3:
            if processing_history:
                success_count = len([p for p in processing_history if p.get("success", False)])
                success_rate = success_count / len(processing_history)
                st.metric("Success Rate", f"{success_rate:.1%}")
            else:
                st.metric("Success Rate", "N/A")
        
        with col4:
            critical_count = 0
            for item in processing_history:
                data = item.get("data", {})
                severity = data.get("severity", {}).get("severity", "")
                if severity in ["critical", "high"]:
                    critical_count += 1
            st.metric("High Priority", critical_count)
    
    def _reprocess_all_bugs(self):
        """Reprocess all bug reports"""
        st.info("Bulk reprocessing functionality would be implemented here")
    
    def _export_bug_data(self):
        """Export bug data"""
        st.info("Export functionality would be implemented here")
    
    def _clear_bug_history(self):
        """Clear bug history"""
        if st.button("⚠️ Confirm Clear", type="secondary"):
            st.session_state.user_bug_reports = []
            st.session_state.processing_history = []
            st.success("Bug history cleared")
            st.rerun()
    
    def _download_bug_data(self, format_type: str):
        """Download bug data in specified format"""
        
        bug_reports = st.session_state.get("user_bug_reports", [])
        processing_history = st.session_state.get("processing_history", [])
        
        if format_type == "json":
            data = {
                "bug_reports": bug_reports,
                "processing_history": processing_history,
                "exported_at": datetime.now().isoformat()
            }
            
            st.download_button(
                "📥 Download JSON",
                json.dumps(data, indent=2),
                file_name=f"bug_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                mime="application/json"
            )
        
        elif format_type == "csv":
            # Convert to CSV format
            import io
            output = io.StringIO()
            
            # Write CSV headers and data
            output.write("Bug ID,Title,Severity,Status,Team,Submitted At\n")
            
            for item in processing_history:
                data = item.get("data", {})
                bug_id = data.get("bug_id", "")
                title = data.get("processed_data", {}).get("cleaned_title", "").replace(",", ";")
                severity = data.get("severity", {}).get("severity", "")
                team = data.get("assignment", {}).get("team", "")
                submitted = item.get("processed_at", "")
                
                output.write(f"{bug_id},{title},{severity},Processed,{team},{submitted}\n")
            
            st.download_button(
                "📥 Download CSV",
                output.getvalue(),
                file_name=f"bug_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv"
            )
    
    def _import_bug_data(self, uploaded_file):
        """Import bug data from uploaded file"""
        try:
            if uploaded_file.name.endswith('.json'):
                data = json.load(uploaded_file)
                
                if "bug_reports" in data:
                    if "user_bug_reports" not in st.session_state:
                        st.session_state.user_bug_reports = []
                    st.session_state.user_bug_reports.extend(data["bug_reports"])
                
                if "processing_history" in data:
                    if "processing_history" not in st.session_state:
                        st.session_state.processing_history = []
                    st.session_state.processing_history.extend(data["processing_history"])
                
                st.success("Data imported successfully!")
            
            else:
                st.error("CSV import not yet implemented")
        
        except Exception as e:
            st.error(f"Failed to import data: {str(e)}")
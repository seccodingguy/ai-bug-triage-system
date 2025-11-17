"""
Draft Issues Page - Manage auto-generated draft issues
Provides interface for reviewing, editing, and managing draft Jira issues
"""

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional

from web_ui.models.database import (
    DraftIssueDatabase, DraftIssue, IssueStatus, IssuePriority, IssueSeverity, CHROMA_AVAILABLE
)


class DraftIssuesPage:
    """Draft issues management page"""
    
    def __init__(self, config, services: Dict[str, Any]):
        self.config = config
        self.services = services
        # Initialize database with proper path for the selected backend
        if CHROMA_AVAILABLE:
            self.database = DraftIssueDatabase()  # ChromaDataStore uses default chroma_data path
        else:
            self.database = DraftIssueDatabase("json_data")  # JSONDataStore uses json_data path
    
    def render(self):
        """Render the draft issues page"""
        st.markdown("# 📋 Draft Issues")
        st.markdown("Review and manage automatically generated draft issues from log monitoring.")
        
        # Quick stats
        self._render_quick_stats()
        
        # Filter controls
        filters = self._render_filters()
        
        # Issues list
        issues = self._get_filtered_issues(filters)
        
        if not issues:
            st.info("No draft issues found. The log monitor will create issues automatically when errors are detected.")
            return
        
        # Bulk operations
        self._render_bulk_operations()
        
        # Issues table
        selected_issues = self._render_issues_table(issues)
        
        # Issue details
        if selected_issues:
            self._render_issue_details(selected_issues[0])
    
    def _render_quick_stats(self):
        """Render quick statistics"""
        try:
            stats = self.database.get_statistics()
            
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                total_draft = stats.get('by_status', {}).get('Draft', 0)
                st.metric("Draft Issues", total_draft)
            
            with col2:
                total_critical = stats.get('by_priority', {}).get('Critical', 0)
                st.metric("Critical Priority", total_critical, delta_color="inverse")
            
            with col3:
                recent_count = stats.get('created_last_24h', 0)
                st.metric("Last 24 Hours", recent_count)
            
            with col4:
                total_all = sum(stats.get('by_status', {}).values())
                st.metric("Total Issues", total_all)
        
        except Exception as e:
            st.error(f"Failed to load statistics: {e}")
    
    def _render_filters(self) -> Dict[str, Any]:
        """Render filter controls"""
        st.markdown("### 🔍 Filters")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            status_filter = st.selectbox(
                "Status",
                options=["All"] + [status.value for status in IssueStatus],
                index=0
            )
        
        with col2:
            priority_filter = st.selectbox(
                "Priority", 
                options=["All"] + [priority.value for priority in IssuePriority],
                index=0
            )
        
        with col3:
            time_filter = st.selectbox(
                "Time Range",
                options=["All Time", "Last 24 Hours", "Last Week", "Last Month"],
                index=0
            )
        
        with col4:
            search_query = st.text_input("Search", placeholder="Search title or description...")
        
        return {
            'status': None if status_filter == "All" else IssueStatus(status_filter),
            'priority': None if priority_filter == "All" else IssuePriority(priority_filter),
            'time_range': time_filter,
            'search': search_query.strip() if search_query else None
        }
    
    def _get_filtered_issues(self, filters: Dict[str, Any]) -> List[DraftIssue]:
        """Get issues based on filters"""
        try:
            if filters['search']:
                search_results = self.database.search_draft_issues(filters['search'])
                # Handle different return types: ChromaDataStore returns tuples, JSONDataStore returns issues
                if search_results and isinstance(search_results[0], tuple):
                    # ChromaDataStore returns List[Tuple[DraftIssue, float]]
                    issues = [issue for issue, score in search_results]
                else:
                    # JSONDataStore returns List[DraftIssue]
                    issues = search_results
            else:
                issues = self.database.get_draft_issues(
                    status=filters['status'],
                    limit=200
                )
            
            # Apply additional filters
            if filters['priority']:
                issues = [issue for issue in issues if issue.priority == filters['priority']]
            
            if filters['time_range'] != "All Time":
                cutoff_time = self._get_time_cutoff(filters['time_range'])
                issues = [issue for issue in issues 
                         if datetime.fromisoformat(issue.created_at) >= cutoff_time]
            
            return issues
        
        except Exception as e:
            st.error(f"Failed to load issues: {e}")
            return []
    
    def _get_time_cutoff(self, time_range: str) -> datetime:
        """Get cutoff time for time range filter"""
        now = datetime.now()
        if time_range == "Last 24 Hours":
            return now - timedelta(days=1)
        elif time_range == "Last Week":
            return now - timedelta(weeks=1)
        elif time_range == "Last Month":
            return now - timedelta(days=30)
        else:
            return datetime.min
    
    def _render_bulk_operations(self):
        """Render bulk operation controls"""
        st.markdown("### ⚡ Bulk Operations")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            if st.button("✅ Approve All Draft", type="secondary"):
                self._bulk_approve_draft()
        
        with col2:
            if st.button("🗑️ Delete All Rejected", type="secondary"):
                self._bulk_delete_rejected()
        
        with col3:
            if st.button("📊 Export to CSV", type="secondary"):
                self._export_to_csv()
        
        with col4:
            if st.button("🔄 Refresh", type="primary"):
                st.rerun()
    
    def _render_issues_table(self, issues: List[DraftIssue]) -> List[DraftIssue]:
        """Render issues table with selection"""
        if not issues:
            return []
        
        # Convert to DataFrame for display
        df_data = []
        for issue in issues:
            df_data.append({
                'ID': issue.id,
                'Title': issue.title[:80] + "..." if len(issue.title) > 80 else issue.title,
                'Priority': issue.priority.value,
                'Severity': issue.severity.value,
                'Status': issue.status.value,
                'Components': ', '.join(issue.components[:3]),
                'Occurrences': issue.occurrence_count,
                'Created': datetime.fromisoformat(issue.created_at).strftime('%Y-%m-%d %H:%M'),
                'Last Seen': datetime.fromisoformat(issue.last_seen).strftime('%Y-%m-%d %H:%M')
            })
        
        df = pd.DataFrame(df_data)
        
        # Add selection and priority color coding
        st.markdown("### 📋 Issues")
        
        # Configure column display
        column_config = {
            'ID': st.column_config.NumberColumn('ID', width='small'),
            'Title': st.column_config.TextColumn('Title', width='large'),
            'Priority': st.column_config.TextColumn('Priority', width='small'),
            'Severity': st.column_config.TextColumn('Severity', width='small'),
            'Status': st.column_config.TextColumn('Status', width='small'),
            'Components': st.column_config.TextColumn('Components', width='medium'),
            'Occurrences': st.column_config.NumberColumn('Count', width='small'),
            'Created': st.column_config.TextColumn('Created', width='medium'),
            'Last Seen': st.column_config.TextColumn('Last Seen', width='medium')
        }
        
        # Display table with selection
        event = st.dataframe(
            df,
            column_config=column_config,
            use_container_width=True,
            hide_index=True,
            on_select="rerun",
            selection_mode="single-row"
        )
        
        # Return selected issues
        selected_issues = []
        if event.selection.rows:
            selected_row = event.selection.rows[0]
            issue_id = df.iloc[selected_row]['ID']
            selected_issue = next(issue for issue in issues if issue.id == issue_id)
            selected_issues.append(selected_issue)
        
        return selected_issues
    
    def _render_issue_details(self, issue: DraftIssue):
        """Render detailed view of selected issue"""
        st.markdown("---")
        st.markdown("### 🔍 Issue Details")
        
        # Issue header
        col1, col2 = st.columns([3, 1])
        with col1:
            st.markdown(f"**{issue.title}**")
        with col2:
            self._render_issue_actions(issue)
        
        # Issue metadata
        self._render_issue_metadata(issue)
        
        # Tabs for different views
        tab1, tab2, tab3, tab4 = st.tabs(["Description", "Error Context", "Root Cause", "Audit Log"])
        
        with tab1:
            self._render_description_tab(issue)
        
        with tab2:
            self._render_error_context_tab(issue)
        
        with tab3:
            self._render_root_cause_tab(issue)
        
        with tab4:
            self._render_audit_log_tab(issue)
    
    def _render_issue_actions(self, issue: DraftIssue):
        """Render action buttons for issue"""
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("✏️ Edit", key=f"edit_{issue.id}"):
                self._show_edit_dialog(issue)
        
        with col2:
            if st.button("✅ Approve", key=f"approve_{issue.id}", type="primary"):
                # Get selected issue type from session state
                issue_type_key = f"issue_type_{issue.id}"
                selected_issue_type_id = st.session_state.get(issue_type_key)
                self._approve_issue(issue, issue_type_id=selected_issue_type_id)
        
        with col3:
            if st.button("🗑️ Delete", key=f"delete_{issue.id}", type="secondary"):
                self._delete_issue(issue)
    
    def _render_issue_metadata(self, issue: DraftIssue):
        """Render issue metadata"""
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.markdown(f"**Priority:** {issue.priority.value}")
            st.markdown(f"**Severity:** {issue.severity.value}")
        
        with col2:
            st.markdown(f"**Status:** {issue.status.value}")
            st.markdown(f"**Occurrences:** {issue.occurrence_count}")
        
        with col3:
            st.markdown(f"**Components:** {', '.join(issue.components)}")
            st.markdown(f"**Environment:** {issue.environment}")
        
        with col4:
            created = datetime.fromisoformat(issue.created_at)
            last_seen = datetime.fromisoformat(issue.last_seen)
            st.markdown(f"**Created:** {created.strftime('%Y-%m-%d %H:%M')}")
            st.markdown(f"**Last Seen:** {last_seen.strftime('%Y-%m-%d %H:%M')}")
        
        # Issue type selector - rendered below metadata
        st.markdown("---")
        self._render_issue_type_selector(issue)
    
    def _render_description_tab(self, issue: DraftIssue):
        """Render description tab"""
        if issue.description:
            st.markdown(issue.description)
        else:
            st.info("No description available.")
        
        # Labels
        if issue.labels:
            st.markdown("**Labels:**")
            label_cols = st.columns(min(len(issue.labels), 5))
            for i, label in enumerate(issue.labels[:5]):
                with label_cols[i % 5]:
                    st.code(label)
    
    def _render_error_context_tab(self, issue: DraftIssue):
        """Render error context tab"""
        if not issue.error_context:
            st.info("No error context available.")
            return
        
        context = issue.error_context
        
        # Error details
        st.markdown("#### Error Information")
        col1, col2 = st.columns(2)
        with col1:
            st.markdown(f"**File:** {context.log_file}")
            st.markdown(f"**Line:** {context.line_number}")
        with col2:
            st.markdown(f"**Level:** {context.log_level}")
            st.markdown(f"**Timestamp:** {context.timestamp}")
        
        # Error message
        st.markdown("#### Error Message")
        st.code(context.message, language="text")
        
        # Stack trace
        if context.stack_trace:
            st.markdown("#### Stack Trace")
            st.code(context.stack_trace, language="text")
        
        # Context lines
        if context.preceding_lines or context.following_lines:
            st.markdown("#### Log Context")
            all_context = context.preceding_lines + [f">>> {context.message}"] + context.following_lines
            st.code('\\n'.join(all_context), language="text")
    
    def _render_root_cause_tab(self, issue: DraftIssue):
        """Render root cause analysis tab"""
        if not issue.root_cause_analysis:
            st.info("No root cause analysis available.")
            return
        
        rca = issue.root_cause_analysis
        
        # Main analysis
        st.markdown("#### Root Cause Analysis")
        st.markdown(f"**Likely Cause:** {rca.likely_cause}")
        st.markdown(f"**Confidence:** {rca.confidence_score:.1%}")
        
        # Suggested fix
        if rca.suggested_fix:
            st.markdown("#### Suggested Fix")
            st.markdown(rca.suggested_fix)
        
        # Affected components
        if rca.affected_components:
            st.markdown("#### Affected Components")
            for component in rca.affected_components:
                st.markdown(f"- {component}")
        
        # Similar issues
        if rca.similar_issues:
            st.markdown("#### Similar Issues")
            for similar in rca.similar_issues:
                st.markdown(f"- {similar}")
    
    def _render_audit_log_tab(self, issue: DraftIssue):
        """Render audit log tab"""
        try:
            audit_logs = self.database.get_audit_logs(issue.id)
            
            if not audit_logs:
                st.info("No audit log entries.")
                return
            
            st.markdown("#### Audit Trail")
            
            for log_entry in audit_logs:
                with st.expander(f"{log_entry.action} by {log_entry.user} - {log_entry.timestamp}"):
                    if log_entry.notes:
                        st.markdown(f"**Notes:** {log_entry.notes}")
                    
                    if log_entry.old_values:
                        st.markdown("**Old Values:**")
                        st.json(log_entry.old_values)
                    
                    if log_entry.new_values:
                        st.markdown("**New Values:**")
                        st.json(log_entry.new_values)
        
        except Exception as e:
            st.error(f"Failed to load audit log: {e}")
    
    def _show_edit_dialog(self, issue: DraftIssue):
        """Show edit dialog for issue"""
        st.session_state.editing_issue = issue.id
        st.rerun()
    
    def _render_issue_type_selector(self, issue: DraftIssue):
        """Render issue type selector dropdown in issue details"""
        # Get Jira service
        jira_service = self.services.get('jira')
        if not jira_service:
            st.info("ℹ️ Jira service is not available. Default issue type will be used.")
            return
        
        if not jira_service.is_connected:
            st.info("ℹ️ Jira service is not connected. Default issue type will be used.")
            return
        
        # Get available issue types
        issue_types = jira_service.get_available_issue_types()
        
        if not issue_types:
            st.info("ℹ️ No issue types available. Default issue type will be used.")
            return
        
        # Create dropdown options with names as display and IDs as values
        issue_type_options = {it['name']: it['id'] for it in issue_types}
        issue_type_names = list(issue_type_options.keys())
        
        # Find default index (Issue type if exists, otherwise first)
        default_index = 0
        if 'Issue' in issue_type_names:
            default_index = issue_type_names.index('Issue')
        
        # Session state key for this issue's selected type
        issue_type_key = f"issue_type_{issue.id}"
        
        # Initialize session state if not set
        if issue_type_key not in st.session_state:
            st.session_state[issue_type_key] = issue_type_options[issue_type_names[default_index]]
        
        # Render dropdown
        col1, col2 = st.columns([1, 3])
        with col1:
            st.markdown("**Jira Issue Type:**")
        with col2:
            # Find current selection index
            current_id = st.session_state[issue_type_key]
            current_name = next((name for name, id_ in issue_type_options.items() if id_ == current_id), issue_type_names[default_index])
            current_index = issue_type_names.index(current_name) if current_name in issue_type_names else default_index
            
            selected_name = st.selectbox(
                "Select Issue Type",
                options=issue_type_names,
                index=current_index,
                key=f"issue_type_select_{issue.id}",
                label_visibility="collapsed",
                help="Select the Jira issue type for this ticket. Default is 'Issue'."
            )
            
            # Update session state when selection changes
            st.session_state[issue_type_key] = issue_type_options[selected_name]
    
    def _approve_issue(self, issue: DraftIssue, issue_type_id: Optional[str] = None):
        """Approve issue and submit to Jira immediately
        
        Args:
            issue: The draft issue to approve
            issue_type_id: Optional Jira issue type ID to use for ticket creation
        """
        try:
            # First, set status to APPROVED
            updates = {'status': IssueStatus.APPROVED}
            success = self.database.update_draft_issue(issue.id, updates, user="web_ui_user")
            
            if not success:
                st.error("Failed to approve issue.")
                return
            
            # Get Jira service
            jira_service = self.services.get('jira')
            if not jira_service:
                st.warning("⚠️ Issue approved, but Jira service is not available. Issue will remain in APPROVED status.")
                st.rerun()
                return
            
            if not jira_service.is_connected:
                st.warning("⚠️ Issue approved, but Jira service is not connected. Issue will remain in APPROVED status.")
                st.rerun()
                return
            
            # Submit to Jira
            with st.spinner(f"Creating Jira ticket for issue {issue.id}..."):
                # Convert DraftIssue to format expected by Jira
                bug_report = self._draft_issue_to_bug_report(issue)
                
                # Create ticket using synchronous wrapper (handles event loop properly)
                # Pass the issue_type_id if provided
                result = jira_service.create_ticket_sync(bug_report, processing_result=None, issue_type_id=issue_type_id)
                
                if result.get("success"):
                    # Update issue with Jira ticket key and change status to SYNCED
                    ticket_key = result.get("ticket_key")
                    ticket_url = result.get("ticket_url")
                    
                    sync_updates = {
                        'status': IssueStatus.SYNCED,
                        'jira_issue_key': ticket_key
                    }
                    
                    self.database.update_draft_issue(issue.id, sync_updates, user="web_ui_user")
                    
                    st.success(f"✅ Issue {issue.id} approved and created as Jira ticket [{ticket_key}]({ticket_url})")
                    st.rerun()
                else:
                    # Jira creation failed, revert to DRAFT
                    error_msg = result.get("error", "Unknown error")
                    revert_updates = {'status': IssueStatus.DRAFT}
                    self.database.update_draft_issue(issue.id, revert_updates, user="web_ui_user")
                    
                    # Show detailed error message
                    st.error(f"❌ Failed to create Jira ticket: {error_msg}")
                    st.error("Issue has been reverted to DRAFT status. Please check your Jira configuration and try again.")
                    
                    # Also show error in an expandable section for debugging
                    with st.expander("🔍 Error Details"):
                        st.code(error_msg)
                    
                    st.rerun()
        
        except Exception as e:
            # On any error, revert to DRAFT
            try:
                revert_updates = {'status': IssueStatus.DRAFT}
                self.database.update_draft_issue(issue.id, revert_updates, user="web_ui_user")
            except:
                pass
            st.error(f"Failed to approve and submit issue: {e}")
            st.rerun()
    
    def _delete_issue(self, issue: DraftIssue):
        """Delete issue"""
        try:
            success = self.database.delete_draft_issue(issue.id, user="web_ui_user")
            
            if success:
                st.success(f"Issue {issue.id} deleted successfully!")
                st.rerun()
            else:
                st.error("Failed to delete issue.")
        
        except Exception as e:
            st.error(f"Failed to delete issue: {e}")
    
    def _draft_issue_to_bug_report(self, issue: DraftIssue) -> Dict[str, Any]:
        """Convert a DraftIssue to the format expected by Jira service"""
        bug_report = {
            "title": issue.title,
            "description": issue.description,
            "tags": issue.labels if issue.labels else [],
            "environment": issue.environment,
        }
        
        # Add error context information if available
        if issue.error_context:
            error_info = []
            error_info.append(f"Log File: {issue.error_context.log_file}")
            error_info.append(f"Line Number: {issue.error_context.line_number}")
            error_info.append(f"Log Level: {issue.error_context.log_level}")
            error_info.append(f"Timestamp: {issue.error_context.timestamp}")
            error_info.append(f"\nError Message:\n{issue.error_context.message}")
            
            if issue.error_context.stack_trace:
                error_info.append(f"\nStack Trace:\n{issue.error_context.stack_trace}")
            
            # Add context to description
            bug_report["description"] += "\n\n" + "\n".join(error_info)
        
        # Add root cause analysis if available
        if issue.root_cause_analysis:
            rca_info = []
            rca_info.append(f"\nRoot Cause Analysis:")
            rca_info.append(f"Likely Cause: {issue.root_cause_analysis.likely_cause}")
            rca_info.append(f"Confidence: {issue.root_cause_analysis.confidence_score:.2f}")
            
            if issue.root_cause_analysis.suggested_fix:
                rca_info.append(f"Suggested Fix: {issue.root_cause_analysis.suggested_fix}")
            
            if issue.root_cause_analysis.affected_components:
                rca_info.append(f"Affected Components: {', '.join(issue.root_cause_analysis.affected_components)}")
            
            bug_report["description"] += "\n\n" + "\n".join(rca_info)
        
        # Add occurrence information
        bug_report["description"] += f"\n\nOccurrence Count: {issue.occurrence_count}"
        bug_report["description"] += f"\nFirst Seen: {issue.first_seen}"
        bug_report["description"] += f"\nLast Seen: {issue.last_seen}"
        
        return bug_report
    
    def _bulk_approve_draft(self):
        """Approve all draft issues"""
        try:
            draft_issues = self.database.get_draft_issues(status=IssueStatus.DRAFT)
            approved_count = 0
            
            for issue in draft_issues:
                updates = {'status': IssueStatus.APPROVED}
                if self.database.update_draft_issue(issue.id, updates, user="web_ui_bulk"):
                    approved_count += 1
            
            st.success(f"Approved {approved_count} draft issues!")
            st.rerun()
        
        except Exception as e:
            st.error(f"Bulk approve failed: {e}")
    
    def _bulk_delete_rejected(self):
        """Delete all rejected issues"""
        try:
            rejected_issues = self.database.get_draft_issues(status=IssueStatus.REJECTED)
            deleted_count = 0
            
            for issue in rejected_issues:
                if self.database.delete_draft_issue(issue.id, user="web_ui_bulk"):
                    deleted_count += 1
            
            st.success(f"Deleted {deleted_count} rejected issues!")
            st.rerun()
        
        except Exception as e:
            st.error(f"Bulk delete failed: {e}")
    
    def _export_to_csv(self):
        """Export issues to CSV"""
        try:
            issues = self.database.get_draft_issues(limit=1000)
            
            if not issues:
                st.warning("No issues to export.")
                return
            
            # Convert to DataFrame
            export_data = []
            for issue in issues:
                export_data.append({
                    'ID': issue.id,
                    'Title': issue.title,
                    'Description': issue.description,
                    'Priority': issue.priority.value,
                    'Severity': issue.severity.value,
                    'Status': issue.status.value,
                    'Components': ', '.join(issue.components),
                    'Labels': ', '.join(issue.labels),
                    'Occurrences': issue.occurrence_count,
                    'First Seen': issue.first_seen,
                    'Last Seen': issue.last_seen,
                    'Created At': issue.created_at,
                    'Environment': issue.environment,
                    'Error Hash': issue.error_hash
                })
            
            df = pd.DataFrame(export_data)
            csv = df.to_csv(index=False)
            
            st.download_button(
                label="📥 Download CSV",
                data=csv,
                file_name=f"draft_issues_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv"
            )
        
        except Exception as e:
            st.error(f"Export failed: {e}")


# Edit dialog component
if 'editing_issue' in st.session_state:
    @st.dialog("Edit Issue")
    def edit_issue_dialog():
        try:
            # Use the same database initialization logic as the main page
            if CHROMA_AVAILABLE:
                database = DraftIssueDatabase()  # ChromaDataStore
            else:
                database = DraftIssueDatabase("json_data")  # JSONDataStore
            issue = database.get_draft_issue(st.session_state.editing_issue)
            
            if not issue:
                st.error("Issue not found")
                return
            
            st.markdown(f"### Editing Issue #{issue.id}")
            
            # Editable fields
            new_title = st.text_input("Title", value=issue.title)
            new_description = st.text_area("Description", value=issue.description, height=200)
            
            col1, col2 = st.columns(2)
            with col1:
                new_priority = st.selectbox(
                    "Priority",
                    options=[p.value for p in IssuePriority],
                    index=list(IssuePriority).index(issue.priority)
                )
            
            with col2:
                new_severity = st.selectbox(
                    "Severity", 
                    options=[s.value for s in IssueSeverity],
                    index=list(IssueSeverity).index(issue.severity)
                )
            
            new_labels = st.text_input("Labels (comma-separated)", value=', '.join(issue.labels))
            new_components = st.text_input("Components (comma-separated)", value=', '.join(issue.components))
            
            # Action buttons
            col1, col2, col3 = st.columns(3)
            
            with col1:
                if st.button("💾 Save Changes", type="primary"):
                    updates = {
                        'title': new_title,
                        'description': new_description,
                        'priority': IssuePriority(new_priority),
                        'severity': IssueSeverity(new_severity),
                        'labels': [label.strip() for label in new_labels.split(',') if label.strip()],
                        'components': [comp.strip() for comp in new_components.split(',') if comp.strip()]
                    }
                    
                    success = database.update_draft_issue(issue.id, updates, user="web_ui_user")
                    
                    if success:
                        st.success("Issue updated successfully!")
                        del st.session_state.editing_issue
                        st.rerun()
                    else:
                        st.error("Failed to update issue")
            
            with col2:
                if st.button("❌ Cancel"):
                    del st.session_state.editing_issue
                    st.rerun()
            
            with col3:
                if st.button("🗑️ Delete", type="secondary"):
                    success = database.delete_draft_issue(issue.id, user="web_ui_user")
                    if success:
                        st.success("Issue deleted!")
                        del st.session_state.editing_issue
                        st.rerun()
                    else:
                        st.error("Failed to delete issue")
        
        except Exception as e:
            st.error(f"Error in edit dialog: {e}")
    
    edit_issue_dialog()
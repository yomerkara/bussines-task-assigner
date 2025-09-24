"""
ui/streamlit_app.py
Main Streamlit UI application
"""

import streamlit as st
import json
from datetime import datetime
from typing import Dict, List, Any

# Import our modules
import sys
from pathlib import Path

# Add parent directory to path for imports
parent_dir = Path(__file__).parent.parent
sys.path.append(str(parent_dir))

from data_loader import EmployeeDataLoader
from models.employee import EmployeeDirectory
from processor.message_processor import MessageProcessor
from utils.logging import StreamlitLogger, setup_logging

class WorkdayApp:
    """Main Workday LLM Assistant Application"""

    def __init__(self):
        """Initialize the application"""
        self.setup_page_config()
        self.setup_logging()
        self.initialize_session_state()

    def setup_page_config(self):
        """Configure Streamlit page"""
        st.set_page_config(
            page_title="Workday LLM Assistant - Modular",
            page_icon="🤖",
            layout="wide"
        )

    def setup_logging(self):
        """Setup application logging"""
        setup_logging(level="INFO")

    def initialize_session_state(self):
        """Initialize Streamlit session state"""

        # Initialize logger first
        if 'logger' not in st.session_state:
            st.session_state.logger = StreamlitLogger(st.session_state)

        # Initialize processing logs
        if 'processing_logs' not in st.session_state:
            st.session_state.processing_logs = []

        # Initialize messages
        if 'messages' not in st.session_state:
            st.session_state.messages = []

        # Load employee data
        if 'employee_directory' not in st.session_state:
            self.load_employee_data()

        # Initialize message processor
        if 'message_processor' not in st.session_state and 'employee_directory' in st.session_state:
            st.session_state.message_processor = MessageProcessor(
                st.session_state.employee_directory,
                st.session_state.logger.create_callback()
            )

    def load_employee_data(self):
        """Load employee data from JSON file"""
        try:
            loader = EmployeeDataLoader(st.session_state.logger.create_callback())

            # Try to load from file, will raise exception if not found
            employees_data = loader.load_employees('employees.json')

            # Create employee directory
            st.session_state.employee_directory = EmployeeDirectory(
                employees_data,
                st.session_state.logger.create_callback()
            )

            st.session_state.employees_loaded = True
            st.session_state.employee_count = len(employees_data)

        except Exception as e:
            st.session_state.employees_loaded = False
            st.session_state.employee_error = str(e)
            st.session_state.logger.log_step("EMPLOYEE_LOAD_FAILED", str(e), "ERROR")

    def render_header(self):
        """Render application header"""
        st.title("🤖 Workday LLM Assistant")
        st.markdown("*AI-powered workplace task management with modular architecture*")

        # Show employee loading status
        if hasattr(st.session_state, 'employees_loaded'):
            if st.session_state.employees_loaded:
                st.success(f"✅ Loaded {st.session_state.employee_count} employees from company directory")
            else:
                st.error(f"❌ Failed to load employee data: {st.session_state.employee_error}")
                st.info("💡 Please ensure 'employees.json' file is present in the application directory")
                return False

        return True

    def render_left_sidebar(self):
        """Render left sidebar with system integrations"""
        with st.sidebar:
            st.header("📂 System Integrations")

            # Mock integration toggles
            integrations = {
                "📧 Email": {"enabled": True, "url": ""},
                "📅 Calendar": {"enabled": False, "url": ""},
                "📋 JIRA": {"enabled": True, "url": "https://company.atlassian.net"},
                "💾 Google Drive": {"enabled": True, "url": ""},
                "☁️ S3 Storage": {"enabled": False, "url": ""},
                "🌐 Web Search": {"enabled": True, "url": ""}
            }

            for name, config in integrations.items():
                with st.expander(name, expanded=False):
                    enabled = st.checkbox(f"Enable", value=config["enabled"], key=f"enable_{name}")
                    if config["url"]:
                        st.text_input("URL", value=config["url"], key=f"url_{name}")

                    if enabled:
                        st.success("✅ Connected")
                    else:
                        st.warning("⚠️ Disabled")

            # Company info
            if hasattr(st.session_state, 'employee_directory'):
                st.header("📊 Company Info")
                stats = st.session_state.employee_directory.get_directory_stats()

                st.metric("Total Employees", stats['total_employees'])
                st.metric("Departments", len(stats['departments']))
                st.metric("Active Managers", stats['total_managers'])

                with st.expander("Department Breakdown"):
                    for dept, count in stats['departments'].items():
                        st.write(f"**{dept}:** {count}")

    def render_main_content(self):
        """Render main content area"""
        col1, col2 = st.columns([2, 1])

        with col1:
            self.render_chat_interface()

        with col2:
            self.render_processing_logs()

    def render_chat_interface(self):
        """Render chat interface"""
        st.header("💬 Message Processing Interface")

        # Message input
        user_message = st.text_area(
            "Enter your workplace message:",
            height=120,
            placeholder="@elif.nur@audexia.com please help with the computer inventory. Check #gdrive:IT-computers for the latest data.",
            help="Use @email or @username for mentions and #system:path for document references"
        )

        # Sender selection
        if hasattr(st.session_state, 'employee_directory'):
            employees = st.session_state.employee_directory.get_all_employees()
            sender_options = [(emp.name, emp.email) for emp in employees]

            sender_idx = st.selectbox(
                "Send as:",
                range(len(sender_options)),
                format_func=lambda i: f"{sender_options[i][0]} ({sender_options[i][1]})"
            )
            sender_email = sender_options[sender_idx][1]
        else:
            st.error("Employee directory not loaded")
            return

        # Process button
        col1, col2 = st.columns([1, 1])

        with col1:
            process_btn = st.button("🔍 Process Message", type="primary", disabled=not user_message.strip())

        with col2:
            if st.button("🧹 Clear Logs"):
                st.session_state.logger.clear_session_logs()
                st.rerun()

        # Process message
        if process_btn and user_message.strip():
            self.process_message(user_message, sender_email)

        # Show results
        if hasattr(st.session_state, 'latest_results'):
            self.render_processing_results()

        # Example messages
        self.render_example_messages()

    def process_message(self, message: str, sender_email: str):
        """Process a workplace message"""
        st.session_state.logger.clear_session_logs()

        with st.spinner("🔄 Processing message..."):
            try:
                # Process message using our modular processor
                results = st.session_state.message_processor.resolve_message(message, sender_email)

                # Store results
                st.session_state.latest_results = results

                # Add to message history
                st.session_state.messages.append({
                    'timestamp': datetime.now(),
                    'sender_email': sender_email,
                    'message': message,
                    'results': results
                })

                st.success("✅ Message processing completed!")
                st.rerun()

            except Exception as e:
                st.session_state.logger.log_step("PROCESSING_ERROR", f"Error processing message: {str(e)}", "ERROR")
                st.error(f"❌ Processing failed: {str(e)}")

    def render_processing_results(self):
        """Render processing results"""
        if not hasattr(st.session_state, 'latest_results'):
            return

        results = st.session_state.latest_results

        st.subheader("📊 Processing Results")

        # Summary metrics
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric("Mentions", len(results.get('resolved_mentions', [])))

        with col2:
            st.metric("Documents", len(results.get('document_references', [])))

        with col3:
            st.metric("Total Actions", results.get('total_actions', 0))

        with col4:
            analysis = results.get('analysis', {})
            st.metric("Priority", analysis.get('urgency', 'normal').title())

        # Detailed results in tabs
        tab1, tab2, tab3, tab4 = st.tabs(["👥 Mentions", "📁 Documents", "⚡ Actions", "📋 Analysis"])

        with tab1:
            mentions = results.get('resolved_mentions', [])
            if mentions:
                for mention in mentions:
                    st.write(f"✅ **{mention['name']}** ({mention['email']})")
                    st.caption(f"{mention['role']} - {mention['department']}")
            else:
                st.info("No mentions found in message")

        with tab2:
            doc_refs = results.get('document_references', [])
            if doc_refs:
                for ref in doc_refs:
                    st.write(f"📄 **{ref['system'].upper()}**: `{ref['path']}`")
                    st.caption(f"{'File' if ref['is_file'] else 'Folder'} - {len(ref['path_parts'])} levels deep")
            else:
                st.info("No document references found")

        with tab3:
            all_actions = (
                results.get('workflow_actions', []) +
                results.get('document_actions', []) +
                results.get('search_actions', [])
            )

            if all_actions:
                for i, action in enumerate(all_actions):
                    st.write(f"**{i+1}. {action['type'].replace('_', ' ').title()}**")

                    # Show action parameters
                    params = action.get('parameters', {})
                    if params:
                        for key, value in params.items():
                            if key not in ['timestamp']:
                                st.caption(f"{key}: {value}")

                    st.write("---")
            else:
                st.info("No actions required for this message")

        with tab4:
            analysis = results.get('analysis', {})

            col1, col2 = st.columns(2)

            with col1:
                st.write(f"**Message Type:** {analysis.get('message_type', 'unknown')}")
                st.write(f"**Language:** {analysis.get('detected_language', 'unknown')}")
                st.write(f"**Word Count:** {analysis.get('word_count', 0)}")

            with col2:
                st.write(f"**Urgency:** {analysis.get('urgency', 'normal')}")
                st.write(f"**Cross-Department:** {'Yes' if analysis.get('cross_department') else 'No'}")

            if analysis.get('clean_description'):
                st.write("**Clean Description:**")
                st.write(analysis['clean_description'])

    def render_processing_logs(self):
        """Render detailed processing logs"""
        st.header("🔍 Processing Logs")

        if not hasattr(st.session_state, 'processing_logs') or not st.session_state.processing_logs:
            st.info("No processing logs yet. Process a message to see detailed logs.")
            return

        logs = st.session_state.processing_logs

        # Summary metrics
        total_logs = len(logs)
        success_logs = len([log for log in logs if log['status'] == 'SUCCESS'])
        warning_logs = len([log for log in logs if log['status'] == 'WARNING'])
        error_logs = len([log for log in logs if log['status'] == 'ERROR'])

        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total Steps", total_logs)
        with col2:
            st.metric("Success", success_logs)
        with col3:
            st.metric("Warnings", warning_logs)
        with col4:
            st.metric("Errors", error_logs)

        # Detailed logs in expandable container
        with st.expander("📋 Detailed Processing Steps", expanded=True):
            for i, log in enumerate(logs):
                status_icons = {
                    "SUCCESS": "✅",
                    "WARNING": "⚠️",
                    "ERROR": "❌",
                    "INFO": "ℹ️"
                }
                icon = status_icons.get(log['status'], "📝")

                st.write(f"{icon} **{log['timestamp']}** - {log['step']}")

                # Show details based on type
                details = log['details']
                if isinstance(details, dict):
                    st.json(details)
                elif isinstance(details, (list, tuple)):
                    for item in details:
                        st.write(f"  • {item}")
                else:
                    st.code(str(details))

                if i < len(logs) - 1:
                    st.divider()

    def render_example_messages(self):
        """Render example messages for testing"""
        st.subheader("💡 Example Messages")

        examples = [
            {
                "title": "Task Assignment with Document",
                "message": "@elif.nur@audexia.com please update the computer inventory. Check #gdrive:IT-computers:inventory.xlsx for current data.",
                "description": "Assigns task to IT specialist with specific document reference"
            },
            {
                "title": "Cross-Department Request",
                "message": "@omer.kara need help with API documentation. Can you check #gdrive:Engineering:API-docs folder?",
                "description": "Request between different departments"
            },
            {
                "title": "Urgent IT Issue",
                "message": "@mert.yildiz URGENT: Server performance issues! Please check #gdrive:IT:Logs:server-performance.log immediately.",
                "description": "High priority IT support request"
            },
            {
                "title": "Turkish Message",
                "message": "@selin.kaya bugün proje durumunu kontrol edebilir misin? #gdrive:Projeler:Q4-2024 klasöründeki son raporu incele lütfen.",
                "description": "Turkish language task assignment"
            }
        ]

        for i, example in enumerate(examples):
            with st.expander(f"📝 {example['title']}", expanded=False):
                st.write(f"**Description:** {example['description']}")
                st.code(example['message'])

                if st.button(f"Use Example {i+1}", key=f"use_example_{i}"):
                    # Store in session state for manual copy
                    st.session_state[f'example_text_{i}'] = example['message']
                    st.info("👆 Example saved! You can copy the text above and paste it in the message area.")

    def render_footer(self):
        """Render application footer with system information"""
        st.divider()

        with st.expander("ℹ️ System Information & Architecture", expanded=False):
            col1, col2, col3 = st.columns(3)

            with col1:
                st.write("**Application Architecture:**")
                st.write("• **Modular Design** - Separated concerns")
                st.write("• **Data Loader** - Handles AD/JSON import")
                st.write("• **Employee Models** - Directory management")
                st.write("• **Message Processor** - Core workflow logic")
                st.write("• **Logging System** - Step-by-step tracking")

            with col2:
                st.write("**Workflow Implementation:**")
                st.write("1. `resolve_message()` - Parse input")
                st.write("2. `resolve_identity()` - Match mentions")
                st.write("3. `analyse_message()` - Understand intent")
                st.write("4. `document_qa()` / `search_in_net()` - Find info")
                st.write("5. Generate JIRA tickets & TODO updates")

            with col3:
                st.write("**Supported Features:**")
                st.write("• **Multi-language** - Turkish & English")
                st.write("• **Smart Mentions** - @email, @username, @firstname")
                st.write("• **Document References** - #system:path format")
                st.write("• **Priority Detection** - Urgent/High/Normal")
                st.write("• **Cross-department** - Assignment tracking")

    def run(self):
        """Main application runner"""
        # Render header - exit if employee data failed to load
        if not self.render_header():
            return

        # Main layout
        self.render_left_sidebar()
        self.render_main_content()
        self.render_footer()

# Application entry point
def main():
    """Main entry point for Streamlit app"""
    app = WorkdayApp()
    app.run()

if __name__ == "__main__":
    main()
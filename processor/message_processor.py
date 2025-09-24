"""
processors/message_processor.py
Core message processing logic following the workflow described
"""

import re
import logging
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
from models.employee import Employee, EmployeeDirectory

logger = logging.getLogger(__name__)


class DocumentReference:
    """Represents a document reference parsed from message"""

    def __init__(self, raw_text: str, system: str, path: str):
        self.raw_text = raw_text
        self.system = system.lower()
        self.path = path
        self.path_parts = path.split(':') if path else []
        self.is_file = '.' in self.path_parts[-1] if self.path_parts else False
        self.file_extension = self.path_parts[-1].split('.')[-1] if self.is_file else None

    def to_dict(self) -> Dict[str, Any]:
        return {
            'raw_text': self.raw_text,
            'system': self.system,
            'path': self.path,
            'path_parts': self.path_parts,
            'is_file': self.is_file,
            'file_extension': self.file_extension
        }


class MessageAnalysis:
    """Contains analysis results of a message"""

    def __init__(self):
        self.message_type = "general_query"  # task_assignment, document_request, general_query
        self.urgency = "normal"  # urgent, high, normal
        self.clean_description = ""
        self.has_mentions = False
        self.has_documents = False
        self.cross_department = False
        self.word_count = 0
        self.character_count = 0
        self.detected_language = "unknown"  # turkish, english, mixed

    def to_dict(self) -> Dict[str, Any]:
        return {
            'message_type': self.message_type,
            'urgency': self.urgency,
            'clean_description': self.clean_description,
            'has_mentions': self.has_mentions,
            'has_documents': self.has_documents,
            'cross_department': self.cross_department,
            'word_count': self.word_count,
            'character_count': self.character_count,
            'detected_language': self.detected_language
        }


class ProcessingAction:
    """Represents a required processing action"""

    def __init__(self, action_type: str, **kwargs):
        self.type = action_type
        self.parameters = kwargs
        self.timestamp = datetime.now().isoformat()

    def to_dict(self) -> Dict[str, Any]:
        return {
            'type': self.type,
            'parameters': self.parameters,
            'timestamp': self.timestamp
        }


class MessageProcessor:
    """Main message processor implementing the workflow"""

    def __init__(self, employee_directory: EmployeeDirectory, log_callback=None):
        """
        Initialize message processor

        Args:
            employee_directory: Employee directory for mention resolution
            log_callback: Function to call for logging steps
        """
        self.employee_directory = employee_directory
        self.log_callback = log_callback or self._default_log

        # Language detection patterns
        self.turkish_patterns = [
            r'\b(bugün|yarın|acil|lütfen|teşekkürler|merhaba|selam)\b',
            r'\b(kontrol|güncelle|hazırla|gönder|bak|ara)\b',
            r'\b(klasör|dosya|belgeler|proje|şirket)\b'
        ]

        self.english_patterns = [
            r'\b(today|tomorrow|urgent|please|thanks|hello|hi)\b',
            r'\b(check|update|prepare|send|look|search)\b',
            r'\b(folder|file|documents|project|company)\b'
        ]

    def _default_log(self, step: str, details: Any, status: str = "INFO"):
        """Default logging if no callback provided"""
        logger.info(f"[{step}] {details}")

    def resolve_message(self, message: str, sender_email: str) -> Dict[str, Any]:
        """
        Main message processing function following the workflow:
        1. resolve_message() - Parse message
        2. resolve_identity() - Resolve mentions if any
        3. analyse_message() - Analyze content and intent
        4. document_qa() or search_in_net() - Handle documents/search
        5. Create JIRA tickets and update TODO lists if needed

        Args:
            message: The workplace message to process
            sender_email: Email of the message sender

        Returns:
            Complete processing results
        """
        self.log_callback("MESSAGE_PROCESSING_START", {
            "message_length": len(message),
            "sender": sender_email,
            "message_preview": message[:100] + "..." if len(message) > 100 else message
        })

        # Find sender employee
        sender = self.employee_directory.find_by_email(sender_email)
        if not sender:
            self.log_callback("SENDER_NOT_FOUND", f"Sender {sender_email} not found in directory", "WARNING")

        # Step 1: Parse message
        raw_mentions = self._extract_mentions(message)
        document_references = self._extract_document_references(message)

        self.log_callback("MESSAGE_PARSED", {
            "mentions_found": len(raw_mentions),
            "documents_found": len(document_references)
        })

        # Step 2: Resolve identity (mentions)
        resolved_mentions = []
        if raw_mentions:
            resolved_mentions = self._resolve_identity(raw_mentions, sender)

        # Step 3: Analyze message
        analysis = self._analyse_message(message, resolved_mentions, document_references, sender)

        # Step 4: Determine if we need document QA or web search
        document_actions = []
        search_actions = []

        if document_references:
            # Company documents mentioned - use document_qa
            document_actions = self._handle_document_qa(document_references, message, analysis)
        elif analysis.message_type == "general_query" and not resolved_mentions:
            # General question without mentions - might need web search
            search_actions = self._handle_search_in_net(message, analysis)

        # Step 5: Determine workflow actions (JIRA, TODO, etc.)
        workflow_actions = self._determine_workflow_actions(
            resolved_mentions, document_references, analysis, sender
        )

        # Compile results
        results = {
            'timestamp': datetime.now().isoformat(),
            'message': message,
            'sender_email': sender_email,
            'sender': sender.to_dict() if sender else None,
            'raw_mentions': raw_mentions,
            'resolved_mentions': [emp.to_dict() for emp in resolved_mentions],
            'document_references': [ref.to_dict() for ref in document_references],
            'analysis': analysis.to_dict(),
            'document_actions': [action.to_dict() for action in document_actions],
            'search_actions': [action.to_dict() for action in search_actions],
            'workflow_actions': [action.to_dict() for action in workflow_actions],
            'total_actions': len(document_actions) + len(search_actions) + len(workflow_actions)
        }

        self.log_callback("MESSAGE_PROCESSING_COMPLETE", {
            "mentions_resolved": len(resolved_mentions),
            "documents_found": len(document_references),
            "total_actions": results['total_actions'],
            "analysis_type": analysis.message_type
        })

        return results

    def _extract_mentions(self, message: str) -> List[str]:
        """Extract user mentions from message"""
        mentions = []

        # Pattern 1: Full email mentions (@user@domain.com)
        email_pattern = r'@([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})'
        email_mentions = re.findall(email_pattern, message)
        mentions.extend(email_mentions)

        # Pattern 2: Username mentions (@username)
        username_pattern = r'@([a-zA-Z0-9._-]+)(?!\.[a-zA-Z])'
        username_mentions = re.findall(username_pattern, message)

        # Filter out email parts and add clean usernames
        clean_username_mentions = []
        for username in username_mentions:
            if '@' not in username and username not in email_mentions:
                clean_username_mentions.append(username)

        mentions.extend(clean_username_mentions)

        self.log_callback("MENTIONS_EXTRACTED", {
            "email_mentions": len(email_mentions),
            "username_mentions": len(clean_username_mentions),
            "total_mentions": len(mentions),
            "mentions": mentions
        })

        return mentions

    def _extract_document_references(self, message: str) -> List[DocumentReference]:
        """Extract document references from message"""
        references = []

        # Pattern: #system:path:to:resource
        pattern = r'#([a-zA-Z0-9]+):([^\s]+)'
        matches = re.findall(pattern, message)

        self.log_callback("DOC_REFERENCE_EXTRACTION", {
            "pattern_used": pattern,
            "raw_matches": len(matches)
        })

        for i, (system, path) in enumerate(matches):
            ref = DocumentReference(f"#{system}:{path}", system, path)
            references.append(ref)

            self.log_callback(f"DOC_REF_{i + 1}_PARSED", {
                "system": ref.system,
                "path_depth": len(ref.path_parts),
                "is_file": ref.is_file,
                "file_extension": ref.file_extension
            })

        return references

    def _resolve_identity(self, mentions: List[str], sender: Optional[Employee]) -> List[Employee]:
        """
        Resolve mentions to actual employees

        Args:
            mentions: List of mention strings to resolve
            sender: Sender employee for context

        Returns:
            List of resolved employees
        """
        self.log_callback("IDENTITY_RESOLUTION_START", f"Resolving {len(mentions)} mentions")

        resolved_employees = []

        for i, mention in enumerate(mentions):
            self.log_callback(f"RESOLVING_MENTION_{i + 1}", f"Processing: {mention}")

            resolved = self.employee_directory.resolve_mention(mention, sender)

            if resolved:
                resolved_employees.append(resolved)
                self.log_callback(f"MENTION_{i + 1}_RESOLVED", {
                    "mention": mention,
                    "resolved_to": resolved.name,
                    "email": resolved.email,
                    "department": resolved.department
                }, "SUCCESS")
            else:
                self.log_callback(f"MENTION_{i + 1}_FAILED", f"Could not resolve: {mention}", "WARNING")

        self.log_callback("IDENTITY_RESOLUTION_COMPLETE",
                          f"Resolved {len(resolved_employees)} out of {len(mentions)} mentions")

        return resolved_employees

    def _analyse_message(self, message: str, mentions: List[Employee],
                         document_refs: List[DocumentReference],
                         sender: Optional[Employee]) -> MessageAnalysis:
        """
        Analyze message content and intent

        Args:
            message: Original message text
            mentions: Resolved employee mentions
            document_refs: Document references found
            sender: Message sender

        Returns:
            MessageAnalysis object with analysis results
        """
        self.log_callback("MESSAGE_ANALYSIS_START", "Analyzing message content and intent")

        analysis = MessageAnalysis()
        message_lower = message.lower()

        # Basic counts
        analysis.word_count = len(message.split())
        analysis.character_count = len(message)
        analysis.has_mentions = len(mentions) > 0
        analysis.has_documents = len(document_refs) > 0

        # Detect language
        analysis.detected_language = self._detect_language(message)

        # Determine message type
        if mentions:
            task_indicators = [
                'please', 'lütfen', 'can you', 'yapabilir misin', 'need', 'ihtiyacım var',
                'help', 'yardım', 'check', 'kontrol', 'find', 'bul', 'prepare', 'hazırla',
                'review', 'gözden geçir', 'update', 'güncelle'
            ]

            found_indicators = [indicator for indicator in task_indicators if indicator in message_lower]

            if found_indicators:
                analysis.message_type = "task_assignment"
                self.log_callback("TASK_ASSIGNMENT_DETECTED", f"Found indicators: {found_indicators}")

        if document_refs and not mentions:
            analysis.message_type = "document_request"
            self.log_callback("DOCUMENT_REQUEST_DETECTED", "Document references found without mentions")

        # Determine urgency
        urgent_keywords = ['urgent', 'acil', 'asap', 'critical', 'kritik', 'immediate', 'hemen', 'emergency',
                           'acil durum', 'today', 'bugün']
        high_keywords = ['important', 'önemli', 'priority', 'öncelik', 'soon', 'yakında', 'quickly', 'hızlıca',
                         'tomorrow', 'yarın']

        urgent_found = [kw for kw in urgent_keywords if kw in message_lower]
        high_found = [kw for kw in high_keywords if kw in message_lower]

        if urgent_found:
            analysis.urgency = "urgent"
            self.log_callback("URGENT_PRIORITY_DETECTED", f"Found urgent keywords: {urgent_found}")
        elif high_found:
            analysis.urgency = "high"
            self.log_callback("HIGH_PRIORITY_DETECTED", f"Found high priority keywords: {high_found}")

        # Check for cross-department assignment
        if mentions and sender:
            different_departments = [emp for emp in mentions if emp.department != sender.department]
            if different_departments:
                analysis.cross_department = True
                self.log_callback("CROSS_DEPARTMENT_DETECTED",
                                  f"Assignment across departments: {[emp.department for emp in different_departments]}")

        # Create clean description
        analysis.clean_description = self._create_clean_description(message)

        self.log_callback("MESSAGE_ANALYSIS_COMPLETE", analysis.to_dict())

        return analysis

    def _detect_language(self, message: str) -> str:
        """Detect message language (Turkish, English, or mixed)"""
        message_lower = message.lower()

        turkish_matches = sum(1 for pattern in self.turkish_patterns if re.search(pattern, message_lower))
        english_matches = sum(1 for pattern in self.english_patterns if re.search(pattern, message_lower))

        if turkish_matches > english_matches:
            return "turkish"
        elif english_matches > turkish_matches:
            return "english"
        elif turkish_matches > 0 and english_matches > 0:
            return "mixed"
        else:
            return "unknown"

    def _create_clean_description(self, message: str) -> str:
        """Create clean task description by removing mentions and references"""
        clean_description = message

        # Remove email mentions
        clean_description = re.sub(r'@[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', '', clean_description)

        # Remove username mentions
        clean_description = re.sub(r'@[a-zA-Z0-9._-]+', '', clean_description)

        # Remove document references
        clean_description = re.sub(r'#[a-zA-Z0-9]+:[^\s]+', '', clean_description)

        # Clean up whitespace
        clean_description = re.sub(r'\s+', ' ', clean_description).strip()

        return clean_description

    def _handle_document_qa(self, document_refs: List[DocumentReference],
                            message: str, analysis: MessageAnalysis) -> List[ProcessingAction]:
        """Handle document QA processing"""
        self.log_callback("DOCUMENT_QA_START", f"Processing {len(document_refs)} document references")

        actions = []

        for ref in document_refs:
            action = ProcessingAction("document_qa_search",
                                      system=ref.system,
                                      path=ref.path,
                                      query=analysis.clean_description,
                                      is_file=ref.is_file
                                      )
            actions.append(action)

            self.log_callback("DOCUMENT_QA_ACTION_CREATED", {
                "system": ref.system,
                "path": ref.path,
                "query_preview": analysis.clean_description[:50] + "..."
            })

        return actions

    def _handle_search_in_net(self, message: str, analysis: MessageAnalysis) -> List[ProcessingAction]:
        """Handle web search processing"""
        self.log_callback("WEB_SEARCH_START", "Message requires web search")

        action = ProcessingAction("web_search",
                                  query=analysis.clean_description,
                                  language=analysis.detected_language
                                  )

        self.log_callback("WEB_SEARCH_ACTION_CREATED", {
            "query": analysis.clean_description,
            "language": analysis.detected_language
        })

        return [action]

    def _determine_workflow_actions(self, mentions: List[Employee],
                                    document_refs: List[DocumentReference],
                                    analysis: MessageAnalysis,
                                    sender: Optional[Employee]) -> List[ProcessingAction]:
        """Determine required workflow actions (JIRA, TODO, etc.)"""
        self.log_callback("WORKFLOW_ACTIONS_START", "Determining required workflow actions")

        actions = []

        # Only create JIRA tickets and TODO updates for task assignments with mentions
        if analysis.message_type == "task_assignment" and mentions:
            # Create JIRA ticket
            jira_action = ProcessingAction("create_jira_ticket",
                                           title=self._generate_jira_title(analysis.clean_description),
                                           description=analysis.clean_description,
                                           assignee_email=mentions[0].email,
                                           assignee_name=mentions[0].name,
                                           priority=analysis.urgency,
                                           project="GENERAL",  # Default project
                                           tags=self._generate_jira_tags(analysis, mentions[0]),
                                           cross_department=analysis.cross_department
                                           )
            actions.append(jira_action)

            self.log_callback("JIRA_TICKET_ACTION_CREATED", {
                "assignee": mentions[0].name,
                "priority": analysis.urgency,
                "cross_department": analysis.cross_department
            })

            # Update TODO lists
            todo_action = ProcessingAction("update_todo_lists",
                                           assignee_email=mentions[0].email,
                                           assignee_name=mentions[0].name,
                                           task_description=analysis.clean_description,
                                           requester_email=sender.email if sender else None,
                                           requester_name=sender.name if sender else None,
                                           urgency=analysis.urgency
                                           )
            actions.append(todo_action)

            self.log_callback("TODO_UPDATE_ACTION_CREATED", {
                "assignee": mentions[0].name,
                "requester": sender.name if sender else "Unknown"
            })

        self.log_callback("WORKFLOW_ACTIONS_COMPLETE", f"Created {len(actions)} workflow actions")

        return actions

    def _generate_jira_title(self, description: str) -> str:
        """Generate JIRA ticket title from description"""
        # Take first 60 characters and ensure it ends properly
        title = description[:60].strip()
        if len(description) > 60:
            # Find last complete word
            last_space = title.rfind(' ')
            if last_space > 30:  # Ensure minimum length
                title = title[:last_space]
            title += "..."

        return title

    def _generate_jira_tags(self, analysis: MessageAnalysis, assignee: Employee) -> List[str]:
        """Generate appropriate JIRA tags"""
        tags = []

        # Add urgency tag
        if analysis.urgency != "normal":
            tags.append(analysis.urgency)

        # Add department tag
        tags.append(assignee.department.lower())

        # Add language tag
        if analysis.detected_language != "unknown":
            tags.append(analysis.detected_language)

        # Add cross-department tag
        if analysis.cross_department:
            tags.append("cross-department")

        return tags
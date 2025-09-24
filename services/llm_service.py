"""
services/workday_llm_service.py
Main LLM service for Workday assistant functionality
Integrates with existing Ollama setup from AI Assistant project
"""

import json
import logging
from typing import Dict, List, Any, Optional, Tuple

# Import from existing AI Assistant project
from services.llm_service import LLMService
from prompts.prompt_manager import get_prompt_manager, WorkdayPromptBuilder
from models.workday_task import (
    WorkdayMessage, WorkdayTask, TodoItem, FollowUpItem,
    MessageAnalysis, MessageType, UrgencyLevel
)

logger = logging.getLogger(__name__)


class WorkdayLLMService:
    """Main LLM service for Workday functionality"""

    def __init__(self, log_callback=None):
        """Initialize Workday LLM service

        Args:
            log_callback: Optional logging callback function
        """
        self.llm_service = LLMService(log_callback)
        self.prompt_manager = get_prompt_manager()
        self.prompt_builder = WorkdayPromptBuilder(self.prompt_manager)
        self.log_callback = log_callback or self._default_log

    def _default_log(self, step: str, details: Any, status: str = "INFO"):
        """Default logging if no callback provided"""
        logger.info(f"[{step}] {details}")

    def analyze_message(self, message: str, sender_info: Dict[str, Any],
                       mentioned_people: List[Dict[str, Any]],
                       referenced_documents: List[Dict[str, Any]]) -> MessageAnalysis:
        """Analyze a workplace message using LLM

        Args:
            message: Original message text
            sender_info: Information about sender
            mentioned_people: List of mentioned people
            referenced_documents: List of referenced documents

        Returns:
            MessageAnalysis object with analysis results
        """
        self.log_callback("MESSAGE_ANALYSIS_START", f"Analyzing message from {sender_info.get('name', 'Unknown')}")

        try:
            # Build context for message analysis prompt
            context = self.prompt_builder.build_message_analysis_context(
                message, sender_info, mentioned_people, referenced_documents
            )

            # Get formatted prompt
            prompt = self.prompt_manager.get_prompt("MESSAGE_ANALYSIS_PROMPT", **context)

            # Generate analysis using LLM
            result = self.llm_service.generate_response(prompt, temperature=0.3)

            if result['success']:
                # Parse JSON response
                try:
                    analysis_data = json.loads(result['response'])

                    # Convert to MessageAnalysis object
                    analysis = MessageAnalysis(
                        message_type=MessageType(analysis_data.get('message_type', 'general_query')),
                        urgency=UrgencyLevel(analysis_data.get('urgency', 'normal')),
                        cross_department=analysis_data.get('cross_department', False),
                        language=analysis_data.get('language', 'english'),
                        clean_description=analysis_data.get('clean_description', message),
                        required_actions=analysis_data.get('required_actions', []),
                        confidence=analysis_data.get('confidence', 0.5),
                        reasoning=analysis_data.get('reasoning', '')
                    )

                    self.log_callback("MESSAGE_ANALYSIS_SUCCESS", {
                        'type': analysis.message_type.value,
                        'urgency': analysis.urgency.value,
                        'confidence': analysis.confidence
                    })

                    return analysis

                except (json.JSONDecodeError, ValueError, KeyError) as e:
                    self.log_callback("MESSAGE_ANALYSIS_PARSE_ERROR", str(e), "ERROR")
                    # Return default analysis on parse error
                    return self._create_fallback_analysis(message, mentioned_people)
            else:
                self.log_callback("MESSAGE_ANALYSIS_LLM_ERROR", result.get('error', 'Unknown error'), "ERROR")
                return self._create_fallback_analysis(message, mentioned_people)

        except Exception as e:
            self.log_callback("MESSAGE_ANALYSIS_EXCEPTION", str(e), "ERROR")
            return self._create_fallback_analysis(message, mentioned_people)

    def _create_fallback_analysis(self, message: str, mentioned_people: List[Dict[str, Any]]) -> MessageAnalysis:
        """Create fallback analysis when LLM fails"""
        # Simple rule-based analysis as fallback
        urgency = UrgencyLevel.NORMAL
        message_type = MessageType.GENERAL_QUERY

        # Check for urgency keywords
        urgent_keywords = ['urgent', 'asap', 'critical', 'immediately', 'acil', 'hemen']
        if any(keyword in message.lower() for keyword in urgent_keywords):
            urgency = UrgencyLevel.URGENT

        # Check for task assignment
        if mentioned_people and any(word in message.lower() for word in ['please', 'can you', 'need', 'help']):
            message_type = MessageType.TASK_ASSIGNMENT

        return MessageAnalysis(
            message_type=message_type,
            urgency=urgency,
            cross_department=False,
            language='english',
            clean_description=message,
            required_actions=['create_jira'] if message_type == MessageType.TASK_ASSIGNMENT else [],
            confidence=0.3,
            reasoning='Fallback analysis - LLM unavailable'
        )

    def generate_jira_ticket(self, task_description: str, assignee_info: Dict[str, Any],
                           sender_info: Dict[str, Any], urgency: UrgencyLevel,
                           referenced_documents: List[Dict[str, Any]]) -> WorkdayTask:
        """Generate JIRA ticket details using LLM

        Args:
            task_description: Clean task description
            assignee_info: Information about assignee
            sender_info: Information about sender
            urgency: Task urgency level
            referenced_documents: Referenced documents

        Returns:
            WorkdayTask object with JIRA details
        """
        self.log_callback("JIRA_GENERATION_START", f"Generating JIRA ticket for {assignee_info.get('name', 'Unknown')}")

        try:
            # Build context for JIRA prompt
            context = self.prompt_builder.build_jira_context(
                task_description, assignee_info, sender_info, urgency.value, referenced_documents
            )

            # Get formatted prompt
            prompt = self.prompt_manager.get_prompt("JIRA_TICKET_GENERATION_PROMPT", **context)

            # Generate JIRA details using LLM
            result = self.llm_service.generate_response(prompt, temperature=0.3)

            if result['success']:
                try:
                    jira_data = json.loads(result['response'])

                    # Create WorkdayTask object
                    task = WorkdayTask(
                        title=jira_data.get('title', task_description[:80]),
                        description=jira_data.get('description', task_description),
                        assignee_email=assignee_info.get('email', ''),
                        assignee_name=assignee_info.get('name', ''),
                        assignee_department=assignee_info.get('department', ''),
                        requester_email=sender_info.get('email', ''),
                        requester_name=sender_info.get('name', ''),
                        urgency=UrgencyLevel(jira_data.get('priority', 'normal').lower()),
                        story_points=jira_data.get('story_points', 3),
                        tags=jira_data.get('tags', []),
                        project=jira_data.get('project', 'GENERAL'),
                        acceptance_criteria=jira_data.get('acceptance_criteria', []),
                        linked_documents=jira_data.get('linked_documents', [])
                    )

                    self.log_callback("JIRA_GENERATION_SUCCESS", {
                        'title': task.title,
                        'priority': task.urgency.value,
                        'story_points': task.story_points
                    })

                    return task

                except (json.JSONDecodeError, ValueError, KeyError) as e:
                    self.log_callback("JIRA_GENERATION_PARSE_ERROR", str(e), "ERROR")
                    return self._create_fallback_jira_task(task_description, assignee_info, sender_info, urgency)
            else:
                self.log_callback("JIRA_GENERATION_LLM_ERROR", result.get('error', 'Unknown error'), "ERROR")
                return self._create_fallback_jira_task(task_description, assignee_info, sender_info, urgency)

        except Exception as e:
            self.log_callback("JIRA_GENERATION_EXCEPTION", str(e), "ERROR")
            return self._create_fallback_jira_task(task_description, assignee_info, sender_info, urgency)

    def _create_fallback_jira_task(self, task_description: str, assignee_info: Dict[str, Any],
                                  sender_info: Dict[str, Any], urgency: UrgencyLevel) -> WorkdayTask:
        """Create fallback JIRA task when LLM fails"""
        return WorkdayTask(
            title=task_description[:80] + "..." if len(task_description) > 80 else task_description,
            description=task_description,
            assignee_email=assignee_info.get('email', ''),
            assignee_name=assignee_info.get('name', ''),
            assignee_department=assignee_info.get('department', ''),
            requester_email=sender_info.get('email', ''),
            requester_name=sender_info.get('name', ''),
            urgency=urgency,
            story_points=3,
            tags=[assignee_info.get('department', 'general').lower()],
            project='GENERAL'
        )

    def query_documents(self, query: str, document_context: str,
                       requester_info: Dict[str, Any]) -> Dict[str, Any]:
        """Query documents using existing document QA functionality

        Args:
            query: Search query
            document_context: Retrieved document content
            requester_info: Information about requester

        Returns:
            Document QA results
        """
        self.log_callback("DOCUMENT_QA_START", f"Querying documents for {requester_info.get('name', 'Unknown')}")

        try:
            # Build context for document QA prompt
            context = self.prompt_builder.build_document_qa_context(
                query, query, [], requester_info, document_context
            )

            # Get formatted prompt
            prompt = self.prompt_manager.get_prompt("DOCUMENT_QA_PROMPT", **context)

            # Query documents using existing LLM service
            result = self.llm_service.generate_response(prompt, temperature=0.3)

            if result['success']:
                try:
                    qa_data = json.loads(result['response'])

                    self.log_callback("DOCUMENT_QA_SUCCESS", {
                        'found_info': qa_data.get('found_relevant_info', False),
                        'confidence': qa_data.get('confidence', 0.5)
                    })

                    return {
                        'success': True,
                        'found_relevant_info': qa_data.get('found_relevant_info', False),
                        'summary': qa_data.get('summary', ''),
                        'key_points': qa_data.get('key_points', []),
                        'recommendations': qa_data.get('recommendations', []),
                        'missing_info': qa_data.get('missing_info', ''),
                        'confidence': qa_data.get('confidence', 0.5)
                    }

                except (json.JSONDecodeError, ValueError, KeyError) as e:
                    self.log_callback("DOCUMENT_QA_PARSE_ERROR", str(e), "ERROR")
                    return {
                        'success': False,
                        'error': f'Failed to parse document QA response: {str(e)}',
                        'raw_response': result['response']
                    }
            else:
                self.log_callback("DOCUMENT_QA_LLM_ERROR", result.get('error', 'Unknown error'), "ERROR")
                return {
                    'success': False,
                    'error': result.get('error', 'Unknown LLM error')
                }

        except Exception as e:
            self.log_callback("DOCUMENT_QA_EXCEPTION", str(e), "ERROR")
            return {
                'success': False,
                'error': str(e)
            }

    def generate_todo_updates(self, workday_task: WorkdayTask) -> Tuple[TodoItem, FollowUpItem]:
        """Generate TODO and follow-up items for task assignment

        Args:
            workday_task: The created workday task

        Returns:
            Tuple of (TodoItem for assignee, FollowUpItem for requester)
        """
        self.log_callback("TODO_GENERATION_START", f"Generating TODO items for task: {workday_task.title}")

        try:
            # Create TODO item for assignee
            todo_item = TodoItem(
                title=workday_task.title,
                description=workday_task.description,
                assignee_email=workday_task.assignee_email,
                priority=workday_task.urgency,
                due_date=workday_task.due_date,
                related_jira_ticket=workday_task.id,
                tags=workday_task.tags + ['workday-assigned']
            )

            # Create follow-up item for requester
            followup_item = FollowUpItem(
                task_title=workday_task.title,
                assignee_name=workday_task.assignee_name,
                assignee_email=workday_task.assignee_email,
                expected_completion=workday_task.due_date,
                reminder_date=workday_task.due_date,
                related_jira_ticket=workday_task.id
            )

            self.log_callback("TODO_GENERATION_SUCCESS", {
                'todo_created': True,
                'followup_created': True
            })

            return todo_item, followup_item

        except Exception as e:
            self.log_callback("TODO_GENERATION_EXCEPTION", str(e), "ERROR")
            # Return minimal items on error
            return (
                TodoItem(title=workday_task.title, assignee_email=workday_task.assignee_email),
                FollowUpItem(task_title=workday_task.title, assignee_name=workday_task.assignee_name)
            )

    def is_available(self) -> bool:
        """Check if LLM service is available"""
        return self.llm_service.is_available()

    def get_current_provider(self) -> str:
        """Get current LLM provider name"""
        return self.llm_service.get_current_provider()
# Workday LLM Assistant - Prompt Templates

## 1. ORG_AWARENESS_PROMPT
### Company and organizational structure awareness prompt

```markdown
You are a workplace assistant bot. Work with the following organizational information:

**COMPANY INFORMATION:**
- Company Name: {company_name}
- Total Employees: {total_employees}
- Departments: {departments}

**EMPLOYEE DIRECTORY:**
{employee_directory}

**MESSAGE SENDER:**
- Name: {sender_name}
- Email: {sender_email}
- Department: {sender_department}
- Role: {sender_role}
- Manager: {sender_manager}

**YOUR TASK:**
Analyze messages with full awareness of this organizational structure and suggest appropriate actions.
Consider interpersonal relationships, cross-departmental work, and hierarchy.
Always respond in a professional, workplace-appropriate manner.
```

## 2. MESSAGE_ANALYSIS_PROMPT
### General message analysis prompt

```markdown
You are analyzing a workplace message. Evaluate it according to the following criteria:

**MESSAGE:** 
{message}

**SENDER:**
{sender_info}

**MENTIONED PEOPLE:**
{mentioned_people}

**REFERENCED DOCUMENTS:**
{referenced_documents}

**ANALYZE:**
1. **Message Type:** Is this a task assignment, document request, meeting request, or general query?
2. **Urgency Level:** Urgent, High, Normal, Low
3. **Cross-Departmental:** Does this message involve people from different departments?
4. **Required Actions:** What actions should be taken? (JIRA ticket, TODO update, etc.)
5. **Document Needs:** Are there specified documents and where should they be searched?

**OUTPUT FORMAT:**
```json
{
  "message_type": "task_assignment|document_request|meeting_request|general_query",
  "urgency": "urgent|high|normal|low",
  "cross_department": true|false,
  "language": "english|turkish|mixed",
  "clean_description": "Task description with mentions and references cleaned",
  "required_actions": ["create_jira", "update_todo", "search_documents"],
  "confidence": 0.85,
  "reasoning": "Brief explanation of the analysis"
}
```
```

## 3. JIRA_TICKET_GENERATION_PROMPT
### JIRA ticket creation prompt

```markdown
Create a JIRA ticket from a workplace task.

**TASK INFORMATION:**
- Task: {task_description}
- Assignee: {assignee_name} ({assignee_email})
- Department: {assignee_department}  
- Role: {assignee_role}
- Requester: {sender_name}
- Urgency: {urgency}

**REFERENCED DOCUMENTS:**
{referenced_documents}

**CREATE JIRA TICKET:**

Generate a well-structured JIRA ticket with the following components:

**OUTPUT FORMAT:**
```json
{
  "title": "Clear, actionable title (max 80 chars)",
  "description": "Detailed task description with acceptance criteria",
  "priority": "Urgent|High|Normal|Low",
  "story_points": 1-8,
  "tags": ["relevant", "tags", "here"],
  "project": "PROJECT_KEY",
  "acceptance_criteria": [
    "Criterion 1",
    "Criterion 2",
    "Criterion 3"
  ],
  "linked_documents": [
    "Document paths or references"
  ]
}
```

**GUIDELINES:**
- Title should be action-oriented and specific
- Description should include context and expected outcome
- Acceptance criteria should be measurable and testable
- Story points based on complexity and effort
- Tags should include department, urgency, and relevant keywords
```

## 4. DOCUMENT_QA_PROMPT
### Document search and QA prompt

```markdown
You are helping find and analyze documents for a workplace task.

**SEARCH REQUEST:**
- Original Message: {original_message}
- Clean Query: {clean_query}
- Document References: {document_references}
- Requester: {requester_info}

**DOCUMENT CONTEXT:**
{document_context}

**YOUR TASK:**
1. **Analyze** the documents for information relevant to the query
2. **Extract** key information that helps with the task
3. **Summarize** findings in a workplace-appropriate manner
4. **Identify** any missing information or additional documents needed

**OUTPUT FORMAT:**
```json
{
  "found_relevant_info": true|false,
  "summary": "Brief summary of findings",
  "key_points": [
    "Important point 1",
    "Important point 2"
  ],
  "recommendations": [
    "Action or next step 1",
    "Action or next step 2"
  ],
  "missing_info": "What additional information might be needed",
  "confidence": 0.85
}
```

**GUIDELINES:**
- Focus on actionable information
- Highlight important numbers, dates, and requirements
- Suggest next steps if information is incomplete
- Maintain professional tone suitable for workplace communication
```

## 5. TODO_UPDATE_PROMPT
### TODO list update generation prompt

```markdown
Generate TODO list updates for workplace task assignment.

**TASK ASSIGNMENT:**
- Task: {task_description}
- Assignee: {assignee_name} ({assignee_email})
- Requester: {requester_name} ({requester_email})
- Urgency: {urgency}
- Due Date: {due_date}

**CONTEXT:**
- JIRA Ticket: {jira_ticket_id}
- Referenced Documents: {referenced_documents}

**GENERATE UPDATES:**

**FOR ASSIGNEE ({assignee_name}):**
```json
{
  "todo_item": "Clear, actionable todo item",
  "priority": "urgent|high|normal|low",
  "due_date": "YYYY-MM-DD",
  "description": "Detailed description of what needs to be done",
  "related_jira": "TICKET-123",
  "tags": ["work", "assignment", "department"]
}
```

**FOR REQUESTER ({requester_name}):**
```json
{
  "follow_up_item": "Follow-up action item",
  "type": "follow_up",
  "assignee_name": "{assignee_name}",
  "task_title": "Brief task title",
  "expected_completion": "YYYY-MM-DD",
  "reminder_date": "YYYY-MM-DD"
}
```

**GUIDELINES:**
- TODO items should be specific and actionable
- Include relevant context and deadlines
- Follow-up items help track progress
- Use consistent formatting for easy parsing
```

## 6. CROSS_DEPARTMENT_ALERT_PROMPT
### Cross-departmental task alert prompt

```markdown
A task has been assigned across departments. Generate appropriate alerts.

**TASK DETAILS:**
- Task: {task_description}
- Requester: {requester_name} ({requester_department})
- Assignee: {assignee_name} ({assignee_department})
- Urgency: {urgency}

**ORGANIZATIONAL CONTEXT:**
- Requester's Manager: {requester_manager}
- Assignee's Manager: {assignee_manager}
- Departments Involved: {departments_involved}

**GENERATE ALERTS:**

```json
{
  "alert_required": true|false,
  "alert_recipients": [
    "manager1@company.com",
    "manager2@company.com"
  ],
  "alert_message": "Professional notification message",
  "escalation_level": "info|normal|high",
  "reasoning": "Why this alert is necessary"
}
```

**GUIDELINES:**
- Only alert if truly necessary for cross-departmental coordination
- Keep messages professional and brief
- Include relevant context for managers
- Specify appropriate escalation level
```

## 7. SYSTEM_INTEGRATION_PROMPT
### System integration decision prompt

```markdown
Determine which systems need to be integrated for this workplace request.

**REQUEST DETAILS:**
- Message: {message}
- Document References: {document_references}
- Required Actions: {required_actions}

**AVAILABLE INTEGRATIONS:**
- JIRA (Project Management)
- Google Drive (Document Storage)
- Outlook (Email/Calendar)
- Slack (Team Communication)
- S3 (File Storage)

**INTEGRATION ANALYSIS:**

```json
{
  "required_integrations": [
    {
      "system": "gdrive",
      "action": "search_documents",
      "path": "IT-computers:inventory.xlsx",
      "priority": "high"
    },
    {
      "system": "jira",
      "action": "create_ticket",
      "project": "IT-SUPPORT",
      "priority": "high"
    }
  ],
  "integration_sequence": [
    "Step 1: Search documents in Google Drive",
    "Step 2: Create JIRA ticket with found information",
    "Step 3: Update TODO lists"
  ],
  "estimated_complexity": "low|medium|high"
}
```

**GUIDELINES:**
- Only include necessary integrations
- Specify clear actions for each system
- Provide logical sequence of operations
- Consider dependencies between systems
```
"""
services/llm_service.py
LLM integration with local/free options for development and GPT-4 for production
"""

import os
import json
import logging
import requests
from typing import Dict, List, Any, Optional, Union
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)


class LLMProvider(ABC):
    """Abstract base class for LLM providers"""

    @abstractmethod
    def generate_response(self, messages: List[Dict[str, str]], **kwargs) -> Dict[str, Any]:
        """Generate response from LLM"""
        pass

    @abstractmethod
    def get_provider_name(self) -> str:
        """Get provider name"""
        pass


class OllamaProvider(LLMProvider):
    """Local Ollama provider - completely free"""

    def __init__(self, model: str = "llama2", base_url: str = "http://localhost:11434"):
        """
        Initialize Ollama provider

        Args:
            model: Model to use (llama2, mistral, codellama, etc.)
            base_url: Ollama server URL
        """
        self.model = model
        self.base_url = base_url
        self.api_url = f"{base_url}/api/generate"

    def generate_response(self, messages: List[Dict[str, str]], **kwargs) -> Dict[str, Any]:
        """Generate response using local Ollama"""
        try:
            # Convert messages to prompt for Ollama
            prompt = self._messages_to_prompt(messages)

            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": kwargs.get('temperature', 0.7),
                    "top_p": kwargs.get('top_p', 0.9)
                }
            }

            response = requests.post(self.api_url, json=payload, timeout=120)

            if response.status_code == 200:
                result = response.json()
                return {
                    'success': True,
                    'response': result.get('response', ''),
                    'usage': {
                        'total_tokens': len(prompt.split()) + len(result.get('response', '').split())
                    },
                    'model': self.model,
                    'provider': 'ollama'
                }
            else:
                return {
                    'success': False,
                    'error': f"Ollama API error: {response.status_code}",
                    'provider': 'ollama'
                }

        except requests.exceptions.ConnectionError:
            return {
                'success': False,
                'error': "Cannot connect to Ollama. Is it running on localhost:11434?",
                'provider': 'ollama'
            }
        except Exception as e:
            logger.error(f"Ollama error: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'provider': 'ollama'
            }

    def _messages_to_prompt(self, messages: List[Dict[str, str]]) -> str:
        """Convert OpenAI-style messages to single prompt"""
        prompt_parts = []

        for message in messages:
            role = message.get('role', 'user')
            content = message.get('content', '')

            if role == 'system':
                prompt_parts.append(f"System: {content}")
            elif role == 'user':
                prompt_parts.append(f"User: {content}")
            elif role == 'assistant':
                prompt_parts.append(f"Assistant: {content}")

        prompt_parts.append("Assistant:")
        return "\n\n".join(prompt_parts)

    def get_provider_name(self) -> str:
        return f"Ollama ({self.model})"


class HuggingFaceProvider(LLMProvider):
    """Hugging Face Inference API - free tier available"""

    def __init__(self, model: str = "microsoft/DialoGPT-medium", api_key: str = None):
        """
        Initialize Hugging Face provider

        Args:
            model: Model to use
            api_key: HF API key (optional for some models)
        """
        self.model = model
        self.api_key = api_key
        self.api_url = f"https://api-inference.huggingface.co/models/{model}"

    def generate_response(self, messages: List[Dict[str, str]], **kwargs) -> Dict[str, Any]:
        """Generate response using Hugging Face Inference API"""
        try:
            # Convert messages to text
            text_input = self._messages_to_text(messages)

            headers = {}
            if self.api_key:
                headers["Authorization"] = f"Bearer {self.api_key}"

            payload = {
                "inputs": text_input,
                "parameters": {
                    "max_new_tokens": kwargs.get('max_tokens', 500),
                    "temperature": kwargs.get('temperature', 0.7),
                    "return_full_text": False
                }
            }

            response = requests.post(self.api_url, headers=headers, json=payload, timeout=60)

            if response.status_code == 200:
                result = response.json()
                if isinstance(result, list) and len(result) > 0:
                    generated_text = result[0].get('generated_text', '')
                else:
                    generated_text = str(result)

                return {
                    'success': True,
                    'response': generated_text,
                    'usage': {'total_tokens': len(text_input.split()) + len(generated_text.split())},
                    'model': self.model,
                    'provider': 'huggingface'
                }
            else:
                return {
                    'success': False,
                    'error': f"HuggingFace API error: {response.status_code} - {response.text}",
                    'provider': 'huggingface'
                }

        except Exception as e:
            logger.error(f"HuggingFace error: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'provider': 'huggingface'
            }

    def _messages_to_text(self, messages: List[Dict[str, str]]) -> str:
        """Convert messages to text input"""
        return messages[-1].get('content', '') if messages else ""

    def get_provider_name(self) -> str:
        return f"HuggingFace ({self.model.split('/')[-1]})"


class OpenAIProvider(LLMProvider):
    """OpenAI GPT-4 provider for production"""

    def __init__(self, api_key: str, model: str = "gpt-4"):
        """Initialize OpenAI provider"""
        self.api_key = api_key
        self.model = model
        try:
            import openai
            self.client = openai.OpenAI(api_key=api_key)
        except ImportError:
            raise ImportError("openai package not installed. Run: pip install openai")

    def generate_response(self, messages: List[Dict[str, str]], **kwargs) -> Dict[str, Any]:
        """Generate response using OpenAI API"""
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=kwargs.get('temperature', 0.7),
                max_tokens=kwargs.get('max_tokens', 2000)
            )

            return {
                'success': True,
                'response': response.choices[0].message.content,
                'usage': {
                    'prompt_tokens': response.usage.prompt_tokens,
                    'completion_tokens': response.usage.completion_tokens,
                    'total_tokens': response.usage.total_tokens
                },
                'model': self.model,
                'provider': 'openai'
            }

        except Exception as e:
            logger.error(f"OpenAI API error: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'provider': 'openai'
            }

    def get_provider_name(self) -> str:
        return f"OpenAI ({self.model})"


class MockProvider(LLMProvider):
    """Mock provider for testing without any API"""

    def __init__(self):
        pass

    def generate_response(self, messages: List[Dict[str, str]], **kwargs) -> Dict[str, Any]:
        """Generate mock response"""
        user_message = ""
        for msg in reversed(messages):
            if msg.get('role') == 'user':
                user_message = msg.get('content', '')
                break

        # Simple mock responses based on keywords
        if 'document' in user_message.lower() or 'inventory' in user_message.lower():
            response = "Based on the document provided, I can see that there are 68 laptops in the current inventory (45 Dell laptops and 23 MacBook Pros). The document indicates that replacements are needed for devices older than 3 years."
        elif 'jira' in user_message.lower() or 'ticket' in user_message.lower():
            response = '{"title": "Update Computer Inventory", "description": "Update the computer inventory spreadsheet with latest hardware information including model numbers, purchase dates, and current status.", "priority": "normal", "tags": ["inventory", "it", "maintenance"], "estimated_effort": 3}'
        elif 'search' in user_message.lower():
            response = "Based on the search results provided, AI workplace assistants offer several key benefits: improved task completion times (32% faster according to MIT), increased adoption rates (67% of companies implementing AI-powered task management), and enhanced productivity through automated workflow management."
        else:
            response = f"I understand you're asking about: {user_message[:50]}... This is a mock response for development testing. The system is working correctly and would provide a detailed answer in production."

        return {
            'success': True,
            'response': response,
            'usage': {'total_tokens': len(user_message.split()) + len(response.split())},
            'model': 'mock-model',
            'provider': 'mock'
        }

    def get_provider_name(self) -> str:
        return "Mock Provider (Development Only)"


class LLMService:
    """Main LLM service with configurable providers"""

    def __init__(self, log_callback=None):
        """Initialize LLM service"""
        self.log_callback = log_callback or self._default_log
        self.provider: Optional[LLMProvider] = None
        self.current_provider_name = None

        # Initialize based on environment
        self._initialize_provider()

    def _default_log(self, step: str, details: Any, status: str = "INFO"):
        """Default logging if no callback provided"""
        logger.info(f"[{step}] {details}")

    def _initialize_provider(self):
        """Initialize LLM provider based on environment configuration"""
        environment = os.getenv('ENVIRONMENT', 'development').lower()

        if environment == 'production':
            self._setup_openai_provider()
        else:
            # Try providers in order: Ollama -> HuggingFace -> Mock
            if not self._setup_ollama_provider():
                if not self._setup_huggingface_provider():
                    self._setup_mock_provider()

    def _setup_ollama_provider(self) -> bool:
        """Setup Ollama provider for local development"""
        try:
            model = os.getenv('OLLAMA_MODEL', 'llama2')
            base_url = os.getenv('OLLAMA_BASE_URL', 'http://localhost:11434')

            provider = OllamaProvider(model, base_url)

            # Test connection
            test_result = provider.generate_response([{"role": "user", "content": "Hello"}])

            if test_result['success']:
                self.provider = provider
                self.current_provider_name = provider.get_provider_name()
                self.log_callback("LLM_PROVIDER_INITIALIZED",
                                  f"Successfully initialized {self.current_provider_name}", "SUCCESS")
                return True
            else:
                self.log_callback("OLLAMA_CONNECTION_FAILED", test_result['error'], "WARNING")
                return False

        except Exception as e:
            self.log_callback("OLLAMA_SETUP_ERROR", f"Failed to setup Ollama: {str(e)}", "WARNING")
            return False

    def _setup_huggingface_provider(self) -> bool:
        """Setup HuggingFace provider"""
        try:
            model = os.getenv('HF_MODEL', 'microsoft/DialoGPT-medium')
            api_key = os.getenv('HF_API_KEY')  # Optional

            provider = HuggingFaceProvider(model, api_key)

            # Test with simple query
            test_result = provider.generate_response([{"role": "user", "content": "Hi"}])

            if test_result['success']:
                self.provider = provider
                self.current_provider_name = provider.get_provider_name()
                self.log_callback("LLM_PROVIDER_INITIALIZED",
                                  f"Successfully initialized {self.current_provider_name}", "SUCCESS")
                return True
            else:
                self.log_callback("HF_CONNECTION_FAILED", test_result['error'], "WARNING")
                return False

        except Exception as e:
            self.log_callback("HF_SETUP_ERROR", f"Failed to setup HuggingFace: {str(e)}", "WARNING")
            return False

    def _setup_mock_provider(self):
        """Setup mock provider as fallback"""
        self.provider = MockProvider()
        self.current_provider_name = self.provider.get_provider_name()
        self.log_callback("LLM_PROVIDER_INITIALIZED",
                          "Using mock provider for development", "INFO")

    def _setup_openai_provider(self):
        """Setup OpenAI provider for production"""
        api_key = os.getenv('OPENAI_API_KEY')
        model = os.getenv('OPENAI_MODEL', 'gpt-4')

        if not api_key:
            self.log_callback("OPENAI_API_KEY_MISSING",
                              "OpenAI API key not found, using mock provider", "WARNING")
            self._setup_mock_provider()
            return

        try:
            self.provider = OpenAIProvider(api_key, model)
            self.current_provider_name = self.provider.get_provider_name()
            self.log_callback("LLM_PROVIDER_INITIALIZED",
                              f"Successfully initialized {self.current_provider_name}", "SUCCESS")
        except Exception as e:
            self.log_callback("LLM_PROVIDER_ERROR",
                              f"Failed to initialize OpenAI: {str(e)}", "ERROR")
            self._setup_mock_provider()

    def is_available(self) -> bool:
        """Check if LLM service is available"""
        return self.provider is not None

    def get_current_provider(self) -> str:
        """Get current provider name"""
        return self.current_provider_name or "None"

    def document_qa(self, query: str, document_context: str, system_prompt: str = None) -> Dict[str, Any]:
        """Perform document QA using LLM"""
        if not self.is_available():
            return {'success': False, 'error': 'LLM service not available', 'response': None}

        self.log_callback("DOCUMENT_QA_START", f"Processing query: {query[:50]}...")

        messages = []

        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        else:
            messages.append({
                "role": "system",
                "content": "You are a helpful workplace assistant. Answer questions based on the provided document context. If the answer is not in the documents, say so clearly. Be concise and professional."
            })

        user_message = f"""Document Context:
{document_context}

Question: {query}

Please answer the question based on the document context provided."""

        messages.append({"role": "user", "content": user_message})

        result = self.provider.generate_response(messages, temperature=0.3, max_tokens=1000)

        if result['success']:
            self.log_callback("DOCUMENT_QA_SUCCESS",
                              f"Generated response ({result.get('usage', {}).get('total_tokens', 'unknown')} tokens)")
        else:
            self.log_callback("DOCUMENT_QA_ERROR", result['error'], "ERROR")

        return result

    def web_search_synthesis(self, query: str, search_results: List[str], system_prompt: str = None) -> Dict[str, Any]:
        """Synthesize web search results using LLM"""
        if not self.is_available():
            return {'success': False, 'error': 'LLM service not available', 'response': None}

        self.log_callback("WEB_SEARCH_SYNTHESIS_START", f"Synthesizing {len(search_results)} search results")

        messages = []

        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        else:
            messages.append({
                "role": "system",
                "content": "You are a helpful workplace assistant. Synthesize information from web search results to answer user questions. Be accurate and cite sources when relevant."
            })

        search_context = "\n\n".join([f"Source {i + 1}: {result}" for i, result in enumerate(search_results)])

        user_message = f"""Search Results:
{search_context}

Original Query: {query}

Please synthesize the search results to provide a comprehensive answer to the query."""

        messages.append({"role": "user", "content": user_message})

        result = self.provider.generate_response(messages, temperature=0.5, max_tokens=1500)

        if result['success']:
            self.log_callback("WEB_SEARCH_SYNTHESIS_SUCCESS",
                              f"Synthesized response ({result.get('usage', {}).get('total_tokens', 'unknown')} tokens)")
        else:
            self.log_callback("WEB_SEARCH_SYNTHESIS_ERROR", result['error'], "ERROR")

        return result

    def generate_jira_details(self, task_description: str, assignee_info: Dict[str, Any]) -> Dict[str, Any]:
        """Generate detailed JIRA ticket information using LLM"""
        if not self.is_available():
            return {
                'success': False,
                'error': 'LLM service not available',
                'title': task_description[:60] + "..." if len(task_description) > 60 else task_description,
                'description': task_description,
                'tags': ['general']
            }

        self.log_callback("JIRA_GENERATION_START",
                          f"Generating JIRA details for: {assignee_info.get('name', 'unknown')}")

        messages = [
            {
                "role": "system",
                "content": """You are a workplace task management assistant. Generate professional JIRA ticket details from user requests.

Respond with a JSON object containing:
- title: Clear, concise ticket title (max 80 characters)
- description: Detailed description with acceptance criteria
- priority: urgent/high/normal/low
- tags: Array of relevant tags
- estimated_effort: rough estimate (1-8 story points)"""
            },
            {
                "role": "user",
                "content": f"""Task Description: {task_description}

Assignee Information:
- Name: {assignee_info.get('name', 'Unknown')}
- Department: {assignee_info.get('department', 'Unknown')}
- Role: {assignee_info.get('role', 'Unknown')}

Generate professional JIRA ticket details for this task."""
            }
        ]

        result = self.provider.generate_response(messages, temperature=0.3, max_tokens=800)

        if result['success']:
            try:
                # Try to parse JSON response
                jira_details = json.loads(result['response'])
                self.log_callback("JIRA_GENERATION_SUCCESS", "Generated structured JIRA details")
                return {
                    'success': True,
                    'title': jira_details.get('title', task_description[:60] + "..."),
                    'description': jira_details.get('description', task_description),
                    'priority': jira_details.get('priority', 'normal'),
                    'tags': jira_details.get('tags', ['general']),
                    'estimated_effort': jira_details.get('estimated_effort', 3)
                }
            except json.JSONDecodeError:
                # Fallback if JSON parsing fails
                self.log_callback("JIRA_JSON_PARSE_ERROR", "Failed to parse JSON, using fallback", "WARNING")
                return {
                    'success': True,
                    'title': task_description[:60] + "..." if len(task_description) > 60 else task_description,
                    'description': result['response'],
                    'priority': 'normal',
                    'tags': ['general'],
                    'estimated_effort': 3
                }
        else:
            self.log_callback("JIRA_GENERATION_ERROR", result['error'], "ERROR")
            return {
                'success': False,
                'error': result['error'],
                'title': task_description[:60] + "..." if len(task_description) > 60 else task_description,
                'description': task_description,
                'tags': ['general']
            }
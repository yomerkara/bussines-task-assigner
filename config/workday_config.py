"""
config/workday_config.py
Configuration settings for Workday LLM Assistant
"""

from typing import Dict, List, Any
import os
from pathlib import Path

# Base configuration
BASE_DIR = Path(__file__).parent.parent
PROMPTS_DIR = BASE_DIR / "prompts"
MODELS_DIR = BASE_DIR / "models"
LOGS_DIR = BASE_DIR / "logs"

# LLM Configuration
LLM_CONFIG = {
    "provider": "ollama",  # ollama, openai, huggingface
    "model": "gemma:latest",  # Default model
    "temperature": 0.3,  # Lower for more deterministic responses
    "max_tokens": 2000,
    "timeout": 120
}

# Ollama specific settings
OLLAMA_CONFIG = {
    "base_url": "http://localhost:11434",
    "available_models": [
        "gemma:latest",
        "llama2:latest",
        "mistral:latest",
        "codellama:latest"
    ]
}

# Message processing settings
MESSAGE_CONFIG = {
    "max_message_length": 5000,
    "max_mentions": 10,
    "max_document_references": 20,
    "mention_patterns": {
        "email": r'@([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})',
        "username": r'@([a-zA-Z0-9._-]+)(?!@)'
    },
    "document_patterns": {
        "system_reference": r'#([a-zA-Z0-9]+):([^\s]+)'
    }
}

# JIRA Integration settings
JIRA_CONFIG = {
    "default_project": "GENERAL",
    "priority_mapping": {
        "urgent": "Highest",
        "high": "High",
        "normal": "Medium",
        "low": "Low"
    },
    "story_points_range": {
        "min": 1,
        "max": 8,
        "default": 3
    }
}

# TODO and Follow-up settings
TODO_CONFIG = {
    "default_due_days": {
        "urgent": 1,
        "high": 3,
        "normal": 7,
        "low": 14
    },
    "reminder_days_before": 1,
    "tags": {
        "workday_assigned": "workday-assigned",
        "auto_generated": "auto-generated",
        "cross_department": "cross-dept"
    }
}

# Supported integrations
INTEGRATION_CONFIG = {
    "supported_systems": [
        "jira",
        "gdrive",
        "outlook",
        "calendar",
        "s3",
        "slack"
    ],
    "system_mappings": {
        "gdrive": "Google Drive",
        "jira": "JIRA",
        "outlook": "Microsoft Outlook",
        "calendar": "Calendar",
        "s3": "AWS S3",
        "slack": "Slack"
    },
    "default_search_paths": {
        "gdrive": ["Shared", "IT", "Projects"],
        "s3": ["documents", "shared"],
        "jira": ["current-sprint", "backlog"]
    }
}

# UI Configuration
UI_CONFIG = {
    "page_title": "Workday LLM Assistant",
    "page_icon": "🤖",
    "layout": "wide",
    "sidebar_width": 300,
    "theme": {
        "primary_color": "#1f77b4",
        "background_color": "#ffffff",
        "secondary_color": "#ff7f0e"
    }
}

# Logging Configuration
LOGGING_CONFIG = {
    "level": "INFO",
    "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    "file_path": LOGS_DIR / "workday_assistant.log",
    "max_file_size": 10 * 1024 * 1024,  # 10MB
    "backup_count": 5,
    "console_output": True
}

# Company-specific settings (can be overridden)
COMPANY_CONFIG = {
    "name": "Audexia",
    "default_timezone": "UTC",
    "working_hours": {
        "start": "09:00",
        "end": "18:00",
        "timezone": "UTC"
    },
    "departments": [
        "Executive",
        "IT",
        "Engineering",
        "Product",
        "Design",
        "Marketing",
        "Sales",
        "HR",
        "Finance"
    ]
}

# Development/Testing settings
DEV_CONFIG = {
    "mock_mode": False,  # Use mock responses when LLM unavailable
    "debug_logging": True,
    "test_data_enabled": True,
    "auto_reload_prompts": True
}

# Feature flags
FEATURE_FLAGS = {
    "llm_analysis": True,
    "document_search": True,
    "jira_integration": True,
    "todo_management": True,
    "cross_department_alerts": True,
    "multilingual_support": True
}

# Performance settings
PERFORMANCE_CONFIG = {
    "max_concurrent_llm_requests": 3,
    "cache_ttl_seconds": 3600,  # 1 hour
    "request_timeout_seconds": 30,
    "retry_attempts": 3,
    "backoff_factor": 2
}

# Security settings
SECURITY_CONFIG = {
    "max_file_size_mb": 50,
    "allowed_file_types": [
        ".txt", ".md", ".pdf", ".docx",
        ".xlsx", ".csv", ".json", ".xml"
    ],
    "sanitize_inputs": True,
    "log_sensitive_data": False
}


def get_config() -> Dict[str, Any]:
    """Get complete configuration dictionary

    Returns:
        Complete configuration dictionary
    """
    return {
        "base": {
            "base_dir": str(BASE_DIR),
            "prompts_dir": str(PROMPTS_DIR),
            "models_dir": str(MODELS_DIR),
            "logs_dir": str(LOGS_DIR)
        },
        "llm": LLM_CONFIG,
        "ollama": OLLAMA_CONFIG,
        "message": MESSAGE_CONFIG,
        "jira": JIRA_CONFIG,
        "todo": TODO_CONFIG,
        "integration": INTEGRATION_CONFIG,
        "ui": UI_CONFIG,
        "logging": LOGGING_CONFIG,
        "company": COMPANY_CONFIG,
        "dev": DEV_CONFIG,
        "features": FEATURE_FLAGS,
        "performance": PERFORMANCE_CONFIG,
        "security": SECURITY_CONFIG
    }


def get_llm_config() -> Dict[str, Any]:
    """Get LLM-specific configuration

    Returns:
        LLM configuration dictionary
    """
    config = LLM_CONFIG.copy()

    # Override with environment variables if available
    config["model"] = os.getenv("WORKDAY_LLM_MODEL", config["model"])
    config["temperature"] = float(os.getenv("WORKDAY_LLM_TEMPERATURE", config["temperature"]))

    return config


def get_company_config() -> Dict[str, Any]:
    """Get company-specific configuration

    Returns:
        Company configuration dictionary
    """
    config = COMPANY_CONFIG.copy()

    # Override with environment variables
    config["name"] = os.getenv("COMPANY_NAME", config["name"])
    config["default_timezone"] = os.getenv("COMPANY_TIMEZONE", config["default_timezone"])

    return config


def update_config(section: str, updates: Dict[str, Any]) -> bool:
    """Update configuration section

    Args:
        section: Configuration section name
        updates: Dictionary of updates to apply

    Returns:
        True if successful, False otherwise
    """
    try:
        globals()[f"{section.upper()}_CONFIG"].update(updates)
        return True
    except KeyError:
        return False


def is_feature_enabled(feature_name: str) -> bool:
    """Check if a feature is enabled

    Args:
        feature_name: Name of the feature to check

    Returns:
        True if feature is enabled, False otherwise
    """
    return FEATURE_FLAGS.get(feature_name, False)


def get_integration_config(system: str) -> Dict[str, Any]:
    """Get integration configuration for specific system

    Args:
        system: System name (jira, gdrive, etc.)

    Returns:
        Integration configuration for the system
    """
    if system not in INTEGRATION_CONFIG["supported_systems"]:
        return {}

    return {
        "system": system,
        "display_name": INTEGRATION_CONFIG["system_mappings"].get(system, system.title()),
        "default_paths": INTEGRATION_CONFIG["default_search_paths"].get(system, [])
    }
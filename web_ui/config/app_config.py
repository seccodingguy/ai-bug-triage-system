"""
Web UI Configuration Management
Handles all application configuration with validation and persistence
"""

import os
import json
import logging
from typing import Dict, Any, Optional
from pathlib import Path
from dataclasses import dataclass, asdict
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class OllamaConfig:
    """Ollama server configuration"""
    host: str = "localhost"
    port: int = 11434
    model: str = "llama2"
    timeout: int = 30
    api_key: Optional[str] = None
    enabled: bool = True


@dataclass
class JiraConfig:
    """Jira integration configuration"""
    server_url: str = ""
    username: str = ""
    api_token: str = ""
    project_key: str = ""
    issue_type: str = "Bug"
    enabled: bool = False
    auto_create_tickets: bool = False
    priority_mapping: Optional[Dict[str, str]] = None
    
    def __post_init__(self):
        if self.priority_mapping is None:
            self.priority_mapping = {
                "critical": "Highest",
                "high": "High", 
                "medium": "Medium",
                "low": "Low"
            }


@dataclass
class MCPConfig:
    """MCP server configuration"""
    server_executable: str = "mcp_server.py"
    timeout: int = 30
    max_retries: int = 3
    enabled: bool = True
    fallback_to_direct: bool = True


@dataclass
class RedisConfig:
    """Redis configuration"""
    host: str = "localhost"
    port: int = 6379
    db: int = 0
    password: Optional[str] = None
    enabled: bool = True


@dataclass
class LogMonitorConfig:
    """Log monitoring configuration"""
    enabled: bool = True
    log_directories: list = None
    log_patterns: list = None
    error_patterns: list = None
    monitoring_interval: int = 5  # seconds
    deduplication_window: int = 300  # seconds
    max_error_context_lines: int = 10
    database_file: str = "draft_issues.db"
    enable_root_cause_analysis: bool = True
    enable_known_issue_detection: bool = True
    auto_priority_assignment: bool = True
    alert_threshold: str = "ERROR"  # ERROR, WARN, INFO
    
    def __post_init__(self):
        if self.log_directories is None:
            self.log_directories = ["logs/", "./", "web_ui/logs/"]
        if self.log_patterns is None:
            self.log_patterns = ["*.log", "*.txt", "error.log*", "application.log*"]
        if self.error_patterns is None:
            self.error_patterns = [
                r"ERROR.*",
                r"CRITICAL.*", 
                r"Exception.*",
                r"Traceback.*",
                r"FATAL.*",
                r"SEVERE.*"
            ]


@dataclass
class WebUISettings:
    """Web UI specific settings"""
    theme: str = "light"
    page_size: int = 20
    auto_refresh: bool = False
    refresh_interval: int = 30
    show_debug_info: bool = False
    chat_history_limit: int = 100


class WebUIConfig:
    """Main configuration class for the web UI"""
    
    def __init__(self, config_file: str = "web_ui_config.json"):
        self.config_file = Path(config_file)
        self.config_dir = Path("web_ui/config")
        self.config_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize configuration sections
        self.ollama = OllamaConfig()
        self.jira = JiraConfig()
        self.mcp = MCPConfig()
        self.redis = RedisConfig()
        self.log_monitor = LogMonitorConfig()
        self.ui_settings = WebUISettings()
        
        # Load existing configuration
        self.load_config()
    
    def load_config(self) -> bool:
        """Load configuration from file"""
        config_path = self.config_dir / self.config_file
        
        try:
            if config_path.exists():
                with open(config_path, 'r') as f:
                    data = json.load(f)
                
                # Update configurations from loaded data
                if 'ollama' in data:
                    self.ollama = OllamaConfig(**data['ollama'])
                if 'jira' in data:
                    self.jira = JiraConfig(**data['jira'])
                if 'mcp' in data:
                    self.mcp = MCPConfig(**data['mcp'])
                if 'redis' in data:
                    self.redis = RedisConfig(**data['redis'])
                if 'log_monitor' in data:
                    self.log_monitor = LogMonitorConfig(**data['log_monitor'])
                if 'ui_settings' in data:
                    self.ui_settings = WebUISettings(**data['ui_settings'])
                
                logger.debug(f"Configuration loaded from {config_path}")
                return True
            else:
                logger.info("No existing configuration found, using defaults")
                self.save_config()  # Save default configuration
                return True
                
        except Exception as e:
            logger.error(f"Failed to load configuration: {e}")
            return False
    
    def save_config(self) -> bool:
        """Save current configuration to file"""
        config_path = self.config_dir / self.config_file
        
        try:
            data = {
                'ollama': asdict(self.ollama),
                'jira': asdict(self.jira),
                'mcp': asdict(self.mcp),
                'redis': asdict(self.redis),
                'log_monitor': asdict(self.log_monitor),
                'ui_settings': asdict(self.ui_settings),
                'last_updated': datetime.now().isoformat()
            }
            
            with open(config_path, 'w') as f:
                json.dump(data, f, indent=2)
            
            logger.info(f"Configuration saved to {config_path}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to save configuration: {e}")
            return False
    
    def validate_ollama_config(self) -> tuple[bool, Optional[str]]:
        """Validate Ollama configuration"""
        if not self.ollama.enabled:
            return True, None
        
        if not self.ollama.host:
            return False, "Ollama host is required"
        
        if not (1 <= self.ollama.port <= 65535):
            return False, "Ollama port must be between 1 and 65535"
        
        if not self.ollama.model:
            return False, "Ollama model is required"
        
        return True, None
    
    def validate_jira_config(self) -> tuple[bool, Optional[str]]:
        """Validate Jira configuration"""
        if not self.jira.enabled:
            return True, None
        
        if not self.jira.server_url:
            return False, "Jira server URL is required"
        
        if not self.jira.username:
            return False, "Jira username is required"
        
        if not self.jira.api_token:
            return False, "Jira API token is required"
        
        if not self.jira.project_key:
            return False, "Jira project key is required"
        
        return True, None
    
    def validate_redis_config(self) -> tuple[bool, Optional[str]]:
        """Validate Redis configuration"""
        if not self.redis.enabled:
            return True, None
        
        if not self.redis.host:
            return False, "Redis host is required"
        
        if not (1 <= self.redis.port <= 65535):
            return False, "Redis port must be between 1 and 65535"
        
        return True, None
    
    def validate_all(self) -> Dict[str, tuple[bool, Optional[str]]]:
        """Validate all configuration sections"""
        return {
            'ollama': self.validate_ollama_config(),
            'jira': self.validate_jira_config(),
            'redis': self.validate_redis_config()
        }
    
    def get_ollama_url(self) -> str:
        """Get Ollama server URL"""
        return f"http://{self.ollama.host}:{self.ollama.port}"
    
    def get_jira_auth(self) -> tuple[str, str]:
        """Get Jira authentication tuple"""
        return (self.jira.username, self.jira.api_token)
    
    def get_redis_url(self) -> str:
        """Get Redis connection URL"""
        if self.redis.password:
            return f"redis://:{self.redis.password}@{self.redis.host}:{self.redis.port}/{self.redis.db}"
        else:
            return f"redis://{self.redis.host}:{self.redis.port}/{self.redis.db}"
    
    def reset_to_defaults(self):
        """Reset all configuration to defaults"""
        self.ollama = OllamaConfig()
        self.jira = JiraConfig()
        self.mcp = MCPConfig()
        self.redis = RedisConfig()
        self.ui_settings = WebUISettings()
    
    def export_config(self) -> Dict[str, Any]:
        """Export configuration as dictionary (for sharing/backup)"""
        return {
            'ollama': asdict(self.ollama),
            'jira': {**asdict(self.jira), 'api_token': '***'},  # Hide sensitive data
            'mcp': asdict(self.mcp),
            'redis': {**asdict(self.redis), 'password': '***' if self.redis.password else None},
            'ui_settings': asdict(self.ui_settings),
            'exported_at': datetime.now().isoformat()
        }
    
    def import_config(self, config_data: Dict[str, Any]) -> bool:
        """Import configuration from dictionary"""
        try:
            if 'ollama' in config_data:
                self.ollama = OllamaConfig(**config_data['ollama'])
            if 'jira' in config_data:
                self.jira = JiraConfig(**config_data['jira'])
            if 'mcp' in config_data:
                self.mcp = MCPConfig(**config_data['mcp'])
            if 'redis' in config_data:
                self.redis = RedisConfig(**config_data['redis'])
            if 'ui_settings' in config_data:
                self.ui_settings = WebUISettings(**config_data['ui_settings'])
            
            return self.save_config()
        except Exception as e:
            logger.error(f"Failed to import configuration: {e}")
            return False
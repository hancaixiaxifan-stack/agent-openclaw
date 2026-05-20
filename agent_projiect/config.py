"""Configuration management for the agent."""
import os
from dataclasses import dataclass, field
from pathlib import Path
import yaml


@dataclass
class LLMConfig:
    provider: str = "minimax"
    api_key: str = ""
    model: str = "MiniMax-M2.5-highspeed"
    base_url: str = "https://api.minimaxi.com/v1"
    temperature: float = 0.7
    max_tokens: int = 4096


@dataclass
class AgentSettings:
    max_iterations: int = 20
    tool_timeout: int = 60
    session_dir: str = ".agent_sessions"


@dataclass
class Config:
    project_class: str = ""
    llm: LLMConfig = field(default_factory=LLMConfig)
    agent: AgentSettings = field(default_factory=AgentSettings)
    tools: dict = field(default_factory=dict)


def load_config(config_path: str | None = None) -> Config:
    """Load configuration from file and environment variables."""
    config = Config()

    # Try to load from config file
    if config_path is None:
        config_path = os.environ.get("AGENT_CONFIG_PATH", "config.yaml")

    config_file = Path(config_path)
    if config_file.exists():
        with open(config_file, "r") as f:
            data = yaml.safe_load(f) or {}
            _merge_dict_to_config(config, data)

    # Override with environment variables
    if api_key := os.environ.get("MINIMAXI_API_KEY", ""):
        config.llm.api_key = api_key

    if base_url := os.environ.get("LLM_BASE_URL", ""):
        config.llm.base_url = base_url

    if model := os.environ.get("LLM_MODEL", ""):
        config.llm.model = model

    # Default project_class to current working directory if not set
    if not config.project_class:
        config.project_class = os.getcwd()

    return config


def _merge_dict_to_config(config: Config, data: dict) -> None:
    """Merge dictionary data into config dataclass."""
    if "project_class" in data:
        config.project_class = data["project_class"]

    if "llm" in data:
        llm_data = data["llm"]
        if "provider" in llm_data:
            config.llm.provider = llm_data["provider"]
        if "api_key" in llm_data:
            config.llm.api_key = llm_data["api_key"]
        if "model" in llm_data:
            config.llm.model = llm_data["model"]
        if "base_url" in llm_data:
            config.llm.base_url = llm_data["base_url"]
        if "temperature" in llm_data:
            config.llm.temperature = llm_data["temperature"]
        if "max_tokens" in llm_data:
            config.llm.max_tokens = llm_data["max_tokens"]

    if "agent" in data:
        agent_data = data["agent"]
        if "max_iterations" in agent_data:
            config.agent.max_iterations = agent_data["max_iterations"]
        if "tool_timeout" in agent_data:
            config.agent.tool_timeout = agent_data["tool_timeout"]
        if "session_dir" in agent_data:
            config.agent.session_dir = agent_data["session_dir"]

    if "tools" in data:
        config.tools = data["tools"]

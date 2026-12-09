# C:\Users\Dell\OneDrive\Documents\AI\agents\base_agent.py

from abc import ABC, abstractmethod
import logging

class BaseAgent(ABC):
    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description
        self.logger = logging.getLogger(name)

    @abstractmethod
    def analyze(self, context: dict) -> dict:
        """All agents must implement this."""
        pass

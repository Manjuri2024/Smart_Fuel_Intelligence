
"""LLM providers. Add another provider by subclassing LLMProvider."""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional

import requests

from backend import config


class AIProviderError(Exception):
    """Raised when the AI provider cannot produce an answer."""


class LLMProvider(ABC):
    name = "base"

    @abstractmethod
    def generate(self, system_prompt: str, messages: List[Dict[str, str]]) -> str:
        """Generate a response using the configured LLM provider."""


class GeminiProvider(LLMProvider):
    name = "gemini"

    def __init__(self, api_key: str, model: str):
        self.api_key = api_key
        self.model = model

    def generate(self, system_prompt: str, messages: List[Dict[str, str]]) -> str:

        url = (
            f"https://generativelanguage.googleapis.com/"
            f"v1beta/models/{self.model}:generateContent"
        )

        body = {
            "system_instruction": {
                "parts": [{"text": system_prompt}]
            },
            "contents": [
                {
                    "role": "model" if m["role"] == "assistant" else "user",
                    "parts": [{"text": m["content"]}]
                }
                for m in messages
            ],
            "generationConfig": {
                "temperature": 0.3,
                "maxOutputTokens": 800
            },
        }

        try:
            response = requests.post(
                url,
                json=body,
                timeout=30,
                headers={
                    "x-goog-api-key": self.api_key,
                    "Content-Type": "application/json",
                },
            )

        except requests.RequestException as exc:
            raise AIProviderError(
                "Could not reach the Gemini API. "
                "Check your internet connection."
            ) from exc

        # Display Google's actual error message for debugging.
        if response.status_code != 200:
            try:
                error_data = response.json()
                error_details = error_data.get("error", {}).get(
                    "message", response.text
                )
            except ValueError:
                error_details = response.text

            raise AIProviderError(
                f"Gemini API error (HTTP {response.status_code}): "
                f"{error_details[:1000]}"
            )

        try:
            data = response.json()
            return (
                data["candidates"][0]["content"]["parts"][0]["text"]
                .strip()
            )

        except (KeyError, IndexError, ValueError, TypeError) as exc:
            raise AIProviderError(
                "Gemini returned an empty or blocked response. "
                "Try rephrasing the question."
            ) from exc


def get_provider() -> Optional[LLMProvider]:
    """Return the configured provider, or None when no API key is set."""

    api_key = config.GEMINI_API_KEY
    model = config.GEMINI_MODEL

    if api_key and api_key != "YOUR_NEW_GEMINI_API_KEY":
        return GeminiProvider(api_key, model)

    return None

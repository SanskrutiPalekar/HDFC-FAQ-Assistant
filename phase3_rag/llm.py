"""Groq API client wrapper with safe key handling and graceful degradation."""
import os
from . import config

class GroqClient:
    def __init__(self, api_key: str | None = None, model: str = config.GROQ_MODEL):
        self.api_key = api_key or os.getenv("GROQ_API_KEY")
        self.model = model
        self._client = None

    def is_available(self) -> bool:
        return bool(self.api_key)

    def _get_client(self):
        if self._client is None:
            if not self.api_key:
                raise ValueError("GROQ_API_KEY is not set.")
            from groq import Groq
            self._client = Groq(api_key=self.api_key)
        return self._client

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        client = self._get_client()
        chat_completion = client.chat.completions.create(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            model=self.model,
            temperature=config.GROQ_TEMPERATURE,
            max_tokens=config.GROQ_MAX_TOKENS,
        )
        return chat_completion.choices[0].message.content.strip()

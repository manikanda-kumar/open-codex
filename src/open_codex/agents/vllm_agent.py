import json
import logging
from typing import Dict, Optional
from urllib import error, request

from open_codex.interfaces.llm_agent import LLMAgent

logger = logging.getLogger(__name__)


class VLLMAgent(LLMAgent):
    """Agent that communicates with a vLLM server via the OpenAI-compatible API."""

    def __init__(
        self,
        system_prompt: str,
        model_name: str,
        host: str,
        api_key: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: int = 500,
        timeout: float = 30.0,
    ) -> None:
        self.system_prompt = system_prompt
        self.model_name = model_name
        self.host = host.strip().rstrip("/") if host else ""
        self.api_key = api_key
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout = timeout

    def one_shot_mode(self, user_input: str) -> str:
        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": user_input},
        ]

        payload = {
            "model": self.model_name,
            "messages": messages,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "stream": False,
        }

        response_json = self._post_json("/v1/chat/completions", payload)
        choices = response_json.get("choices")
        if not choices:
            logger.error("vLLM response missing choices: %s", response_json)
            raise ConnectionError("vLLM server did not return any choices")

        message = choices[0].get("message") if choices else None
        if not message or "content" not in message:
            logger.error("Unexpected vLLM response format: %s", response_json)
            raise ConnectionError("vLLM server returned an unexpected response format")

        return str(message["content"]).strip()

    def _post_json(self, path: str, payload: Dict[str, object]) -> Dict[str, object]:
        url = self._build_url(path)
        data = json.dumps(payload).encode("utf-8")

        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json"
        }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        req = request.Request(url, data=data, headers=headers, method="POST")

        try:
            with request.urlopen(req, timeout=self.timeout) as response:
                body = response.read().decode("utf-8")
        except error.HTTPError as exc:
            error_body = exc.read().decode("utf-8", errors="ignore")
            logger.error("vLLM HTTP error %s: %s", exc.code, error_body)
            raise ConnectionError(
                f"vLLM server responded with status {exc.code}: {error_body or exc.reason}"
            ) from exc
        except error.URLError as exc:
            logger.error("Unable to reach vLLM server at %s: %s", url, exc.reason)
            raise ConnectionError(
                f"Could not connect to vLLM server at {url}: {exc.reason}"
            ) from exc

        try:
            return json.loads(body)
        except json.JSONDecodeError as exc:
            logger.error("Failed to decode vLLM response: %s", body)
            raise ConnectionError("vLLM server returned invalid JSON") from exc

    def _build_url(self, path: str) -> str:
        if not self.host:
            raise ConnectionError("vLLM host URL is not configured")

        h = self.host.strip().rstrip("/")
        if "://" not in h:
            h = f"http://{h}"
        
        p = path if path.startswith("/") else f"/{path}"
        
        if h.endswith("/v1") and p.startswith("/v1/"):
            p = p[3:]
        
        return f"{h}{p}"

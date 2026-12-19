"""Minimal Ollama client (standard library only). Local models cost nothing per call."""

import http.client
import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass


@dataclass
class Reply:
    content: str
    seconds: float
    prompt_tokens: int
    output_tokens: int
    tool_calls: list | None = None


class Ollama:
    def __init__(self, model: str = "qwen3:8b", url: str = "http://localhost:11434", timeout: int = 900):
        self.model, self.url, self.timeout = model, url.rstrip("/"), timeout
        self.send_think = True  # dropped after a model says it does not support thinking

    def chat(self, messages: list[dict], json_schema: dict | None = None, think: bool = False,
             tools: list[dict] | None = None) -> Reply:
        body = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": 0},  # same input, same answer: evals must be repeatable
        }
        if json_schema is not None:
            body["format"] = json_schema  # Ollama constrains the output to this schema
        if tools:
            body["tools"] = tools
        t0 = time.time()
        data = self._chat(body, think)
        return Reply(
            content=data.get("message", {}).get("content", ""),
            seconds=round(time.time() - t0, 2),
            prompt_tokens=data.get("prompt_eval_count", 0),
            output_tokens=data.get("eval_count", 0),
            tool_calls=data.get("message", {}).get("tool_calls") or None,
        )

    def _chat(self, body: dict, think: bool) -> dict:
        """POST /api/chat. qwen3 thinks unless told not to, so "think" is sent; a model that cannot
        think (llama3.1) may reject the field, and then it is dropped for the rest of the run."""
        if self.send_think:
            body = {**body, "think": think}
        req = urllib.request.Request(
            f"{self.url}/api/chat", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="replace")
            if self.send_think and "think" in detail.lower() and not think:
                self.send_think = False
                return self._chat({k: v for k, v in body.items() if k != "think"}, think)
            raise RuntimeError(f"Ollama call failed ({self.url}): {e} {detail[:200]}") from e
        except (urllib.error.URLError, http.client.HTTPException, OSError, json.JSONDecodeError) as e:
            # A dropped connection or a bad reply fails this one case, not the whole eval run.
            raise RuntimeError(f"Ollama call failed ({self.url}): {e}") from e

    def embed(self, texts: list[str], model: str | None = None) -> list[list[float]]:
        """One vector per text, from an embedding model (e.g. nomic-embed-text), in one call."""
        body = {"model": model or self.model, "input": texts}
        req = urllib.request.Request(
            f"{self.url}/api/embed", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                data = json.load(r)
        except (urllib.error.URLError, http.client.HTTPException, OSError, json.JSONDecodeError) as e:
            raise RuntimeError(f"Ollama embed failed ({self.url}): {e}") from e
        vectors = data.get("embeddings") or []
        if len(vectors) != len(texts):
            raise RuntimeError(f"Ollama embed returned {len(vectors)} vectors for {len(texts)} texts")
        return vectors

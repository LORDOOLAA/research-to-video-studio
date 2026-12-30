"""Model providers.

The framework does not ship a model. Stages that need judgement are artifact
contracts: the stage writes a prompt packet (instructions, inputs, the exact
schema, the constraints) and something fills it in.

Two providers, and the default costs nothing:

``manual``               writes the packet to ``.r2v/prompts/`` and waits for a
                         submitted artifact. An agent reads the packet and writes
                         the JSON; a person can do the same. No key, no network.
``openai-compatible``    posts the packet to any ``/chat/completions`` endpoint
                         configured by ``R2V_MODEL_BASE_URL`` and
                         ``R2V_MODEL_API_KEY``. Optional; not required, not
                         bundled, and not exercised by this repository's tests.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path


class ManualProvider:
    id = "manual"
    requires: tuple[str, ...] = ()

    def __init__(self, config=None):
        self.config = config

    def complete(self, prompt: str, schema: dict, out_dir: Path) -> dict:
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "prompt.md").write_text(prompt, encoding="utf-8")
        (out_dir / "schema.json").write_text(json.dumps(schema, indent=2), encoding="utf-8")
        return {"status": "awaiting_artifact", "prompt": str(out_dir / "prompt.md"),
                "schema": str(out_dir / "schema.json")}


class OpenAICompatibleProvider:
    id = "openai-compatible"
    requires: tuple[str, ...] = ()

    def __init__(self, config=None):
        self.base_url = (os.environ.get("R2V_MODEL_BASE_URL") or "").rstrip("/")
        self.api_key = os.environ.get("R2V_MODEL_API_KEY") or ""
        self.model = os.environ.get("R2V_MODEL_NAME") or ""

    def complete(self, prompt: str, schema: dict, out_dir: Path) -> dict:
        if not (self.base_url and self.model):
            raise RuntimeError(
                "R2V_MODEL_BASE_URL and R2V_MODEL_NAME must be set to use this provider"
            )
        body = json.dumps({
            "model": self.model,
            "messages": [
                {"role": "system",
                 "content": "You return one JSON object that satisfies the given schema. "
                            "No prose, no markdown fences."},
                {"role": "user", "content": prompt + "\n\nSchema:\n" + json.dumps(schema)},
            ],
            "temperature": 0.2,
        }).encode()
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        request = urllib.request.Request(f"{self.base_url}/chat/completions", data=body,
                                         headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=180) as response:
                payload = json.loads(response.read())
        except urllib.error.HTTPError as exc:
            raise RuntimeError(f"model endpoint returned HTTP {exc.code}: {exc.read()[:300]!r}") from exc
        text = payload["choices"][0]["message"]["content"].strip()
        if text.startswith("```"):
            text = text.split("```")[1]
            text = text[text.find("{"):]
        return {"status": "complete", "data": json.loads(text)}


def build_provider(provider_id: str = "manual", config=None):
    if provider_id == "manual":
        return ManualProvider(config)
    if provider_id == "openai-compatible":
        return OpenAICompatibleProvider(config)
    raise KeyError(f"unknown model provider {provider_id!r}; known: manual, openai-compatible")

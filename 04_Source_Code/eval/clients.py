"""Inference backends: Hugging Face Transformers (local GPU), OpenAI-compatible host, and offline mock."""
from __future__ import annotations

import gc
import json
import os
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

import requests
import yaml

ALLOWED_FAMILIES = {"qwen", "deepseek", "gpt-oss", "mock"}

# Only one local model is kept active at a time to fit a 15-GB Colab T4.
_ACTIVE_HF_MODEL = None
_ACTIVE_HF_TOKENIZER = None
_ACTIVE_HF_ID = None


@dataclass
class Completion:
    text: str
    reasoning: str = ""
    input_tokens: int | None = None
    output_tokens: int | None = None
    latency_s: float = 0.0
    finish_reason: str | None = None


class EndpointError(Exception):
    pass


def check_allowed(alias: str, cfg: dict) -> None:
    family, tag = cfg.get("family"), str(cfg.get("model", "")).lower()
    if family not in ALLOWED_FAMILIES:
        raise ValueError(f"{alias}: family '{family}' is not allowed")
    if family == "mock":
        return
    name = tag.split("/")[-1]
    ok = {
        "qwen": name.startswith("qwen"),
        "deepseek": name.startswith("deepseek"),
        "gpt-oss": name.startswith("gpt-oss") and "20b" in name,
    }[family]
    if not ok:
        raise ValueError(
            f"{alias}: model '{tag}' does not belong to allowed family '{family}'"
        )


def load_config(path: str = "models/config.yaml") -> dict:
    cfg = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    for alias, m in cfg["models"].items():
        check_allowed(alias, m)
    return cfg


def _post(url: str, payload: dict, headers: dict, timeout: int, retries: int = 5) -> tuple[dict, float]:
    """Transport retries only. Validation retries are handled by the evaluator."""
    last = ""
    for attempt in range(retries):
        start = time.perf_counter()
        try:
            r = requests.post(url, json=payload, headers=headers, timeout=timeout)
        except requests.RequestException as exc:
            last = str(exc)
        else:
            if r.status_code == 200:
                return r.json(), time.perf_counter() - start
            last = f"HTTP {r.status_code}: {r.text[:300]}"
            if r.status_code not in (408, 429) and r.status_code < 500:
                break
            wait = r.headers.get("retry-after", "")
            if wait.replace(".", "", 1).isdigit():
                time.sleep(min(float(wait), 60))
        if attempt < retries - 1:
            time.sleep(min(2 ** attempt, 20))
    raise EndpointError(last)


class HuggingFaceClient:
    """Local Transformers inference with 4-bit NF4 weights on a CUDA GPU."""
    def __init__(self, cfg: dict):
        global _ACTIVE_HF_MODEL, _ACTIVE_HF_TOKENIZER, _ACTIVE_HF_ID

        import torch
        from transformers import (
            AutoModelForCausalLM,
            AutoTokenizer,
            BitsAndBytesConfig,
        )

        if not torch.cuda.is_available():
            raise RuntimeError(
                "CUDA GPU is not available. In Colab choose Runtime > Change runtime type > T4 GPU."
            )

        model_id = cfg["model"]

        # Release the previously loaded local model before loading the next family.
        if _ACTIVE_HF_MODEL is not None and _ACTIVE_HF_ID != model_id:
            del _ACTIVE_HF_MODEL
            del _ACTIVE_HF_TOKENIZER
            _ACTIVE_HF_MODEL = None
            _ACTIVE_HF_TOKENIZER = None
            gc.collect()
            torch.cuda.empty_cache()

        self.cfg = cfg
        self.model_id = model_id

        if _ACTIVE_HF_MODEL is None:
            print(f"Loading {model_id} in 4-bit NF4...")
            quant_config = BitsAndBytesConfig(
                load_in_4bit=True,
                bnb_4bit_quant_type="nf4",
                bnb_4bit_compute_dtype=torch.float16,
                bnb_4bit_use_double_quant=True,
            )
            _ACTIVE_HF_TOKENIZER = AutoTokenizer.from_pretrained(model_id)
            _ACTIVE_HF_MODEL = AutoModelForCausalLM.from_pretrained(
                model_id,
                quantization_config=quant_config,
                device_map="auto",
                dtype=torch.float16,
                low_cpu_mem_usage=True,
            )
            _ACTIVE_HF_MODEL.eval()
            _ACTIVE_HF_ID = model_id
            print(f"Loaded {model_id}")

        self.tokenizer = _ACTIVE_HF_TOKENIZER
        self.model = _ACTIVE_HF_MODEL

    def chat(self, messages, params, schema, seed, **_) -> Completion:
        import torch

        if hasattr(self.tokenizer, "apply_chat_template"):
            prompt = self.tokenizer.apply_chat_template(
                messages,
                tokenize=False,
                add_generation_prompt=True,
            )
        else:
            prompt = "\n".join(
                f"{m['role']}: {m['content']}" for m in messages
            ) + "\nassistant:"

        inputs = self.tokenizer(prompt, return_tensors="pt")
        input_device = self.model.get_input_embeddings().weight.device
        inputs = {k: v.to(input_device) for k, v in inputs.items()}

        max_new_tokens = int(params.get("max_tokens", 512))
        temperature = float(params.get("temperature", 0.0))
        generation_kwargs = {
            "max_new_tokens": max_new_tokens,
            "do_sample": temperature > 0,
            "pad_token_id": self.tokenizer.eos_token_id,
        }
        if temperature > 0:
            generation_kwargs["temperature"] = temperature
        if self.tokenizer.eos_token_id is not None:
            generation_kwargs["eos_token_id"] = self.tokenizer.eos_token_id

        start = time.perf_counter()
        with torch.inference_mode():
            generated = self.model.generate(**inputs, **generation_kwargs)
        latency = time.perf_counter() - start

        input_len = inputs["input_ids"].shape[1]
        new_tokens = generated[0, input_len:]
        text = self.tokenizer.decode(new_tokens, skip_special_tokens=True)

        finish_reason = "length" if len(new_tokens) >= max_new_tokens else "stop"
        return Completion(
            text=text,
            input_tokens=int(input_len),
            output_tokens=int(len(new_tokens)),
            latency_s=latency,
            finish_reason=finish_reason,
        )

    def describe(self) -> dict:
        import torch
        props = torch.cuda.get_device_properties(0)
        return {
            "quantisation": "4-bit NF4 (bitsandbytes)",
            "hardware": props.name,
            "gpu_total_gb": round(props.total_memory / 1024**3, 2),
            "model_id": self.model_id,
        }

    def close(self) -> None:
        """Release this model before the evaluator loads the next family."""
        global _ACTIVE_HF_MODEL, _ACTIVE_HF_TOKENIZER, _ACTIVE_HF_ID
        import torch
        if _ACTIVE_HF_ID == self.model_id:
            _ACTIVE_HF_MODEL = None
            _ACTIVE_HF_TOKENIZER = None
            _ACTIVE_HF_ID = None
        self.model = None
        self.tokenizer = None
        gc.collect()
        torch.cuda.empty_cache()


class OpenAICompatibleClient:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.base = cfg["base_url"].rstrip("/")
        self.key = os.environ.get(cfg["api_key_env"], "")
        if not self.key:
            raise ValueError(f"Set the environment variable {cfg['api_key_env']} before using {cfg['model']}")

    def chat(self, messages, params, schema, seed, **_) -> Completion:
        payload = {
            "model": self.cfg["model"],
            "messages": messages,
            "seed": seed,
            "temperature": params["temperature"],
            "max_tokens": params["max_tokens"],
        }
        fmt = params.get("response_format")
        if fmt == "json_schema":
            payload["response_format"] = {
                "type": "json_schema",
                "json_schema": {"name": "output", "schema": schema},
            }
        elif fmt == "json_object":
            payload["response_format"] = {"type": "json_object"}
        if params.get("reasoning_effort"):
            payload["reasoning_effort"] = params["reasoning_effort"]
        if params.get("enable_thinking") is not None:
            payload["chat_template_kwargs"] = {
                "enable_thinking": params["enable_thinking"]
            }
        payload.update(params.get("extra_body") or {})
        body, latency = _post(
            f"{self.base}/chat/completions",
            payload,
            {"Authorization": f"Bearer {self.key}"},
            self.cfg.get("timeout_s", 180),
        )
        try:
            choice = body["choices"][0]
        except (KeyError, IndexError) as exc:
            raise EndpointError(
                f"Unexpected response: {json.dumps(body)[:300]}"
            ) from exc
        msg, usage = choice.get("message", {}), body.get("usage", {})
        return Completion(
            msg.get("content") or "",
            msg.get("reasoning_content") or msg.get("reasoning") or "",
            usage.get("prompt_tokens"),
            usage.get("completion_tokens"),
            latency,
            choice.get("finish_reason"),
        )

    def describe(self) -> dict:
        return {
            "quantisation": self.cfg.get("quantisation", "provider-managed"),
            "hardware": self.cfg.get("hardware", "provider-hosted"),
        }


class MockClient:
    """Offline pipeline test. Fabricates outcomes; never report mock results as model results."""
    def __init__(self, cfg: dict):
        self.cfg = cfg

    def chat(self, messages, params, schema, seed, expected=None, case_index=0, attempt=0, **_) -> Completion:
        good = json.dumps(expected)
        mode = case_index % 4
        if mode == 1:
            text = f"```json\n{good}\n```"
        elif mode == 2 and attempt == 0:
            text = '{"unexpected": true}'
        elif mode == 3:
            text = f"<think>mock reasoning</think>{good}"
        else:
            text = good
        return Completion(
            text, "", sum(len(m["content"]) for m in messages) // 4,
            len(text) // 4, 0.01, "stop"
        )

    def describe(self) -> dict:
        return {"quantisation": "n/a", "hardware": "mock"}


def make_client(cfg: dict):
    providers = {
        "hf": HuggingFaceClient,
        "openai": OpenAICompatibleClient,
        "mock": MockClient,
    }
    provider = cfg["provider"]
    if provider not in providers:
        raise ValueError(
            f"Unsupported provider '{provider}'. Use hf, openai, or mock."
        )
    return providers[provider](cfg)

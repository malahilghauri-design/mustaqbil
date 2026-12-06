"""Local small-model reasoning for Mustaqbil.

The model runs on this machine with transformers and torch, on CPU, so
the app works without any API key. The preferred model is
Qwen2.5-0.5B-Instruct. If it cannot load or is too slow, the loader
falls back to SmolLM2-135M-Instruct. If no model loads, generation is
reported as unavailable and the caller must use the extractive
fallback. A failed model load is never hidden and never faked.

The model is loaded lazily, only when an explanation is first asked
for, so the app starts fast.
"""

import os
import threading

DEFAULT_MODEL = "Qwen/Qwen2.5-0.5B-Instruct"
FALLBACK_MODEL = "HuggingFaceTB/SmolLM2-135M-Instruct"

_lock = threading.Lock()
_state = {"model": None, "tokenizer": None, "name": None, "error": None,
          "tried": False}


def _try_load(name):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    torch.set_num_threads(2)
    tokenizer = AutoTokenizer.from_pretrained(name)
    model = AutoModelForCausalLM.from_pretrained(
        name, dtype=torch.float16, low_cpu_mem_usage=True)
    model.eval()
    return model, tokenizer


def load_model():
    """Load the model once. Returns (name, error)."""
    with _lock:
        if _state["tried"]:
            return _state["name"], _state["error"]
        _state["tried"] = True
        wanted = os.environ.get("MUSTAQBIL_MODEL", DEFAULT_MODEL)
        candidates = [wanted]
        if wanted != FALLBACK_MODEL:
            candidates.append(FALLBACK_MODEL)
        errors = []
        for name in candidates:
            try:
                model, tokenizer = _try_load(name)
                _state["model"] = model
                _state["tokenizer"] = tokenizer
                _state["name"] = name
                return name, None
            except Exception as exc:  # noqa: BLE001 - report, do not crash
                errors.append("%s: %s" % (name, exc))
        _state["error"] = "; ".join(errors)
        return None, _state["error"]


def status():
    """Report whether a model is available, and which one."""
    name, error = load_model() if not _state["tried"] else (_state["name"], _state["error"])
    return {"available": name is not None, "model": name, "error": error}


def generate(prompt, max_new_tokens=140):
    """Generate text from a prompt. Returns (text, model_name).

    Raises RuntimeError when no model is available.
    """
    name, error = load_model()
    if name is None:
        raise RuntimeError("No local model available: %s" % error)
    import torch
    tokenizer = _state["tokenizer"]
    model = _state["model"]
    messages = [{"role": "user", "content": prompt}]
    try:
        text = tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True)
    except Exception:  # noqa: BLE001 - models without a chat template
        text = prompt
    inputs = tokenizer(text, return_tensors="pt")
    input_len = inputs["input_ids"].shape[1]
    with torch.no_grad():
        out = model.generate(
            **inputs, max_new_tokens=max_new_tokens, temperature=0.3,
            top_p=0.9, do_sample=True, pad_token_id=tokenizer.eos_token_id)
    # Decode only the newly generated tokens, so the prompt and the
    # chat template never leak into the answer.
    answer = tokenizer.decode(out[0][input_len:], skip_special_tokens=True).strip()
    return answer, name

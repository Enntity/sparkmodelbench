# SPDX-License-Identifier: AGPL-3.0-only
"""Canonical request parameter builders so every lane sets explicit reasoning, thinking, and sampling controls.

Portable mode omits neutral penalties, template switches and non-greedy seeds for chat servers
that reject them. Compare runs only with matching controls.
"""

VALID_EFFORTS = ("low", "medium", "high", "xhigh", "default")


def chat_params(
    *,
    thinking: bool,
    effort: str = "low",
    temperature: float = 0.0,
    top_p: float = 1.0,
    seed: int = 20261224,
    portable: bool = False,
) -> dict:
    """Return explicit sampling, thinking, and reasoning_effort fields for /v1/chat/completions.

    - When ``thinking=True``: explicitly enables thinking (both ``thinking`` and ``enable_thinking``
      in ``chat_template_kwargs`` unless ``portable=True``) and sets ``reasoning_effort`` when not
      ``default``.
    - When ``thinking=False``: explicitly disables thinking (both ``thinking: False`` and
      ``enable_thinking: False`` in ``chat_template_kwargs`` unless ``portable=True``) and omits
      ``reasoning_effort`` so no server re-enables thinking from a conflicting effort flag.
    """
    params = {
        "temperature": temperature,
        "top_p": top_p,
        "presence_penalty": 0.0,
        "frequency_penalty": 0.0,
        "seed": int(seed),
    }
    if portable:
        # Some endpoints reject even neutral penalties. Do not claim these were pinned.
        del params["presence_penalty"], params["frequency_penalty"]
        if temperature != 0:
            del params["seed"]
    if thinking:
        if effort and effort != "default":
            params["reasoning_effort"] = effort
        if not portable:
            params["chat_template_kwargs"] = {"thinking": True, "enable_thinking": True}
    else:
        if not portable:
            params["chat_template_kwargs"] = {"thinking": False, "enable_thinking": False}
        elif effort and effort != "default":
            # In chat-only portable mode without chat_template_kwargs, still pin effort explicitly
            # so servers cannot silently default to max/high reasoning.
            params["reasoning_effort"] = effort
    return params


def rigmark_extra_body(effort: str = "low", portable: bool = False) -> dict:
    """Extra body for RigMark decode and concurrency lanes (RigMark already fixes temperature/top_p/seed)."""
    extra = {} if portable else {
        "presence_penalty": 0.0,
        "frequency_penalty": 0.0,
    }
    if effort and effort != "default":
        extra["reasoning_effort"] = effort
    if not portable:
        extra["chat_template_kwargs"] = {"thinking": True, "enable_thinking": True}
    return extra

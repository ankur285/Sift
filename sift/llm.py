"""One helper for every Claude call in Sift: send a prompt, get back schema-valid JSON."""

import json

import anthropic

# Models that support server-side refusal fallbacks. Haiku does not.
FALLBACK_BETA = "server-side-fallback-2026-07-01"
FALLBACK_MODELS = {"claude-opus-5-5", "claude-opus-5", "claude-sonnet-5-5", "claude-fable-5-2", "claude-fable-5-1"}


class LLMError(RuntimeError):
    """The model returned no usable answer (refusal, truncation, or bad JSON)."""


def get_client() -> anthropic.Anthropic:
    # Reads ANTHROPIC_API_KEY from the environment. Never pass keys in code.
    return anthropic.Anthropic()


def call_json(
    client: anthropic.Anthropic,
    *,
    model: str,
    system: str,
    user: str,
    schema: dict,
    effort: str,
    max_tokens: int,
) -> dict:
    """Call Claude with a JSON schema and return the parsed object. Raises LLMError."""
    kwargs = dict(
        model=model,
        max_tokens=max_tokens,
        system=system,
        messages=[{"role": "user", "content": user}],
        output_config={"effort": effort, "format": {"type": "json_schema", "schema": schema}},
    )
    if model in FALLBACK_MODELS:
        # If the model declines, the API retries on a fallback model inside the same call.
        response = client.beta.messages.create(betas=[FALLBACK_BETA], fallbacks="default", **kwargs)
    else:
        response = client.messages.create(**kwargs)

    if response.stop_reason == "refusal":
        raise LLMError(f"model refused (request {response._request_id})")
    if response.stop_reason == "max_tokens":
        raise LLMError(f"output truncated at max_tokens={max_tokens} (request {response._request_id})")

    text = next((b.text for b in response.content if b.type == "text"), None)
    if text is None:
        raise LLMError(f"no text in response (request {response._request_id})")
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        raise LLMError(f"invalid JSON from model: {e}") from e

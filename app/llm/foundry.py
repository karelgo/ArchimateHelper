"""Microsoft / Azure AI Foundry assist.

Talks to the OpenAI-compatible surface Foundry exposes:

    POST {endpoint}/responses
    Authorization: Bearer <key>

`llm_api_style = "chat_completions"` switches to the classic Azure OpenAI
surface instead (`{endpoint}/openai/deployments/{deployment}/chat/completions`
with an `api-key` header), for instances that only publish that one.

No new dependency: this is `urllib.request` and `json` from the standard
library. The module is only imported when the assist is switched on, so with the
default configuration nothing in the process can open a socket.

What it is allowed to do is narrow on purpose. It reads a free-text project
brief and proposes candidate items for ONE item_list question. The user ticks
the ones that are right and they enter the model through the ordinary answer
route, marked `confidence = "suggested"` until a person confirms them. This
module never writes to a session.
"""

import json
import re
import urllib.error
import urllib.request

from ..config import resolve_llm_api_key
from ..model import element_types as et
from .base import LlmAssist, LlmUnavailable

# Enough room for a reasoning model's hidden tokens plus the JSON we want back.
MAX_OUTPUT_TOKENS = 2000

# The brief is user text going to a third party. Cap it so a paste of an entire
# intranet cannot be shipped off by accident, and so the request stays cheap.
MAX_BRIEF_CHARS = 6000

_WHITESPACE = re.compile(r"\s+")

SYSTEM_INSTRUCTIONS = (
    "You help an architect fill in one field of an ArchiMate 3.2 interview.\n"
    "You are given a project brief and one ArchiMate element type.\n"
    "Propose candidate items of that element type, and nothing else.\n"
    "\n"
    "Rules:\n"
    "- Only propose things the brief actually supports. Do not invent context.\n"
    "- If the brief says nothing relevant, return an empty list. That is a good answer.\n"
    "- A name is a short noun phrase as a person in the organisation would say it.\n"
    "- A description is one plain sentence saying what it is. No jargon, no restating the name.\n"
    "- Do not repeat anything in the 'already captured' list.\n"
    "- Never propose a different element type than the one asked for.\n"
)

RESPONSE_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "name": {"type": "string"},
                    "description": {"type": "string"},
                },
                "required": ["name", "description"],
            },
        }
    },
    "required": ["items"],
}


class UrllibTransport(object):
    """The only thing in the codebase that opens a socket."""

    def __init__(self, timeout_seconds):
        self.timeout_seconds = timeout_seconds

    def post_json(self, url, headers, payload):
        body = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(url, data=body, method="POST")
        for name, value in headers.items():
            request.add_header(name, value)
        try:
            with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
                raw = response.read()
        except urllib.error.HTTPError as exc:
            detail = ""
            try:
                detail = exc.read().decode("utf-8", "replace")[:400]
            except Exception:
                pass
            raise LlmUnavailable(
                "The model endpoint returned HTTP %s. %s"
                % (exc.code, _safe_detail(detail))
            )
        except urllib.error.URLError as exc:
            raise LlmUnavailable(
                "Could not reach the model endpoint (%s). The interview carries "
                "on without it." % (getattr(exc, "reason", exc),)
            )
        except Exception as exc:
            raise LlmUnavailable(
                "The model endpoint call failed (%s). The interview carries on "
                "without it." % (type(exc).__name__,)
            )
        try:
            return json.loads(raw.decode("utf-8"))
        except ValueError:
            raise LlmUnavailable("The model endpoint returned something that was not JSON.")


def _safe_detail(text):
    """Never echo anything that looks like a credential back to a user."""
    if not text:
        return ""
    cleaned = _WHITESPACE.sub(" ", text).strip()
    cleaned = re.sub(r"(?i)(api[-_ ]?key|authorization|bearer)\s*[:=]?\s*\S+", r"\1 [redacted]", cleaned)
    return cleaned[:300]


class FoundryLlmAssist(LlmAssist):
    def __init__(self, config, transport=None):
        self.config = config
        self.transport = transport or UrllibTransport(config.llm_timeout_seconds)

    # -- plumbing ----------------------------------------------------------

    def _key(self):
        key = resolve_llm_api_key(self.config)
        if not key:
            raise LlmUnavailable(
                "No API key for the model endpoint. Set ARCHIMATE_LLM_API_KEY, or "
                "in Dataiku add a user secret called %r." % (self.config.llm_secret_name,)
            )
        return key

    def available(self):
        try:
            self._key()
        except LlmUnavailable:
            return False
        return bool(self.config.llm_endpoint and self.config.llm_deployment)

    def describe(self):
        ready = self.available()
        return {
            "enabled": True,
            "ready": ready,
            "provider": "azure-ai-foundry",
            "model": self.config.llm_deployment,
            "endpoint": self.config.llm_endpoint,
            "api_style": self.config.llm_api_style,
            "reason": None
            if ready
            else "The endpoint is configured but no API key could be resolved.",
        }

    def _url(self):
        base = self.config.llm_endpoint.rstrip("/")
        if self.config.llm_api_style == "chat_completions":
            url = "%s/openai/deployments/%s/chat/completions" % (
                base,
                self.config.llm_deployment,
            )
            if self.config.llm_api_version:
                url += "?api-version=%s" % self.config.llm_api_version
            return url
        return "%s/responses" % base

    def _headers(self, key):
        if self.config.llm_api_style == "chat_completions":
            return {"Content-Type": "application/json", "api-key": key}
        return {"Content-Type": "application/json", "Authorization": "Bearer %s" % key}

    def _payload(self, instructions, user_text):
        if self.config.llm_api_style == "chat_completions":
            return {
                "messages": [
                    {"role": "system", "content": instructions},
                    {"role": "user", "content": user_text},
                ],
                "response_format": {
                    "type": "json_schema",
                    "json_schema": {
                        "name": "suggestions",
                        "strict": True,
                        "schema": RESPONSE_SCHEMA,
                    },
                },
                "max_completion_tokens": MAX_OUTPUT_TOKENS,
            }
        return {
            "model": self.config.llm_deployment,
            "instructions": instructions,
            "input": user_text,
            "text": {
                "format": {
                    "type": "json_schema",
                    "name": "suggestions",
                    "strict": True,
                    "schema": RESPONSE_SCHEMA,
                }
            },
            "max_output_tokens": MAX_OUTPUT_TOKENS,
        }

    def _extract_text(self, document):
        """Pull the model's text out of either response shape."""
        if self.config.llm_api_style == "chat_completions":
            choices = document.get("choices") or []
            if not choices:
                raise LlmUnavailable("The model returned no choices.")
            message = choices[0].get("message") or {}
            text = message.get("content")
            if not text:
                raise LlmUnavailable("The model returned an empty message.")
            return text

        status = document.get("status")
        if status and status != "completed":
            incomplete = (document.get("incomplete_details") or {}).get("reason")
            raise LlmUnavailable(
                "The model stopped before finishing (%s)." % (incomplete or status)
            )
        for item in document.get("output") or []:
            if item.get("type") != "message":
                continue
            for part in item.get("content") or []:
                if part.get("type") == "output_text" and part.get("text"):
                    return part["text"]
            refusal = [
                p.get("refusal") for p in item.get("content") or [] if p.get("refusal")
            ]
            if refusal:
                raise LlmUnavailable("The model declined to answer: %s" % refusal[0])
        raise LlmUnavailable("The model returned no text.")

    # -- the one thing this is allowed to do -------------------------------

    def suggest_element_names(self, question, brief, model):
        if not question.element_type:
            raise LlmUnavailable(
                "Suggestions are only offered for questions that collect ArchiMate elements."
            )
        brief = (brief or "").strip()
        if not brief:
            raise LlmUnavailable("Paste a short project brief first; there is nothing to read.")
        if len(brief) > MAX_BRIEF_CHARS:
            brief = brief[:MAX_BRIEF_CHARS]

        element_type = et.get(question.element_type)
        existing = [element.name for element in model.elements_from_answer(question.id)]

        user_text = "\n".join(
            [
                "Project brief:",
                brief,
                "",
                "Element type to propose: %s (%s, %s layer)."
                % (element_type.key, element_type.plain_name, element_type.layer),
                "The interview question is: %s" % question.prompt,
                "Hint shown to the user: %s" % (question.hint or "(none)"),
                "Already captured for this question, do not repeat: %s"
                % (", ".join(existing) if existing else "(nothing yet)"),
                "Propose at most %d items." % self.config.llm_max_suggestions,
            ]
        )

        document = self.transport.post_json(
            self._url(), self._headers(self._key()), self._payload(SYSTEM_INSTRUCTIONS, user_text)
        )
        text = self._extract_text(document)
        return self._parse(text, existing)

    def _parse(self, text, existing):
        try:
            parsed = json.loads(text)
        except ValueError:
            raise LlmUnavailable("The model's reply was not the JSON that was asked for.")
        if not isinstance(parsed, dict) or not isinstance(parsed.get("items"), list):
            raise LlmUnavailable("The model's reply did not have the expected shape.")

        seen = set(name.strip().lower() for name in existing)
        out = []
        for item in parsed["items"]:
            if not isinstance(item, dict):
                continue
            name = _tidy(item.get("name"), self.config.max_label_chars)
            if not name or name.lower() in seen:
                continue
            seen.add(name.lower())
            out.append(
                {
                    "name": name,
                    "description": _tidy(item.get("description"), self.config.max_label_chars * 2),
                }
            )
            if len(out) >= self.config.llm_max_suggestions:
                break
        return out

    def suggest_description(self, element, model):
        raise LlmUnavailable(
            "Rewriting descriptions is not implemented. Only item suggestions are."
        )


def _tidy(value, limit):
    if not isinstance(value, str):
        return ""
    cleaned = _WHITESPACE.sub(" ", value).strip()
    if len(cleaned) > limit:
        cleaned = cleaned[: limit - 1].rstrip() + "…"
    return cleaned

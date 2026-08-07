"""The language model seam.

The rule that makes this safe to have at all: **an assist may only propose text
for a person to accept.** It must never create, delete or relate elements, and
nothing it returns reaches the model without the user answering a question in
the normal way.

That is not a style preference. The whole product claims that the diagram says
what you said, and the golden-file test proves the output is a deterministic
function of the answers. Both stop being true the moment a model can write to
the session.

`llm_assist_enabled` is False by default. With it off, the no-op below is used
and nothing in the process can reach the network.
"""


class LlmUnavailable(RuntimeError):
    """The assist could not answer. The interview carries on without it.

    Raised for a missing key, a network failure, a timeout, a refusal, or a
    malformed reply. The message is safe to show a user and never contains the
    API key or the raw request.
    """


class LlmAssist(object):
    """Interface for an optional assistant that suggests wording.

    An implementation must be side-effect free from the model's point of view:
    it may only propose text for a human to accept. It must never create,
    delete or relate elements. Everything in the exported files is generated
    deterministically from the interview answers.
    """

    def suggest_element_names(self, question, brief, model):
        """Propose candidate items for one item_list question.

        Returns a list of {"name": str, "description": str}. Returning [] is a
        valid answer. Raises LlmUnavailable if it could not run at all.
        """
        raise NotImplementedError("LlmAssist.suggest_element_names")

    def suggest_description(self, element, model):
        raise NotImplementedError("LlmAssist.suggest_description")

    def available(self):
        raise NotImplementedError("LlmAssist.available")

    def describe(self):
        """Non-secret facts about this assist, safe to return from a route."""
        raise NotImplementedError("LlmAssist.describe")


class NoOpLlmAssist(LlmAssist):
    """The default. Reports itself as unavailable and suggests nothing."""

    def __init__(self, messages=None):
        from ..i18n import load

        self.messages = messages or load()
        self.reason = self.messages.t("llm.off")

    def suggest_element_names(self, question, brief, model):
        raise LlmUnavailable(self.reason)

    def suggest_description(self, element, model):
        raise LlmUnavailable(self.reason)

    def available(self):
        return False

    def describe(self):
        return {"enabled": False, "reason": self.reason, "provider": None, "model": None}


def build_assist(config, transport=None):
    """Pick the assist that matches the configuration.

    With the flag off this returns the no-op and never imports anything that
    can open a socket, which is what keeps the default path offline.
    """
    if not config.llm_assist_enabled:
        return NoOpLlmAssist(config.messages)
    # Imported here on purpose: with the assist off, nothing in the process has
    # imported urllib and there is no network-capable code path at all.
    from .foundry import FoundryLlmAssist

    return FoundryLlmAssist(config, transport=transport)

"""The language model seam. Version 1 has a no-op default and nothing calls it.

SPEC.md section 18 puts every language model call out of scope for version 1.
This module exists so that a later version has one obvious place to add one, and
so that the rest of the codebase never grows an ad-hoc call site. Nothing else
imports this; `llm_assist_enabled` defaults to False and stays False.
"""


class LlmAssist(object):
    """Interface for an optional assistant that suggests wording.

    An implementation must be side-effect free from the model's point of view:
    it may only propose text for a human to accept. It must never create,
    delete or relate elements. Everything in the exported files is generated
    deterministically from the interview answers.
    """

    def suggest_element_names(self, question, partial_text, model):
        raise NotImplementedError("LlmAssist.suggest_element_names")

    def suggest_description(self, element, model):
        raise NotImplementedError("LlmAssist.suggest_description")

    def available(self):
        raise NotImplementedError("LlmAssist.available")


class NoOpLlmAssist(LlmAssist):
    """The default. Reports itself as unavailable and suggests nothing."""

    def suggest_element_names(self, question, partial_text, model):
        return []

    def suggest_description(self, element, model):
        return ""

    def available(self):
        return False


def build_assist(config):
    """Always the no-op in version 1; the flag exists so the seam is testable."""
    if not config.llm_assist_enabled:
        return NoOpLlmAssist()
    raise NotImplementedError(
        "llm_assist_enabled is True but no LlmAssist implementation is bundled. "
        "Language model support is out of scope for version 1 (SPEC.md section 18)."
    )

"""Message catalogues.

One code path, two languages. Everything a user reads - the interview, the
diagram furniture, the summary, the error messages a person can actually
trigger - comes from a catalogue keyed by locale.

What is deliberately NOT translated:

  * The ArchiMate element type keys (`ApplicationComponent`) and relationship
    type names (`serving`). They are identifiers, they go in the session
    document and in the `.drawio` attributes, and they must be identical in
    every locale or a session would stop being portable between them.
  * Developer-facing diagnostics: validator failures naming a cell, questionnaire
    load errors, configuration errors at startup. Those are read by whoever is
    operating the thing, not by the person being interviewed, and translating
    them would make support harder rather than easier.

A session document contains no prose from either language, only question ids
and ArchiMate type keys, so a session started in Dutch opens in English and the
other way round. `tests/test_i18n.py` enforces that.
"""

import json
import os

LOCALE_DIR = os.path.dirname(os.path.abspath(__file__))

DEFAULT_LOCALE = "en"
LOCALES = ("en", "nl")

LOCALE_NAMES = {"en": "English", "nl": "Nederlands"}


class MissingMessage(KeyError):
    """A key that is not in the catalogue. Raised loudly rather than falling back."""


class Messages(object):
    def __init__(self, locale, catalogue):
        self.locale = locale
        self.catalogue = catalogue

    def t(self, key, **kwargs):
        """Look up a key and format it. Unknown keys raise rather than degrade."""
        try:
            value = self.catalogue[key]
        except KeyError:
            raise MissingMessage(
                "No message %r in the %r catalogue. Add it to "
                "app/i18n/%s.json." % (key, self.locale, self.locale)
            )
        if not isinstance(value, str):
            return value
        if kwargs:
            try:
                return value.format(**kwargs)
            except (KeyError, IndexError) as exc:
                raise MissingMessage(
                    "Message %r in %r could not be formatted: %s"
                    % (key, self.locale, exc)
                )
        return value

    def list(self, key):
        """A key whose value is a list, e.g. a viewpoint's stakeholders."""
        value = self.t(key)
        if not isinstance(value, list):
            raise MissingMessage("Message %r in %r is not a list." % (key, self.locale))
        return list(value)

    def has(self, key):
        return key in self.catalogue

    def prefixed(self, prefix):
        """Every key under a prefix, with the prefix stripped. Used by the API."""
        cut = len(prefix)
        return dict(
            (key[cut:], value)
            for key, value in self.catalogue.items()
            if key.startswith(prefix)
        )


_CACHE = {}


def _path(locale):
    return os.path.join(LOCALE_DIR, "%s.json" % locale)


def load(locale=None):
    """Load and cache one catalogue. Falls back to the default for an unknown locale."""
    locale = locale or DEFAULT_LOCALE
    if locale not in LOCALES:
        raise ValueError(
            "Unknown locale %r. Available: %s" % (locale, ", ".join(LOCALES))
        )
    if locale in _CACHE:
        return _CACHE[locale]
    path = _path(locale)
    if not os.path.exists(path):
        raise RuntimeError("Message catalogue missing: %s" % path)
    with open(path, "r", encoding="utf-8") as handle:
        try:
            catalogue = json.load(handle)
        except ValueError as exc:
            raise RuntimeError("%s is not valid JSON: %s" % (path, exc))
    messages = Messages(locale, catalogue)
    _CACHE[locale] = messages
    return messages


def clear_cache():
    _CACHE.clear()


def available():
    return [
        {"locale": locale, "name": LOCALE_NAMES[locale]}
        for locale in LOCALES
        if os.path.exists(_path(locale))
    ]

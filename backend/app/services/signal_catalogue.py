"""The Spanish catalogue of the learning signals (change `learning-difficulty-signals`).

A versioned constant: changing it is a code change with review and a new held-out measurement
(design DD2). It is **not validated pedagogically**: no teacher has reviewed it.

Entries are normalised word sequences (`signal_rules.words`). `DECLARATIONS` are the signal: the
student says they did not understand; `REQUESTS`, a part of them, ask to be told again. A
declaration inside one of `EXCLUDED_PHRASES` does not count, nor does a denied one: after a
`NEGATING_FRAMES` entry; for a request, after a `REFUSALS` entry; for a statement that does not
itself begin with "no", after one of `NEGATORS` (`SKIPPED_AFTER_NEGATOR` may stand in between).
The negation lists are short on purpose: they are not a grammar.
`CONTEXT_DEPENDENT` phrases are not a signal; they say that a question has no subject of its own,
once the `FILLER` words are set aside.
"""

from collections.abc import Iterable

VERSION = "v3-draft"  # the phrases of v2-draft; negation and bounds added


def _forms(*parts: Iterable[str]) -> list[str]:
    """Every combination of the parts, joined by single spaces; an empty part is skipped."""
    found = [""]
    for options in parts:
        found = [f"{prefix} {option}".strip() for prefix in found for option in options]
    return found


_AGAIN = ("de nuevo", "otra vez", "mas facil", "mas simple")
_CLEAR = ("claro", "clara", "claros", "claras")

# asking for it again or simpler
REQUESTS: tuple[str, ...] = tuple(
    dict.fromkeys(
        [
            *_forms(
                ("explica", "explicame", "explicamelo", "explicamela", "explicalo", "explicala"),
                (*_AGAIN, "mas sencillo"),
            ),
            *_forms(("me",), ("lo", "la"), ("explicas", "explicarias"), _AGAIN),
            *_forms(
                ("podes", "puedes", "podrias", "podria"),
                ("explicarlo", "explicarla", "explicarme", "explicarmelo"),
                _AGAIN,
            ),
            "repetilo con otras palabras",
            "explicalo con otras palabras",
            "explicamelo con otras palabras",
        ]
    )
)

DECLARATIONS: tuple[str, ...] = tuple(
    dict.fromkeys(
        [
            # not understanding, with and without a pronoun
            *_forms(
                ("no",),
                ("", "lo", "la", "los", "las", "te"),
                (
                    "entiendo",
                    "entendi",
                    "estoy entendiendo",
                    "comprendo",
                    "comprendi",
                    "capto",
                    "capte",
                ),
            ),
            *_forms(
                ("sigo sin", "no logro", "no puedo", "no termino de", "todavia sin", "me cuesta"),
                (
                    "entender",
                    "entenderlo",
                    "entenderla",
                    "entenderlos",
                    "entenderlas",
                    "comprender",
                    "comprenderlo",
                    "comprenderla",
                ),
            ),
            # not clear
            *_forms(
                ("no me",),
                ("queda", "quedo", "quedan", "quedaron"),
                ("", "muy", "del todo", "tan", "bien", "nada"),
                _CLEAR,
            ),
            *_forms(("no",), ("", "lo", "la", "los", "las"), ("tengo",), ("", "muy"), _CLEAR),
            # colloquial and confusion
            "no cazo",
            "no la cazo",
            "no lo cazo",
            "no me entra",
            "no me entran",
            "no me cierra",
            "no me cierran",
            "no me sale",
            "no me salen",
            "me trabo",
            "me confunde",
            "me confunden",
            "me confundo",
            "me marea",
            "me pierdo",
            "me perdi",
            "sigo con dudas",
            *[
                form
                for state in (
                    "perdido",
                    "perdida",
                    "confundido",
                    "confundida",
                    "trabado",
                    "trabada",
                )
                for form in _forms(("estoy", "estoy re", "estoy muy", "ando"), (state,))
            ],
            *REQUESTS,
            # frequent typos
            "no entedi",
            "no entindo",
            "no etiendo",
            "noentiendo",
            "noentendi",
        ]
    )
)

EXCLUDED_PHRASES: tuple[str, ...] = (
    "si no entiendo mal",
    "si no entendi mal",
    "si no lo entiendo mal",
    "si no la entiendo mal",
    "me perdi la clase",
    "me pierdo la clase",
    "me perdi el parcial",
    "me perdi la fecha",
    "me perdi la entrega",
)

NEGATORS: tuple[str, ...] = (
    "no",
    "nunca",
    "jamas",
    "tampoco",
    "ni",
    "para nada",
    "en absoluto",
    "en ningun momento",
)

SKIPPED_AFTER_NEGATOR: frozenset[str] = frozenset(["ya", "mas", "yo"])

NEGATING_FRAMES: tuple[str, ...] = (
    "no es que",
    "no es que yo",
    "no es como que",
    "tampoco es que",
    "no digo que",
    "tampoco digo que",
    "no creo que",
    "no siento que",
    "no pienso que",
    "no quiere decir que",
    "no significa que",
    "no hay nada que",
)

REFUSALS: tuple[str, ...] = (
    "no hace falta",
    "no hace falta que",
    "no necesito",
    "no necesito que",
    "no es necesario",
    "no es necesario que",
)

CONTEXT_DEPENDENT: tuple[str, ...] = (
    "por que",
    "por que es eso",
    "como",
    "como es eso",
    "como seria",
    "que significa eso",
    "a que te referis",
    "a que te refieres",
    "dame un ejemplo",
    "me das un ejemplo",
    "podes dar un ejemplo",
    "puedes dar un ejemplo",
    "me podes dar un ejemplo",
    "un ejemplo",
    "otro ejemplo",
    "dame otro ejemplo",
    "me das otro ejemplo",
    "podes dar otro ejemplo",
    "mas ejemplos",
    "dame mas ejemplos",
    "me das mas ejemplos",
    "explica mejor",
    "explicame mejor",
    "mas detalle",
    "mas despacio",
    "entonces",
    "y eso",
    "eso",
)

FILLER: frozenset[str] = frozenset(
    [
        "y",
        "pero",
        "ok",
        "bueno",
        "gracias",
        "por",
        "favor",
        "porfa",
        "perdon",
        "disculpa",
        "che",
        "todavia",
        "aun",
        "tampoco",
        "igual",
        "esto",
        "eso",
        "lo",
        "la",
        "el",
        "nada",
        "me",
        "de",
        "profe",
        "hola",
        "si",
        "bien",
        "muy",
        "del",
        "todo",
        "esta",
        "parte",
    ]
)

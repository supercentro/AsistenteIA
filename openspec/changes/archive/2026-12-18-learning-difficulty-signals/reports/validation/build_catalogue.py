"""Builds examples/catalogue.json (v2) from explicit patterns. Planning artifact, not product code."""

import json
import pathlib

OUT = pathlib.Path(__file__).resolve().parents[2] / "examples" / "catalogue.json"

declarations: list[str] = []


def add(*entries):
    declarations.extend(e for e in entries if e not in declarations)


# not understanding, with and without a pronoun
for pronoun in ("", "lo ", "la ", "los ", "las ", "te "):
    for verb in ("entiendo", "entendi", "estoy entendiendo", "comprendo", "comprendi", "capto", "capte"):
        add(f"no {pronoun}{verb}")
for lead in ("sigo sin", "no logro", "no puedo", "no termino de", "todavia sin", "me cuesta"):
    for verb in ("entender", "entenderlo", "entenderla", "entenderlos", "entenderlas", "comprender",
                 "comprenderlo", "comprenderla"):
        add(f"{lead} {verb}")
# not clear
for verb in ("queda", "quedo", "quedan", "quedaron"):
    for degree in ("", "muy ", "del todo ", "tan ", "bien ", "nada "):
        for adjective in ("claro", "clara", "claros", "claras"):
            add(f"no me {verb} {degree}{adjective}")
for pronoun in ("", "lo ", "la ", "los ", "las "):
    for degree in ("", "muy "):
        for adjective in ("claro", "clara", "claros", "claras"):
            add(f"no {pronoun}tengo {degree}{adjective}")
# colloquial and confusion
add("no cazo", "no la cazo", "no lo cazo", "no me entra", "no me entran", "no me cierra",
    "no me cierran", "no me sale", "no me salen", "me trabo", "me confunde", "me confunden",
    "me confundo", "me marea", "me pierdo", "me perdi", "sigo con dudas")
for state in ("perdido", "perdida", "confundido", "confundida", "trabado", "trabada"):
    add(f"estoy {state}", f"estoy re {state}", f"estoy muy {state}", f"ando {state}")
# asking for it again or simpler
for form in ("explica", "explicame", "explicamelo", "explicamela", "explicalo", "explicala"):
    for how in ("de nuevo", "otra vez", "mas facil", "mas simple", "mas sencillo"):
        add(f"{form} {how}")
for pronoun in ("lo", "la"):
    for verb in ("explicas", "explicarias"):
        for how in ("de nuevo", "otra vez", "mas facil", "mas simple"):
            add(f"me {pronoun} {verb} {how}")
for modal in ("podes", "puedes", "podrias", "podria"):
    for verb in ("explicarlo", "explicarla", "explicarme", "explicarmelo"):
        for how in ("de nuevo", "otra vez", "mas facil", "mas simple"):
            add(f"{modal} {verb} {how}")
add("repetilo con otras palabras", "explicalo con otras palabras", "explicamelo con otras palabras")
# frequent typos
add("no entedi", "no entindo", "no etiendo", "noentiendo", "noentendi")

catalogue = {
    "version": "v2-draft",
    "language": "es",
    "status": "Not validated pedagogically. A teacher review is pending (decision D6).",
    "normalisation": "Unicode NFKD without combining marks, case folded, every character that is not "
                     "a letter or digit of any script becomes a space. Entries match whole words only.",
    "declarations": declarations,
    "excluded_phrases": [
        "si no entiendo mal", "si no entendi mal", "si no lo entiendo mal", "si no la entiendo mal",
        "me perdi la clase", "me pierdo la clase", "me perdi el parcial", "me perdi la fecha",
        "me perdi la entrega",
    ],
    "context_dependent": [
        "por que", "por que es eso", "como", "como es eso", "como seria", "que significa eso",
        "a que te referis", "a que te refieres", "dame un ejemplo", "me das un ejemplo",
        "podes dar un ejemplo", "puedes dar un ejemplo", "me podes dar un ejemplo", "un ejemplo",
        "otro ejemplo", "dame otro ejemplo", "me das otro ejemplo", "podes dar otro ejemplo",
        "mas ejemplos", "dame mas ejemplos", "me das mas ejemplos", "explica mejor",
        "explicame mejor", "mas detalle", "mas despacio", "entonces", "y eso", "eso",
    ],
    "filler": [
        "y", "pero", "ok", "bueno", "gracias", "por", "favor", "porfa", "perdon", "disculpa", "che",
        "todavia", "aun", "tampoco", "igual", "esto", "eso", "lo", "la", "el", "nada", "me", "de",
        "profe", "hola", "si", "no", "bien", "muy", "del", "todo", "esta", "parte",
    ],
}
catalogue["filler"].remove("no")  # "no" carries meaning: never filler
OUT.write_text(json.dumps(catalogue, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
print(len(declarations), "declarations written")

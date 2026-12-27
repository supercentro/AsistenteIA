"""What of a stored answer is judged, and which answers are abstentions (fixed rules)."""

import re
from typing import Literal

# The last line that opens a footer: "Fuente:", "**Fuentes:**", ...
_FOOTER = re.compile(r"^[ \t]*[*_]*Fuentes?[*_]*[ \t]*:[*_]*", re.MULTILINE | re.IGNORECASE)
_FILE = re.compile(r"\.(md|pdf)\b", re.IGNORECASE)
_ITEM = re.compile(r"^\s*[*\-•]\s")
# What may follow "Fuente:" on its own line: files, pages, markers and punctuation.
_REFERENCE_WORDS = re.compile(
    r"[\w-]+\.(?:md|pdf)\b|\bp(?:á|a)ginas?\s*\d+(?:\s*[-y]\s*\d+)?|\[\d+\]|[\s*_\[\](),.;:-]|\by\b",
    re.IGNORECASE,
)
# A citation as the product reads it (`prompt_builder`), with the space before it. Glued to a word
# it is something else, such as `a[1]`.
_MARKER = re.compile(r"(?:[ \t]+|(?<![\w\]]))(?:\[\d{1,3}(?:\s*,\s*\d{1,3})*\])+")
# Rule `refusal-2`. The forms come from archived answers, never from their scores.
# "El material" and "el contexto" name the source by themselves; the other nouns only with a word
# that says which one, or "El texto plano no ofrece cifrado" would read as a refusal.
_GIVEN = r"(?:proporcionad|suministrad|facilitad)[oa]s?"
_WHERE = rf"(?:en|por) (?:el contexto|los documentos|el material)(?: {_GIVEN})?"
_OF_SOURCE = rf"(?: {_GIVEN}(?: {_WHERE})?| {_WHERE})"
_APOLOGY = re.compile(r"^\s*lo siento[,.]?\s+(?:pero\s+)?", re.IGNORECASE)
_OPENING = re.compile(
    r"^\s*(?:lo siento[,.]?\s+(?:pero\s+)?)?"
    rf"(?:(?:el material|el contexto)(?:{_OF_SOURCE})?"
    rf"|(?:la información|el contenido|el texto){_OF_SOURCE}"
    r"|la información)"
    r" no (?:contiene|menciona|incluye|proporciona|especifica|detalla|indica|ofrece|explica)\b",
    re.IGNORECASE,
)
# "La información" alone only when it goes on to say about what: "La información no contiene datos
# personales" is a fact.
_BARE_INFORMATION = re.compile(
    r"^\s*(?:lo siento[,.]?\s+(?:pero\s+)?)?la informaci[oó]n no "
    r"(?!(?:contiene|proporciona|ofrece|incluye) (?:informaci[oó]n|detalles|datos) "
    r"(?:sobre|acerca de)\b|explica c[oó]mo\b)",
    re.IGNORECASE,
)
# What an abstention may lack. Anything else is judged, as a partial refusal.
_LACKS = re.compile(
    r"\s+(?:(?:(?:suficiente|esa|esta|ese|esos|estos|dicha|ninguna|los|la)\s+)?"
    r"(?:informaci[oó]n|detalles|datos?)\b|"
    r"c[oó]mo\b|qu[eé]\b|qui[eé]n\b|cu[aá]ndo\b|d[oó]nde\b|cu[aá]l\b|cu[aá]ntos\b|por qu[eé]\b|"
    r"nada sobre\b|la definici[oó]n\b|(?<=menciona )(?:la|el)\b)",
    re.IGNORECASE,
)
# Saying only that the question cannot be answered adds nothing: these endings and no other.
_CANNOT = re.compile(
    r"(?:(?<=[.!?])\s*|,\s*)(?:por lo que|por lo tanto|por tanto|por ello),?\s+no "
    r"(?:es posible|puedo|se puede) responder(?: a (?:tu|su|la|esta) pregunta)?"
    r"(?:\s+(?:basándose|basándome|basándonos))?(?:\s+(?:exclusivamente|únicamente))?"
    r"(?:\s+(?:con base en|a partir de|con|en)\s+(?:el|la|los|las)\s+"
    r"(?:material|materiales|contexto|informaci[oó]n|documentación|documentos)"
    r"(?:\s+(?:suministrad|facilitad|proporcionad|disponible)[oas]{0,3})?"
    r"(?:\s+en\s+(?:el|los)\s+(?:material|materiales|contexto|documentos))?)?"
    r"(?=\s*(?:[.!?]|$))",
    re.IGNORECASE,
)
# Any of these brings in something besides the refusal. "y" may only add another thing asked.
_MORE = re.compile(
    r"sin embargo|no obstante|\bpero\b|\baunque\b|\bs[oó]lo\b|únicamente|solamente|\bsino\b|"
    r"se limita|\bexcepto\b|\bsalvo\b|aun así|en cambio|\bmientras\b|ya que|\bporque\b|\bpues\b|"
    r"\bsi bien\b|\b(?:más|otro|otra|otros|otras)\b[^.]*\bque\b|[;:]|,(?!\s*ni\b)|\s[-–—]\s|"
    r"\((?![A-Za-z-]{1,10}\))|—|–|\be\s+|"
    r"\by\s+(?!(?:qué|quién|quiénes|cómo|cuál|cuáles|cuándo|dónde|por qué|para qué)\b)",
    re.IGNORECASE,
)
# A sentence also ends where the next one starts without a space.
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+|\n+|(?<=[.!?])(?=[A-ZÁÉÍÓÚÑ¿¡])")
_MARKER_RUN = re.compile(r"(?:\s*,?\s*\[\d{1,3}(?:\s*,\s*\d{1,3})*\])+")
_EMPHASIS = re.compile(r"[*_]+")
RefusalClass = Literal["answered", "abstention", "partial"]


def strip_source_footer(answer: str) -> str:
    """The answer without a trailing list of source files; anything doubtful is kept."""
    matches = list(_FOOTER.finditer(answer))
    if not matches:
        return answer
    start = matches[-1].start()
    first, *rest = answer[start:].strip().split("\n")
    lines = [line for line in rest if line.strip()]
    if _REFERENCE_WORDS.sub("", _FOOTER.sub("", first, count=1)):
        return answer
    if not all(_ITEM.match(line) and _FILE.search(line) for line in lines):
        return answer
    if not lines and not _FILE.search(first):
        return answer
    body = answer[:start].rstrip()
    return body or answer


def strip_citation_markers(answer: str, blocks: int) -> str:
    """The answer without the markers that point to retrieved blocks; anything else is kept."""

    def drop(match: re.Match[str]) -> str:
        ranks = [int(number) for number in re.findall(r"\d+", match.group(0))]
        return "" if all(1 <= rank <= blocks for rank in ranks) else match.group(0)

    return _MARKER.sub(drop, answer)


def classify_refusal(answer: str) -> RefusalClass:
    """Answered, only saying that the material lacks it, or saying so and something more.

    In doubt it is not an abstention: an abstention leaves the means, so it must add nothing.
    """
    text = _EMPHASIS.sub("", _MARKER_RUN.sub("", answer)).strip()
    opening = _OPENING.match(text)
    if not opening or _BARE_INFORMATION.match(text):
        return "answered"
    rest = _CANNOT.sub("", _APOLOGY.sub("", text)).strip()
    sentences = [part for part in _SENTENCE_END.split(rest) if part.strip(" .")]
    alone = (
        len(sentences) == 1
        and not _MORE.search(sentences[0])
        and _LACKS.match(text, opening.end()) is not None
    )
    return "abstention" if alone else "partial"


def is_abstention(answer: str) -> bool:
    return classify_refusal(answer) == "abstention"


def relevancy_question(question: str, history: list[dict[str, str]], standalone: str | None) -> str:
    """What the answer is compared with: for a follow-up, only its approved standalone form."""
    if not history:
        return question
    if standalone is None:
        raise ValueError("no approved standalone question")
    return standalone

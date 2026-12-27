"""Rule `refusal-2` (change `rag-evaluation-pipeline`), over archived answers of the fictitious set.

The classes of the corpus were labelled by reading each text, before the rule was written.
"""

import json
from pathlib import Path

import pytest

from tests.evaluation.judge.answers import classify_refusal, is_abstention
from tests.evaluation.judge.scoring import SCORING_SETTINGS

CORPUS = json.loads(
    (Path(__file__).resolve().parents[1] / "evaluation" / "refusal-corpus.json").read_text(
        encoding="utf-8"
    )
)


@pytest.mark.parametrize("item", CORPUS, ids=lambda item: f"{item['case_id']}-{item['class']}")
def test_every_archived_answer_gets_its_reviewed_class(item: dict[str, str]) -> None:
    assert classify_refusal(item["text"]) == item["class"]


def test_the_corpus_holds_every_class() -> None:
    assert {item["class"] for item in CORPUS} == {"answered", "abstention", "partial"}


@pytest.mark.parametrize(
    "answer",
    [
        "No, un índice no ordena la tabla: guarda una estructura aparte [1].",
        "No es posible garantizar a la vez las tres propiedades [2].",
        "Una red no necesita etiquetas para agrupar datos.",
        "El texto plano no ofrece cifrado [1].",
        "El contenido duplicado no incluye una clave propia.",
        "La información no se pierde porque el registro se escribe antes [1].",
        "El material indica que un índice hash no sirve para rangos [1].",
    ],
)
def test_a_negation_that_is_content_leaves_the_answer_answered(answer: str) -> None:
    assert classify_refusal(answer) == "answered"


@pytest.mark.parametrize(
    "answer",
    [
        "El material no contiene ese dato, pero explica que el índice acelera las búsquedas.",
        "El material no contiene ese dato y explica solo la normalización.",
        "El material no contiene ese dato, ya que trata de otra época.",
        "El material no contiene ese dato, el índice acelera las búsquedas.",
        "El material no contiene ese dato.\nEl índice acelera las búsquedas [1].",
    ],
)
def test_when_more_is_said_it_is_never_an_abstention(answer: str) -> None:
    assert classify_refusal(answer) == "partial"
    assert not is_abstention(answer)


def test_an_unknown_wording_stays_answered() -> None:
    assert classify_refusal("De eso no se dice nada en los apuntes.") == "answered"


def test_the_rules_are_part_of_the_metric_settings() -> None:
    assert SCORING_SETTINGS["abstention_rule"] == "refusal-2"
    assert SCORING_SETTINGS["unusable_retries"] == 1


# Adversarial review of 2026-12-26: content that must not leave the means.
@pytest.mark.parametrize(
    "answer",
    [
        "El material no contiene la fecha, por lo que no puedo responder con exactitud pero sí "
        "que TCP usa un saludo de tres pasos [1].",
        "El material no contiene el año exacto, por lo que no se puede responder con precisión, "
        "aunque indica que TCP usa un saludo de tres pasos",
        "El material no menciona el puerto de HTTPS y HTTP usa el puerto 80 [1].",
        "El material no explica el algoritmo de Dijkstra que calcula caminos mínimos en grafos "
        "con pesos positivos [1].",
        "El material no contiene datos sobre HTTPS (HTTP usa el puerto 80) [1].",
        "El material no contiene datos sobre HTTPS - HTTP usa el puerto 80 [1].",
        "El material no contiene datos sobre HTTPS si bien HTTP usa el puerto 80 [1].",
        "El material no contiene esa información.El protocolo TCP garantiza la entrega [1].",
        "El material no especifica más protocolos que TCP y UDP [1].",
        "El material no menciona otro campo que la clave primaria para identificar filas [1].",
        "La información no contiene datos personales una vez anonimizada [1].",
        "La información no contiene detalles identificativos tras la seudonimización [1].",
        "El material no ofrece resistencia a la corrosión [1].",
    ],
)
def test_content_behind_a_refusal_wording_is_never_an_abstention(answer: str) -> None:
    assert classify_refusal(answer) != "abstention"


# Second pass of the same review.
@pytest.mark.parametrize(
    "answer",
    [
        "El material no contiene información sobre el puerto de HTTPS (443).",
        "El material no contiene información sobre el puerto—es el 443—.",
        "El material no contiene información sobre el puerto de HTTPS e HTTP usa el 80.",
    ],
)
def test_short_content_behind_a_refusal_wording_is_not_an_abstention(answer: str) -> None:
    assert classify_refusal(answer) != "abstention"


@pytest.mark.parametrize(
    "answer",
    [
        "El material no especifica cuándo se publicó la norma.",
        "El material no indica dónde se almacena la clave.",
        "El material no contiene nada sobre ese protocolo.",
        "El material no contiene la definición de grafo.",
        "El material no contiene información sobre ese tema, por lo que no puedo responder "
        "a tu pregunta con la información proporcionada en los documentos.",
    ],
)
def test_a_plain_refusal_in_other_words_is_an_abstention(answer: str) -> None:
    assert classify_refusal(answer) == "abstention"

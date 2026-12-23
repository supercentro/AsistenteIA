import pytest

from tests.evaluation.judge.answers import is_abstention, strip_source_footer

BODY = "El sobreajuste memoriza los datos [1].\n\nSe corrige con regularización [2]."


@pytest.mark.parametrize(
    "footer",
    [
        "Fuente: ia-unidad-2.md, página 1.",
        "**Fuente:** ia-unidad-1.md, página 1.",
        "Fuente: *bd-unidad-2.md*, página 1.",
        "Fuente: [3] bd-unidad-1.md, página 1.",
        "Fuentes:\n*   [ia-unidad-1.md]",
        "Fuentes:\n* [hist-unidad-1.md], página 1.\n* [hist-unidad-4.md], página 1.",
    ],
)
def test_a_trailing_source_footer_is_removed(footer: str) -> None:
    assert strip_source_footer(f"{BODY}\n\n{footer}") == BODY


@pytest.mark.parametrize(
    "answer",
    [
        BODY,
        "Fuente: la energía del sol, según el apunte.",
        "Fuente: apunte.md\n\nAdemás, la regularización ayuda.",
        "Fuentes:\n* [a.md]\nEsto último es una afirmación más.",
        "Fuente: a.md, página 1.",
        f"{BODY}\n\nFuente: a.md, y además todo modelo memoriza.",
        f"{BODY}\n\nFuentes: siempre falla.\n* [a.md]",
    ],
)
def test_anything_else_is_kept(answer: str) -> None:
    assert strip_source_footer(answer) == answer


@pytest.mark.parametrize(
    "answer",
    [
        "El material proporcionado no contiene información sobre eso.",
        "El contexto proporcionado no contiene información sobre los pesos [1].",
        "La información proporcionada en el contexto no menciona la suspensión.",
        "**El material** no incluye ese dato.",
    ],
)
def test_an_answer_that_opens_by_saying_the_material_lacks_it_is_an_abstention(
    answer: str,
) -> None:
    assert is_abstention(answer)


@pytest.mark.parametrize(
    "answer",
    [
        BODY,
        "Se usan redes convolucionales. El material no contiene más detalles.",
        "Sobre 1812, la información proporcionada no contiene detalles.",
    ],
)
def test_a_partial_answer_is_not_an_abstention(answer: str) -> None:
    assert not is_abstention(answer)

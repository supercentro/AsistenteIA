"""Which statements of an answer are attached to each cited rank (design D3 of the change
`source-attribution-offline-evaluation`), checked on real answers of the six stage B runs."""

from tests.evaluation.source_review.statements import attach_statements

# `brief`, ans-hi05: the marker follows the full stop of a refusal.
BRIEF_REFUSAL = (
    "La información proporcionada no contiene detalles sobre quién gobernó en los años veinte "
    "tras suspender la Constitución. [1, 2, 3, 4, 5]"
)
# `detailed`, ans-ia01: a sentence, a lead-in, numbered items and a closing paragraph.
DETAILED_LIST = (
    "Cuando un modelo recibe ejemplos que incluyen la respuesta correcta, el proceso se denomina "
    "**aprendizaje supervisado** [2]. El funcionamiento y la lógica detrás de este aprendizaje "
    "siguen estos pasos:\n\n"
    "1.  **Recepción de datos etiquetados:** El algoritmo recibe pares de información que "
    "consisten en una entrada y su salida esperada (la etiqueta correcta) [2].\n"
    "2.  **Ajuste de parámetros:** A partir de estos ejemplos, el algoritmo ajusta sus parámetros "
    "[2].\n\n"
    "Es importante notar que se debe evitar el **sobreajuste**, que ocurre cuando el modelo "
    "memoriza el ruido. Esto se identifica cuando el error de entrenamiento es bajo. Se mitiga "
    "con regularización [3]."
)
# Baseline ans-hi04: two sentences, markers before the full stop, then a `Fuentes:` section.
WITH_SOURCES_SECTION = (
    "Al terminar el siglo XIX se perdieron los territorios de Cuba, Puerto Rico y las Filipinas. "
    "Esta derrota provocó una profunda crisis moral [2]. Además, Joaquín Costa criticó el "
    "caciquismo [1].\n\nFuentes:\n* [hist-unidad-1.md], página 1.\n* [hist-unidad-4.md], página 1."
)
# step_by_step ans-ia08: the trailer line itself holds a marker.
TRAILER_MARKER = "La red reduce el número de parámetros [1].\n\nFuente: [2] ia-unidad-2.md"


def test_a_marker_after_the_full_stop_attaches_to_that_sentence_and_every_rank_of_the_marker() -> (
    None
):
    attached = attach_statements(BRIEF_REFUSAL, 5)

    assert sorted(attached) == [1, 2, 3, 4, 5]
    assert attached[3].statements == (BRIEF_REFUSAL,)
    assert attached[3].co_ranks == (1, 2, 4, 5)


def test_a_marker_at_the_end_of_a_paragraph_with_several_sentences_attaches_to_all_of_them() -> (
    None
):
    attached = attach_statements(DETAILED_LIST, 3)

    closing = attached[3].statements
    assert len(closing) == 3
    assert closing[0].startswith("Es importante notar")
    assert closing[2].endswith("regularización [3].")


def test_a_marker_inside_a_sentence_attaches_to_that_sentence_only() -> None:
    attached = attach_statements(DETAILED_LIST, 3)

    assert attached[2].statements[0].startswith("Cuando un modelo recibe")
    assert not any(s.startswith("El funcionamiento") for s in attached[2].statements)


def test_list_items_are_statements_of_their_own() -> None:
    attached = attach_statements(DETAILED_LIST, 3)

    items = [s for s in attached[2].statements if s.startswith("**Recepción")]
    assert len(items) == 1
    assert any(s.startswith("**Ajuste de parámetros") for s in attached[2].statements)


def test_a_sources_section_is_not_a_statement_and_its_markers_are_ignored() -> None:
    attached = attach_statements(WITH_SOURCES_SECTION, 2)

    assert sorted(attached) == [1, 2]
    for attachment in attached.values():
        assert all("Fuentes" not in s and "hist-unidad" not in s for s in attachment.statements)
    assert attached[2].statements == ("Esta derrota provocó una profunda crisis moral [2].",)


def test_a_rank_named_only_in_a_sources_line_has_no_statement() -> None:
    attached = attach_statements(TRAILER_MARKER, 2)

    assert attached[1].statements == ("La red reduce el número de parámetros [1].",)
    assert 2 not in attached


def test_abbreviations_and_initials_do_not_end_a_sentence() -> None:
    answer = "Ocurrió en el s. XIX, según el cap. 3 y la pág. 4 etc. y más [1].\n\nOtra frase [2]."

    attached = attach_statements(answer, 2)

    assert attached[1].statements == (
        "Ocurrió en el s. XIX, según el cap. 3 y la pág. 4 etc. y más [1].",
    )
    assert attached[2].statements == ("Otra frase [2].",)


def test_markers_outside_the_retrieved_blocks_are_ignored() -> None:
    attached = attach_statements("Dice algo [1] y otra cosa [7].", 3)

    assert sorted(attached) == [1]


def test_an_answer_without_markers_attaches_nothing() -> None:
    assert attach_statements("No hay fuentes.", 3) == {}


def test_a_range_or_a_malformed_marker_is_not_a_citation() -> None:
    assert attach_statements("Mira [1-3] y [ 2 ] y [a].", 5) == {}


def test_a_body_line_that_starts_with_the_word_fuente_is_not_a_sources_section() -> None:
    answer = "Fuente de datos abierta, según el material [1].\n\nSegundo párrafo con otra idea [2]."

    attached = attach_statements(answer, 2)

    assert sorted(attached) == [1, 2]
    assert attached[1].statements == ("Fuente de datos abierta, según el material [1].",)


def test_a_bold_sources_header_with_the_colon_inside_the_bold_cuts_the_answer() -> None:
    attached = attach_statements("Algo dicho [1].\n\n**Fuente:** ia-unidad-1.md [2]", 2)

    assert sorted(attached) == [1]


def test_a_block_final_marker_skips_the_sentences_that_cite_only_other_ranks() -> None:
    # Baseline repeat, ans-hi04: the last marker names rank 1, the middle sentence names rank 2.
    attached = attach_statements(WITH_SOURCES_SECTION, 2)

    assert attached[1].statements == (
        "Al terminar el siglo XIX se perdieron los territorios de Cuba, Puerto Rico y las "
        "Filipinas.",
        "Además, Joaquín Costa criticó el caciquismo [1].",
    )
    assert attached[2].statements == ("Esta derrota provocó una profunda crisis moral [2].",)


def test_a_block_final_marker_keeps_the_sentences_that_name_its_rank_or_no_rank() -> None:
    answer = "Uno sin marca. Dos con marca [1]. Tres con otra marca [2]. Cuatro final [1, 3]."

    attached = attach_statements(answer, 3)

    assert attached[1].statements == (
        "Uno sin marca.",
        "Dos con marca [1].",
        "Cuatro final [1, 3].",
    )
    assert attached[3].statements == ("Uno sin marca.", "Cuatro final [1, 3].")
    assert attached[2].statements == ("Tres con otra marca [2].",)


def test_a_marker_outside_the_blocks_does_not_exclude_a_sentence() -> None:
    attached = attach_statements("Uno [9]. Dos final [1].", 2)

    assert attached[1].statements == ("Uno [9].", "Dos final [1].")

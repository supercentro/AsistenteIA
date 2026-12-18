"""`approve-student` and `revoke-student`: parsing and rules, with a fake repository (change
`activity-student-eligibility`, task 2.2). Fictitious emails only."""

import io
import uuid
from collections.abc import Collection

import pytest

from app.cli import build_parser
from app.services.student_eligibility_service import (
    MAX_BATCH,
    MAX_INPUT_CHARS,
    EligibilityRefused,
    StudentEligibilityService,
    normalise_single,
    parse_batch,
    read_batch,
)

STUDENT_A = "a@example.com"
STUDENT_B = "b@example.com"
TEACHER = "t@example.com"


class FakeRepository:
    """Students are the accounts it was built with; `eligible` is the set the operator approved."""

    def __init__(self, students: dict[str, uuid.UUID], eligible: set[uuid.UUID] | None = None):
        self.students = students
        self.eligible = eligible or set()
        self.calls: list[str] = []

    def students_by_email(self, emails: Collection[str]) -> dict[str, uuid.UUID]:
        return {email: self.students[email] for email in emails if email in self.students}

    def approve(self, student_ids: Collection[uuid.UUID]) -> int:
        self.calls.append("approve")
        added = set(student_ids) - self.eligible
        self.eligible |= added
        return len(added)

    def revoke(self, student_ids: Collection[uuid.UUID]) -> int:
        self.calls.append("revoke")
        removed = set(student_ids) & self.eligible
        self.eligible -= removed
        return len(removed)


@pytest.fixture
def repository() -> FakeRepository:
    return FakeRepository({STUDENT_A: uuid.uuid4(), STUDENT_B: uuid.uuid4()})


def test_a_batch_skips_blank_lines_and_keeps_the_line_numbers() -> None:
    assert parse_batch(f"{STUDENT_A}\n\n  \n{STUDENT_B}\n") == [(1, STUDENT_A), (4, STUDENT_B)]


def test_a_batch_normalises_case_and_drops_duplicates() -> None:
    assert parse_batch("A@Example.com\na@example.com\r\n") == [(1, STUDENT_A)]


def test_a_batch_over_the_limit_is_refused_before_anything_else() -> None:
    lines = "\n".join(f"s{n}@example.com" for n in range(MAX_BATCH + 1))

    with pytest.raises(EligibilityRefused, match=str(MAX_BATCH)):
        parse_batch(lines)


def test_a_batch_at_the_limit_is_accepted() -> None:
    lines = "\n".join(f"s{n}@example.com" for n in range(MAX_BATCH))

    assert len(parse_batch(lines)) == MAX_BATCH


def test_an_empty_batch_is_refused() -> None:
    with pytest.raises(EligibilityRefused):
        parse_batch("\n \n")


def test_approving_reports_counts_and_repeating_changes_nothing(
    repository: FakeRepository,
) -> None:
    service = StudentEligibilityService(repository)

    first = service.approve([(1, STUDENT_A), (2, STUDENT_B)])
    second = service.approve([(1, STUDENT_A)])

    assert (first.changed, first.unchanged) == (2, 0)
    assert (second.changed, second.unchanged) == (0, 1)


def test_revoking_an_account_that_is_not_eligible_changes_nothing(
    repository: FakeRepository,
) -> None:
    service = StudentEligibilityService(repository)
    service.approve([(1, STUDENT_A)])

    result = service.revoke([(1, STUDENT_A), (2, STUDENT_B)])

    assert (result.changed, result.unchanged) == (1, 1)
    assert repository.eligible == set()


@pytest.mark.parametrize("wrong", ["unknown@example.com", TEACHER, "not-an-email"])
def test_one_wrong_line_refuses_the_whole_batch_and_names_only_its_number(
    repository: FakeRepository, wrong: str
) -> None:
    service = StudentEligibilityService(repository)

    with pytest.raises(EligibilityRefused) as refused:
        service.approve([(1, STUDENT_A), (2, wrong), (3, STUDENT_B)])

    assert refused.value.lines == (2,)
    assert repository.eligible == set()
    assert repository.calls == []  # nothing was written
    assert wrong not in str(refused.value)
    assert STUDENT_A not in str(refused.value)


def test_every_refusal_has_the_same_text(repository: FakeRepository) -> None:
    service = StudentEligibilityService(repository)
    texts = set()
    for wrong in ("unknown@example.com", TEACHER, "not-an-email"):
        with pytest.raises(EligibilityRefused) as refused:
            service.approve([(1, wrong)])
        texts.add(str(refused.value))

    assert len(texts) == 1


def test_the_two_commands_take_one_email_or_a_batch_and_never_both() -> None:
    parser = build_parser()
    for command in ("approve-student", "revoke-student"):
        assert parser.parse_args([command, "--email", STUDENT_A]).email == STUDENT_A
        assert parser.parse_args([command, "--emails-stdin"]).emails_stdin is True
        for bad in ([command], [command, "--email", STUDENT_A, "--emails-stdin"]):
            with pytest.raises(SystemExit):
                parser.parse_args(bad)


def test_the_parser_error_for_the_commands_does_not_print_a_typed_email(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit):
        build_parser().parse_args(["approve-student", "--email", STUDENT_A, "--unknown", TEACHER])

    assert STUDENT_A not in capsys.readouterr().err


# Finding F-3 of the independent review: strict parsing of the batch (spec scenarios "A batch with
# control characters or unusual line breaks" and "A batch larger than the limit in bytes").


def _refused_lines(text: str) -> tuple[int, ...]:
    service = StudentEligibilityService(
        FakeRepository({STUDENT_A: uuid.uuid4(), STUDENT_B: uuid.uuid4()})
    )
    with pytest.raises(EligibilityRefused) as caught:
        service.approve(parse_batch(text))
    return caught.value.lines


@pytest.mark.parametrize(
    "separator", ["\x0c", "\x85", "\u2028", "\u2029", "\x00", "\x0b", "\x1c", "\x1f", "\x7f"]
)
def test_a_line_with_a_control_or_unusual_separator_is_one_refused_line(separator: str) -> None:
    """Lines are numbered by the line feed only, so the numbers match the file."""
    text = f"{STUDENT_A}\n{STUDENT_B[0]}{separator}{STUDENT_B[1:]}\n{STUDENT_B}\n"

    assert _refused_lines(text) == (2,)


def test_a_separator_at_the_edge_of_a_line_is_not_trimmed_away() -> None:
    assert _refused_lines(f"{STUDENT_A}\n{STUDENT_B}\u2028\n") == (2,)
    assert _refused_lines(f"\x0c{STUDENT_A}\n") == (1,)


def test_lines_are_numbered_by_the_line_feed_and_a_carriage_return_is_ignored() -> None:
    assert parse_batch(f"{STUDENT_A}\r\n\r\n{STUDENT_B}\r\n") == [(1, STUDENT_A), (3, STUDENT_B)]
    assert parse_batch(f"  {STUDENT_A}\t\n") == [(1, STUDENT_A)]


def test_two_spellings_of_one_address_count_once() -> None:
    service = StudentEligibilityService(FakeRepository({STUDENT_A: uuid.uuid4()}))

    result = service.approve(parse_batch(f"{STUDENT_A}\n  A@EXAMPLE.COM \t\n{STUDENT_A}\n"))

    assert (result.changed, result.unchanged) == (1, 0)


class _Stream:
    """A standard input that records how much was asked of it and never has an end."""

    def __init__(self) -> None:
        self.asked: list[int] = []

    def read(self, size: int = -1) -> str:
        self.asked.append(size)
        assert size >= 0, "an unbounded read of the standard input"
        return "x" * size


def test_the_input_is_read_up_to_a_limit_and_a_larger_one_is_refused() -> None:
    stream = _Stream()

    with pytest.raises(EligibilityRefused, match="nothing was changed"):
        read_batch(stream)  # type: ignore[arg-type]

    assert len(stream.asked) == 1 and stream.asked[0] == MAX_INPUT_CHARS + 1


def test_a_full_batch_fits_in_the_limit() -> None:
    lines = "".join(f"{'a' * 64}{n:04}@{'d' * 60}.example.com\r\n" for n in range(MAX_BATCH))

    assert len(lines) <= MAX_INPUT_CHARS
    assert len(read_batch(io.StringIO(lines))) == MAX_BATCH


# Second review, N-2: the real standard input is a text stream, not a `StringIO`.


def test_input_that_is_not_utf8_is_refused_without_a_traceback() -> None:
    stream = io.TextIOWrapper(io.BytesIO(b"a@example.com\n\xff\xfe\n"), encoding="utf-8")

    with pytest.raises(EligibilityRefused, match="nothing was changed"):
        read_batch(stream)


def test_a_lone_carriage_return_ends_a_line_on_a_real_standard_input() -> None:
    """The text layer of the platform turns it into a line feed; the numbering follows the
    stream, as an editor does (the spec says so)."""
    stream = io.TextIOWrapper(io.BytesIO(b"a@example.com\rb@example.com\r\n"), encoding="utf-8")

    assert read_batch(stream) == [(1, STUDENT_A), (2, STUDENT_B)]


def test_a_single_email_is_normalised_like_a_line_of_a_batch() -> None:
    assert normalise_single("  A@Example.com\t") == STUDENT_A
    assert normalise_single("\x0cA@Example.com") == "\x0ca@example.com"  # refused later, as a line

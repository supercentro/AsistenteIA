"""Open risks of the learning signals, shown to exist.

Change `learning-difficulty-signals`, task 3.2. These tests pass **because the risks are real**.
None of them is accepted: see `docs/technical-debt.md`. Fictitious data only.
"""

from datetime import UTC, date, datetime

from app.services.signal_service import LearningSignalService
from tests.unit.test_signal_service import STUDENTS, SUBJECT, TEACHER, UNO, World, figures

FIRST_READ, NEXT_READ = date(2026, 3, 31), date(2026, 4, 7)
NEXT_WEEK = datetime(2026, 3, 31, 10, 0, tzinfo=UTC)


def read_on(world: World, today: date) -> dict[str, tuple[int, int]]:
    service = LearningSignalService(world, world, world, world, today=lambda: today)  # type: ignore[arg-type]
    return figures(service.get(TEACHER, SUBJECT))


def declare_next_week(world: World) -> None:
    """The last student, who had asked without a signal, declares in the following week."""
    world.turn(STUDENTS[10], "no entiendo este tema nuevo", UNO, when=NEXT_WEEK)


def test_open_risk_the_weekly_delta_is_one_student() -> None:
    world = World()
    world.crowd(5, 6, UNO)
    assert read_on(world, FIRST_READ) == {"Uno": (11, 5)}

    declare_next_week(world)

    assert read_on(world, FIRST_READ) == {"Uno": (11, 5)}  # control: the open week is not shown
    assert read_on(world, NEXT_READ) == {"Uno": (11, 6)}


def test_open_risk_a_row_that_disappears_reveals_a_change_of_one_student() -> None:
    world = World()
    world.crowd(6, 5, UNO)
    assert read_on(world, FIRST_READ) == {"Uno": (11, 6)}

    declare_next_week(world)

    assert read_on(world, NEXT_READ) == {}  # 11 asked, 7 with a signal: only four without

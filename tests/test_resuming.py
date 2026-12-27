"""Resuming an interrupted read. Never the network (rule 7).

The case these tests exist for happened on 2026-12-27: 200 perturbations read one at a time, a read
timed out around row 150, and every request already made was lost. So the tests ask the two questions
that matter after that -- is a finished step skipped on the next run, and is a FAILED step asked again
-- plus the one that keeps a half-written file from being read as a whole one.
"""

from pathlib import Path

from tcell_sim.resuming import answered_in, finish, note, partial_of, resume_from


def test_nothing_to_resume_from_is_not_an_error(tmp_path: Path):
    rows, asked = resume_from(tmp_path / "out.csv")
    assert rows == []
    assert asked == {}


def test_a_step_is_on_disk_before_the_next_one_is_asked(tmp_path: Path):
    out = tmp_path / "out.csv"
    note(out, [{"row": 1, "responders": 47}], "1", failed=False)
    rows, asked = resume_from(out)
    assert rows == [{"row": "1", "responders": "47"}]
    assert asked == {"1": True}


def test_a_step_that_found_nothing_is_still_recorded(tmp_path: Path):
    # This is the whole reason there are two files: no row, but the step was asked.
    out = tmp_path / "out.csv"
    note(out, [], "7", failed=False)
    rows, asked = resume_from(out)
    assert rows == []
    assert asked == {"7": True}


def test_a_failed_step_is_asked_again(tmp_path: Path):
    # A failure is not an answer. A timed-out request will probably not time out twice.
    out = tmp_path / "out.csv"
    note(out, [], "150", failed=True)
    _, asked = resume_from(out)
    assert asked == {"150": False}
    assert answered_in(asked) == set()


def test_answered_steps_are_the_ones_to_skip(tmp_path: Path):
    out = tmp_path / "out.csv"
    note(out, [{"row": 1, "responders": 3}], "1", failed=False)
    note(out, [], "2", failed=True)
    note(out, [{"row": 3, "responders": 0}], "3", failed=False)
    _, asked = resume_from(out)
    assert answered_in(asked) == {"1", "3"}


def test_the_final_name_is_not_worn_by_a_half_written_read(tmp_path: Path):
    # Nothing downstream should have to ask whether the file it found is complete.
    out = tmp_path / "out.csv"
    note(out, [{"row": 1, "responders": 3}], "1", failed=False)
    assert not out.exists()
    assert all(p.exists() for p in partial_of(out) if p.suffix == ".partial" or p.suffix == ".progress")


def test_finishing_removes_the_partial_files(tmp_path: Path):
    out = tmp_path / "out.csv"
    note(out, [{"row": 1, "responders": 3}], "1", failed=False)
    finish(out)
    assert not any(p.exists() for p in partial_of(out))


def test_finishing_a_read_that_never_started_is_harmless(tmp_path: Path):
    finish(tmp_path / "never.csv")


def test_a_missing_folder_is_created_for_the_partials(tmp_path: Path):
    out = tmp_path / "deep" / "down" / "out.csv"
    note(out, [{"row": 1, "responders": 3}], "1", failed=False)
    assert partial_of(out)[0].exists()

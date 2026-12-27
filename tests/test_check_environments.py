import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts" / "checks"))

from check_environments import VECOLI_PACKAGES, Probe, our_python, report, vecoli  # noqa: E402


def make_vecoli(root: Path, venv: bool = True, python: str = "python3.14", packages: int | None = None) -> Path:
    """A folder shaped like a vEcoli checkout, with or without its venv and with N packages in it."""
    root.mkdir(parents=True, exist_ok=True)
    (root / "pyproject.toml").write_text('requires-python = "==3.14.11"\n')
    if venv:
        (root / ".venv" / "bin").mkdir(parents=True)
        (root / ".venv" / "bin" / "python").write_text("")
        site = root / ".venv" / "lib" / python / "site-packages"
        site.mkdir(parents=True)
        for n in range(VECOLI_PACKAGES if packages is None else packages):
            (site / f"package{n}").mkdir()
    return root


def said(probes):
    out = io.StringIO()
    code = report(probes, out=out)
    return code, out.getvalue()


def test_a_missing_checkout_is_named_with_what_to_do(tmp_path):
    probes = vecoli(tmp_path / "nowhere")
    assert probes[0].found is False
    assert "git clone" in probes[0].detail


def test_a_checkout_without_a_venv_says_which_command_makes_one(tmp_path):
    probes = vecoli(make_vecoli(tmp_path / "vecoli", venv=False))
    venv = next(p for p in probes if "venv" in p.name)
    assert venv.found is False
    assert "uv sync" in venv.detail


def test_the_venv_python_is_checked_against_the_pin(tmp_path):
    probes = vecoli(make_vecoli(tmp_path / "vecoli"))
    assert next(p for p in probes if "3.14.11" in p.name).found is True


def test_a_venv_on_the_wrong_python_is_caught(tmp_path):
    # vEcoli pins ==3.14.11, so a venv built on 3.12 is not its environment even though it exists.
    probes = vecoli(make_vecoli(tmp_path / "vecoli", python="python3.12"))
    wrong = next(p for p in probes if "3.14.11" in p.name)
    assert wrong.found is False
    assert "python3.12" in wrong.detail


def test_nothing_about_vecoli_belongs_to_this_repository(tmp_path):
    # It has its own checkout and its own Python, so none of it may fail this repository's command.
    assert all(p.ours is False for p in vecoli(make_vecoli(tmp_path / "vecoli")))


def test_a_missing_outside_tool_is_reported_but_forgiven():
    code, text = said([Probe("nextflow", False, "not on PATH", ours=False)])
    assert code == 0, "not having cloned vEcoli yet is a state of the work, not a broken environment"
    assert "MISS" in text and "nextflow" in text


def test_a_missing_thing_of_ours_fails_the_command():
    code, _ = said([Probe("tcell-sim h5py", False, "run `uv sync`", ours=True)])
    assert code == 1


def test_everything_present_passes():
    code, text = said([Probe("a", True, "here", ours=True), Probe("b", True, "there")])
    assert code == 0
    assert "2/2 present" in text


def test_the_tally_separates_inside_from_outside():
    code, text = said(
        [
            Probe("ours", False, "broken", ours=True),
            Probe("theirs", False, "absent"),
            Probe("fine", True, "here", ours=True),
        ]
    )
    assert code == 1
    assert "1 missing here" in text and "1 missing outside" in text


def test_our_own_environment_is_whole_when_the_tests_run():
    # If this fails, the venv running the tests is not the one pyproject.toml describes.
    assert all(p.found for p in our_python())


def test_every_probe_explains_itself():
    for probe in our_python():
        assert probe.detail, f"{probe.name} says nothing about what was seen"


def test_a_venv_whose_packages_are_still_installing_is_not_ready(tmp_path):
    # Measured 2026-12-27: the .venv folder appears the moment `uv sync` starts, and the first version of
    # this check reported 7/7 while 293 packages were still downloading.
    probes = vecoli(make_vecoli(tmp_path / "vecoli", packages=0))
    half_done = next(p for p in probes if "packages" in p.name)
    assert half_done.found is False
    assert "unfinished or failed" in half_done.detail


def test_a_finished_install_is_ready(tmp_path):
    probes = vecoli(make_vecoli(tmp_path / "vecoli"))
    assert next(p for p in probes if "packages" in p.name).found is True

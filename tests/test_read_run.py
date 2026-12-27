"""Tests for the vEcoli run reader.

The fixtures are written here rather than copied from a real run: a Nextflow report is 3 MB, and
what this reader needs from it is six fields. Each test builds the smallest page that carries the
shape the reader depends on, so a change in that shape fails here instead of in a study.
"""

from __future__ import annotations

import io
import json
import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "studies" / "vecoli-reproduction"))

import read_run  # noqa: E402


def _validation_page(panels: list[tuple[str, list[tuple[float, float]]]]) -> str:
    """Build an Altair-style page with one scatter panel per published dataset."""
    datasets: dict[str, list[dict[str, float]]] = {}
    hconcat = []
    for name, points in panels:
        key = f"data-{name}"
        datasets[key] = [{name: x, "sim": y} for x, y in points]
        hconcat.append(
            {
                "layer": [
                    {
                        "data": {"name": key},
                        "mark": {"type": "point"},
                        "encoding": {
                            "x": {"field": name, "type": "quantitative"},
                            "y": {"field": "sim", "type": "quantitative"},
                        },
                        "title": f"Pearson r: 0.{len(points)}",
                    },
                    {
                        # the diagonal reference line: an x but no sim on y, so it is not a panel
                        "data": {"name": "data-diagonal"},
                        "mark": {"type": "line"},
                        "encoding": {
                            "x": {"field": "x", "type": "quantitative"},
                            "y": {"field": "x", "type": "quantitative"},
                        },
                    },
                ]
            }
        )
    datasets["data-diagonal"] = [{"x": 0.0}, {"x": 1.0}]
    spec = {"hconcat": hconcat, "datasets": datasets}
    return "<html><script>\n    var spec = " + json.dumps(spec) + ";\n</script></html>"


def _report_page(rows: list[dict[str, str]]) -> str:
    """Build a Nextflow report page carrying the trace rows given."""
    return "<html><script>\nwindow.data = " + json.dumps({"trace": rows}) + ";\n</script></html>"


def _row(**over: str) -> dict[str, str]:
    base = {
        "process": "runParca",
        "status": "COMPLETED",
        "exit": "0",
        "realtime": "1000",
        "peak_rss": str(2**30),
        "submit": "1000",
        "start": "1000",
        "complete": "3000",
    }
    base.update(over)
    return base


def test_validation_reads_one_fit_per_panel(tmp_path: Path) -> None:
    page = tmp_path / "v.html"
    page.write_text(
        _validation_page([("schmidt", [(1.0, 1.0), (2.0, 2.0), (3.0, 3.0)]), ("wisniewski", [(1.0, 2.0), (2.0, 1.0)])])
    )
    fits = read_run.validation(page)
    assert [f.dataset for f in fits] == ["schmidt", "wisniewski"]
    assert fits[0].n == 3


def test_validation_ignores_the_diagonal_line(tmp_path: Path) -> None:
    page = tmp_path / "v.html"
    page.write_text(_validation_page([("schmidt", [(1.0, 1.0), (2.0, 2.0)])]))
    assert len(read_run.validation(page)) == 1


def test_validation_recomputes_rather_than_reading_the_title(tmp_path: Path) -> None:
    # The title says 0.3 (three points); the points are a perfect correlation.
    page = tmp_path / "v.html"
    page.write_text(_validation_page([("schmidt", [(1.0, 1.0), (2.0, 2.0), (3.0, 3.0)])]))
    fit = read_run.validation(page)[0]
    assert fit.title == "Pearson r: 0.3"
    assert math.isclose(fit.pearson, 1.0)


def test_validation_without_a_spec_is_an_error(tmp_path: Path) -> None:
    page = tmp_path / "v.html"
    page.write_text("<html>nothing here</html>")
    with pytest.raises(ValueError):
        read_run.validation(page)


def test_pearson_matches_a_known_value() -> None:
    # A textbook anticorrelation, so a sign error cannot pass.
    assert math.isclose(read_run._pearson([1.0, 2.0, 3.0], [3.0, 2.0, 1.0]), -1.0)


def test_pearson_needs_both_axes_to_vary() -> None:
    with pytest.raises(ValueError):
        read_run._pearson([1.0, 1.0, 1.0], [1.0, 2.0, 3.0])


def test_tasks_survives_the_javascript_quote_escape(tmp_path: Path) -> None:
    # Nextflow writes the task's shell script into the report, escaping quotes the JavaScript way:
    # the file holds a literal backslash-apostrophe inside a JSON string, which JSON itself rejects.
    # The fixture is written by hand because json.dumps cannot produce invalid JSON.
    page = tmp_path / "r.html"
    row = _report_page([_row()]).replace('"process": "runParca"', r'"process": "cut -d\' \' -f1"')
    page.write_text(row)
    assert read_run.tasks(page)[0].process == "cut -d' ' -f1"


def test_tasks_converts_milliseconds_to_seconds(tmp_path: Path) -> None:
    page = tmp_path / "r.html"
    page.write_text(_report_page([_row(realtime="1823798")]))
    assert read_run.tasks(page)[0].seconds == pytest.approx(1823.798)


def test_tasks_without_trace_data_is_an_error(tmp_path: Path) -> None:
    page = tmp_path / "r.html"
    page.write_text("<html>no report</html>")
    with pytest.raises(ValueError):
        read_run.tasks(page)


def test_wall_clock_is_not_the_sum_of_the_tasks(tmp_path: Path) -> None:
    # Two tasks of 2 s each, run at the same time: the user waited 2 s, not 4.
    page = tmp_path / "r.html"
    page.write_text(
        _report_page(
            [
                _row(submit="1000", complete="3000", realtime="2000"),
                _row(submit="1000", complete="3000", realtime="2000"),
            ]
        )
    )
    assert read_run.wall_clock(page) == pytest.approx(2.0)


def test_report_is_zero_when_every_task_completed(tmp_path: Path) -> None:
    out = io.StringIO()
    code = read_run.report([], read_run.tasks(_written(tmp_path, [_row()])), 100.0, out=out)
    assert code == 0
    assert "none" in out.getvalue()


def test_report_is_one_when_a_task_failed(tmp_path: Path) -> None:
    out = io.StringIO()
    rows = [_row(), _row(process="sim_gen_1", status="FAILED", exit="137")]
    code = read_run.report([], read_run.tasks(_written(tmp_path, rows)), 100.0, out=out)
    assert code == 1
    assert "sim_gen_1" in out.getvalue()


def test_report_is_one_when_a_task_completed_with_a_bad_exit_code(tmp_path: Path) -> None:
    # Nextflow can mark a task COMPLETED while the command inside it exited non-zero.
    out = io.StringIO()
    code = read_run.report([], read_run.tasks(_written(tmp_path, [_row(exit="1")])), 100.0, out=out)
    assert code == 1


def test_report_names_the_task_the_peak_was_measured_on(tmp_path: Path) -> None:
    out = io.StringIO()
    rows = [_row(process="small", peak_rss="1000"), _row(process="runParca", peak_rss=str(4 * 2**30))]
    read_run.report([], read_run.tasks(_written(tmp_path, rows)), 100.0, out=out)
    assert "runParca" in out.getvalue()
    assert "4.00 GiB" in out.getvalue()


def test_report_writes_where_it_is_told_not_to_stdout(tmp_path: Path) -> None:
    # A default of sys.stdout would bind at import and ignore this.
    out = io.StringIO()
    read_run.report([], read_run.tasks(_written(tmp_path, [_row()])), 100.0, out=out)
    assert out.getvalue() != ""


def test_main_reads_both_files_and_returns_zero(tmp_path: Path) -> None:
    validation = tmp_path / "v.html"
    validation.write_text(_validation_page([("schmidt", [(1.0, 1.0), (2.0, 2.0)])]))
    report = _written(tmp_path, [_row()])
    assert read_run.main([str(validation), str(report)]) == 0


def _written(tmp_path: Path, rows: list[dict[str, str]]) -> Path:
    page = tmp_path / "r.html"
    page.write_text(_report_page(rows))
    return page


def test_overlap_adds_tasks_that_run_at_the_same_time(tmp_path: Path) -> None:
    # Two 1 GiB tasks in the same window: the machine had to hold 2 GiB, not 1.
    rows = [
        _row(start="1000", complete="3000", peak_rss=str(2**30)),
        _row(start="2000", complete="4000", peak_rss=str(2**30)),
    ]
    assert read_run._overlap(read_run.tasks(_written(tmp_path, rows))) == 2 * 2**30


def test_overlap_does_not_add_tasks_that_never_met(tmp_path: Path) -> None:
    rows = [
        _row(start="1000", complete="2000", peak_rss=str(2**30)),
        _row(start="3000", complete="4000", peak_rss=str(2**30)),
    ]
    assert read_run._overlap(read_run.tasks(_written(tmp_path, rows))) == 2**30


def test_overlap_of_nothing_is_nothing() -> None:
    assert read_run._overlap([]) == 0

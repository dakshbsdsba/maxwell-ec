"""Tests for the terminal progress bar."""

import io

from maxwell_ec.progress import ProgressBar, format_duration, render_bar


def test_format_duration():
    assert format_duration(0.0) == "00:00"
    assert format_duration(65.0) == "01:05"
    assert format_duration(3661.0) == "01:01:01"
    assert format_duration(-1.0) == "--:--"
    assert format_duration(float("inf")) == "--:--"


def test_render_bar_fills_in_proportion():
    assert render_bar(0, 10, 10) == "----------"
    assert render_bar(5, 10, 10) == "#####-----"
    assert render_bar(10, 10, 10) == "##########"
    assert render_bar(20, 10, 10) == "##########"


def test_progress_bar_writes_updates_and_close():
    stream = io.StringIO()
    bar = ProgressBar(10, "Test", stream=stream, interactive=False)
    bar.update(5)
    bar.close()
    text = stream.getvalue()
    assert "Test" in text
    assert "50%" in text
    assert "100%" in text
    assert "ETA" in text


def test_progress_bar_rejects_empty_total():
    try:
        ProgressBar(0, "Test")
    except ValueError as exc:
        assert "positive" in str(exc)
    else:
        raise AssertionError("expected ValueError")

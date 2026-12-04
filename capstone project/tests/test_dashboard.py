from pathlib import Path

import pytest


def test_dashboard_recovery_button_flow(tmp_path, monkeypatch):
    streamlit = pytest.importorskip("streamlit.testing.v1")
    monkeypatch.setenv("PIPELINE_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("PIPELINE_MODE", "fixture")
    monkeypatch.setenv("RECOVERY_WRITES_ENABLED", "true")
    app_file = Path(__file__).resolve().parents[1] / "app.py"
    app = streamlit.AppTest.from_file(str(app_file), default_timeout=30).run()
    assert not app.exception
    assert app.metric[1].value == "2,000"

    def click(label):
        next(button for button in app.button if button.label == label).click()
        app.run()
        assert not app.exception

    click("Start Investigation")
    assert any("SHJ-20261201 is absent" in str(item.value) for item in app.markdown)
    click("Approve")
    assert app.metric[1].value == "3,000"
    click("Retry approved operation")
    assert app.metric[1].value == "3,000"

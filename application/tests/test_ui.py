from pathlib import Path
from streamlit.testing.v1 import AppTest


def test_login_page_starts_without_connecting_to_mysql():
    path = Path(__file__).resolve().parents[1] / 'app.py'
    app = AppTest.from_file(str(path), default_timeout=30).run()
    assert not app.exception
    assert not app.error
    assert app.text_input(key='login_email')
    assert app.text_input(key='login_password')
    assert any(b.label == 'Open workspace' for b in app.button)
    assert not app.radio
    assert 'workspace' not in app.session_state

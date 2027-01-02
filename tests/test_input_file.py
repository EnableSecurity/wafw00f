"""Tests for ``--input-file`` validation and read errors."""

import json
import sys

import pytest

import wafw00f.main as main_mod


@pytest.fixture
def scanned(monkeypatch):
    """Replace ``WAFW00F`` with a stub that records the targets it gets."""
    calls = []

    class FakeWAF:
        def __init__(self, target, **kwargs):
            calls.append(target)
            self.rq = object()
            self.requestnumber = 1
            self.wafdetections = {}

        def identwaf(self, findall=False):
            return [], None

        def genericdetect(self):
            return False

    monkeypatch.setattr(main_mod, 'WAFW00F', FakeWAF)
    return calls


def _run_main(monkeypatch, args):
    monkeypatch.setattr(sys, 'argv', ['wafw00f', '--no-colors', *args])
    main_mod.main()


def test_valid_json_input_is_scanned(tmp_path, monkeypatch, scanned):
    path = tmp_path / 'urls.json'
    path.write_text(
        json.dumps([{'url': 'https://example.com'}, {'url': 'http://plain.test/'}]),
        encoding='utf-8',
    )

    _run_main(monkeypatch, ['-i', str(path)])

    assert scanned == ['https://example.com', 'http://plain.test/']


def test_valid_csv_input_is_scanned(tmp_path, monkeypatch, scanned):
    path = tmp_path / 'urls.csv'
    path.write_text('url,note\nexample.com,x\n', encoding='utf-8')

    _run_main(monkeypatch, ['-i', str(path)])

    assert scanned == ['https://example.com']


def test_malformed_json_syntax_is_reported(tmp_path, monkeypatch, scanned, caplog):
    path = tmp_path / 'bad.json'
    path.write_text('{not json', encoding='utf-8')

    with pytest.raises(SystemExit) as excinfo:
        _run_main(monkeypatch, ['-i', str(path)])

    assert excinfo.value.code == 1
    assert scanned == []
    assert 'did not contain well-formed JSON' in caplog.text


@pytest.mark.parametrize(
    'content',
    [
        pytest.param({'url': 'https://example.com'}, id='object'),
        pytest.param([{'link': 'https://example.com'}], id='missing-url'),
        pytest.param([{'url': 5}], id='non-string-url'),
        pytest.param('https://example.com', id='string'),
    ],
)
def test_json_input_without_url_elements_is_reported(
    tmp_path, monkeypatch, scanned, caplog, content
):
    path = tmp_path / 'urls.json'
    path.write_text(json.dumps(content), encoding='utf-8')

    with pytest.raises(SystemExit) as excinfo:
        _run_main(monkeypatch, ['-i', str(path)])

    assert excinfo.value.code == 1
    assert scanned == []
    assert 'must contain a list of objects with a "url" element' in caplog.text


def test_csv_input_without_url_column_is_reported(
    tmp_path, monkeypatch, scanned, caplog
):
    path = tmp_path / 'urls.csv'
    path.write_text('hostname,note\nexample.com,x\n', encoding='utf-8')

    with pytest.raises(SystemExit) as excinfo:
        _run_main(monkeypatch, ['-i', str(path)])

    assert excinfo.value.code == 1
    assert scanned == []
    assert 'must contain a "url" column' in caplog.text


def test_unreadable_input_is_reported(tmp_path, monkeypatch, scanned, caplog):
    with pytest.raises(SystemExit) as excinfo:
        _run_main(monkeypatch, ['-i', str(tmp_path)])

    assert excinfo.value.code == 1
    assert scanned == []
    assert 'could not be read. No targets loaded.' in caplog.text

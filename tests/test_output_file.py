"""Tests for the --output file handling in the command line entry point."""

import io
import json
import sys

import pytest
import responses

from wafw00f.main import _open_output, _resolve_output_format, _write_results, main as wafw00f_main


def _run_stdout_command(monkeypatch, args, stdout):
    monkeypatch.setattr(sys, 'argv', ['wafw00f'] + list(args))
    monkeypatch.setattr(sys, '__stdout__', stdout)
    monkeypatch.setattr(sys, 'stdout', stdout)


class TestOpenOutput:
    """Tests for _open_output."""

    def test_writes_to_an_existing_directory(self, tmp_path):
        """Verify a writable path is opened and usable."""
        outfile = _open_output(str(tmp_path / 'report.csv'))
        try:
            outfile.write('data')
        finally:
            outfile.close()
        assert (tmp_path / 'report.csv').read_text() == 'data'

    def test_missing_directory_is_an_error(self):
        """Verify a missing directory exits instead of raising a traceback."""
        with pytest.raises(SystemExit) as excinfo:
            _open_output('/nonexistent-report-dir/report.csv')
        assert excinfo.value.code == 1


class TestStdoutListAndVersion:
    """--list and --version should not be silenced by -o -."""

    def test_list_is_printed_with_stdout_output(self, monkeypatch):
        stdout = io.StringIO()
        _run_stdout_command(monkeypatch, ['--list', '-o', '-'], stdout)

        with pytest.raises(SystemExit) as excinfo:
            wafw00f_main()

        assert excinfo.value.code == 0
        assert 'Can test for these WAFs' in stdout.getvalue()

    def test_version_is_printed_with_stdout_output(self, monkeypatch):
        stdout = io.StringIO()
        _run_stdout_command(monkeypatch, ['--version', '-o', '-'], stdout)

        wafw00f_main()

        assert 'The version of WAFW00F' in stdout.getvalue()


def test_forced_format_wins_over_extension():
    assert _resolve_output_format('report.json', 'csv') == 'csv'
    assert _resolve_output_format('report.csv', 'json') == 'json'
    assert _resolve_output_format('-', 'json') == 'json'


def test_extension_used_when_no_format_forced():
    assert _resolve_output_format('report.json') == 'json'
    assert _resolve_output_format('report.csv') == 'csv'
    assert _resolve_output_format('report.txt') == 'text'
    assert _resolve_output_format('-') == 'text'


def test_write_results_json():
    out = io.StringIO()
    _write_results([{'url': 'example.com'}], 'json', out)
    assert json.loads(out.getvalue()) == [{'url': 'example.com'}]


def test_write_results_csv():
    out = io.StringIO()
    _write_results([{'url': 'example.com', 'found': True}], 'csv', out)
    lines = out.getvalue().splitlines()
    assert lines[0] == 'url,found'
    assert lines[1] == 'example.com,True'


def test_write_results_csv_follows_the_header():
    """Records with another key order must not shift the columns."""
    out = io.StringIO()
    _write_results([{'url': 'a', 'found': True}, {'found': False, 'url': 'b'}], 'csv', out)
    assert out.getvalue().splitlines() == ['url,found', 'a,True', 'b,False']


def test_unknown_format_rejected_early(monkeypatch, capsys):
    monkeypatch.setattr(sys, 'argv', ['wafw00f', '-f', 'yaml', 'https://example.com'])
    with pytest.raises(SystemExit) as excinfo:
        wafw00f_main()
    assert excinfo.value.code == 2
    assert 'Invalid output format: yaml' in capsys.readouterr().err


@responses.activate
def test_report_is_written_without_results(monkeypatch, tmp_path):
    """A scan where no site responds replaces an old report with an empty one."""
    report = tmp_path / 'report.json'
    report.write_text('[{"url": "old"}]')
    monkeypatch.setattr(sys, 'argv', ['wafw00f', '-o', str(report), 'https://down.example.com'])
    wafw00f_main()
    assert json.loads(report.read_text()) == []

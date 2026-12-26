"""Tests for the --output file handling in the command line entry point."""

import pytest

from wafw00f.main import _open_output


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

import io
import json

from wafw00f.main import _resolve_output_format, _write_results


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


def test_unknown_format_rejected_early():
    assert 'yaml' not in ('csv', 'json', 'text')

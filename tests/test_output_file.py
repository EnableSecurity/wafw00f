"""Tests for the --output file handling in the command line entry point."""

import io
import sys

import pytest

from wafw00f.main import _open_output, main as wafw00f_main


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

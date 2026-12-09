"""Tests for target handling and option parsing in the command line entry point."""

import json
import sys

import pytest
import responses

from wafw00f.lib.asciiarts import Color
from wafw00f.main import main

CLOUDFLARE = 'Cloudflare (Cloudflare Inc.)'


def run(monkeypatch, argv):
    monkeypatch.setattr(sys, 'argv', ['wafw00f'] + argv)
    main()


def checked(capsys):
    return [
        line.split('Checking ', 1)[1]
        for line in capsys.readouterr().out.splitlines()
        if '[*] Checking ' in line
    ]


class TestSchemeDetection:
    """A host that merely starts with "http" still needs a scheme."""

    @responses.activate
    @pytest.mark.parametrize('host', ['httpbin.org', 'http.example.com'])
    def test_host_starting_with_http_gets_a_scheme(self, monkeypatch, capsys, host):
        responses.add(responses.GET, f'https://{host}', body='ok', status=200)
        run(monkeypatch, [host])
        assert checked(capsys) == [f'https://{host}']
        assert 'appears to be down' not in capsys.readouterr().err

    @responses.activate
    def test_uppercase_scheme_is_kept(self, monkeypatch, capsys):
        responses.add(responses.GET, 'HTTP://example.com/', body='ok', status=200)
        run(monkeypatch, ['HTTP://example.com/'])
        assert checked(capsys) == ['HTTP://example.com/']


class TestInputFile:
    @responses.activate
    def test_blank_lines_and_comments_are_not_targets(self, monkeypatch, capsys, tmp_path):
        responses.add(responses.GET, 'https://a.example/', body='ok', status=200)
        responses.add(responses.GET, 'https://b.example/', body='ok', status=200)
        targets = tmp_path / 'targets.txt'
        targets.write_text('https://a.example/\n\n   \n# skipped\n  https://b.example/  \n')
        run(monkeypatch, ['-i', str(targets)])
        assert checked(capsys) == ['https://a.example/', 'https://b.example/']

    @responses.activate
    def test_json_list_of_plain_strings(self, monkeypatch, capsys, tmp_path):
        responses.add(responses.GET, 'https://a.example/', body='ok', status=200)
        targets = tmp_path / 'targets.json'
        targets.write_text(json.dumps(['https://a.example/']))
        run(monkeypatch, ['-i', str(targets)])
        assert checked(capsys) == ['https://a.example/']


class TestTestOption:
    @responses.activate
    def test_every_target_is_tested(self, monkeypatch, capsys):
        for host in ('a.example', 'b.example'):
            responses.add(
                responses.GET, f'https://{host}/', body='ok', status=200,
                headers={'Server': 'cloudflare'},
            )
        run(monkeypatch, ['-t', CLOUDFLARE, 'https://a.example/', 'https://b.example/'])
        out = capsys.readouterr().out
        assert out.count('is behind') == 2

    @responses.activate
    def test_unknown_waf_name_stops_after_one_message(self, monkeypatch, capsys):
        responses.add(responses.GET, 'https://a.example/', body='ok', status=200)
        run(monkeypatch, ['-t', 'No Such WAF', 'https://a.example/', 'https://b.example/'])
        assert capsys.readouterr().out.count('was not found in our list') == 1


class TestColors:
    @responses.activate
    def test_colors_stay_on_for_darwin(self, monkeypatch, capsys):
        """"win" is a substring of "darwin"; only Windows lacks ANSI support."""
        responses.add(responses.GET, 'https://a.example/', body='ok', status=200)
        for name, code in (('W', '97'), ('Y', '93'), ('G', '92'), ('R', '91'),
                           ('B', '94'), ('C', '96')):
            monkeypatch.setattr(Color, name, f'\033[1;{code}m')
        monkeypatch.setattr(Color, 'E', '\033[0m')
        monkeypatch.setattr(sys, 'platform', 'darwin')
        # wo0f is plain ASCII; pin the banner to a colored art so the
        # assertion does not depend on the random choice.
        monkeypatch.setattr('wafw00f.lib.asciiarts.randint', lambda a, b: 0)
        run(monkeypatch, ['https://a.example/'])
        assert '\033[' in capsys.readouterr().out

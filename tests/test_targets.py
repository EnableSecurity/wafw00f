"""Tests for how main() prepares the targets given on the command line."""

import re
import sys

import pytest
import responses
from wafw00f.main import main


@responses.activate
@pytest.mark.parametrize('target, checked', [
    # No scheme: https:// is added, also when the host itself starts with "http"
    ('example.com', 'https://example.com'),
    ('httpbin.example.com', 'https://httpbin.example.com'),
    ('http.example.com/app/', 'https://http.example.com/app/'),
    # A scheme is kept as it is
    ('http://example.com', 'http://example.com'),
    ('https://httpbin.example.com', 'https://httpbin.example.com'),
    ('HTTPS://example.com', 'HTTPS://example.com'),
])
def test_scheme_is_added_only_when_missing(monkeypatch, capsys, target, checked):
    responses.add(responses.GET, re.compile(r'https?://[a-z.]*example\.com/.*', re.I), status=200)
    monkeypatch.setattr(sys, 'argv', ['wafw00f', target])

    main()

    assert '[*] Checking %s\n' % checked in capsys.readouterr().out
    assert responses.calls, 'no request was sent to %s' % checked
    assert responses.calls[0].request.url.startswith(checked)

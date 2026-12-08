"""Regression tests for command line and detection edge cases."""

import sys
from unittest.mock import MagicMock, patch

import pytest
from requests.structures import CaseInsensitiveDict

from wafw00f import main as m
from wafw00f.main import WAFW00F, getTextResults, buildResultRecord


def _resp(code=200, headers=None):
    r = MagicMock()
    r.status_code = code
    r.headers = CaseInsensitiveDict(headers or {})
    r.url = 'https://example.com/'
    return r


class TestGenericDetectHeaders:
    def test_does_not_mutate_the_callers_header_dict(self):
        """The no-User-Agent probe must not delete User-Agent from the shared dict."""
        shared = {'User-Agent': 'custom', 'X-Test': '1'}
        with patch.object(WAFW00F, 'Request', return_value=_resp()):
            w = WAFW00F('https://example.com', extraheaders=shared)
            w.genericdetect()
        assert shared == {'User-Agent': 'custom', 'X-Test': '1'}

    def test_attack_requests_keep_the_user_agent(self):
        seen = []

        def fake(self, headers=None, path=None, params=None, delay=0):
            seen.append(dict(headers if headers is not None else self.headers))
            return _resp()

        with patch.object(WAFW00F, 'Request', fake):
            w = WAFW00F('https://example.com', extraheaders={'User-Agent': 'ua', 'A': 'b'})
            w.genericdetect()
        no_ua = [i for i, h in enumerate(seen) if 'User-Agent' not in h]
        assert len(no_ua) == 1  # only the dedicated probe omits it
        assert len(seen) > no_ua[0] + 1  # attack requests followed it
        assert all(h.get('User-Agent') == 'ua' for i, h in enumerate(seen) if i != no_ua[0])


class TestTextResults:
    def test_empty_results_return_no_rows(self):
        assert getTextResults([]) == []


class TestChecklistGlobal:
    def test_priority_list_is_not_mutated(self):
        from wafw00f.wafprio import wafdetectionsprio
        assert len(wafdetectionsprio) == len(set(wafdetectionsprio))
        assert list(WAFW00F.checklist[: len(wafdetectionsprio)]) == list(wafdetectionsprio)
        assert WAFW00F.checklist is not wafdetectionsprio


class TestRequestReleasesConnections:
    def _engine(self):
        from wafw00f.lib.evillib import waftoolsengine
        return waftoolsengine(target='https://example.com')

    def test_session_and_response_are_closed(self):
        resp = MagicMock()
        resp.iter_content.return_value = iter([b'x' * 200 * 1024])  # over the size cap
        resp.headers = {}
        with patch('wafw00f.lib.evillib.requests.Session') as S:
            S.return_value.send.return_value = resp
            out = self._engine().Request()
        S.return_value.close.assert_called_once()
        resp.close.assert_called()
        assert out is resp

    def test_session_closed_when_send_fails(self):
        import requests
        with patch('wafw00f.lib.evillib.requests.Session') as S:
            S.return_value.send.side_effect = requests.exceptions.ConnectionError('boom')
            assert self._engine().Request() is None
        S.return_value.close.assert_called_once()


class TestShieldonHeader:
    def test_x_protected_by_header_is_detected(self):
        from wafw00f.plugins import shieldon
        w = WAFW00F.__new__(WAFW00F)
        w.rq = _resp(200, {'X-Protected-By': 'Shieldon.io'})
        w.attackres = _resp(200, {'X-Protected-By': 'Shieldon.io'})
        w.matchHeader = WAFW00F.matchHeader.__get__(w)
        w.matchContent = lambda *a, **k: False
        assert shieldon.is_waf(w) is True

    def test_does_not_match_other_domains(self):
        from wafw00f.plugins import shieldon
        w = WAFW00F.__new__(WAFW00F)
        w.rq = _resp(200, {'X-Protected-By': 'shieldonXio'})
        w.attackres = w.rq
        w.matchHeader = WAFW00F.matchHeader.__get__(w)
        w.matchContent = lambda *a, **k: False
        assert shieldon.is_waf(w) is False


class TestSetCookieMatching:
    def _w(self, cookie):
        w = WAFW00F.__new__(WAFW00F)
        w.rq = _resp(200, {'Set-Cookie': cookie})
        w.attackres = w.rq
        return w

    def test_expires_date_comma_does_not_split_a_cookie(self):
        w = self._w('a=1; Expires=Wed, 21 Oct 2026 07:28:00 GMT; Path=/, waf_id=xyz; Path=/')
        assert w.matchCookie(r'Expires=Wed, 21 Oct 2026') is True
        assert w.matchCookie(r'^waf_id=xyz') is True

    def test_anchored_match_applies_to_each_cookie_start(self):
        w = self._w('a=1; Path=/, b=2; Path=/')
        assert w.matchCookie(r'^b=2') is True
        assert w.matchCookie(r'^c=3') is False


class TestGenericDetectEdges:
    def test_no_server_header_change_claim_without_an_attack_response(self):
        """With no attack response to compare against, a Server header must not be called 'changed'."""
        w = WAFW00F.__new__(WAFW00F)
        w.log = MagicMock()
        w.headers = {'User-Agent': 'ua'}
        w.knowledge = {'generic': {'found': False, 'reason': ''}, 'wafname': []}
        w.attackres = None
        same = _resp(200, {'Server': 'nginx'})
        w.normalRequest = lambda: same
        w.customRequest = lambda headers=None: same
        w.xssAttack = w.lfiAttack = w.sqliAttack = lambda: same
        assert w.genericdetect() is False

    def test_generic_trigger_url_is_a_string(self):
        w = WAFW00F.__new__(WAFW00F)
        w.log = MagicMock()
        w.headers = {'User-Agent': 'ua'}
        w.knowledge = {'generic': {'found': False, 'reason': ''}, 'wafname': []}
        w.attackres = _resp(200, {'Server': 'other'})
        w.attackres.url = 'https://example.com/?x=1'
        normal = _resp(200, {'Server': 'nginx'})
        w.normalRequest = lambda: normal
        w.customRequest = lambda headers=None: normal
        w.xssAttack = w.lfiAttack = w.sqliAttack = lambda: normal
        assert w.genericdetect() == 'https://example.com/?x=1'


class TestPluginDotsAreEscaped:
    def _w(self, headers=None, text=''):
        from tests.conftest import MockResponse
        w = WAFW00F.__new__(WAFW00F)
        w.rq = w.attackres = MockResponse(200, CaseInsensitiveDict(headers or {}), text)
        return w

    def test_powercdn_needs_a_real_dot(self):
        from wafw00f.plugins import powercdn
        assert powercdn.is_waf(self._w({'Via': '1.1 edge.powercdn.com'})) is True
        assert not powercdn.is_waf(self._w({'Via': '1.1 powercdnXcom'}))

    def test_fortiguard_needs_a_real_dot(self):
        from wafw00f.plugins import fortiguard
        assert fortiguard.check_schema(self._w(text='//globalurl.fortinet.net')) is True
        assert not fortiguard.check_schema(self._w(text='//globalurlXfortinetXnet'))

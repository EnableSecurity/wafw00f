"""Integration tests for WAF detection."""

import re
import sys

import pytest
import requests
import responses
from wafw00f.main import WAFW00F, main


class TestCloudflareDetection:
    """Tests for Cloudflare WAF detection."""

    @responses.activate
    def test_detect_cloudflare_by_header(self):
        """Test detecting Cloudflare by server header."""
        responses.add(
            responses.GET,
            'https://example.com',
            headers={'Server': 'cloudflare'},
            status=200
        )
        responses.add(
            responses.GET,
            'https://example.com',
            headers={'Server': 'cloudflare'},
            status=200
        )

        waf = WAFW00F(target='https://example.com')
        waf.rq = waf.Request()
        waf.attackres = waf.Request()

        from wafw00f.plugins import cloudflare
        assert cloudflare.is_waf(waf)

    @responses.activate
    def test_detect_cloudflare_by_cf_ray(self):
        """Test detecting Cloudflare by CF-RAY header."""
        responses.add(
            responses.GET,
            'https://example.com',
            headers={'CF-RAY': '1234567890abcdef-LAX'},
            status=200
        )
        responses.add(
            responses.GET,
            'https://example.com',
            headers={'CF-RAY': '1234567890abcdef-LAX'},
            status=200
        )

        waf = WAFW00F(target='https://example.com')
        waf.rq = waf.Request()
        waf.attackres = waf.Request()

        from wafw00f.plugins import cloudflare
        assert cloudflare.is_waf(waf)


class TestFastlyDetection:
    """Tests for Fastly detection."""

    @responses.activate
    def test_detect_fastly_by_request_id(self):
        """Test detecting Fastly by X-Fastly-Request-ID header."""
        responses.add(
            responses.GET,
            'https://example.com',
            headers={'X-Fastly-Request-ID': 'abc123def456'},
            status=200
        )
        responses.add(
            responses.GET,
            'https://example.com',
            headers={'X-Fastly-Request-ID': 'abc123def456'},
            status=200
        )

        waf = WAFW00F(target='https://example.com')
        waf.rq = waf.Request()
        waf.attackres = waf.Request()

        from wafw00f.plugins import fastly
        assert fastly.is_waf(waf)

    @responses.activate
    def test_detect_fastly_by_served_by(self):
        """Test detecting Fastly by X-Served-By header."""
        responses.add(
            responses.GET,
            'https://example.com',
            headers={'X-Served-By': 'cache-sjc10049-SJC'},
            status=200
        )
        responses.add(
            responses.GET,
            'https://example.com',
            headers={'X-Served-By': 'cache-sjc10049-SJC'},
            status=200
        )

        waf = WAFW00F(target='https://example.com')
        waf.rq = waf.Request()
        waf.attackres = waf.Request()

        from wafw00f.plugins import fastly
        assert fastly.is_waf(waf)


class TestAWSWAFDetection:
    """Tests for AWS WAF detection."""

    @responses.activate
    def test_detect_awswaf_by_header(self):
        """Test detecting AWS WAF by X-AMZ-ID header."""
        responses.add(
            responses.GET,
            'https://example.com',
            headers={'X-AMZ-ID': 'abc123xyz'},
            status=200
        )
        responses.add(
            responses.GET,
            'https://example.com',
            headers={'X-AMZ-ID': 'abc123xyz'},
            status=200
        )

        waf = WAFW00F(target='https://example.com')
        waf.rq = waf.Request()
        waf.attackres = waf.Request()

        from wafw00f.plugins import awswaf
        assert awswaf.is_waf(waf)


class TestShieldonDetection:
    """Tests for Shieldon Firewall detection."""

    @responses.activate
    def test_detect_shieldon_by_header(self):
        """Test detecting Shieldon by X-Protected-By header.

        Regression test: the matchHeader call in shieldon.py previously had
        its arguments swapped (a regex meant for the header value sat in the
        header-name slot, which matchHeader treats as a literal dict key),
        so this header-based signature could never fire regardless of what
        the server actually sent.
        """
        responses.add(
            responses.GET,
            'https://example.com',
            headers={'X-Protected-By': 'shieldon.io'},
            status=200
        )
        responses.add(
            responses.GET,
            'https://example.com',
            headers={'X-Protected-By': 'shieldon.io'},
            status=200
        )

        waf = WAFW00F(target='https://example.com')
        waf.rq = waf.Request()
        waf.attackres = waf.Request()

        from wafw00f.plugins import shieldon
        assert shieldon.is_waf(waf)


class TestNoWAFDetection:
    """Tests for when no WAF is detected."""

    @responses.activate
    def test_no_waf_plain_response(self):
        """Test that plain response doesn't trigger false positive."""
        responses.add(
            responses.GET,
            'https://example.com',
            headers={'Server': 'nginx'},
            body='<html><body>Hello World</body></html>',
            status=200
        )
        responses.add(
            responses.GET,
            'https://example.com',
            headers={'Server': 'nginx'},
            body='<html><body>Hello World</body></html>',
            status=200
        )

        waf = WAFW00F(target='https://example.com')
        waf.rq = waf.Request()
        waf.attackres = waf.Request()

        # Test some common WAF plugins don't trigger
        from wafw00f.plugins import cloudflare, fastly, awswaf
        assert not cloudflare.is_waf(waf)
        assert not fastly.is_waf(waf)
        assert not awswaf.is_waf(waf)


class TestBlockedAttackRequest:
    """The connection is closed when the attack is sent."""

    def _identify(self, headers):
        def answer(request):
            if 'passwd' in request.url:
                raise requests.exceptions.ConnectionError('Connection reset by peer')
            return 200, headers, 'Hello World'

        responses.add_callback(responses.GET, 'https://example.com/', callback=answer)
        waf = WAFW00F(target='https://example.com/')
        return waf, waf.identwaf(findall=True)

    @responses.activate
    def test_waf_of_normal_response_is_identified(self):
        _, result = self._identify({'Server': 'cloudflare', 'CF-RAY': '1234567890abcdef-LAX'})
        assert result == (['Cloudflare (Cloudflare Inc.)'], None)

    @responses.activate
    def test_unknown_waf_is_left_to_generic_detection(self):
        waf, result = self._identify({'Server': 'nginx'})
        assert result == ([], None)
        assert waf.genericdetect()


class TestAnubisDetection:
    """Tests for Anubis bot protection detection."""

    @responses.activate
    def test_detect_anubis_by_cookie(self):
        """Test detecting Anubis by cookie pattern."""
        responses.add(
            responses.GET,
            'https://example.com',
            headers={'Set-Cookie': 'site-anubis-auth=token123; path=/'},
            status=200
        )
        responses.add(
            responses.GET,
            'https://example.com',
            headers={'Set-Cookie': 'site-anubis-auth=token123; path=/'},
            status=200
        )

        waf = WAFW00F(target='https://example.com')
        waf.rq = waf.Request()
        waf.attackres = waf.Request()

        from wafw00f.plugins import anubis
        assert anubis.is_waf(waf)

    @responses.activate
    def test_detect_anubis_by_content(self):
        """Test detecting Anubis by page content."""
        anubis_page = '''
        <html>
        <head><script id="anubis_version">v1.0</script></head>
        <body>Protected by Anubis From Techaro</body>
        </html>
        '''
        responses.add(
            responses.GET,
            'https://example.com',
            body=anubis_page,
            status=200
        )
        responses.add(
            responses.GET,
            'https://example.com',
            body=anubis_page,
            status=200
        )

        waf = WAFW00F(target='https://example.com')
        waf.rq = waf.Request()
        waf.attackres = waf.Request()

        from wafw00f.plugins import anubis
        assert anubis.is_waf(waf)


class TestTestOption:
    """Tests for the -t/--test option."""

    # Armor Defense is only recognisable from the attack response, so -t can only
    # report it once the attack response has been fetched.
    ARMOR_BODY = '<html><body>Blocked by Website Protection from Armor</body></html>'

    def _run(self, monkeypatch, argv):
        monkeypatch.setattr(sys, 'argv', ['wafw00f'] + argv)
        main()

    @responses.activate
    def test_test_option_uses_attack_response(self, monkeypatch, capsys):
        """Test that -t reports a signature taken from the attack response."""
        responses.add(
            responses.GET,
            'https://example.com/',
            body=self.ARMOR_BODY,
            headers={'Server': 'nginx'},
            status=403
        )

        self._run(monkeypatch, ['-t', 'Armor Defense (Armor)', 'https://example.com'])

        out = capsys.readouterr().out
        assert 'is behind' in out
        assert 'was not detected' not in out

    @responses.activate
    def test_test_option_still_reports_normal_response_signature(self, monkeypatch, capsys):
        """Test that -t keeps reporting signatures taken from the normal response."""
        responses.add(
            responses.GET,
            'https://example.com/',
            headers={'Server': 'cloudflare'},
            status=200
        )

        self._run(monkeypatch, ['-t', 'Cloudflare (Cloudflare Inc.)', 'https://example.com'])

        out = capsys.readouterr().out
        assert 'is behind' in out

    @responses.activate
    def test_test_option_checks_every_target(self, monkeypatch, capsys):
        """Test that -t goes on to the targets after the first one."""
        responses.add(
            responses.GET,
            re.compile(r'https://one\.example\.com/.*'),
            headers={'Server': 'cloudflare'},
            status=200
        )
        responses.add(
            responses.GET,
            re.compile(r'https://two\.example\.com/.*'),
            headers={'Server': 'nginx'},
            status=200
        )

        self._run(monkeypatch, ['-t', 'Cloudflare (Cloudflare Inc.)',
                                'https://one.example.com', 'https://two.example.com'])

        out = capsys.readouterr().out
        assert out.count('is behind') == 1
        assert 'was not detected on https://two.example.com' in out

    @responses.activate
    def test_test_option_reports_unknown_waf_once(self, monkeypatch, capsys):
        """Test that an unknown WAF name is reported once, not for every target."""
        responses.add(responses.GET, re.compile(r'https://(one|two)\.example\.com/.*'), status=200)

        self._run(monkeypatch, ['-t', 'No Such WAF',
                                'https://one.example.com', 'https://two.example.com'])

        out = capsys.readouterr().out
        assert out.count('was not found in our list') == 1
        assert 'Checking https://two.example.com' not in out


class TestGenericDetection:
    """Tests for generic detection."""

    @responses.activate
    def test_lowercase_user_agent_is_removed_for_generic_probe(self):
        """A lowercase user-agent header must also be dropped for the no-UA probe."""
        sent_agents = []

        def answer(request):
            agent = request.headers.get('User-Agent')
            sent_agents.append(agent)
            if agent is None:
                return (403, {'Server': 'nginx'}, 'blocked')
            return (200, {'Server': 'nginx'}, '<html><body>Hello World</body></html>')

        responses.add_callback(
            responses.GET,
            re.compile(r'https://example\.com/.*'),
            callback=answer
        )

        waf = WAFW00F(
            target='https://example.com/',
            extraheaders={'user-agent': 'CustomUA/1.0'}
        )
        waf.identwaf()

        assert waf.genericdetect()
        assert sent_agents.count(None) == 1

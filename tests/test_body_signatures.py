"""Tests for plugins that recognise a WAF by the text of its block page."""

import pytest
import responses

from wafw00f.main import WAFW00F

TARGET = 'https://example.com/'

PKSEC = 'pkSecurity IDS (pkSec)'
SOPHOS = 'UTM Web Protection (Sophos)'
SAFELINE = 'Safeline (Chaitin Tech.)'
BARRACUDA = 'Barracuda (Barracuda Networks)'

SOPHOS_DEBUG_PAGE = '''
<title>Access to the requested URL was blocked</title>
<p>Access to the requested URL was blocked.</p>
<p>The incident was logged with the following log identifier: 1234</p>
<p>Inbound Anomaly Score Exceeded</p>
<p>Your cache administrator is <a href="mailto:admin@example.com">admin</a>.</p>
'''


def detect(body, status):
    """Return every WAF reported for a site that answers all requests with *body*."""
    with responses.RequestsMock(assert_all_requests_are_fired=False) as mock:
        mock.add(responses.GET, TARGET, body=body, status=status)
        engine = WAFW00F(target=TARGET)
        return engine.identwaf(findall=True)[0]


@pytest.mark.parametrize('waf, body', [
    (PKSEC, '<h1>pkSecurityModule: Security.Alert</h1>'),
    (PKSEC, '<p>A safety-critical call was detected and blocked!</p>'),
    (PKSEC, '<p>A safety critical request was discovered and blocked!</p>'),
    (PKSEC, '<p>As this could be a potential hack attack, the access to this site was blocked.</p>'),
    (PKSEC, '<p>You have exceeded the maximum number of reloads per minute and prevented access to this page!</p>'),
    (SOPHOS, '<p class="copyright">Powered by UTM Web Protection</p>'),
    (SOPHOS, SOPHOS_DEBUG_PAGE),
    (SAFELINE, '<h1>403 Forbidden</h1><!-- event_id: c0c039a7c348486eaffd9e2f9846b66b -->'),
    (SAFELINE, '{"code": 403, "success":false, "message": "blocked by Chaitin SafeLine Web Application Firewall", '
               '"event_id": "8b41a021ea9541c89bb88f3773b4da24"}'),
    (SAFELINE, '<p>Security Detection Powered By SafeLine WAF</p>'),
    (BARRACUDA, '<p>&copy; Barracuda Networks, Inc. All rights reserved.</p>'),
])
def test_block_page_is_detected(waf, body):
    assert waf in detect(body, 403)


@pytest.mark.parametrize('body', [
    '<div class="banner">Security alert: we never ask for your PIN by email.</div>',
    '<p>Our partners: <a href="https://www.sophos.com/">Sophos</a></p>',
    '<h1>SafeLine emergency telephones for lifts</h1>',
    '<!-- event id: 42 --><p>Concert, 8 pm</p>',
    '<!-- event_id: 42 --><p>Concert, 8 pm</p>',
    '<p>We support products by Barracuda Networks.</p>',
])
def test_ordinary_page_is_not_detected(body):
    assert detect(body, 200) == []

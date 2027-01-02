"""Tests for the text output helper."""

from wafw00f.main import buildResultRecord, getTextResults


def test_get_text_results_with_results():
    results = [
        {
            'url': 'http://example.com',
            'trigger_url': 'http://example.com/?x=1',
            'firewall': 'None',
            'manufacturer': 'None',
            'detected': False,
        }
    ]
    rows = getTextResults(results)
    assert len(rows) == 1
    assert 'http://example.com' in rows[0]


def test_get_text_results_without_results():
    """An empty result list must not raise (a report with no hits is valid)."""
    assert getTextResults([]) == []


def test_text_row_is_url_then_firewall_and_manufacturer():
    record = buildResultRecord(
        'https://waf.test/', 'Cloudflare (Cloudflare Inc.)', 'https://waf.test/?x=1'
    )
    rows = getTextResults([record])
    assert len(rows) == 1
    row = rows[0]
    assert row.endswith('Cloudflare (Cloudflare Inc.)')
    assert row.index('https://waf.test/') < row.index('Cloudflare')
    # The trigger URL is not part of the text report and is not glued to anything.
    assert 'x=1' not in row


def test_text_rows_for_undetected_and_generic_results():
    rows = getTextResults([
        buildResultRecord('https://a.test/', None, None),
        buildResultRecord('https://b.test/', 'generic', 'https://b.test/?x=1'),
        buildResultRecord(
            'https://c.test/', 'Cloudflare (Cloudflare Inc.)', 'https://c.test/?x=1'
        ),
    ])
    assert rows[0].endswith('None (None)')
    assert rows[1].endswith('Generic (Unknown)')
    assert rows[2].endswith('Cloudflare (Cloudflare Inc.)')
    # Right-aligned columns: every row is padded to the same width.
    assert len({len(r) for r in rows}) == 1

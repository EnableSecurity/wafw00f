#!/usr/bin/env python3
'''
Copyright (C) 2026, WAFW00F Developers.
See the LICENSE file for copying permission.
'''

NAME = 'Varnish (OWASP)'


def is_waf(self):
    # OWASP VFW blocks with: error 403 "VFW: <threat>", which Varnish
    # renders in the title of its default error page
    if self.matchContent(r'<title>403 VFW: '):
        return True

    return False

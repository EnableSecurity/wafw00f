#!/usr/bin/env python3
'''
Copyright (C) 2026, WAFW00F Developers.
See the LICENSE file for copying permission.
'''

NAME = 'Varnish Security Firewall (Varnish Cache Project)'


def is_waf(self):
    if self.matchContent(r'<title>403 Naughty, not nice!</title>'):
        return True

    return False

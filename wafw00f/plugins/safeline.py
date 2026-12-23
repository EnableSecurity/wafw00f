#!/usr/bin/env python3
'''
Copyright (C) 2026, WAFW00F Developers.
See the LICENSE file for copying permission.
'''

NAME = 'Safeline (Chaitin Tech.)'


def is_waf(self):
    if self.matchContent(r'<!\-\-\s*event_id:\s*[0-9a-f]{32}'):
        return True

    if self.matchContent(r'SafeLine (WAF|Web Application Firewall)'):
        return True

    if self.matchContent(r'powered by safeline'):
        return True

    return False

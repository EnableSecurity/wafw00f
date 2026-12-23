#!/usr/bin/env python3
'''
Copyright (C) 2026, WAFW00F Developers.
See the LICENSE file for copying permission.
'''

NAME = 'GTMC WAF (GTMC)'


def is_waf(self):
    if self.matchContent(r'GTMC WAF1 Protection:'):
        return True
    if self.matchContent(r'waf@nm\.gtmc\.com\.tw'):
        return True

    return False

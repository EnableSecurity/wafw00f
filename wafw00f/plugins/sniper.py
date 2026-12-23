#!/usr/bin/env python3
'''
Copyright (C) 2026, WAFW00F Developers.
See the LICENSE file for copying permission.
'''

NAME = 'Sniper WAF (Wins)'


def is_waf(self):
    if self.matchContent(r'document\.title = [^;]+Sniper WAF'):
        return True

    return False

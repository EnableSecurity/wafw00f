#!/usr/bin/env python3
'''
Copyright (C) 2026, WAFW00F Developers.
See the LICENSE file for copying permission.
'''

NAME = 'Kuipernet (ASTSoft)'


def is_waf(self):
    if self.matchHeader(('Content-Length', r'^118214$'), attack=True):
        if self.matchContent(r'W5M0MpCehiHzreSzNTczkc9d'):
            return True

    return False

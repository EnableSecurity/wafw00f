#!/usr/bin/env python3
'''
Copyright (C) 2026, WAFW00F Developers.
See the LICENSE file for copying permission.
'''

NAME = 'CacheWall (Varnish)'


def is_waf(self):
    if self.matchHeader(('X-Cachewall-Action', '.+?')):
        return True

    if self.matchHeader(('X-Cachewall-Reason', '.+?')):
        return True

    if self.matchContent(r'security by cachewall'):
        return True

    # CacheWall was formerly released as xVarnish
    if self.matchContent(r'Request rejected by xVarnish\-WAF'):
        return True

    return False

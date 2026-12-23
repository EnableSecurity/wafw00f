#!/usr/bin/env python3
'''
Copyright (C) 2026, WAFW00F Developers.
See the LICENSE file for copying permission.
'''

NAME = 'OpenRASP (Baidu)'


def is_waf(self):
    if self.matchContent(r'400 - Request blocked by OpenRASP'):
        return True
    if self.matchContent(r'rasp\.baidu\.com/blocked'):
        return True

    return False

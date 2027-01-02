#!/usr/bin/env python3
'''
Copyright (C) 2026, WAFW00F Developers.
See the LICENSE file for copying permission.
'''

NAME = 'pkSecurity IDS (pkSec)'


def is_waf(self):
    if check_schema_01(self):
        return True

    if check_schema_02(self):
        return True

    return False


def check_schema_01(self):
    if not self.matchContent(r'pk.?Security.?Module'):
        return False

    if not self.matchContent(r'Security.Alert'):
        return False

    return True


def check_schema_02(self):
    if self.matchContent(r'As this could be a potential hack attack'):
        return True

    if self.matchContent(r'A safety.critical (call|request) was (detected|discovered) and blocked'):
        return True

    if self.matchContent(r'maximum number of reloads per minute and prevented access'):
        return True

    return False

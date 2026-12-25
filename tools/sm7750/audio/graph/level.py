"""Serialized percentage controls for the isolated SM7750 test graph."""
import re


def muted_config(template):
    anchor = 'node.name = banana-local'
    if template.count(anchor) != 1 or 'node.param.Props' in template:
        raise ValueError('unexpected sink definition')
    return template.replace(anchor, anchor +
        '\n        node.param.Props = { mute = true channelVolumes = [ 0.0 0.0 ] }')


def read_level(reply):
    match = re.fullmatch(rb'Volume: (0\.[0-9]{2}|1\.00)( \[MUTED\])?', reply.strip())
    if not match:
        raise ValueError('unknown volume response')
    return int(match[1].replace(b'.', b'')), bool(match[2])


class Level:
    """Use a fresh private graph. Never import gain from another sink."""
    def __init__(self, invoke):
        self.invoke = invoke
        self.level = 0
        self.failed = False
        self.command("get")

    def check(self, percent, muted):
        if read_level(self.invoke('get-volume')) != (percent, muted):
            raise ValueError('unexpected graph state')

    def command(self, action, amount=None):
        if self.failed:
            raise RuntimeError('discard the session after a failed transition')
        if action == 'get' and amount is None:
            action, amount = 'set', self.level
        if action not in ('set', 'up', 'down') or type(amount) is not int or not 0 <= amount <= 100:
            raise ValueError('invalid percentage command')
        target = amount
        if action == 'up':
            target = min(100, self.level + amount)
        elif action == 'down':
            target = max(0, self.level - amount)
        try:
            self.check(self.level, self.level == 0)
            if target == self.level:
                return target
            if target == 0:
                self.invoke('set-mute', '1')
                self.check(self.level, True)
            self.invoke('set-volume', f'{target//100}.{target%100:02d}')
            self.check(target, not self.level or not target)
            if self.level == 0:
                self.invoke('set-mute', '0')
                self.check(target, False)
            self.level = target
            return target
        except Exception:
            self.failed = True
            self.invoke('set-mute', '1')
            raise

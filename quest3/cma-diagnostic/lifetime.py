#!/usr/bin/env python3
"""Host-only observer lifetime model, not module code or callback management."""
from dataclasses import dataclass

NAMES = frozenset(('cma_alloc_start', 'cma_alloc_busy_retry',
                   'cma_alloc_finish', 'cma_alloc_info'))

@dataclass(frozen=True)
class State:
    pinned: bool = False
    registered: tuple = ()
    ever_registered: bool = False
    active: bool = False
    drained: bool = False
    frozen: bool = False

    def step(self, operation, *, ok=True):
        if type(ok) is not bool or self.frozen:
            raise ValueError('frozen or malformed transition')
        values = dict(self.__dict__)
        if operation == 'pin':
            if self.pinned or self.ever_registered:
                raise ValueError('duplicate/late self-pin')
            values['pinned'] = True
        elif operation.startswith('register:'):
            name = operation.partition(':')[2]
            if (name not in NAMES or not self.pinned or self.active or
                    self.drained or name in self.registered):
                raise ValueError('unsafe registration')
            if ok:
                values['registered'] = (*self.registered, name)
                values['ever_registered'] = True
        elif operation == 'activate':
            if (not self.pinned or frozenset(self.registered) != NAMES or
                    self.active or self.drained):
                raise ValueError('incomplete observer')
            values['active'] = True
        elif operation == 'deactivate':
            if not self.active:
                raise ValueError('observer not active')
            values['active'] = False
        elif operation.startswith('detach:'):
            name = operation.partition(':')[2]
            if self.active or not self.registered or self.registered[-1] != name:
                raise ValueError('detach must be inactive and reverse registration order')
            if ok:
                values['registered'] = self.registered[:-1]
            else:
                # Unknown/residual callback registration keeps the pin and core.
                values['frozen'] = True
        elif operation == 'drain':
            if self.active or self.registered or not self.ever_registered or self.drained:
                raise ValueError('unregister all callbacks before SRCU/RCU drain')
            if ok:
                values['drained'] = True
            else:
                values['frozen'] = True
        elif operation == 'unpin':
            if (not self.pinned or self.active or self.registered or
                    (self.ever_registered and not self.drained)):
                raise ValueError('callback lifetime not closed')
            values['pinned'] = False
        else:
            raise ValueError('unknown transition')
        return State(**values)

    def init_failure_allowed(self):
        return (not self.pinned and not self.active and not self.registered and
                not self.frozen and (not self.ever_registered or self.drained))

#!/usr/bin/env python3
"""Declared synthetic timelines only; not an observer, controller or recovery test."""
from dataclasses import replace
import random

import mapping_temporal_review as v
from relocation_plan import flags

BOOT='a'*32;ATTEMPT='b'*32;SNAPSHOT='c'*32
BASE=1<<36
A=v.Resource('d'*32,BASE,4096)
B=v.Resource('e'*32,BASE+8192,4096)
RESOURCES=(A,B)


def event(kind,**kwargs):
    return v.Event(kind,BOOT,ATTEMPT,SNAPSHOT,**kwargs)


def named(kind,a=A):
    return event(kind,scope='resource',allocation_id=a.allocation_id)


DESCRIBE=(named('describe'),named('describe',B))
USE=named('use-described')
FINISH=event('finish-described')


def review(events=DESCRIBE+(USE,FINISH),resources=RESOURCES,**kwargs):
    options=dict(boot=BOOT,attempt=ATTEMPT,snapshot_id=SNAPSHOT);options.update(kwargs)
    result=v.review(resources,events,**options)
    assert result['overall'] in ('PENDING','REJECT')
    for key in (*flags(),'observation_complete_verified','event_order_observed','mapping_verified',
                'mapping_continuity_verified','alias_inventory_complete','actual_lifetime_proven',
                'state_is_hardware_state','helper_implemented','helper_approved',
                'authorization_verified','cache_protocol_verified','runtime_admission_enabled'):
        assert result[key] is False
    return result


def rejected(events,**kwargs):
    result=review(events,**kwargs)
    assert result['overall']=='REJECT' and not result['trace_consistent'],result
    return result


matched=review()
assert matched['trace_consistent'] and matched['review_state']=='TERMINAL'
assert matched['uses_described']==1 and matched['resource_states'][A.allocation_id]=='DESCRIBED'
assert review(())['review_state']=='PREFIX_ONLY'
assert review(DESCRIBE)['review_state']=='DESCRIBED'
assert review(tuple(replace(e) for e in DESCRIBE))==review(DESCRIBE)
rejected((USE,))
rejected(DESCRIBE+(named('describe'),))
rejected(DESCRIBE+(FINISH,USE))
rejected((named('translation-change'),named('describe')))
coherent=review(tuple(replace(e,snapshot_id='f'*32) for e in DESCRIBE+(USE,FINISH)),
                snapshot_id='f'*32)
assert coherent['trace_consistent'] and coherent['overall']=='PENDING'
assert not coherent['mapping_continuity_verified']

for change in v.CHANGES:
    mutation=event(change) if change=='cpu-domain-change' else named(change)
    stale=review(DESCRIBE+(mutation,))
    assert stale['resource_states'][A.allocation_id]=='STALE_DECLARED'
    rejected(DESCRIBE+(mutation,USE))
    rejected(DESCRIBE+(mutation,named('describe')))
    if change!='cpu-domain-change':
        assert review(DESCRIBE+(mutation,named('use-described',B)))['trace_consistent']

# Physical intersection invalidates the whole resource/all aliases, not only a
# named VA. Adjacent/disjoint ranges remain conditional metadata, never observation.
overlap=event('alias-change',scope='range',physical_start=BASE+4095,size=2)
stale=review(DESCRIBE+(overlap,))
assert stale['resource_states'][A.allocation_id]=='STALE_DECLARED'
assert stale['resource_states'][B.allocation_id]=='DESCRIBED'
rejected(DESCRIBE+(overlap,USE))
gap=event('translation-change',scope='range',physical_start=BASE+4096,size=4096)
assert review(DESCRIBE+(gap,USE))['trace_consistent']
assert not review(DESCRIBE+(gap,USE))['observation_complete_verified']
for kind in v.CONTEXT:
    boundary=event(kind)
    pending=review(DESCRIBE+(boundary,))
    assert pending['review_state']=='CONTEXT_REVIEW_REQUIRED'
    rejected(DESCRIBE+(boundary,USE))
    rejected(DESCRIBE+(boundary,named('describe')))
    rejected(DESCRIBE+(boundary,replace(USE,snapshot_id='f'*32)))

for kind in v.UNKNOWN+('translation-change',):
    uncertain=event(kind,scope='unknown')
    frozen=review(DESCRIBE+(uncertain,))
    assert frozen['review_state']=='FROZEN_UNKNOWN' and frozen['terminal']
    for later in (USE,FINISH,named('describe'),event('read'),event('cleanup'),event('retry'),event('rebaseline')):
        rejected(DESCRIBE+(uncertain,later))
for kind in v.UNKNOWN:
    frozen=review(DESCRIBE+(named(kind),))
    assert all(state=='FROZEN_UNKNOWN' for state in frozen['resource_states'].values())
    assert set(frozen['transitions'][-1]['affected_resources'])=={A.allocation_id,B.allocation_id}

for key,value in (('boot','f'*32),('attempt','f'*32),('snapshot_id','f'*32),
                  ('physical_start',True),('size',True),('scope','disjoint'),('kind','resume')):
    rejected(DESCRIBE+(replace(USE,**{key:value}),))
for resources in ([],(),RESOURCES+RESOURCES[:1],(replace(A,size=0),),
                  (replace(A,physical_start=v.U64_MAX,size=1),),
                  (replace(A,provenance='verified-live'),),
                  (A,replace(B,physical_start=BASE+1)),(A,)*17):
    rejected((),resources=resources)
rejected(list(DESCRIBE))
rejected((event('finish-described'),)*(v.MAX_EVENTS+1))
rejected(DESCRIBE+(event('translation-change',scope='range',physical_start=v.U64_MAX,size=1),))
rejected(DESCRIBE+(event('translation-change',scope='range',physical_start=BASE,size=1,allocation_id=A.allocation_id),))
rejected(DESCRIBE+(event('cpu-domain-change',scope='resource',allocation_id=A.allocation_id),))

# Independent integer interval oracle for declared range invalidation.
rng=random.Random(20261126)
for _ in range(2000):
    start=BASE+rng.randrange(16384);size=rng.randrange(1,8193)
    changed=event('attribute-change',scope='range',physical_start=start,size=size)
    result=review(DESCRIBE+(changed,))
    assert result['trace_consistent']
    for a in RESOURCES:
        intersects=max(start,a.physical_start)<min(start+size,a.physical_start+a.size)
        assert (result['resource_states'][a.allocation_id]=='STALE_DECLARED')==intersects
print('PASS HOST temporal review: stale/context/frozen terminal rules, all-alias resource invalidation, no restore/cleanup/retry and 2000 range cases; consistent metadata never proves observed continuity')

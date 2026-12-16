#!/usr/bin/env python3
"""Labels of uses/loss only; never acquire/release refs or read target memory."""
from dataclasses import replace
import importlib.util
from pathlib import Path

import dependency_lifetime_review as v
from relocation_plan import flags

here=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('lifetime_graph_cases',here/'test-dependency-retention-review.py')
cases=importlib.util.module_from_spec(spec);spec.loader.exec_module(cases)
SNAPSHOT='c'*32


def event(kind,node='',phase='staging'):
    return v.Event(kind,cases.BOOT,cases.ATTEMPT,SNAPSHOT,phase,node)


EVENTS=(event('use-described','caller'),event('last-use-described','caller','last-va'),
        event('dependency-lost','stack','last-va'))+tuple(
            event('use-described',name,'physical-entry') for name in cases.PUB)+(event('finish-described',phase='physical-entry'),)


def review(events=EVENTS,nodes=cases.NODES,**kwargs):
    options=dict(boot=cases.BOOT,attempt=cases.ATTEMPT,snapshot_id=SNAPSHOT,
                 last_va_roots=('caller',),publication_roots=cases.PUB,
                 retained_nodes=cases.RETAINED,published_nodes=cases.PUB,module_phase='post-init-claim')
    options.update(kwargs)
    result=v.review(cases.RESOURCES,nodes,events,**options)
    assert result['overall'] in ('PENDING','REJECT')
    for key in (*flags(),'dependency_lifetime_verified','retention_continuity_verified',
                'dependency_inventory_complete','last_use_observed','observation_complete_verified',
                'event_order_observed','context_compatibility_evaluated','context_bridge_verified',
                'state_is_hardware_state','release_authorized','mapping_verified',
                'helper_implemented','helper_approved','authorization_verified',
                'cache_protocol_verified','runtime_admission_enabled'):
        assert result[key] is False
    return result


def rejected(events,**kwargs):
    result=review(events,**kwargs)
    assert result['overall']=='REJECT' and not result['trace_consistent'],result
    return result


matched=review()
assert matched['trace_consistent'] and matched['terminal']
assert matched['node_states']['stack']==matched['node_states']['caller']=='STALE_DECLARED'
assert matched['node_states']['code']=='DESCRIBED' and matched['closed_nodes']==['caller']
assert matched['latest_use_claims']['stack']['phase']=='last-va'
assert matched['last_use_markers']=={'caller':dict(event=1,phase='last-va')}
assert review(tuple(replace(e) for e in EVENTS))==matched  # No actual lifecycle demonstrated.
assert review(())['trace_consistent']
rejected((event('last-use-described','stack'),event('use-described','caller')))
rejected((event('last-use-described','caller'),event('use-described','caller')))
rejected((event('dependency-lost','scs'),event('use-described','caller')))
rejected((event('dependency-changed','provider'),event('use-described','caller')))
rejected((event('use-described','caller','physical-entry'),))
rejected((event('use-described','code','physical-entry'),event('use-described','caller','last-va')))
rejected(EVENTS+(event('use-described','code','physical-entry'),))
for kind in v.UNKNOWN:
    frozen=review((event(kind),))
    assert frozen['terminal'] and all(s=='FROZEN_UNKNOWN' for s in frozen['node_states'].values())
    for next_event in (event('use-described','caller'),event('cleanup'),event('retry'),event('rebaseline')):
        rejected((event(kind),next_event))
for key,value in (('boot','f'*32),('attempt','f'*32),('snapshot_id','f'*32),
                  ('phase',True),('node',[]),('kind','release'),('node','missing')):
    rejected((replace(EVENTS[0],**{key:value}),))
rejected(list(EVENTS))
rejected((EVENTS[0],)*(v.MAX_EVENTS+1))
rejected((event('finish-described','stack'),))
rejected((event('init-return-described'),))  # Initial description already claims post-init.
init_events=(event('use-described','caller'),event('init-return-described'),event('use-described','caller'))
init_loss=rejected(init_events,nodes=cases.init,retained_nodes=cases.RETAINED+('init_code',),
                   module_phase='init-not-returned-claim')
assert init_loss['node_states']['init_code']==init_loss['node_states']['caller']=='STALE_DECLARED'
coherent=review(tuple(replace(e,snapshot_id='f'*32) for e in EVENTS),snapshot_id='f'*32)
assert coherent['trace_consistent'] and not coherent['dependency_lifetime_verified']

# Independent reverse-edge reachability oracle for every victim/consumer pair.
graph={n.name:n.dependencies for n in cases.NODES}
pairs=0
for victim in graph:
    affected={victim}
    while True:
        expanded=affected|{name for name,deps in graph.items() if affected.intersection(deps)}
        if expanded==affected: break
        affected=expanded
    for consumer in graph:
        result=review((event('dependency-lost',victim),event('use-described',consumer)))
        assert (result['overall']=='REJECT')==(consumer in affected)
        pairs+=1
assert pairs==169
print(f'PASS HOST dependency lifetime: {pairs} victim/consumer pairs, phase/last-use closure, init memory loss and global uncertainty freeze; no observed last use, context bridge or release authority')

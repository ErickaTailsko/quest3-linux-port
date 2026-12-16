#!/usr/bin/env python3
"""Pure HOST last-use/invalidation consistency on a declared dependency DAG.

No reference acquisition, release dispatcher, task/mapping observation or
permission to deallocate. Phase labels do not prove context compatibility.
"""
from dataclasses import dataclass

import dependency_retention_review as d
import returned_layout as r
from relocation_plan import flags

PROFILE='q3-dependency-lifetime-review-host-v1'
MAX_EVENTS=2048
PHASES=('staging','sealed','shutdown','last-va','physical-entry')
UNKNOWN=('unknown-effect','timeout','interrupted','journal-failed','observation-gap')


@dataclass(frozen=True)
class Event:
    kind: str
    boot: str
    attempt: str
    snapshot_id: str
    phase: str = 'staging'
    node: str = ''


def review(resources,nodes,events,*,boot,attempt,snapshot_id,last_va_roots,
           publication_roots,retained_nodes,published_nodes,module_phase):
    result=dict(profile=PROFILE,scope='HOST declared dependency use/invalidation only',
        overall='REJECT',reason='invalid lifetime description',graph=None,
        trace_consistent=False,node_states={},latest_use_claims={},last_use_markers={},closed_nodes=[],
        transitions=[],processed_events=0,rejected_event=None,terminal=False,
        dependency_lifetime_verified=False,retention_continuity_verified=False,
        dependency_inventory_complete=False,last_use_observed=False,
        observation_complete_verified=False,event_order_observed=False,
        context_compatibility_evaluated=False,context_bridge_verified=False,
        state_is_hardware_state=False,release_authorized=False,
        mapping_verified=False,helper_implemented=False,helper_approved=False,
        authorization_verified=False,cache_protocol_verified=False,
        runtime_admission_enabled=False,**flags())
    states={};uses={};markers={};closed=set();transitions=[];terminal=False;index=None
    try:
        if type(snapshot_id) is not str: raise ValueError('typed synthetic snapshot required')
        r._nonce(snapshot_id)
        if snapshot_id in (boot,attempt): raise ValueError('distinct snapshot/boot/attempt labels required')
        graph=d.review(resources,nodes,boot=boot,attempt=attempt,last_va_roots=last_va_roots,
            publication_roots=publication_roots,retained_nodes=retained_nodes,
            published_nodes=published_nodes,module_phase=module_phase)
        result['graph']=graph
        if graph['overall']=='REJECT': raise ValueError('dependency graph: '+graph['reason'])
        if type(events) is not tuple or len(events)>MAX_EVENTS:
            raise ValueError('bounded immutable event tuple required')
        by_name={n.name:n for n in nodes};closures={}
        for name in by_name:
            found=set();pending=[name]
            while pending:
                item=pending.pop()
                if item in found: continue
                found.add(item);pending.extend(by_name[item].dependencies)
            closures[name]=found
        states={name:'DESCRIBED' for name in by_name}
        publication=set(graph['publication_closure'])
        current_phase=0;init_returned=module_phase=='post-init-claim'
        for index,e in enumerate(events):
            if terminal: raise ValueError('terminal/frozen review; no later use, query or cleanup')
            if (type(e) is not Event or type(e.kind) is not str or
                    e.kind not in UNKNOWN+('use-described','last-use-described',
                        'dependency-lost','dependency-changed','init-return-described','finish-described') or
                    type(e.boot) is not str or e.boot!=boot or
                    type(e.attempt) is not str or e.attempt!=attempt or
                    type(e.snapshot_id) is not str or e.snapshot_id!=snapshot_id or
                    type(e.phase) is not str or e.phase not in PHASES or type(e.node) is not str):
                raise ValueError('typed same-context declared event required; no restore/release API')
            ordinal=PHASES.index(e.phase)
            if ordinal<current_phase: raise ValueError('declared phases cannot move backwards')
            current_phase=ordinal
            before=dict(states);affected=[]
            if e.kind in ('use-described','last-use-described','dependency-lost','dependency-changed'):
                if not d._label(e.node) or e.node not in by_name:
                    raise ValueError('known dependency node required')
                if e.kind in ('use-described','last-use-described'):
                    if e.phase=='physical-entry' and e.node not in publication:
                        raise ValueError('old-kernel object use outside publication-only physical label profile')
                    needed=closures[e.node]
                    if any(states[n]!='DESCRIBED' or n in closed for n in needed):
                        raise ValueError('use depends on stale, frozen or closed evidence')
                    for name in needed: uses[name]=dict(event=index,phase=e.phase,consumer=e.node)
                    if e.kind=='last-use-described':
                        closed.add(e.node);states[e.node]='LAST_USE_DESCRIBED'
                        markers[e.node]=dict(event=index,phase=e.phase)
                    affected=sorted(needed)
                else:
                    affected=sorted(name for name,required in closures.items() if e.node in required)
                    for name in affected: states[name]='STALE_DECLARED'
            elif e.node:
                raise ValueError('global event must not name a node')
            elif e.kind in UNKNOWN:
                affected=sorted(states)
                for name in states: states[name]='FROZEN_UNKNOWN'
                terminal=True
            elif e.kind=='init-return-described':
                if init_returned: raise ValueError('init return cannot repeat or reset lifetime')
                init_returned=True
                init_names={name for name,n in by_name.items() if n.kind=='module-init'}
                affected=sorted(name for name,required in closures.items() if required&init_names)
                for name in affected: states[name]='STALE_DECLARED'
            else:
                terminal=True
            transitions.append(dict(event=index,kind=e.kind,phase=e.phase,node=e.node,
                                    affected_nodes=affected,before=before,after=dict(states)))
            result['processed_events']=index+1
        return dict(result,overall='PENDING',trace_consistent=True,
            reason='declared phase/dependency consistency only; no real retention or release authority',
            node_states=states,latest_use_claims=uses,last_use_markers=markers,closed_nodes=sorted(closed),
            transitions=transitions,terminal=terminal)
    except ValueError as error:
        return dict(result,reason=str(error),node_states=states,latest_use_claims=uses,last_use_markers=markers,
                    closed_nodes=sorted(closed),transitions=transitions,
                    terminal=terminal,rejected_event=index)

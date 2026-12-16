#!/usr/bin/env python3
"""Pure HOST review states for declared events, not hardware or command states.

No event observer/dispatcher, clocks, journal, recovery or runtime admission.
Even an unchanged declared timeline never proves mapping continuity.
"""
from dataclasses import dataclass
import re

from relocation_plan import flags

PROFILE='q3-mapping-temporal-review-host-v1'
U64_MAX=(1<<64)-1
MAX_RESOURCES=16
MAX_EVENTS=2048
CHANGES=('translation-change','attribute-change','alias-change','unmap',
         'resource-release','resource-reuse','resource-migration','memory-offline',
         'cpu-domain-change','content-change')
CONTEXT=('shutdown-boundary','translation-regime-change')
UNKNOWN=('change-uncertain','timeout','interrupted','journal-failed',
         'observation-gap','completion-unknown')


@dataclass(frozen=True)
class Resource:
    allocation_id: str
    physical_start: int
    size: int
    provenance: str = 'host-fixture-only'


@dataclass(frozen=True)
class Event:
    kind: str
    boot: str
    attempt: str
    snapshot_id: str
    scope: str = 'global'
    allocation_id: str = ''
    physical_start: int = 0
    size: int = 0


def _id(value):
    return type(value) is str and re.fullmatch('[0-9a-f]{32}',value)


def _end(start,size):
    if (type(start) is not int or type(size) is not int or
            not 0<=start<=U64_MAX or not 0<size<=U64_MAX-start):
        raise ValueError('nonempty uint64 range without end overflow required')
    return start+size


def review(resources,events,*,boot,attempt,snapshot_id):
    """One immutable synthetic context; no rebaseline or restoration transition.

    A range change invalidates every overlapping declared resource, hence all
    its aliases. Unknown scope/effects freeze the whole review conservatively.
    STALE refers to the evidence bundle; content-change does not assert PTEs changed.
    """
    result=dict(profile=PROFILE,scope='HOST declared evidence-state transitions only',
        overall='REJECT',trace_consistent=False,reason='invalid review inputs',
        review_state='PREFIX_ONLY',resource_states={},processed_events=0,
        rejected_event=None,terminal=False,transitions=[],uses_described=0,
        observation_complete_verified=False,event_order_observed=False,
        mapping_verified=False,mapping_continuity_verified=False,
        alias_inventory_complete=False,actual_lifetime_proven=False,
        state_is_hardware_state=False,helper_implemented=False,helper_approved=False,
        authorization_verified=False,cache_protocol_verified=False,
        runtime_admission_enabled=False,**flags())
    states={};by_id={};transitions=[];index=None;terminal=False
    def state():
        values=set(states.values())
        for priority in ('FROZEN_UNKNOWN','CONTEXT_REVIEW_REQUIRED','STALE_DECLARED','UNDESCRIBED'):
            if priority in values: return 'PREFIX_ONLY' if priority=='UNDESCRIBED' else priority
        return 'DESCRIBED' if values else 'PREFIX_ONLY'
    try:
        if (not all(_id(x) for x in (boot,attempt,snapshot_id)) or
                len({boot,attempt,snapshot_id})!=3):
            raise ValueError('distinct typed synthetic boot/attempt/snapshot required')
        if (type(resources) is not tuple or not 1<=len(resources)<=MAX_RESOURCES or
                any(type(a) is not Resource for a in resources)):
            raise ValueError('bounded immutable typed resource tuple required')
        spans=[]
        for a in resources:
            if (not _id(a.allocation_id) or a.allocation_id in by_id or
                    type(a.provenance) is not str or a.provenance!='host-fixture-only'):
                raise ValueError('unique synthetic resource IDs required')
            end=_end(a.physical_start,a.size)
            if any(a.physical_start<hi and lo<end for lo,hi in spans):
                raise ValueError('declared resource extents overlap')
            spans.append((a.physical_start,end));by_id[a.allocation_id]=a
            states[a.allocation_id]='UNDESCRIBED'
        if type(events) is not tuple or len(events)>MAX_EVENTS:
            raise ValueError('bounded immutable event tuple required')
        for index,e in enumerate(events):
            if terminal: raise ValueError('terminal/frozen review: no later event, query or cleanup')
            if (type(e) is not Event or type(e.kind) is not str or
                    e.kind not in CHANGES+CONTEXT+UNKNOWN+('describe','use-described','finish-described') or
                    type(e.boot) is not str or e.boot!=boot or
                    type(e.attempt) is not str or e.attempt!=attempt or
                    type(e.snapshot_id) is not str or e.snapshot_id!=snapshot_id or
                    type(e.scope) is not str or e.scope not in ('resource','range','global','unknown') or
                    type(e.allocation_id) is not str or
                    type(e.physical_start) is not int or type(e.size) is not int):
                raise ValueError('typed same-context declared event required; no recovery API')
            if e.scope=='resource':
                if e.allocation_id not in by_id or e.physical_start or e.size:
                    raise ValueError('resource scope requires one known ID and no range')
                targets=[e.allocation_id]
            elif e.scope=='range':
                if e.allocation_id: raise ValueError('range scope cannot hide aliases behind an ID')
                end=_end(e.physical_start,e.size)
                targets=[key for key,a in by_id.items()
                         if e.physical_start<a.physical_start+a.size and a.physical_start<end]
            else:
                if e.allocation_id or e.physical_start or e.size:
                    raise ValueError('global/unknown scope requires empty resource/range fields')
                targets=list(by_id)
            before=dict(states)
            if e.kind in ('describe','use-described'):
                if e.scope!='resource': raise ValueError('description/use must name one resource')
                key=targets[0]
                if e.kind=='describe':
                    if states[key]!='UNDESCRIBED':
                        raise ValueError('no repeated snapshot, restore, epoch reset or rebaseline')
                    states[key]='DESCRIBED'
                else:
                    if states[key]!='DESCRIBED':
                        raise ValueError('use cannot rely on undescribed, stale or unbridged evidence')
                    result['uses_described']+=1
            elif e.kind=='finish-described':
                if e.scope!='global': raise ValueError('terminal description must be global')
                terminal=True
            elif e.kind in UNKNOWN or e.scope=='unknown':
                targets=list(by_id)
                for key in states: states[key]='FROZEN_UNKNOWN'
                terminal=True
            elif e.kind in CONTEXT:
                if e.scope!='global': raise ValueError('context boundary affects the whole review')
                for key in states:
                    if states[key]!='STALE_DECLARED': states[key]='CONTEXT_REVIEW_REQUIRED'
            else:
                if e.kind=='cpu-domain-change' and e.scope!='global':
                    raise ValueError('CPU domain change must be global or unknown')
                for key in targets: states[key]='STALE_DECLARED'
            transitions.append(dict(event=index,kind=e.kind,scope=e.scope,
                affected_resources=targets,before=before,after=dict(states)))
            result['processed_events']=index+1
        return dict(result,overall='PENDING',trace_consistent=True,
            reason='declared sequence consistent only; observation and real continuity unproven',
            review_state='TERMINAL' if terminal and state()!='FROZEN_UNKNOWN' else state(),
            resource_states=states,terminal=terminal,transitions=transitions)
    except ValueError as error:
        return dict(result,reason=str(error),review_state=state(),resource_states=states,
                    terminal=terminal,transitions=transitions,rejected_event=index)

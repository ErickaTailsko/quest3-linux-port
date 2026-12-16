#!/usr/bin/env python3
"""Pure HOST composition of static staging claims and temporal review states.

Derivations and notes are metadata only. No actual observation, context bridge,
PTE access, writer, dispatcher, recovery or runtime admission exists here.
"""
from dataclasses import dataclass

import cache_publication_plan as c
import direct_staging_trace as phase
import mapping_temporal_review as t
import returned_layout as r
import staging_mapping_binding as s
from relocation_plan import flags

PROFILE='q3-staging-temporal-binding-host-v1'
MAX_NOTES=128


@dataclass(frozen=True)
class Note:
    before_step: int
    event: t.Event


def review(image,initrd,prepared_dtb,allocations,resources,steps,views,*,config_bytes,
           declared_page_bytes,boot,attempt,snapshot_id,buffer_bytes=r.PAGE,
           stride=64,effect_lines=None,icache_line=64,notes=()):
    """Notes add invalidation only, before an unchanged source step (or EOF).

    Initial descriptions are declared snapshot premises, NOT observed mappings.
    Both irreversible and global-shutdown fences require context review.
    Ordinary write uses do not assert a PTE mutation or prove publication.
    """
    result=dict(profile=PROFILE,scope='HOST derived temporal consistency of declared staging only',
        overall='REJECT',reason='invalid temporal binding',static_binding=None,temporal=None,
        origins=[],first_rejected_origin=None,full_fixture_description=False,
        context_bridge_verified=False,mapping_continuity_verified=False,
        observation_complete_verified=False,event_order_observed=False,
        mapping_verified=False,page_tables_verified=False,alias_inventory_complete=False,
        actual_lifetime_proven=False,helper_implemented=False,helper_approved=False,
        authorization_verified=False,cache_protocol_verified=False,
        runtime_admission_enabled=False,**flags())
    try:
        static=s.review(image,initrd,prepared_dtb,allocations,resources,steps,views,
            config_bytes=config_bytes,declared_page_bytes=declared_page_bytes,
            boot=boot,attempt=attempt,snapshot_id=snapshot_id,buffer_bytes=buffer_bytes,
            stride=stride,effect_lines=effect_lines,icache_line=icache_line)
        result['static_binding']=static
        if static['overall']=='REJECT': raise ValueError('static binding: '+static['reason'])
        if not static['static_projection_matches']:
            return dict(result,overall='PENDING',reason='static profile unresolved; temporal layer not evaluated')
        if type(notes) is not tuple or len(notes)>MAX_NOTES:
            raise ValueError('bounded immutable invalidation note tuple required')
        declared=tuple(t.Resource(a.allocation_id,a.physical_start,a.allocated_bytes) for a in resources)
        def event(kind,**kwargs): return t.Event(kind,boot,attempt,snapshot_id,**kwargs)
        descriptions=tuple(event('describe',scope='resource',allocation_id=a.allocation_id) for a in resources)
        if not t.review(declared,descriptions,boot=boot,attempt=attempt,snapshot_id=snapshot_id)['trace_consistent']:
            raise ValueError('invalid declared initial resource snapshot')
        note_at={};previous=-1
        for index,note in enumerate(notes):
            if (type(note) is not Note or type(note.before_step) is not int or
                    not previous<=note.before_step<=len(steps) or note.before_step<0 or
                    type(note.event) is not t.Event or type(note.event.kind) is not str or
                    note.event.kind not in t.CHANGES+t.CONTEXT+t.UNKNOWN):
                raise ValueError('ordered in-range notes may only invalidate; no describe/use/restore notes')
            check=t.review(declared,descriptions+(note.event,),boot=boot,attempt=attempt,snapshot_id=snapshot_id)
            if check['overall']=='REJECT': raise ValueError('invalid note: '+check['reason'])
            note_at.setdefault(note.before_step,[]).append((index,note.event))
            previous=note.before_step
        uses={}
        for entry in static['event_projections']:
            uses.setdefault(entry['step'],[]).append(entry)
        derived=list(descriptions)
        origins=[dict(step=None,source='declared-snapshot',allocation_id=a.allocation_id) for a in resources]
        def append(e,index,source,**details):
            if len(derived)>=t.MAX_EVENTS: raise ValueError('derived temporal review exceeds event budget')
            derived.append(e);origins.append(dict(step=index,source=source,**details))
        for index in range(len(steps)+1):
            for note_index,e in note_at.get(index,()):
                append(e,index,'invalidation-note',note=note_index)
            if index==len(steps): break
            e=steps[index]
            if ((type(e) is phase.Event and e.kind=='irreversible-boundary') or
                    (type(e) is c.Event and e.kind=='global-shutdown')):
                append(event('shutdown-boundary'),index,'context-fence',kind=e.kind)
            for entry in uses.get(index,()):
                append(event('use-described',scope='resource',allocation_id=entry['allocation_id']),
                       index,'projection-use',lane=entry['lane'],allocation_id=entry['allocation_id'])
            if type(e) is phase.Event:
                if e.kind in phase.UNCERTAIN:
                    append(event('observation-gap' if e.kind=='restart' else e.kind),index,'uncertainty',kind=e.kind)
                elif e.kind in ('mapping-changed','handle-lost'):
                    append(event('change-uncertain',scope='unknown'),index,'uncertain-scope',kind=e.kind)
                elif (e.kind in phase.FAILURES or e.kind=='entry-described' or
                      (e.kind=='read-complete' and not e.amount)):
                    append(event('finish-described'),index,'terminal-description',kind=e.kind)
        temporal=t.review(declared,tuple(derived),boot=boot,attempt=attempt,snapshot_id=snapshot_id)
        bad=temporal['rejected_event']
        origin=origins[bad] if bad is not None and bad<len(origins) else None
        return dict(result,overall=temporal['overall'],reason=temporal['reason'],
            temporal=temporal,origins=origins,first_rejected_origin=origin,
            # No context bridge can be established by this profile's inputs.
            full_fixture_description=False)
    except ValueError as error:
        return dict(result,reason=str(error))

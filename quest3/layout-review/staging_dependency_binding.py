#!/usr/bin/env python3
"""HOST dependency-use derivation with independent context/lifetime verdicts.

No inferred last-use, real refs, release, observer, device calls or context bridge.
Passing declared dependency lifetime never overrides the context-layer rejection.
"""
from dataclasses import dataclass

import dependency_lifetime_review as l
import dependency_retention_review as d
import direct_staging_trace as p
import returned_layout as r
import staging_temporal_binding as t
from relocation_plan import flags

PROFILE='q3-staging-dependency-binding-host-v1'
MAX_NOTES=128
NODE_NOTES=('dependency-lost','dependency-changed','last-use-described')


@dataclass(frozen=True)
class DependencyNote:
    before_step: int
    kind: str
    node: str = ''


def review(image,initrd,prepared_dtb,allocations,resources,steps,views,nodes,*,
           config_bytes,declared_page_bytes,boot,attempt,snapshot_id,last_va_roots,
           publication_roots,retained_nodes,published_nodes,module_phase,
           buffer_bytes=r.PAGE,stride=64,effect_lines=None,icache_line=64,
           temporal_notes=(),dependency_notes=()):
    """Keep source indices and all context fences; dependency edges are supplied.

    Conservative requirements use every last-VA root at projected work points,
    final-clean and immediately before described entry. This is not discovery
    of actual machine-code accesses or a claim of their complete inventory.
    """
    result=dict(profile=PROFILE,scope='HOST dependency use origins on declared staging only',
        overall='REJECT',reason='invalid staging dependency binding',
        context_binding=None,lifetime=None,origins=[],first_lifetime_rejected_origin=None,
        full_fixture_description=False,last_use_markers_inferred=False,
        dependency_lifetime_verified=False,dependency_inventory_complete=False,
        context_bridge_verified=False,mapping_continuity_verified=False,
        last_use_observed=False,observation_complete_verified=False,
        event_order_observed=False,release_authorized=False,mapping_verified=False,
        helper_implemented=False,helper_approved=False,authorization_verified=False,
        cache_protocol_verified=False,runtime_admission_enabled=False,**flags())
    try:
        context=t.review(image,initrd,prepared_dtb,allocations,resources,steps,views,
            config_bytes=config_bytes,declared_page_bytes=declared_page_bytes,
            boot=boot,attempt=attempt,snapshot_id=snapshot_id,buffer_bytes=buffer_bytes,
            stride=stride,effect_lines=effect_lines,icache_line=icache_line,notes=temporal_notes)
        result['context_binding']=context
        if context['temporal'] is None:
            return dict(result,overall=context['overall'],reason='context/static layer unresolved or rejected; dependencies not evaluated')
        graph=d.review(resources,nodes,boot=boot,attempt=attempt,last_va_roots=last_va_roots,
            publication_roots=publication_roots,retained_nodes=retained_nodes,
            published_nodes=published_nodes,module_phase=module_phase)
        if graph['overall']=='REJECT': raise ValueError('dependency graph: '+graph['reason'])
        if type(dependency_notes) is not tuple or len(dependency_notes)>MAX_NOTES:
            raise ValueError('bounded immutable dependency notes required')
        names={n.name for n in nodes};note_at={};previous=-1
        for index,note in enumerate(dependency_notes):
            if (type(note) is not DependencyNote or type(note.before_step) is not int or
                    not 0<=note.before_step<=len(steps) or note.before_step<previous or
                    type(note.kind) is not str or
                    note.kind not in NODE_NOTES+l.UNKNOWN+('init-return-described',) or
                    type(note.node) is not str):
                raise ValueError('ordered in-range invalidation/closure notes only; no restore/use/release notes')
            if note.kind in NODE_NOTES:
                if note.node not in names: raise ValueError('note must name a declared dependency')
            elif note.node:
                raise ValueError('global dependency note cannot name a node')
            note_at.setdefault(note.before_step,[]).append((index,note))
            previous=note.before_step
        work={}
        for entry in context['static_binding']['event_projections']:
            work.setdefault(entry['step'],[]).append(entry)
        resource_nodes={n.allocation_id:n.name for n in nodes if n.allocation_id}
        current='staging';derived=[];origins=[]
        def append(kind,node,index,source,**details):
            if len(derived)>=l.MAX_EVENTS: raise ValueError('derived dependency review exceeds event budget')
            derived.append(l.Event(kind,boot,attempt,snapshot_id,current,node))
            origins.append(dict(step=index,source=source,node=node,phase=current,**details))
        def caller_uses(index,source,**details):
            for root in last_va_roots: append('use-described',root,index,source,**details)
        for index in range(len(steps)+1):
            for note_index,note in note_at.get(index,()):
                append(note.kind,note.node,index,'dependency-note',note=note_index)
            if index==len(steps): break
            e=steps[index]
            if type(e) is p.Event:
                if e.kind=='seal': current='sealed'
                elif e.kind=='irreversible-boundary': current='shutdown'
                elif e.kind=='final-clean': current='last-va'
            for entry in work.get(index,()):
                caller_uses(index,'projected-caller-requirement',lane=entry['lane'],
                            allocation_id=entry['allocation_id'])
                append('use-described',resource_nodes[entry['allocation_id']],index,
                       'projected-resource-use',lane=entry['lane'],allocation_id=entry['allocation_id'])
            if type(e) is p.Event:
                if e.kind=='final-clean':
                    caller_uses(index,'final-clean-caller-requirement')
                elif e.kind=='entry-described':
                    current='last-va'
                    caller_uses(index,'pre-entry-caller-requirement')
                    current='physical-entry'
                    for name in publication_roots:
                        append('use-described',name,index,'publication-entry-requirement')
                    append('finish-described','',index,'terminal-description',source_kind=e.kind)
                elif e.kind in p.UNCERTAIN or e.kind in ('mapping-changed','handle-lost'):
                    kind=e.kind if e.kind in l.UNKNOWN else 'unknown-effect'
                    append(kind,'',index,'source-uncertainty',source_kind=e.kind)
                elif e.kind in p.FAILURES or (e.kind=='read-complete' and not e.amount):
                    append('finish-described','',index,'terminal-description',source_kind=e.kind)
        lifetime=l.review(resources,nodes,tuple(derived),boot=boot,attempt=attempt,
            snapshot_id=snapshot_id,last_va_roots=last_va_roots,publication_roots=publication_roots,
            retained_nodes=retained_nodes,published_nodes=published_nodes,module_phase=module_phase)
        bad=lifetime['rejected_event']
        origin=origins[bad] if bad is not None and bad<len(origins) else None
        rejected=context['overall']=='REJECT' or lifetime['overall']=='REJECT'
        return dict(result,overall='REJECT' if rejected else 'PENDING',
            reason='independent context and declared-lifetime obligations; no positive verdict overrides a rejection',
            lifetime=lifetime,origins=origins,first_lifetime_rejected_origin=origin)
    except ValueError as error:
        return dict(result,reason=str(error))

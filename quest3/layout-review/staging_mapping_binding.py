#!/usr/bin/env python3
"""HOST single-snapshot label composition, NOT a writer or mapping API.

A snapshot ID is only a consistency label. Applying static claims to several
phase events does not demonstrate real mapping continuity between those phases.
"""
from dataclasses import dataclass

import cache_publication_plan as c
import mapping_projection_review as m
import returned_layout as r
import staging_page_binding as p
from relocation_plan import flags

PROFILE='q3-staging-mapping-binding-host-v1'


@dataclass(frozen=True)
class View:
    allocation_id: str
    snapshot_id: str
    write_alias: str
    write_virtual_start: int
    maintenance_alias: str
    maintenance_virtual_start: int
    segments: tuple
    provenance: str = 'host-fixture-only'


def review(image,initrd,prepared_dtb,allocations,resources,steps,views,*,config_bytes,
           declared_page_bytes,boot,attempt,snapshot_id,buffer_bytes=r.PAGE,
           stride=64,effect_lines=None,icache_line=64):
    """Bind six resources and derived write/PoC ranges in ONE unchanged timeline.

    Executable/I-cache mapping effects, temporal permission changes and the
    streaming buffer mapping are outside this static resource-view profile.
    """
    result=dict(profile=PROFILE,scope='HOST synthetic single-snapshot staging projections only',
        overall='REJECT',reason='invalid binding inputs',page_binding=None,
        snapshot_id=None,static_projection_matches=False,full_fixture_description=False,
        required_projections=[],event_projections=[],
        mapping_verified=False,page_tables_verified=False,alias_inventory_complete=False,
        mapping_continuity_verified=False,attributes_verified=False,permissions_verified=False,
        canonical_va_verified=False,actual_lifetime_proven=False,geometry_verified=False,
        page_boundary_contract_verified=False,icache_effects_evaluated=False,
        streaming_buffer_mapping_evaluated=False,phase_snapshots_supported=False,
        helper_implemented=False,helper_approved=False,authorization_verified=False,
        cache_protocol_verified=False,runtime_admission_enabled=False,**flags())
    try:
        r._nonce(snapshot_id)
        if snapshot_id in (boot,attempt): raise ValueError('distinct synthetic snapshot context required')
        result['snapshot_id']=snapshot_id
        page=p.review(image,initrd,prepared_dtb,allocations,resources,steps,
            config_bytes=config_bytes,declared_page_bytes=declared_page_bytes,
            boot=boot,attempt=attempt,buffer_bytes=buffer_bytes,stride=stride,
            effect_lines=effect_lines,icache_line=icache_line)
        result['page_binding']=page
        if page['overall']=='REJECT': raise ValueError('page binding: '+page['reason'])
        if page['staging'] is None:
            return dict(result,overall='PENDING',reason='unsupported page composition; views not evaluated')
        if (type(views) is not tuple or len(views)!=6 or any(type(v) is not View for v in views)):
            raise ValueError('exact immutable tuple of six typed resource views required')
        by_id={a.allocation_id:a for a in resources};by_view={}
        for v in views:
            if (type(v.allocation_id) is not str or v.allocation_id not in by_id or
                    v.allocation_id in by_view or type(v.snapshot_id) is not str or
                    v.snapshot_id!=snapshot_id or type(v.provenance) is not str or
                    v.provenance!='host-fixture-only' or not m._name(v.write_alias) or
                    not m._name(v.maintenance_alias)):
                raise ValueError('exact resource/single-snapshot view labels required')
            a=by_id[v.allocation_id]
            for base in (v.write_virtual_start,v.maintenance_virtual_start):
                m._end(base,a.allocated_bytes)
                if base%declared_page_bytes: raise ValueError('whole-page logical VA bases required')
            by_view[v.allocation_id]=v
        def project(a,offset,size,lane,step=None):
            v=by_view[a.allocation_id]
            alias=v.write_alias if lane=='write' else v.maintenance_alias
            base=v.write_virtual_start if lane=='write' else v.maintenance_virtual_start
            projection=m.review(a.physical_start,a.allocated_bytes,v.segments,
                alias_id=alias,virtual_start=base+offset,expected_pa=a.physical_start+offset,
                size=size,stride=stride,page_bytes=declared_page_bytes,effect_lines=effect_lines)
            if projection['projection_status']!='PASS':
                raise ValueError('resource projection: '+projection['reason'])
            if lane=='write' and any(v.segments[s['segment']].permissions!='rw'
                                     for s in projection['projected_spans']):
                raise ValueError('declared write alias must be RW throughout its envelope')
            return dict(step=step,kind=a.kind,allocation_id=a.allocation_id,lane=lane,
                        offset=offset,size=size,projection=projection)
        required=[]
        for a in resources:
            for lane in ('write','maintenance'):
                required.append(project(a,a.required_offset,a.required_bytes,lane))
        # m.review validates each resource separately. Also reject VA collisions
        # between resources in the same declared address space.
        spans=[]
        for v in views:
            for s in v.segments:
                for owner,lo,hi in spans:
                    if owner!=v.allocation_id and m._overlap(
                            (s.virtual_start,s.virtual_start+s.size),(lo,hi)):
                        raise ValueError('cross-resource VA collision in declared snapshot')
                spans.append((v.allocation_id,s.virtual_start,s.virtual_start+s.size))
        result['required_projections']=required
        events=[]
        for link in page['staging']['derived_payload_write_links']:
            a=by_id[link['allocation_id']]
            events.append(project(a,link['offset'],link['size'],'write',link['step']))
        for index,e in enumerate(steps):
            if type(e) is c.Event and e.kind in ('write-claimed','poc-claimed'):
                a=by_id[e.allocation_id]
                events.append(project(a,e.offset,e.size,
                                      'write' if e.kind=='write-claimed' else 'maintenance',index))
        events.sort(key=lambda entry:entry['step'])
        return dict(result,overall='PENDING',
            reason='static label consistency only; no mappings, continuity or physical publication proven',
            static_projection_matches=True,full_fixture_description=page['full_fixture_description'],
            event_projections=events)
    except ValueError as error:
        return dict(result,reason=str(error))

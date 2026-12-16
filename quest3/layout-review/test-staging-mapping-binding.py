#!/usr/bin/env python3
"""Synthetic static VAs only; never create mappings, write payloads or query PTEs."""
from dataclasses import replace
import importlib.util
from pathlib import Path

import mapping_projection_review as m
import staging_mapping_binding as v
from relocation_plan import flags

here=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('mapping_binding_cases',here/'test-staging-page-binding.py')
cases=importlib.util.module_from_spec(spec);spec.loader.exec_module(cases)
DATA=cases.cases.DATA
LARGE=cases.cases.LARGE
SNAPSHOT='d'*32


def views(data=DATA):
    result=[]
    for i,a in enumerate(data[4]):
        base=(1<<40)+i*(1<<32);other=base+(1<<30)
        segments=(m.Projection('writer',base,a.physical_start,a.allocated_bytes),
                  m.Projection('maintenance',other,a.physical_start,a.allocated_bytes,permissions='r'))
        result.append(v.View(a.allocation_id,SNAPSHOT,'writer',base,'maintenance',other,segments))
    return tuple(result)


VIEWS=views()


def review(data=DATA,declared_views=VIEWS,**kwargs):
    options=dict(config_bytes=cases.CONFIG,declared_page_bytes=4096,
                 boot=cases.cases.BOOT,attempt=cases.cases.ATTEMPT,
                 snapshot_id=SNAPSHOT,effect_lines=(64,128))
    options.update(kwargs)
    result=v.review(*data,declared_views,**options)
    assert result['overall'] in ('PENDING','REJECT')
    for key in (*flags(),'mapping_verified','page_tables_verified','alias_inventory_complete',
                'mapping_continuity_verified','attributes_verified','permissions_verified',
                'canonical_va_verified','actual_lifetime_proven','geometry_verified',
                'page_boundary_contract_verified','icache_effects_evaluated',
                'streaming_buffer_mapping_evaluated','phase_snapshots_supported',
                'helper_implemented','helper_approved','authorization_verified',
                'cache_protocol_verified','runtime_admission_enabled'):
        assert result[key] is False
    return result


def rejected(*args,**kwargs):
    result=review(*args,**kwargs)
    assert result['overall']=='REJECT',result
    return result


matched=review()
assert matched['static_projection_matches'] and matched['full_fixture_description']
assert len(matched['required_projections'])==12
links=matched['page_binding']['staging']['derived_payload_write_links']
assert len(matched['event_projections'])==len(links)+3+6
for entry in matched['event_projections']:
    assert entry['projection']['projection_status']=='PASS'
    if entry['lane']=='write':
        assert all(VIEWS[next(i for i,v in enumerate(VIEWS) if v.allocation_id==entry['allocation_id'])].segments[
            s['segment']].permissions=='rw' for s in entry['projection']['projected_spans'])
assert review(declared_views=tuple(replace(x) for x in VIEWS))==matched  # Replay != continuity.
assert review(effect_lines=None)['static_projection_matches']
assert not review(effect_lines=None)['full_fixture_description']
large=review(LARGE,views(LARGE),config_bytes=cases.STOCK,buffer_bytes=65536)
assert large['full_fixture_description'] and not large['mapping_continuity_verified']
unsupported=review(config_bytes=cases.config64,declared_page_bytes=65536,buffer_bytes=65536)
assert unsupported['overall']=='PENDING' and not unsupported['static_projection_matches']
rejected(LARGE,views(LARGE))
rejected(cases.small_buffer,views(cases.small_buffer))
for bad in (list(VIEWS),(),VIEWS[:-1],VIEWS+(VIEWS[0],),VIEWS[:5]+VIEWS[:1]):
    rejected(declared_views=bad)
for field,bad in (('allocation_id','e'*32),('snapshot_id','e'*32),
                  ('write_virtual_start',True),('write_virtual_start',VIEWS[0].write_virtual_start+4096),
                  ('maintenance_alias','missing'),('provenance','runtime-verified')):
    rejected(declared_views=(replace(VIEWS[0],**{field:bad}),)+VIEWS[1:])
for changes in ({'permissions':'r'},{'permissions':'rx'},{'memory_type':'normal-nc'}):
    changed=replace(VIEWS[0],segments=(replace(VIEWS[0].segments[0],**changes),VIEWS[0].segments[1]))
    rejected(declared_views=(changed,)+VIEWS[1:])
partial=replace(VIEWS[0],segments=(replace(VIEWS[0].segments[0],size=4096),VIEWS[0].segments[1]))
rejected(declared_views=(partial,)+VIEWS[1:])
rejected(declared_views=(replace(VIEWS[0],segments=list(VIEWS[0].segments)),)+VIEWS[1:])
rejected(snapshot_id=cases.cases.BOOT)
rejected(boot='e'*32)

# Each resource is internally coherent, but two resources claim identical VAs.
first,second=VIEWS[:2]
collision=replace(second,write_virtual_start=first.write_virtual_start,
    maintenance_virtual_start=first.maintenance_virtual_start,
    segments=(replace(second.segments[0],virtual_start=first.write_virtual_start),
              replace(second.segments[1],virtual_start=first.maintenance_virtual_start)))
cross=rejected(declared_views=VIEWS[:1]+(collision,)+VIEWS[2:])
assert 'cross-resource VA collision' in cross['reason']

# A coherent replacement of all numeric VAs still proves no real mapping.
shifted=tuple(replace(x,write_virtual_start=x.write_virtual_start+(1<<38),
    maintenance_virtual_start=x.maintenance_virtual_start+(1<<38),
    segments=tuple(replace(s,virtual_start=s.virtual_start+(1<<38)) for s in x.segments)) for x in VIEWS)
assert review(declared_views=shifted)['full_fixture_description']
assert not review(declared_views=shifted)['mapping_verified']
for end in (0,1,cases.cases.seal,cases.cases.boundary,len(DATA[-1])-1):
    assert not review((*DATA[:-1],DATA[-1][:end]))['full_fixture_description']
failed=(*DATA[:-1],DATA[-1][:cases.cases.seal]+(cases.cases.phase('timeout'),))
assert not review(failed)['full_fixture_description']
rejected((*DATA[:-1],failed[-1]+(DATA[-1][cases.cases.clean],)))
rejected((*DATA[:-1],DATA[-1][:cases.cases.seal]+(DATA[-1][cases.cases.clean],)+DATA[-1][cases.cases.seal:]))
print('PASS HOST staging/mapping binding: exact six resource views, single static snapshot, derived writes/PoC, RW writer and cross-resource VA collision refusals; coherent VAs never prove mapping continuity or runtime')

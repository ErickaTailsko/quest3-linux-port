#!/usr/bin/env python3
"""Synthetic VA/PA labels; never inspect a live address or execute cache code."""
from dataclasses import replace
import random

import mapping_projection_review as v
from relocation_plan import flags

PA=1<<36
VA=1<<40
PAGE=4096
SEGMENTS=(v.Projection('primary',VA,PA,PAGE),
          v.Projection('primary',VA+PAGE,PA+PAGE,PAGE),
          v.Projection('secondary',VA+8*PAGE,PA,2*PAGE,permissions='r'))


def review(segments=SEGMENTS,**kwargs):
    options=dict(alias_id='primary',virtual_start=VA+PAGE-1,expected_pa=PA+PAGE-1,
                 size=2,stride=64,page_bytes=PAGE,effect_lines=(64,128))
    options.update(kwargs)
    result=v.review(PA,2*PAGE,segments,**options)
    assert result['overall'] in ('PENDING','REJECT')
    for key in (*flags(),'mapping_verified','page_tables_verified','canonical_va_verified',
                'physical_address_width_verified','alias_inventory_complete','attributes_verified',
                'page_size_verified','page_boundary_contract_verified',
                'permissions_verified','actual_lifetime_proven','geometry_verified',
                'helper_implemented','helper_approved','authorization_verified',
                'cache_protocol_verified','runtime_admission_enabled'):
        assert result[key] is False
    return result


def rejected(*args,**kwargs):
    result=review(*args,**kwargs)
    assert result['overall']=='REJECT',result
    return result


matched=review()
assert matched['projection_status']=='PASS' and matched['declared_projection_matches']
assert matched['virtual_envelope']==[VA,VA+2*PAGE] and len(matched['projected_spans'])==2
assert matched['page_review']['page_envelope']==[PA,PA+2*PAGE]
assert review(tuple(replace(s) for s in SEGMENTS))==matched  # Replay is not lifetime.
assert review(effect_lines=None)['projection_status']=='PASS'
assert review(effect_lines=None)['page_review']['domain_status']=='PENDING'
zero=review(size=0,virtual_start=0,expected_pa=0,alias_id='unknown')
assert zero['projection_status']=='NOOP' and not zero['declared_projection_matches']
for segments in ([],(),SEGMENTS*(v.MAX_SEGMENTS+1)):
    rejected(segments)
for field,bad in (('alias_id',''),('alias_id',[]),('virtual_start',True),
                  ('physical_start',-1),('size',0),('size',PAGE-1),
                  ('memory_type','unknown'),('permissions','rwx'),
                  ('shareability','unknown'),('provenance','runtime-verified')):
    rejected((replace(SEGMENTS[0],**{field:bad}),)+SEGMENTS[1:])
for field in ('virtual_start','expected_pa','size'):
    for bad in (True,-1,'0',None,v.p.U64_MAX+1):
        rejected(**{field:bad})
rejected(alias_id='missing')
rejected(segments=SEGMENTS[:1]+SEGMENTS[2:])  # Base translates but next page is absent.
rejected((replace(SEGMENTS[0],size=2*PAGE),)+SEGMENTS[1:])  # Ambiguous overlap.
rejected((SEGMENTS[0],replace(SEGMENTS[1],physical_start=PA),SEGMENTS[2]))
rejected((replace(SEGMENTS[0],physical_start=PA+2*PAGE),)+SEGMENTS[1:])
rejected(expected_pa=PA+PAGE-2)  # Page offset mismatch.
for field,value in (('memory_type','normal-nc'),('memory_type','device'),
                    ('shareability','outer'),('permissions','rx')):
    rejected(SEGMENTS[:2]+(replace(SEGMENTS[2],**{field:value}),))
for memory,share in (('normal-nc','inner'),('device','none'),('normal-wb','outer')):
    rejected(tuple(replace(s,memory_type=memory,shareability=share) for s in SEGMENTS))
rejected((replace(SEGMENTS[0],virtual_start=v.p.U64_MAX-4095),)+SEGMENTS[1:])
rejected(virtual_start=v.p.U64_MAX,size=1)
overflow=rejected(virtual_start=v.p.U64_MAX-65,expected_pa=PA+4030,size=1)
assert 'virtual page envelope overflows' in overflow['reason']
assert review(page_bytes=8192)['overall']=='PENDING'

# Virtual adjacency is not physical adjacency. Even a base-correct request of
# one byte is rejected if the rest of its containing page lacks a whole segment.
rejected((replace(SEGMENTS[0],size=64),)+SEGMENTS[1:],virtual_start=VA,expected_pa=PA,size=1)

# Deterministic independent request-endpoint oracle plus exact envelope length,
# crossing segment edges. This is not exhaustive enumeration of all bytes.
rng=random.Random(20261125)
for _ in range(2000):
    offset=rng.randrange(2*PAGE);size=rng.randrange(1,2*PAGE-offset+1)
    result=review(virtual_start=VA+offset,expected_pa=PA+offset,size=size)
    assert result['projection_status']=='PASS'
    spans=result['projected_spans']
    for delta in (0,size-1):
        virtual=VA+offset+delta;physical=PA+offset+delta
        selected=[s for s in SEGMENTS if s.alias_id=='primary' and s.virtual_start<=virtual<s.virtual_start+s.size]
        assert len(selected)==1 and selected[0].physical_start+virtual-selected[0].virtual_start==physical
    assert sum(s['virtual_interval'][1]-s['virtual_interval'][0] for s in spans)==result['virtual_envelope'][1]-result['virtual_envelope'][0]

# Bounded in segment count, not allocation size.
huge=v.review(0,1<<60,(v.Projection('primary',VA,0,1<<60),),
              alias_id='primary',virtual_start=VA,expected_pa=0,size=1<<60,
              effect_lines=(64,4096))
assert huge['overall']=='PENDING' and huge['projection_status']=='PASS'
assert len(huge['projected_spans'])==1 and not huge['mapping_verified']
print('PASS HOST mapping projection: whole-envelope segmented VA/PA relation, declared alias attribute/W^X conflicts, holes/overflow/types, 2000 synthetic requests and huge constant-segment case; no PTE/ownership/lifetime proof')

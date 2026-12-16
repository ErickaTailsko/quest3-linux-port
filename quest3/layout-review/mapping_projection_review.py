#!/usr/bin/env python3
"""Pure HOST VA/PA label arithmetic; no PTE inspection or mapping creation.

One declared resource and one static address-space snapshot. Records are
synthetic claims, never evidence of exhaustive aliases, ownership or lifetime.
"""
from dataclasses import dataclass
import re

import cache_page_envelope as p
from relocation_plan import flags

PROFILE='q3-mapping-projection-host-v1'
MAX_SEGMENTS=64


@dataclass(frozen=True)
class Projection:
    alias_id: str
    virtual_start: int
    physical_start: int
    size: int
    memory_type: str = 'normal-wb'
    shareability: str = 'inner'
    permissions: str = 'rw'
    provenance: str = 'host-fixture-only'


def _name(value):
    return type(value) is str and re.fullmatch('[a-z][a-z0-9_-]{0,63}',value)


def _end(start,size):
    if (type(start) is not int or type(size) is not int or
            not 0<=start<=p.U64_MAX or not 0<size<=p.U64_MAX-start):
        raise ValueError('nonempty uint64 segment without end overflow required')
    return start+size


def _overlap(a,b): return a[0]<b[1] and b[0]<a[1]


def review(owned_pa,owned_bytes,segments,*,alias_id,virtual_start,expected_pa,size,
           stride=64,page_bytes=4096,effect_lines=None):
    """Project the WHOLE page envelope, not just a translated request base.

    Only normal-WB/inner targets are in this narrow maintenance-label profile.
    No inference about canonicality, actual page tables, translation permissions,
    TLBs, tags, physical address width or cache instructions is made.
    """
    result=dict(profile=PROFILE,scope='HOST one-resource static label projection only',
        overall='REJECT',projection_status='REJECT',reason='invalid request',
        declared_projection_matches=False,declared_aliases_consistent=False,
        virtual_envelope=None,projected_spans=[],page_review=None,
        mapping_verified=False,page_tables_verified=False,canonical_va_verified=False,
        physical_address_width_verified=False,alias_inventory_complete=False,
        page_size_verified=False,page_boundary_contract_verified=False,
        attributes_verified=False,permissions_verified=False,actual_lifetime_proven=False,
        geometry_verified=False,helper_implemented=False,helper_approved=False,
        authorization_verified=False,cache_protocol_verified=False,
        runtime_admission_enabled=False,**flags())
    try:
        if (not _name(alias_id) or type(virtual_start) is not int or
                not 0<=virtual_start<=p.U64_MAX or type(size) is not int or
                not 0<=size<=p.U64_MAX-virtual_start):
            raise ValueError('typed alias and uint64 virtual request required')
        page=p.review(owned_pa,owned_bytes,expected_pa,size,stride,page_bytes,effect_lines=effect_lines)
        result['page_review']=page
        if page['overall']=='REJECT':
            raise ValueError('physical page envelope: '+page['reason'])
        if page['arithmetic_status']=='PENDING':
            return dict(result,overall='PENDING',projection_status='PENDING',reason=page['reason'])
        if type(segments) is not tuple or not 1<=len(segments)<=MAX_SEGMENTS:
            raise ValueError('bounded immutable projection tuple required')
        checked=[]
        for index,s in enumerate(segments):
            if (type(s) is not Projection or not _name(s.alias_id) or
                    type(s.provenance) is not str or s.provenance!='host-fixture-only' or
                    type(s.memory_type) is not str or s.memory_type not in ('normal-wb','normal-nc','device') or
                    type(s.shareability) is not str or s.shareability not in ('inner','outer','none') or
                    type(s.permissions) is not str or s.permissions not in ('r','rw','rx')):
                raise ValueError('typed synthetic projection attributes required; no RWX profile')
            ve=_end(s.virtual_start,s.size);pe=_end(s.physical_start,s.size)
            if s.virtual_start%page_bytes or s.physical_start%page_bytes or s.size%page_bytes:
                raise ValueError('projection segments must cover whole declared pages')
            if not owned_pa<=s.physical_start<pe<=owned_pa+owned_bytes:
                raise ValueError('projection outside one declared resource')
            checked.append((index,s,ve,pe))
        for i,(_,a,ave,ape) in enumerate(checked):
            for _,b,bve,bpe in checked[i+1:]:
                if _overlap((a.virtual_start,ave),(b.virtual_start,bve)):
                    raise ValueError('overlapping or ambiguous VA segments in one address space')
                if _overlap((a.physical_start,ape),(b.physical_start,bpe)):
                    if (a.memory_type,a.shareability)!=(b.memory_type,b.shareability):
                        raise ValueError('conflicting attributes on declared physical aliases')
                    if {a.permissions,b.permissions}=={'rw','rx'}:
                        raise ValueError('simultaneous writable/executable aliases outside static profile')
        result['declared_aliases_consistent']=True
        if not size:
            return dict(result,overall='PENDING',projection_status='NOOP',
                        reason='empty request; no translation, ownership or publication claimed')
        if virtual_start%page_bytes!=expected_pa%page_bytes:
            raise ValueError('VA/PA page offsets differ')
        lo=virtual_start//page_bytes*page_bytes
        hi=(virtual_start+size+page_bytes-1)//page_bytes*page_bytes
        if hi>p.U64_MAX: raise ValueError('virtual page envelope overflows uint64')
        result['virtual_envelope']=[lo,hi]
        cursor=lo;spans=[]
        for index,s,ve,pe in sorted(checked,key=lambda item:item[1].virtual_start):
            if s.alias_id!=alias_id or ve<=cursor or s.virtual_start>=hi: continue
            if s.virtual_start>cursor: raise ValueError('hole in requested alias page envelope')
            if s.memory_type!='normal-wb' or s.shareability!='inner':
                raise ValueError('target attributes outside normal-WB/inner profile')
            stop=min(ve,hi)
            actual=s.physical_start+cursor-s.virtual_start
            expected=expected_pa+cursor-virtual_start
            if actual!=expected: raise ValueError('PA projection differs inside full envelope')
            spans.append(dict(segment=index,virtual_interval=[cursor,stop],
                              physical_interval=[actual,actual+stop-cursor]))
            cursor=stop
            if cursor==hi: break
        if cursor!=hi: raise ValueError('incomplete requested alias page envelope')
        return dict(result,overall='PENDING',projection_status='PASS',
            reason='conditional arithmetic only; real mappings, aliases and lifetime unverified',
            declared_projection_matches=True,projected_spans=spans)
    except ValueError as error:
        return dict(result,reason=str(error))

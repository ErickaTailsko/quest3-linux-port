#!/usr/bin/env python3
"""Pure HOST page-boundary hypothesis; not a cache primitive or DMA wrapper.

An assumed page envelope is not a measured hardware line or verified mapping.
No adoption of draft ABI v2, no changes to existing range/ELF verifiers.
"""
from relocation_plan import flags

PROFILE='q3-cache-page-envelope-host-v1'
U64_MAX=(1<<64)-1
PAGES=(4096,16384,65536)
STRIDES=(16,32,64,128,256)
MAX_DOMAIN=32


def review(owned_start,owned_bytes,start,size,stride,page_bytes,*,effect_lines=None):
    """Conditional containment inside one entire, page-aligned declared extent.

    Hypothetical effects are L-aligned lines, with S dividing L and L dividing P.
    P is only an envelope assumption. No claim about physical cache propagation.
    Arithmetic is constant-time in request length, with a bounded line tuple.
    """
    result=dict(profile=PROFILE,scope='HOST declared page-boundary hypothesis only',
        overall='REJECT',arithmetic_status='REJECT',domain_status='PENDING',
        reason='invalid uint64 input or page/stride',step_interval=None,page_envelope=None,
        step_count=0,page_count=0,declared_domain_bounded=False,
        geometry_verified=False,page_size_verified=False,page_boundary_contract_verified=False,
        mapping_verified=False,actual_lifetime_proven=False,helper_called=False,
        helper_approved=False,runtime_admission_enabled=False,authorization_verified=False,
        cache_protocol_verified=False,inspected_bytes_executed=False,**flags())
    numbers=(owned_start,owned_bytes,start,size,stride,page_bytes)
    if any(type(x) is not int or not 0<=x<=U64_MAX for x in numbers):
        return result
    if not owned_bytes or any(not x or x&(x-1) for x in (stride,page_bytes)):
        return result
    if stride>page_bytes or page_bytes%stride:
        return dict(result,reason='stride incompatible with declared page')
    if owned_start+owned_bytes>U64_MAX or start+size>U64_MAX:
        return dict(result,reason='extent or request end overflows uint64')
    if effect_lines is not None:
        if (type(effect_lines) is not tuple or not 1<=len(effect_lines)<=MAX_DOMAIN or
                any(type(x) is not int or not 0<x<=U64_MAX or x&(x-1) for x in effect_lines) or
                len(set(effect_lines))!=len(effect_lines)):
            return dict(result,domain_status='REJECT',reason='bounded unique immutable line domain required')
        if any(x<stride or x>page_bytes or x%stride or page_bytes%x for x in effect_lines):
            return dict(result,domain_status='REJECT',reason='line domain incompatible with stride/page hypothesis')
    if page_bytes not in PAGES or stride not in STRIDES:
        return dict(result,overall='PENDING',arithmetic_status='PENDING',
                    reason='page or stride outside synthetic profile')
    if owned_start%page_bytes or owned_bytes%page_bytes:
        return dict(result,reason='entire declared extent must begin/end at page boundaries')
    if not size:
        return dict(result,overall='PENDING',arithmetic_status='NOOP',
                    reason='empty request; no ownership, barrier or publication claimed')
    end=start+size
    lo=start//stride*stride;hi=(end+stride-1)//stride*stride
    page_lo=start//page_bytes*page_bytes;page_hi=(end+page_bytes-1)//page_bytes*page_bytes
    if hi>U64_MAX or page_hi>U64_MAX:
        return dict(result,reason='rounded step or page end overflows uint64')
    if not owned_start<=page_lo<page_hi<=owned_start+owned_bytes:
        return dict(result,reason='page envelope outside one declared extent',
                    step_interval=[lo,hi],page_envelope=[page_lo,page_hi])
    return dict(result,overall='PENDING',arithmetic_status='PASS',
        domain_status='PASS' if effect_lines is not None else 'PENDING',
        reason='conditional page containment only; page boundary contract and hardware unverified',
        step_interval=[lo,hi],page_envelope=[page_lo,page_hi],
        step_count=(hi-lo)//stride,page_count=(page_hi-page_lo)//page_bytes,
        declared_domain_bounded=effect_lines is not None)

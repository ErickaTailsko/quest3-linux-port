#!/usr/bin/env python3
"""Pure HOST arithmetic for synthetic stride/effect assumptions, not cache code.

No CPU queries, mappings, ownership acquisition or operational admission.
This separate model neither adopts draft v2 nor extends the v1 ELF verifier.
"""
from relocation_plan import flags

PROFILE='q3-cache-effect-envelope-host-v1'
U64_MAX=(1<<64)-1
LINES=(16,32,64,128,256)
MAX_DOMAIN=32


def review(owned_start,owned_bytes,start,size,stride,granule,*,effect_lines=None):
    """Model aligned line effects only; supplied geometry is NOT hardware evidence.

    Each hypothetical operation at an S-spaced address affects the containing
    L-aligned line. G must bound those effects with compatible alignment.
    O(1) interval arithmetic plus a bounded tuple of declared line sizes.
    """
    result=dict(profile=PROFILE,scope='HOST arithmetic on declared synthetic extents/geometry only',
        overall='REJECT',arithmetic_status='REJECT',domain_status='PENDING',
        reason='invalid uint64 input or geometry',step_interval=None,effect_envelope=None,
        step_count=0,declared_domain_bounded=False,geometry_verified=False,
        actual_lifetime_proven=False,helper_called=False,helper_approved=False,
        runtime_admission_enabled=False,authorization_verified=False,
        cache_protocol_verified=False,inspected_bytes_executed=False,**flags())
    numbers=(owned_start,owned_bytes,start,size,stride,granule)
    if any(type(x) is not int or not 0<=x<=U64_MAX for x in numbers):
        return result
    if not owned_bytes or any(not x or x&(x-1) for x in (stride,granule)):
        return result
    if granule<stride or granule%stride:
        return dict(result,reason='effect granule must be a compatible multiple of stride')
    if owned_start+owned_bytes>U64_MAX or start+size>U64_MAX:
        return dict(result,reason='extent or request end overflows uint64')
    if effect_lines is not None:
        if (type(effect_lines) is not tuple or not 1<=len(effect_lines)<=MAX_DOMAIN or
                any(type(x) is not int or not 0<x<=U64_MAX or x&(x-1) for x in effect_lines) or
                len(set(effect_lines))!=len(effect_lines)):
            return dict(result,domain_status='REJECT',reason='bounded unique immutable line domain required')
        if any(x<stride or x>granule or x%stride or granule%x for x in effect_lines):
            return dict(result,domain_status='REJECT',reason='declared line domain incompatible with S/G')
    if (stride not in LINES or granule not in LINES or
            effect_lines is not None and any(x not in LINES for x in effect_lines)):
        return dict(result,overall='PENDING',arithmetic_status='PENDING',
                    reason='geometry outside reviewed synthetic profile; not hardware approval')
    if not size:
        return dict(result,overall='PENDING',arithmetic_status='NOOP',
                    reason='empty request; no operation, barrier or publication claimed')
    end=start+size
    lo=start//stride*stride;hi=(end+stride-1)//stride*stride
    effect_lo=start//granule*granule;effect_hi=(end+granule-1)//granule*granule
    if hi>U64_MAX or effect_hi>U64_MAX:
        return dict(result,reason='rounded step or effect end overflows uint64')
    if not owned_start<=effect_lo<effect_hi<=owned_start+owned_bytes:
        return dict(result,reason='effect envelope outside one declared extent',
                    step_interval=[lo,hi],effect_envelope=[effect_lo,effect_hi])
    return dict(result,overall='PENDING',arithmetic_status='PASS',
        domain_status='PASS' if effect_lines is not None else 'PENDING',
        reason='conditional interval containment only; no geometry/context/ownership proof',
        step_interval=[lo,hi],effect_envelope=[effect_lo,effect_hi],
        step_count=(hi-lo)//stride,declared_domain_bounded=effect_lines is not None)

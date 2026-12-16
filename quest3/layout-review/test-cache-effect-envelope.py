#!/usr/bin/env python3
"""Synthetic numbers only. Never run inspected instructions or cache operations."""
import random

import cache_effect_envelope as v
from relocation_plan import flags


def review(*args,**kwargs):
    result=v.review(*args,**kwargs)
    assert result['overall'] in ('PENDING','REJECT')
    for key in (*flags(),'geometry_verified','actual_lifetime_proven','helper_called',
                'helper_approved','runtime_admission_enabled','authorization_verified',
                'cache_protocol_verified','inspected_bytes_executed'):
        assert result[key] is False
    return result


def rejected(*args,**kwargs):
    result=review(*args,**kwargs)
    assert result['overall']=='REJECT',result
    return result


# Step-only containment is insufficient: 64 fits, but the 128-byte effect does not.
edge=rejected(64,64,64,1,64,128,effect_lines=(64,128))
assert edge['step_interval']==[64,128] and edge['effect_envelope']==[0,128]
matched=review(0,256,65,64,64,128,effect_lines=(64,128))
assert matched['arithmetic_status']=='PASS' and matched['domain_status']=='PASS'
assert matched['step_interval']==[64,192] and matched['effect_envelope']==[0,256]
assert matched['step_count']==2 and matched['overall']=='PENDING'
missing=review(0,256,65,64,64,128)
assert missing['arithmetic_status']=='PASS' and missing['domain_status']=='PENDING'
zero=review(0,256,999,0,64,128,effect_lines=(64,128))
assert zero['arithmetic_status']=='NOOP' and zero['step_count']==0
assert zero['effect_envelope'] is None and not zero['declared_domain_bounded']

base=[0,4096,64,1,64,128]
for position in range(len(base)):
    for bad in (True,False,-1,1.5,'64',None,v.U64_MAX+1):
        args=base.copy();args[position]=bad;rejected(*args)
for s,g in ((0,128),(64,0),(3,128),(64,127),(128,64)):
    rejected(0,4096,64,1,s,g)
rejected(0,0,0,1,64,128)
for domain in ([],(),[64],(64,64),(True,),(0,),(-1,),(3,),('64',),
               (16,),(256,),tuple([64]*33)):
    rejected(*base,effect_lines=domain)
assert review(0,4096,64,1,8,512,effect_lines=(8,512))['arithmetic_status']=='PENDING'
rejected(v.U64_MAX,1,0,1,64,128)
rejected(0,v.U64_MAX,v.U64_MAX,1,64,128)
rejected(0,v.U64_MAX,v.U64_MAX-1,1,64,128)
rejected(128,128,127,1,64,128)
rejected(0,128,128,1,64,128)
rejected(0,128,127,2,64,128)  # Must not borrow an adjacent object's extent.

# Large declared requests use arithmetic, never enumerate addresses.
huge=review(0,1<<60,0,1<<60,16,256,effect_lines=v.LINES)
assert huge['step_count']==1<<56 and huge['arithmetic_status']=='PASS'

# Exhaustive small-domain oracle: enumerate actual hypothetical line effects
# independently, then ensure coverage and containment for every declared L.
cases=0
for stride in v.LINES:
    for granule in v.LINES:
        if granule<stride: continue
        domain=tuple(x for x in v.LINES if stride<=x<=granule)
        for start in range(0,513,17):
            for size in (1,2,15,63,64,65,127,128,255):
                result=review(0,1024,start,size,stride,granule,effect_lines=domain)
                assert result['arithmetic_status']=='PASS'
                addresses=list(range(start//stride*stride,start+size,stride))
                assert len(addresses)==result['step_count']
                for line in domain:
                    spans={(x//line*line,x//line*line+line) for x in addresses}
                    needed=set(range(start//line*line,start+size,line))
                    assert needed<={lo for lo,hi in spans}
                    lo,hi=result['effect_envelope']
                    assert all(lo<=a<b<=hi for a,b in spans)
                cases+=1

# Deterministic fuzz includes unaligned declared extents and both edges.
rng=random.Random(20261125)
for _ in range(2000):
    stride=rng.choice(v.LINES);granule=rng.choice(tuple(x for x in v.LINES if x>=stride))
    owned=rng.randrange(512);extent=rng.randrange(1,1025)
    start=rng.randrange(1536);size=rng.randrange(1,300)
    result=review(owned,extent,start,size,stride,granule,effect_lines=(stride,granule) if stride!=granule else (stride,))
    lo=start//granule*granule;hi=((start+size+granule-1)//granule)*granule
    assert (result['arithmetic_status']=='PASS')==(owned<=lo<hi<=owned+extent)

print(f'PASS HOST effect envelope: {cases} enumerated domains and 2000 random extents; stride-only edge refusal, uint64 bounds, zero and huge requests; no hardware/cache/ownership approval')

#!/usr/bin/env python3
"""Synthetic arithmetic only; no cache/DMA/allocator calls or inspected execution."""
import random

import cache_page_envelope as v
import cache_effect_envelope as old
from relocation_plan import flags


def review(*args,**kwargs):
    result=v.review(*args,**kwargs)
    assert result['overall'] in ('PENDING','REJECT')
    for key in (*flags(),'geometry_verified','page_size_verified','page_boundary_contract_verified',
                'mapping_verified','actual_lifetime_proven','helper_called','helper_approved',
                'runtime_admission_enabled','authorization_verified','cache_protocol_verified',
                'inspected_bytes_executed'):
        assert result[key] is False
    return result


def rejected(*args,**kwargs):
    result=review(*args,**kwargs)
    assert result['overall']=='REJECT',result
    return result


args=[0,8192,4095,2,64,4096]
matched=review(*args,effect_lines=(64,128,4096))
assert matched['arithmetic_status']==matched['domain_status']=='PASS'
assert matched['step_interval']==[4032,4160] and matched['step_count']==2
assert matched['page_envelope']==[0,8192] and matched['page_count']==2
missing=review(*args)
assert missing['arithmetic_status']=='PASS' and missing['domain_status']=='PENDING'
zero=review(4096,4096,0,0,64,4096,effect_lines=(64,128))
assert zero['arithmetic_status']=='NOOP' and zero['step_count']==zero['page_count']==0
assert zero['page_envelope'] is None and not zero['declared_domain_bounded']
for position in range(len(args)):
    for bad in (True,False,-1,1.5,'64',None,v.U64_MAX+1):
        bad_args=args.copy();bad_args[position]=bad;rejected(*bad_args)
for stride,page in ((0,4096),(64,0),(3,4096),(64,4095),(8192,4096)):
    rejected(0,8192,1,1,stride,page)
rejected(0,0,1,1,64,4096)
for domain in ([],(),[64],(64,64),(True,),(0,),(-1,),(3,),('64',),
               (32,),(8192,),tuple([64]*33)):
    rejected(*args,effect_lines=domain)
for stride,page in ((8,4096),(4096,4096),(64,8192)):
    assert review(0,65536,1,1,stride,page)['arithmetic_status']=='PENDING'
for owned,size in ((1,4096),(0,4095),(64,4032),(4096,1)):
    rejected(owned,size,owned,1,64,4096)
rejected(0,4096,4095,2,64,4096)  # Cannot borrow the adjacent page.
rejected(4096,4096,4095,1,64,4096)
rejected(0,4096,4096,1,64,4096)
rejected(v.U64_MAX,1,0,1,64,4096)
rejected(0,4096,v.U64_MAX,1,64,4096)
rejected(0,4096,v.U64_MAX-1,1,64,4096)
rounded=rejected(0,4096,v.U64_MAX-65,1,64,4096)
assert rounded['reason']=='rounded step or page end overflows uint64'
assert rejected(1,4096,0,0,64,4096)['arithmetic_status']=='REJECT'
last_page=v.U64_MAX//4096*4096
rejected(last_page,4096,last_page,1,64,4096)  # Conservative uint64 end policy.
huge=review(0,1<<60,0,1<<60,16,4096,effect_lines=(16,4096))
assert huge['step_count']==1<<56 and huge['page_count']==1<<48
assert huge['arithmetic_status']=='PASS'

# A separate profile, not silent expansion/reinterpretation of the prior G model.
assert v.PROFILE!=old.PROFILE
assert old.review(0,8192,4095,2,64,4096)['arithmetic_status']=='PENDING'

cases=0
for page in v.PAGES:
    for stride in v.STRIDES:
        domain=tuple(1<<bit for bit in range(stride.bit_length()-1,page.bit_length()))
        for start in sorted({0,stride-1,page-1,page,2*page-1}):
            for size in (1,2,63,64,65,255,page+1):
                result=review(0,4*page,start,size,stride,page,effect_lines=domain)
                assert result['arithmetic_status']=='PASS'
                addresses=range(start//stride*stride,start+size,stride)
                assert len(addresses)==result['step_count']
                lo,hi=result['page_envelope']
                for line in domain:
                    spans={(x//line*line,x//line*line+line) for x in addresses}
                    needed=set(range(start//line*line,start+size,line))
                    assert needed<={a for a,b in spans}
                    assert all(lo<=a<b<=hi for a,b in spans)
                cases+=1

rng=random.Random(20261126)
for _ in range(2000):
    page=rng.choice(v.PAGES);stride=rng.choice(v.STRIDES)
    owned=rng.randrange(5)*page;extent=rng.randrange(1,6)*page
    start=rng.randrange(11*page);size=rng.randrange(1,3*page)
    line=1<<rng.randrange(stride.bit_length()-1,page.bit_length())
    result=review(owned,extent,start,size,stride,page,effect_lines=(line,))
    # Independent interval oracle based on first/last touched page numbers.
    first=start//page;last=(start+size-1)//page
    fits=owned//page<=first<=last<(owned+extent)//page
    assert (result['arithmetic_status']=='PASS')==fits

print(f'PASS HOST page envelope: {cases} enumerated domains and 2000 random extents; distinct stride/page profile, whole-page containment, overflow/zero/huge and no hardware/ownership/cache approval')

#!/usr/bin/env python3
"""HOST fixtures; no writer, mapping acquisition or execution of cache instructions."""
from dataclasses import replace
import hashlib
import importlib.util
from pathlib import Path

import staging_page_binding as v
import returned_layout as r
from relocation_plan import flags

here=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('page_binding_cases',here/'test-staging-binding-review.py')
cases=importlib.util.module_from_spec(spec);spec.loader.exec_module(cases)

CONFIG=(b'CONFIG_ARM64_PAGE_SHIFT=12\nCONFIG_ARM64_4K_PAGES=y\n'
        b'# CONFIG_ARM64_16K_PAGES is not set\n# CONFIG_ARM64_64K_PAGES is not set\n')
root=here.parents[1]
STOCK=(root/'.work/cma-identity-stock-out/.config').read_bytes()
assert hashlib.sha256(STOCK).hexdigest()=='e45b01529aa554bab274e7362b1a052517016314270cdd30adfa20413ea0faed'


def review(data=cases.DATA,**kwargs):
    options=dict(config_bytes=CONFIG,declared_page_bytes=4096,boot=cases.BOOT,
                 attempt=cases.ATTEMPT,effect_lines=(64,128))
    options.update(kwargs)
    result=v.review(*data,**options)
    assert result['overall'] in ('PENDING','REJECT')
    for key in (*flags(),'config_is_build_provenance','page_size_verified','geometry_verified',
                'page_boundary_contract_verified','mapping_verified','actual_lifetime_proven',
                'icache_effects_evaluated','fixture_claims_are_runtime_evidence',
                'helper_implemented','helper_approved','authorization_verified',
                'cache_protocol_verified','runtime_admission_enabled'):
        assert result[key] is False
    return result


def denied(data=cases.DATA,**kwargs):
    try: result=review(data,**kwargs)
    except ValueError: return
    assert result['overall']=='REJECT',result


matched=review()
assert matched['full_fixture_description'] and matched['arithmetic_bindings_match']
assert matched['declared_page_bytes']==matched['streaming_buffer_bytes']==4096
assert len(matched['required_envelopes'])==6 and len(matched['publication_envelopes'])==6
assert review(config_bytes=STOCK)['full_fixture_description']
assert review(effect_lines=None)['arithmetic_bindings_match']
assert not review(effect_lines=None)['full_fixture_description']
for domain in ((32,),(8192,),[],(),(64,64)):
    denied(effect_lines=domain)
for config in (b'',bytearray(CONFIG),CONFIG+b'CONFIG_ARM64_PAGE_SHIFT=12\n',
               CONFIG.replace(b'12',b'14'),CONFIG.replace(b'4K_PAGES=y',b'4K_PAGES=m'),
               CONFIG.replace(b'# CONFIG_ARM64_16K_PAGES is not set\n',b''),
               CONFIG.replace(b'# CONFIG_ARM64_16K_PAGES is not set',b'CONFIG_ARM64_16K_PAGES=y'),
               CONFIG.replace(b'CONFIG_ARM64_4K_PAGES=y',b'# CONFIG_ARM64_4K_PAGES is not set'),
               CONFIG+b'# CONFIG_ARM64_16K_PAGES is not set\n',
               CONFIG+b'CONFIG_ARM64_4K_PAGES=n\n',b'\xff',b'x'*(v.MAX_CONFIG_BYTES+1)):
    denied(config_bytes=config)
for page in (True,'4096',65536,16384):
    denied(declared_page_bytes=page)
config64=(b'CONFIG_ARM64_PAGE_SHIFT=16\n# CONFIG_ARM64_4K_PAGES is not set\n'
          b'# CONFIG_ARM64_16K_PAGES is not set\nCONFIG_ARM64_64K_PAGES=y\n')
unsupported=review(config_bytes=config64,declared_page_bytes=65536,buffer_bytes=65536)
assert not unsupported['fixture_bindings_match'] and unsupported['staging'] is None

# Streaming size is not the kernel page: keep the known full-size 64 KiB-buffer
# scenario, with 4 KiB config and one unchanged single staging timeline.
large=review(cases.LARGE,config_bytes=STOCK,buffer_bytes=65536)
assert large['full_fixture_description']
assert large['declared_page_bytes']==4096 and large['streaming_buffer_bytes']==65536
assert large['required_envelopes'][0]['review']['page_count']>1
denied(cases.LARGE)  # Full 64 KiB requests cannot be re-labelled as 4 KiB-buffer I/O.
denied(cases.LARGE,buffer_bytes=65536,declared_page_bytes=65536)
small_buffer=cases.fixture(k=cases.LARGE[0],rd=cases.LARGE[1],tree=cases.LARGE[2],buffer_bytes=4096)
assert len(small_buffer[-1])>cases.b.MAX_STEPS
denied(small_buffer)

# No context/ID/resource substitution, pre-shutdown reordering or prefix upgrade.
data=cases.DATA
resources=(replace(data[4][0],allocation_id='e'*32),)+data[4][1:]
denied((*data[:4],resources,data[5]))
resources=data[4][:3]+(replace(data[4][3],allocated_bytes=4095),)+data[4][4:]
denied((*data[:4],resources,data[5]))
denied(boot='c'*32)
denied((*data[:-1],data[-1][:cases.seal]+(data[-1][cases.clean],)+data[-1][cases.seal:]))
for end in (0,1,cases.seal,cases.boundary,len(data[-1])-1):
    assert not review((*data[:-1],data[-1][:end]))['full_fixture_description']
failed=(*data[:-1],data[-1][:cases.seal]+(cases.phase('timeout'),))
assert not review(failed)['full_fixture_description']
denied((*data[:-1],failed[-1]+(data[-1][cases.clean],)))

# The minimal code body is not the entire allocation; its containing page is
# in-bounds, but this calculation is on PA labels, NOT a verified VA mapping.
code=next(x for x in matched['required_envelopes'] if x['kind']=='code')['review']
assert code['page_count']==1 and code['step_count']<4096//64
print('PASS HOST staging/page binding: exact config selectors/shift, six resources and PoC claim envelopes, 4 KiB page vs 64 KiB streaming, immutable timeline/terminal refusals; no mapping/cache/ownership/runtime proof')

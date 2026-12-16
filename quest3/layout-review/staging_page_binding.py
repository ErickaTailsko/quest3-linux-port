#!/usr/bin/env python3
"""Pure HOST composition: config page declarations + staging + page envelopes.

Numeric PA fixture labels are not cache-operation VAs or evidence of mappings.
No ABI adoption, allocator, DMA/cache calls, loader or operational admission.
"""
import hashlib

import cache_page_envelope as p
import cache_publication_plan as c
import returned_layout as r
import staging_binding_review as b
from relocation_plan import flags

PROFILE='q3-staging-page-binding-host-v1'
MAX_CONFIG_BYTES=1024*1024
PAGE_KEYS={'CONFIG_ARM64_4K_PAGES':12,'CONFIG_ARM64_16K_PAGES':14,'CONFIG_ARM64_64K_PAGES':16}
SHIFT='CONFIG_ARM64_PAGE_SHIFT'


def config_page(blob):
    """Parse exact declared page fields only; not full Kconfig/build verification."""
    if type(blob) is not bytes or not 0<len(blob)<=MAX_CONFIG_BYTES:
        raise ValueError('bounded immutable config bytes required')
    try: text=blob.decode('ascii')
    except UnicodeDecodeError: raise ValueError('ASCII config required')
    fields={}
    for line in text.splitlines():
        key,sep,value=line.partition('=')
        if line.startswith('# ') and line.endswith(' is not set'):
            key=line[2:-11];sep='=';value='n'
        if key not in PAGE_KEYS and key!=SHIFT: continue
        if not sep or key in fields: raise ValueError('duplicate or malformed page config field')
        fields[key]=value
    if set(fields)!=set(PAGE_KEYS)|{SHIFT}:
        raise ValueError('all page selectors and shift must be explicit')
    if any(fields[key] not in ('y','n') for key in PAGE_KEYS):
        raise ValueError('boolean page selectors required')
    enabled=[key for key in PAGE_KEYS if fields[key]=='y']
    if len(enabled)!=1 or fields[SHIFT]!=str(PAGE_KEYS[enabled[0]]):
        raise ValueError('one page selector and matching shift required')
    return dict(page_bytes=1<<PAGE_KEYS[enabled[0]],selector=enabled[0],
                config_sha256=hashlib.sha256(blob).hexdigest())


def review(image,initrd,prepared_dtb,allocations,resources,steps,*,config_bytes,
           declared_page_bytes,boot,attempt,buffer_bytes=r.PAGE,stride=64,
           effect_lines=None,icache_line=64):
    """Bind one unchanged staging timeline, never prescribe publication timing.

    The prior composition's post-shutdown claims remain synthetic and do not
    inherit the separately discussed pre-shutdown lock/context hypothesis.
    """
    config=config_page(config_bytes)
    if type(declared_page_bytes) is not int or declared_page_bytes!=config['page_bytes']:
        raise ValueError('declared page size must match config, not streaming buffer')
    result=dict(profile=PROFILE,scope='HOST declared config/layout/timeline arithmetic only',
        overall='PENDING',reason='staging composition supports 4 KiB pages only',
        config=config,declared_page_bytes=declared_page_bytes,streaming_buffer_bytes=buffer_bytes,
        fixture_bindings_match=False,arithmetic_bindings_match=False,full_fixture_description=False,
        staging=None,required_envelopes=[],publication_envelopes=[],
        config_is_build_provenance=False,page_size_verified=False,geometry_verified=False,
        page_boundary_contract_verified=False,mapping_verified=False,actual_lifetime_proven=False,
        icache_effects_evaluated=False,fixture_claims_are_runtime_evidence=False,
        helper_implemented=False,helper_approved=False,authorization_verified=False,
        cache_protocol_verified=False,runtime_admission_enabled=False,**flags())
    if declared_page_bytes!=r.PAGE: return result
    staging=b.review(image,initrd,prepared_dtb,allocations,resources,steps,boot=boot,attempt=attempt,
                     buffer_bytes=buffer_bytes,dcache_line=stride,icache_line=icache_line)
    by_id={a.allocation_id:a for a in resources}
    def envelope(a,offset,size):
        return p.review(a.physical_start,a.allocated_bytes,a.physical_start+offset,size,
                        stride,declared_page_bytes,effect_lines=effect_lines)
    required=[dict(kind=a.kind,allocation_id=a.allocation_id,
                   review=envelope(a,a.required_offset,a.required_bytes)) for a in resources]
    publication=[]
    for index,e in enumerate(steps):
        if type(e) is c.Event and e.kind=='poc-claimed':
            a=by_id[e.allocation_id]
            publication.append(dict(step=index,kind=a.kind,allocation_id=a.allocation_id,
                                    review=envelope(a,e.offset,e.size)))
    reviews=[entry['review'] for entry in required+publication]
    rejected=any(x['overall']=='REJECT' for x in reviews)
    arithmetic=all(x['arithmetic_status']=='PASS' for x in reviews)
    domain=all(x['domain_status']=='PASS' for x in reviews)
    return dict(result,overall='REJECT' if rejected else 'PENDING',
        reason=('page envelope rejects declared extents/domain' if rejected else
                'conditional binding only; no CPU geometry, mapping, lifetime or physical publication proof'),
        fixture_bindings_match=True,arithmetic_bindings_match=arithmetic,
        full_fixture_description=staging['full_fixture_description'] and arithmetic and domain,
        staging=staging,required_envelopes=required,publication_envelopes=publication)

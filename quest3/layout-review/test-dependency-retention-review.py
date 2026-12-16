#!/usr/bin/env python3
"""Synthetic dependency labels; no refs, allocations, mappings or cache operations."""
from dataclasses import replace

import cache_publication_plan as c
import dependency_retention_review as v
from relocation_plan import flags

BOOT='a'*32;ATTEMPT='b'*32;BASE=1<<36
RESOURCES=tuple(c.Resource(kind,f'{i+16:032x}',BASE+i*0x200000,4096,0,4096)
                for i,kind in enumerate(c.KINDS))
PUB=tuple(a.kind for a in RESOURCES)
NODES=(
    v.Node('caller','module-core',('provider','task','control')),
    v.Node('provider','provider',('active_tables',)),
    v.Node('task','task',('stack','scs')),
    v.Node('stack','stack',('active_tables',)),
    v.Node('scs','scs',('active_tables',)),
    v.Node('active_tables','active-tables'),
    v.Node('control','control-data',PUB+('active_tables',)),
)+tuple(v.Node(a.kind,a.kind,('pud',) if a.kind=='pgd' else (),a.allocation_id) for a in RESOURCES)
RETAINED=tuple(n.name for n in NODES)


def review(nodes=NODES,resources=RESOURCES,**kwargs):
    options=dict(boot=BOOT,attempt=ATTEMPT,last_va_roots=('caller',),
                 publication_roots=PUB,retained_nodes=RETAINED,published_nodes=PUB,
                 module_phase='post-init-claim')
    options.update(kwargs)
    result=v.review(resources,nodes,**options)
    assert result['overall'] in ('PENDING','REJECT')
    for key in (*flags(),'dependency_inventory_complete','dependency_lifetime_verified',
                'module_phase_verified','temporal_retention_evaluated',
                'dependency_graph_is_runtime_evidence','context_bridge_verified','mapping_verified',
                'helper_implemented','helper_approved','authorization_verified',
                'cache_protocol_verified','runtime_admission_enabled'):
        assert result[key] is False
    assert result['runtime_retained_bytes'] is result['runtime_published_bytes'] is None
    return result


def rejected(*args,**kwargs):
    result=review(*args,**kwargs)
    assert result['overall']=='REJECT',result
    return result


matched=review()
assert matched['declared_retention_closure_matches'] and matched['declared_publication_set_matches']
assert matched['retained_label_count']==13 and matched['published_label_count']==6
assert set(matched['retained_only'])=={'caller','provider','task','stack','scs','active_tables','control'}
assert set(matched['retained_and_published'])==set(PUB)
assert review(tuple(reversed(NODES)),retained_nodes=tuple(reversed(RETAINED)))==matched
assert review(tuple(replace(n) for n in NODES))==matched  # Replay cannot retain real objects.
for bad in ([],(),NODES+NODES[:1],NODES*6):
    rejected(bad)
for name in RETAINED:
    # All declared required dependencies matter, not only the six published IDs.
    rejected(retained_nodes=tuple(x for x in RETAINED if x!=name))
for name in PUB:
    rejected(published_nodes=tuple(x for x in PUB if x!=name))
rejected(published_nodes=RETAINED)
rejected(retained_nodes=PUB)
rejected(publication_roots=PUB+('stack',))
rejected(retained_nodes=list(RETAINED))
rejected(last_va_roots=('missing',))
for field,bad in (('name',''),('kind','unknown'),('dependencies',[]),
                  ('dependencies',('missing',)),('dependencies',('task','task')),
                  ('dependencies',('task',)*(v.MAX_DEPENDENCIES+1)),
                  ('allocation_id',RESOURCES[0].allocation_id),('provenance','runtime-pinned')):
    rejected((replace(NODES[0],**{field:bad}),)+NODES[1:])
rejected((replace(NODES[0],dependencies=('caller',)),)+NODES[1:])
rejected(tuple(replace(n,dependencies=('pgd',)) if n.name=='pud' else n for n in NODES))
rejected(tuple(replace(n,dependencies=n.dependencies+('stack',)) if n.name=='code' else n for n in NODES))
rejected(tuple(replace(n,allocation_id='f'*32) if n.name=='image' else n for n in NODES))
rejected(tuple(replace(n,kind='control-data') if n.name=='active_tables' else n for n in NODES))
rejected(tuple(replace(n,kind='stack') if n.name=='scs' else n for n in NODES))
rejected(NODES+(v.Node('orphan','provider'),),retained_nodes=RETAINED+('orphan',))
rejected(tuple(replace(n,dependencies=('active_tables',)) if n.name=='control' else n for n in NODES))
rejected(resources=RESOURCES[:-1])
rejected(module_phase=True)

# Init memory cannot be retained by a core-module label after init returned.
init=NODES+(v.Node('init_code','module-init'),)
init=tuple(replace(n,dependencies=n.dependencies+('init_code',)) if n.name=='caller' else n for n in init)
rejected(init,retained_nodes=RETAINED+('init_code',))
before_init=review(init,retained_nodes=RETAINED+('init_code',),module_phase='init-not-returned-claim')
assert before_init['overall']=='PENDING' and not before_init['module_phase_verified']
# This is not permission to call a helper from a refusal-only init.
assert not before_init['runtime_admission_enabled']

# Coherently replacing every resource ID and its node reference still proves no
# handle acquisition, provenance, retention or complete dependency inventory.
changed_resources=tuple(replace(a,allocation_id=f'{i+64:032x}') for i,a in enumerate(RESOURCES))
by_kind={a.kind:a for a in changed_resources}
changed_nodes=tuple(replace(n,allocation_id=by_kind[n.kind].allocation_id) if n.kind in c.KINDS else n for n in NODES)
coherent=review(changed_nodes,resources=changed_resources)
assert coherent['overall']=='PENDING' and coherent['declared_retention_closure_matches']
assert not coherent['dependency_lifetime_verified']
print('PASS HOST dependency retention: distinct old-kernel retention vs six publication resources, exact graph/set closure, missing stack/SCS/active-tables, init lifetime and cycle/substitution refusals; no real refs or memory accounting')

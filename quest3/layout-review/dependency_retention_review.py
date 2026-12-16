#!/usr/bin/env python3
"""Pure HOST dependency-label closure, not reference acquisition or pinning.

Retained old-kernel dependencies are distinct from six publication resources.
Complete supplied metadata never proves the actual dependency inventory/lifetime.
"""
from dataclasses import dataclass
import re

import cache_publication_plan as c
from relocation_plan import flags

PROFILE='q3-dependency-retention-host-v1'
MAX_NODES=64
MAX_DEPENDENCIES=16
RETAIN_KINDS=('module-core','provider','task','stack','scs','active-tables','control-data')


@dataclass(frozen=True)
class Node:
    name: str
    kind: str
    dependencies: tuple = ()
    allocation_id: str = ''
    provenance: str = 'host-fixture-only'


def _label(value):
    return type(value) is str and re.fullmatch('[a-z][a-z0-9_-]{0,63}',value)


def _names(values,known,*,empty=False,limit=MAX_NODES):
    if (type(values) is not tuple or not (0 if empty else 1)<=len(values)<=limit or
            any(not _label(x) or x not in known for x in values) or
            len(set(values))!=len(values)):
        raise ValueError('bounded unique immutable known node names required')
    return set(values)


def review(resources,nodes,*,boot,attempt,last_va_roots,publication_roots,
           retained_nodes,published_nodes,module_phase):
    """Narrow DAG fixture: six publication nodes must also survive last VA uses.

    The module phase is an unverified claim, not a module-state observation or
    permission to invoke a helper from init. No graph edges are discovered.
    """
    result=dict(profile=PROFILE,scope='HOST declared retained/publication dependency sets only',
        overall='REJECT',reason='invalid dependency description',
        declared_retention_closure_matches=False,declared_publication_set_matches=False,
        last_va_closure=[],publication_closure=[],retained_only=[],retained_and_published=[],
        publication_resources=[],retained_label_count=0,published_label_count=0,
        runtime_retained_bytes=None,runtime_published_bytes=None,
        dependency_inventory_complete=False,dependency_lifetime_verified=False,
        module_phase_verified=False,temporal_retention_evaluated=False,
        dependency_graph_is_runtime_evidence=False,context_bridge_verified=False,
        mapping_verified=False,helper_implemented=False,helper_approved=False,
        authorization_verified=False,cache_protocol_verified=False,
        runtime_admission_enabled=False,**flags())
    try:
        c.review(resources,(),boot=boot,attempt=attempt)
        if (type(module_phase) is not str or
                module_phase not in ('init-not-returned-claim','post-init-claim')):
            raise ValueError('explicit synthetic module phase required')
        if (type(nodes) is not tuple or not 1<=len(nodes)<=MAX_NODES or
                any(type(n) is not Node for n in nodes)):
            raise ValueError('bounded immutable typed dependency nodes required')
        by_name={};by_kind={a.kind:a for a in resources};resource_nodes={}
        for n in nodes:
            if (not _label(n.name) or n.name in by_name or type(n.kind) is not str or
                    n.kind not in RETAIN_KINDS+c.KINDS+('module-init',) or
                    type(n.provenance) is not str or n.provenance!='host-fixture-only' or
                    type(n.allocation_id) is not str):
                raise ValueError('unique typed synthetic node labels/kinds required')
            if n.kind in c.KINDS:
                if n.kind in resource_nodes or n.allocation_id!=by_kind[n.kind].allocation_id:
                    raise ValueError('exact six kind/allocation bindings required')
                resource_nodes[n.kind]=n.name
            elif n.allocation_id:
                raise ValueError('retained-only object cannot impersonate a publication allocation')
            by_name[n.name]=n
        if set(resource_nodes)!=set(c.KINDS):
            raise ValueError('one publication node for each of the six resources required')
        for n in nodes:
            _names(n.dependencies,by_name,empty=True,limit=MAX_DEPENDENCIES)
        last_roots=_names(last_va_roots,by_name)
        pub_roots=_names(publication_roots,by_name)
        retained=_names(retained_nodes,by_name)
        published=_names(published_nodes,by_name)
        if pub_roots!=set(resource_nodes.values()):
            raise ValueError('publication roots must be exactly the six resource nodes')
        visiting=set();done=set()
        def visit(name):
            if name in visiting: raise ValueError('dependency cycle outside this DAG profile')
            if name in done: return
            visiting.add(name)
            for child in by_name[name].dependencies: visit(child)
            visiting.remove(name);done.add(name)
        for name in by_name: visit(name)
        def closure(roots):
            found=set();pending=list(roots)
            while pending:
                name=pending.pop()
                if name in found: continue
                found.add(name);pending.extend(by_name[name].dependencies)
            return found
        last=closure(last_roots);pub=closure(pub_roots)
        if not set(RETAIN_KINDS)<={by_name[name].kind for name in last}:
            raise ValueError('last-VA closure lacks distinct core/provider/task/stack/SCS/active-tables/control roles')
        if not pub<=last:
            raise ValueError('publication resources must also be reachable for last-VA retention')
        if any(by_name[name].kind not in c.KINDS for name in pub):
            raise ValueError('old-kernel dependency cannot be silently added to publication set')
        if set(by_name)!=last:
            raise ValueError('unaccounted nodes outside declared last-VA closure')
        if retained!=last or published!=pub:
            raise ValueError('declared retained/published sets must match their distinct closures')
        if module_phase=='post-init-claim' and any(by_name[name].kind=='module-init' for name in last):
            raise ValueError('core module retention does not retain init memory after init')
        return dict(result,overall='PENDING',
            reason='supplied graph/set consistency only; actual dependency closure and lifetime unknown',
            declared_retention_closure_matches=True,declared_publication_set_matches=True,
            last_va_closure=sorted(last),publication_closure=sorted(pub),
            retained_only=sorted(last-pub),retained_and_published=sorted(last&pub),
            publication_resources=[dict(kind=kind,node=resource_nodes[kind],
                allocation_id=by_kind[kind].allocation_id) for kind in sorted(resource_nodes)],
            retained_label_count=len(last),published_label_count=len(pub))
    except ValueError as error:
        return dict(result,reason=str(error))

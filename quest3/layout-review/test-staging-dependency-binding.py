#!/usr/bin/env python3
"""Synthetic graphs/VAs and phase requirements, not actual accesses or ref pinning."""
from dataclasses import replace
import importlib.util
from pathlib import Path

import cache_publication_plan as c
import staging_dependency_binding as v
from relocation_plan import flags

here=Path(__file__).resolve().parent


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,here/path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


cases=load('dependency_stage_cases','test-staging-temporal-binding.py')
graph_cases=load('dependency_graph_cases','test-dependency-retention-review.py')
DATA=cases.DATA;SOURCE=cases.SOURCE;STATIC=cases.cases


def nodes(data=DATA):
    by_kind={a.kind:a for a in data[4]}
    return tuple(replace(n,allocation_id=by_kind[n.kind].allocation_id)
                 if n.kind in c.KINDS else n for n in graph_cases.NODES)


NODES=nodes()


def review(data=DATA,views=STATIC.VIEWS,declared_nodes=NODES,**kwargs):
    options=dict(config_bytes=cases.CONFIG,declared_page_bytes=4096,boot=SOURCE.BOOT,
        attempt=SOURCE.ATTEMPT,snapshot_id=STATIC.SNAPSHOT,effect_lines=(64,128),
        last_va_roots=('caller',),publication_roots=graph_cases.PUB,
        retained_nodes=graph_cases.RETAINED,published_nodes=graph_cases.PUB,module_phase='post-init-claim')
    options.update(kwargs)
    result=v.review(*data,views,declared_nodes,**options)
    assert result['overall'] in ('PENDING','REJECT')
    for key in (*flags(),'last_use_markers_inferred','dependency_lifetime_verified',
                'dependency_inventory_complete','context_bridge_verified','mapping_continuity_verified',
                'last_use_observed','observation_complete_verified','event_order_observed',
                'release_authorized','mapping_verified','helper_implemented','helper_approved',
                'authorization_verified','cache_protocol_verified','runtime_admission_enabled'):
        assert result[key] is False
    assert not result['full_fixture_description']
    return result


def rejected(*args,**kwargs):
    result=review(*args,**kwargs)
    assert result['overall']=='REJECT',result
    return result


combined=rejected()
assert combined['context_binding']['overall']=='REJECT'
assert combined['context_binding']['first_rejected_origin']['step']==SOURCE.clean
assert combined['lifetime']['overall']=='PENDING' and combined['lifetime']['trace_consistent']
assert combined['lifetime']['last_use_markers']=={}  # No inferred end of all hidden C accesses.
assert any(o['source']=='pre-entry-caller-requirement' for o in combined['origins'])
assert sum(o['source']=='publication-entry-requirement' for o in combined['origins'])==6
assert review(declared_nodes=tuple(replace(n) for n in NODES))==combined
large=rejected(STATIC.LARGE,STATIC.views(STATIC.LARGE),nodes(STATIC.LARGE),
               config_bytes=STATIC.cases.STOCK,buffer_bytes=65536)
assert large['lifetime']['trace_consistent'] and large['context_binding']['overall']=='REJECT'
prefix=cases.prefix
partial=review(prefix)
assert partial['overall']=='PENDING' and partial['lifetime']['trace_consistent']
context_loss=rejected(prefix,temporal_notes=(cases.change,))
assert context_loss['context_binding']['overall']=='REJECT'
assert context_loss['lifetime']['trace_consistent']
for target in ('stack','scs','provider','active_tables'):
    note=v.DependencyNote(0,'dependency-lost',target)
    lost=rejected(prefix,dependency_notes=(note,))
    assert lost['lifetime']['node_states']['caller']=='STALE_DECLARED'
    assert lost['first_lifetime_rejected_origin']['source']=='projected-caller-requirement'
final=next(i for i,e in enumerate(DATA[-1]) if type(e) is SOURCE.t.Event and e.kind=='final-clean')
closed=rejected(dependency_notes=(v.DependencyNote(final,'last-use-described','caller'),))
assert closed['first_lifetime_rejected_origin']['step']==final
assert closed['first_lifetime_rejected_origin']['source']=='final-clean-caller-requirement'
assert not closed['release_authorized']
unknown=rejected(prefix,dependency_notes=(v.DependencyNote(0,'unknown-effect'),))
assert unknown['lifetime']['terminal']
assert all(state=='FROZEN_UNKNOWN' for state in unknown['lifetime']['node_states'].values())
for notes in ([],(v.DependencyNote(0,'dependency-lost','stack'),)*(v.MAX_NOTES+1),
              (v.DependencyNote(True,'dependency-lost','stack'),),
              (v.DependencyNote(len(DATA[-1])+1,'dependency-lost','stack'),),
              (v.DependencyNote(2,'dependency-lost','stack'),v.DependencyNote(1,'dependency-lost','scs')),
              (v.DependencyNote(0,'use-described','caller'),),(v.DependencyNote(0,'release','stack'),),
              (v.DependencyNote(0,'dependency-lost','missing'),)):
    rejected(prefix,dependency_notes=notes)
rejected(prefix,retained_nodes=graph_cases.PUB)
rejected(prefix,declared_nodes=tuple(replace(n,dependencies=()) if n.name=='task' else n for n in NODES))
rejected(prefix,declared_nodes=tuple(replace(n,allocation_id='f'*32) if n.kind=='image' else n for n in NODES))
budget=rejected(STATIC.LARGE,STATIC.views(STATIC.LARGE),nodes(STATIC.LARGE),
                config_bytes=STATIC.cases.STOCK,buffer_bytes=65536,last_va_roots=graph_cases.RETAINED)
assert 'exceeds event budget' in budget['reason']
timeout=review(cases.failed)
assert timeout['overall']=='PENDING' and timeout['lifetime']['terminal']
assert all(state=='FROZEN_UNKNOWN' for state in timeout['lifetime']['node_states'].values())
rejected(cases.failed,dependency_notes=(v.DependencyNote(len(cases.failed[-1]),'dependency-lost','stack'),))
rejected(cases.cases.cases.small_buffer,STATIC.views(cases.cases.cases.small_buffer),
         nodes(cases.cases.cases.small_buffer))
print('PASS HOST staging/dependency binding: source-indexed caller/resource/entry requirements, last-use/loss refusal and independent context rejection; no observed uses, release or lifetime proof')

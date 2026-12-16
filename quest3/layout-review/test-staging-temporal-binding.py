#!/usr/bin/env python3
"""One declared timeline; derived events never become hardware observations."""
from dataclasses import replace
import importlib.util
from pathlib import Path

import mapping_temporal_review as t
import staging_temporal_binding as v
from relocation_plan import flags

here=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('temporal_binding_cases',here/'test-staging-mapping-binding.py')
cases=importlib.util.module_from_spec(spec);spec.loader.exec_module(cases)
SOURCE=cases.cases.cases
DATA=cases.DATA
CONFIG=cases.cases.CONFIG


def event(kind,**kwargs):
    return t.Event(kind,SOURCE.BOOT,SOURCE.ATTEMPT,cases.SNAPSHOT,**kwargs)


def review(data=DATA,views=cases.VIEWS,**kwargs):
    options=dict(config_bytes=CONFIG,declared_page_bytes=4096,boot=SOURCE.BOOT,
                 attempt=SOURCE.ATTEMPT,snapshot_id=cases.SNAPSHOT,effect_lines=(64,128))
    options.update(kwargs)
    result=v.review(*data,views,**options)
    assert result['overall'] in ('PENDING','REJECT')
    for key in (*flags(),'context_bridge_verified','mapping_continuity_verified',
                'observation_complete_verified','event_order_observed','mapping_verified',
                'page_tables_verified','alias_inventory_complete','actual_lifetime_proven',
                'helper_implemented','helper_approved','authorization_verified',
                'cache_protocol_verified','runtime_admission_enabled'):
        assert result[key] is False
    assert not result['full_fixture_description']
    return result


def rejected(*args,**kwargs):
    result=review(*args,**kwargs)
    assert result['overall']=='REJECT',result
    return result


# Positive static description is NOT a temporal positive control.
gap=rejected()
assert gap['static_binding']['full_fixture_description']
assert gap['temporal']['review_state']=='CONTEXT_REVIEW_REQUIRED'
assert gap['first_rejected_origin']['step']==SOURCE.clean
assert gap['first_rejected_origin']['source']=='projection-use'
assert gap['first_rejected_origin']['lane']=='maintenance'
assert [o['kind'] for o in gap['origins'] if o['source']=='context-fence']==[
    'irreversible-boundary','global-shutdown']
assert review(views=tuple(replace(x) for x in cases.VIEWS))==gap
large=rejected(cases.LARGE,cases.views(cases.LARGE),config_bytes=cases.cases.STOCK,buffer_bytes=65536)
assert large['static_binding']['full_fixture_description']
assert large['first_rejected_origin']['source']=='projection-use'

prefix=(*DATA[:-1],DATA[-1][:SOURCE.boundary])
partial=review(prefix)
assert partial['overall']=='PENDING' and partial['temporal']['trace_consistent']
assert partial['temporal']['review_state']=='DESCRIBED'
shutdown=next(i for i,e in enumerate(DATA[-1]) if type(e) is SOURCE.c.Event and e.kind=='global-shutdown')
at_boundary=review((*DATA[:-1],DATA[-1][:shutdown+1]))
assert at_boundary['overall']=='PENDING'
assert at_boundary['temporal']['review_state']=='CONTEXT_REVIEW_REQUIRED'

allocation=DATA[4][0].allocation_id
change=v.Note(0,event('translation-change',scope='resource',allocation_id=allocation))
stale=rejected(prefix,notes=(change,))
assert stale['temporal']['resource_states'][allocation]=='STALE_DECLARED'
unknown=v.Note(0,event('change-uncertain',scope='unknown'))
frozen=rejected(prefix,notes=(unknown,))
assert frozen['temporal']['review_state']=='FROZEN_UNKNOWN'
assert frozen['temporal']['terminal']
disjoint=v.Note(0,event('alias-change',scope='range',physical_start=0,size=1))
assert review(prefix,notes=(disjoint,))['temporal']['trace_consistent']
assert not review(prefix,notes=(disjoint,))['observation_complete_verified']

for bad in ([],(change,)*(v.MAX_NOTES+1),(v.Note(True,change.event),),
            (v.Note(len(DATA[-1])+1,change.event),),
            (v.Note(2,change.event),v.Note(1,change.event)),
            (v.Note(0,event('describe',scope='resource',allocation_id=allocation)),),
            (v.Note(0,replace(change.event,snapshot_id='e'*32)),)):
    rejected(prefix,notes=bad)
failed=(*DATA[:-1],DATA[-1][:SOURCE.seal]+(SOURCE.phase('timeout'),))
timeout=review(failed)
assert timeout['overall']=='PENDING' and timeout['temporal']['review_state']=='FROZEN_UNKNOWN'
assert not timeout['static_binding']['full_fixture_description']
rejected(failed,notes=(v.Note(len(failed[-1]),change.event),))
rejected((*DATA[:-1],failed[-1]+(DATA[-1][SOURCE.clean],)))
removed=tuple(e for e in DATA[-1] if not (type(e) is SOURCE.c.Event and e.kind=='global-shutdown'))
assert rejected((*DATA[:-1],removed))['temporal'] is None  # Cannot erase a fence to get a pass.
rejected(cases.cases.small_buffer,cases.views(cases.cases.small_buffer))
print('PASS HOST temporal/staging composition: exact derived indices, static-full vs unbridged shutdown rejection, stale/unknown notes, prefixes and timeout freeze; no context bridge, observation or runtime proof')

"""Native WATCH must not spend every bounded fetch on dead Generation rows."""
from datetime import datetime, timezone, timedelta
from test_spot_v4_l3_stage_provenance_existing_owner_writer_v1 import runner

BASE=datetime(2026,10,22,4,30,tzinfo=timezone.utc)


def cohort(active=15,inactive=54):
    candidates=[]
    g={}
    for i in range(active+inactive):
        oid=f'UO-{i:03d}'
        symbol=f'COIN{i:03d}USDT'
        candidates.append((oid,{'opportunity_id':oid,'symbol':symbol}))
        if i<active:
            g[oid]={'symbol':symbol,'generation_alive':True,
                    'generation':{'status':'ACTIVE_RESEARCH','generation_id':f'UG-{i}'}}
        else:
            g[oid]={'symbol':symbol,'generation_alive':False,'generation':None}
    return candidates,g


def test_15_active_54_inactive_get_hourly_sized_two_active_five_other_slots():
    f=runner()._select_bounded_stage_cohort
    items,g=cohort()
    for n in range(20):
        batch=f(items,g,BASE+timedelta(minutes=5*n),emit_native=True)
        assert len(batch)==7 and len({row[0] for row in batch})==7
        assert sum(g[oid]['generation_alive'] is True for oid,row in batch)==2
        assert sum(g[oid]['generation_alive'] is False for oid,row in batch)==5


def test_active_cohort_rotation_covers_all_15_and_inactive_all_54():
    f=runner()._select_bounded_stage_cohort
    rows,g=cohort()
    visited=set();ordinary=set()
    for n in range(12):
        batch=f(rows,g,BASE+timedelta(minutes=5*n),emit_native=True)
        visited.update(x[0] for x in batch if g[x[0]]['generation_alive'])
        ordinary.update(x[0] for x in batch if not g[x[0]]['generation_alive'])
    assert len(visited)==15 and len(ordinary)==54


def test_original_rotation_exactly_preserved_when_native_optout():
    f=runner()._select_bounded_stage_cohort
    rows,g=cohort()
    for n in range(70):
        now=BASE+timedelta(minutes=5*n)
        offset=(int(now.timestamp())//300)%len(rows)
        assert f(rows,g,now,emit_native=False)==(rows[offset:]+rows[:offset])[:5]


def test_all_inactive_and_all_active_still_bounded_and_progressive():
    f=runner()._select_bounded_stage_cohort
    for n_live,n_dead in [(0,69),(69,0),(1,68),(4,0),(0,0)]:
        rows,g=cohort(n_live,n_dead)
        seen=set()
        for step in range(max(1,len(rows))):
            batch=f(rows,g,BASE+timedelta(minutes=5*step),emit_native=True)
            if not rows:
                expected = 0
            elif n_live and n_dead:
                need_live = (n_live + 11) // 12
                need_dead = (n_dead + 11) // 12
                expected = min(len(rows), min(8, max(5, need_live + need_dead)))
            else:
                expected = min(
                    len(rows), min(8, max(5, (len(rows) + 11) // 12))
                )
            assert len(batch)==expected
            assert len(set(x[0] for x in batch))==len(batch)
            seen.update(x[0] for x in batch)
        assert len(seen)==len(rows)


def test_invalid_generation_rows_do_not_get_priority_or_mutate_source():
    f=runner()._select_bounded_stage_cohort
    rows,g=cohort(3,10)
    g[rows[0][0]]['generation']['generation_id']='WRONG-ID'
    g[rows[1][0]]['generation']['status']='TERMINAL'
    g[rows[2][0]]['symbol']='WRONGUSDT'
    before=[(x[0],x[1]['symbol']) for x in rows]
    batch=f(rows,g,BASE,emit_native=True)
    assert len(batch)==5
    assert all(x[0] in g for x in batch)
    assert before==[(x[0],x[1]['symbol']) for x in rows]

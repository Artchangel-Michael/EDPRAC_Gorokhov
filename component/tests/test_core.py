import pytest
from datetime import datetime,timedelta
from tenantdesk.data import load
from tenantdesk.triage import *
from tenantdesk.planner import *
from tenantdesk.service import plan_for,clock
from tenantdesk.energy import calculate
@pytest.fixture
def ds(): return load()
@pytest.mark.parametrize('kind,expected', [('авария','P1'),('инженерные системы','P2'),('помещение','P3'),('отделка','P4')])
def test_priority(kind,expected):
    c=Category('X','test',kind,'x','помещение',1)
    assert priority_for(c,'помещение',None)[0]==expected
@pytest.mark.parametrize('scale,expected',[('помещение','P3'),('этаж','P2'),('объект','P2')])
def test_scale(scale,expected):
    assert priority_for(Category('X','test','помещение','x','помещение',1),scale,None)[0]==expected
@pytest.mark.parametrize('n,expected',[(200,.096),(2000,.096),(20000,.097)])
def test_energy(n,expected): assert round(calculate(n)['E_day'],3)==expected
def test_data(ds):
    assert len(ds.requests)==42 and len(ds.units)==23 and len(ds.technicians)==5
    assert sum(q.status==DONE for q in ds.requests)==14
    assert len(ds.rules)==12 and len(ds.leases)==16
@pytest.mark.parametrize('hours,expected',[(0,0),(1,1),(3,3),(4,None)])
def test_slot(hours,expected):
    lo=datetime(2026,12,7,8); hi=lo+timedelta(hours=4)
    busy=[(lo,lo+timedelta(hours=hours))] if hours else []
    start=earliest_slot(busy,lo,hi,timedelta(hours=1))
    assert start==(lo+timedelta(hours=expected) if expected is not None else None)
def test_plan(ds):
    p=plan_for(ds,clock()); ids=[a.triage.request.id for a in p.assigned]
    assert len(ids)==len(set(ids))
    for a in p.assigned:
        assert a.triage.category.skill in a.technician.skills
        assert a.technician.property_id in (None,a.triage.unit.property_id)
        assert a.starts_at.time()>=a.technician.day_start and a.ends_at.time()<=a.technician.day_end
        if a.triage.lease and a.triage.priority!='P1':
            assert a.starts_at.time()>=a.triage.lease.access_from and a.ends_at.time()<=a.triage.lease.access_to
        for b in p.assigned:
            if a is not b and a.technician.id==b.technician.id: assert a.ends_at<=b.starts_at or b.ends_at<=a.starts_at
    assert len(p.assigned)+len(p.waiting)+len(p.unassigned)==len(triage_all(ds,clock())[0])
def test_duplicates(ds):
    _,dup=triage_all(ds,clock()); assert dup[204]==203
    assert len(dup)==3

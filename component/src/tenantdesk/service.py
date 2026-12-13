import os, socket
from .data import load, connect
from .model import *
from .triage import classify, triage_all
from .planner import build_plan
def clock(): return datetime.fromisoformat(os.getenv('TENANTDESK_NOW') or '2026-12-07 08:00')
def plan_for(ds,now):
    busy=defaultdict(list)
    for a in ds.assignments: busy[a['technician_id']].append((a['starts_at'],a['ends_at']))
    return build_plan(triage_all(ds,now)[0],ds,now,busy=busy)
def triage_json(t):
    return dict(id=t.request.id,unit=t.unit.code,category=t.category.name,scale=t.scale,priority=t.priority,reasons=t.reasons,sla=t.lease.sla_class if t.lease else 'B',responsible=t.responsible,responsibility_reason=t.responsibility_reason,reaction_due=str(t.reaction_due),resolve_due=str(t.resolve_due),overdue=t.resolve_due<clock(),duplicates=t.duplicates,host=socket.gethostname())
def plan_json(p):
    return dict(assigned=[dict(id=a.triage.request.id,priority=a.triage.priority,unit=a.triage.unit.code,technician=a.technician.code,starts_at=str(a.starts_at),ends_at=str(a.ends_at),resolve_due=str(a.triage.resolve_due),responsible=a.triage.responsible,late=a.ends_at>a.triage.resolve_due) for a in p.assigned],waiting_consent=[triage_json(t) for t in p.waiting],unassigned=[dict(id=t.request.id,reason=why) for t,why in p.unassigned])
def approve():
    with connect() as c:
        c.execute('LOCK TABLE service_request, assignment IN SHARE ROW EXCLUSIVE MODE')
        p=plan_for(load(c),clock())
        for a in p.assigned:
            t=a.triage
            c.execute('INSERT INTO assignment(request_id,technician_id,starts_at,ends_at,approved_at) VALUES (%s,%s,%s,%s,%s)',(t.request.id,a.technician.id,a.starts_at,a.ends_at,clock()))
            c.execute('UPDATE service_request SET status=%s WHERE id=%s',(ASSIGNED,t.request.id))
        return len(p.assigned)
def register(body):
    if not isinstance(body,dict): raise ValueError('ожидается JSON-объект')
    with connect() as c:
        c.execute('LOCK TABLE service_request IN SHARE ROW EXCLUSIVE MODE')
        ds=load(c); u=next((u for u in ds.units.values() if u.code==body.get('unit')),None)
        if not u: raise ValueError('нет помещения '+str(body.get('unit')))
        cat=body.get('category'); scale=body.get('scale','помещение'); channel=body.get('channel','портал')
        if cat not in ds.categories: raise ValueError('неизвестная категория')
        if scale not in ('помещение','этаж','объект') or channel not in ('портал','телефон','почта','мессенджер','обход','система'): raise ValueError('недопустимый масштаб или канал')
        rid=c.execute('INSERT INTO service_request(created_at,unit_id,category,scale,channel) VALUES (%s,%s,%s,%s,%s) RETURNING id',(clock(),u.id,cat,scale,channel)).fetchone()['id']
        ds=load(c); q=next(q for q in ds.requests if q.id==rid); t=classify(q,ds)
        c.execute('UPDATE service_request SET priority=%s,responsible=%s,resolve_due=%s WHERE id=%s',(t.priority,t.responsible,t.resolve_due,rid))
        result=triage_json(t); _,dups=triage_all(ds,clock())
        if rid in dups: result.update(status='объединена',with_id=dups[rid])
        return result
def status(rid):
    ds=load(); q=next((q for q in ds.requests if q.id==rid),None)
    if not q: raise KeyError(rid)
    ts,dups=triage_all(ds,clock())
    if rid in dups: return {'id':rid,'status':'объединена','with':dups[rid]}
    t=next((t for t in ts if t.request.id==rid),None) or classify(q,ds)
    result=triage_json(t); result['status']=q.status
    a=next((a for a in ds.assignments if a['request_id']==rid),None)
    result['visit']=str(a['starts_at']) if a else ('ожидает вашего согласия на оплату работ' if t.needs_consent else 'ожидает назначения')
    return result

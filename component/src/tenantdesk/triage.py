from .model import *
def _wider(a,b): return max((a,b),key=['помещение','этаж','объект'].index)
def overlaps(a,sa,b,sb,units):
    if a.category != b.category: return False
    u,v=units[a.unit_id],units[b.unit_id]
    if u.property_id != v.property_id: return False
    s=_wider(sa,sb)
    return s=='объект' or (s=='этаж' and u.floor==v.floor) or u.id==v.id
def group_duplicates(requests: list[Request], units: dict[int, Unit]) -> tuple[dict[int, str], dict[int, int]]:
    """Объединяет повторные заявки об одной неисправности, поданные в течение 48 ч.

    Возвращает масштаб каждой основной заявки (расширенный до самого широкого в группе)
    и соответствие «дубликат → основная заявка».
    """
    scale: dict[int, str] = {}
    dup_of: dict[int, int] = {}
    masters: list[Request] = []
    for r in sorted(requests, key=lambda x: (x.created_at, x.id)):
        master = next((m for m in masters
                       if r.created_at - m.created_at <= DUPLICATE_WINDOW
                       and overlaps(m, scale[m.id], r, r.scale, units)), None)
        if master is None:
            masters.append(r)
            scale[r.id] = r.scale
        else:
            dup_of[r.id] = master.id
            scale[master.id] = _wider(scale[master.id], r.scale)
    return scale, dup_of


def find_repeat(req: Request, history: list[Request]) -> Request | None:
    """Та же неисправность в том же помещении уже устранялась в последние 30 суток."""
    done = [h for h in history
            if h.status == DONE and h.closed_at is not None and h.id != req.id
            and h.unit_id == req.unit_id and h.category == req.category
            and req.created_at - REPEAT_WINDOW <= h.closed_at <= req.created_at]
    return max(done, key=lambda h: h.closed_at, default=None)


def priority_for(cat: Category, scale: str, repeat: Request | None) -> tuple[str, list[str]]:
    level = BASE_PRIORITY[cat.kind]
    reasons = [f"{cat.kind}: «{cat.name}» — базовый приоритет {PRIORITIES[level]}"]
    if scale != "помещение":
        reasons.append(f"затронут {'весь объект' if scale == 'объект' else 'весь этаж'} — повышение на уровень")
        level -= 1
    if repeat is not None:
        reasons.append(f"повторное обращение: заявка {repeat.id} закрыта {repeat.closed_at:%d.%m.%Y}"
                       " — повышение на уровень")
        level -= 1
    return PRIORITIES[max(level, 0)], reasons


def responsibility(req: Request, unit: Unit, lease: Lease | None, cat: Category, scale: str) -> tuple[str, str]:
    """Кто оплачивает работы: правила проверяются по порядку, срабатывает первое."""
    if req.tenant_fault:
        return TENANT, "повреждение по вине арендатора зафиксировано в акте"
    if unit.common:
        return OWNER, "общая зона здания"
    if lease is None:
        return OWNER, "помещение свободно от аренды"
    if cat.part == "здание":
        return OWNER, "общие инженерные системы и конструкции здания (ГК РФ, ст. 616, п. 1)"
    if scale != "помещение":
        return OWNER, "неисправность затрагивает не только арендуемое помещение"
    if lease.repair_terms == "полный сервис":
        return OWNER, "текущий ремонт включен в договор «полный сервис»"
    return TENANT, "текущий ремонт помещения (ГК РФ, ст. 616, п. 2)"

def classify(req,ds,scale=None,duplicates=None):
    scale=scale or req.scale
    unit=ds.units[req.unit_id]; cat=ds.categories[req.category]
    lease=next((l for l in ds.leases if l.unit_id==unit.id and l.starts_on<=req.created_at.date()<=l.ends_on),None)
    p,reasons=priority_for(cat,scale,find_repeat(req,ds.requests))
    payer,why=responsibility(req,unit,lease,cat,scale)
    reaction,resolve=ds.rules[(lease.sla_class if lease else 'B',p)]
    return Triage(req,unit,lease,cat,p,reasons,payer,why,req.created_at+timedelta(hours=reaction),req.created_at+timedelta(hours=resolve),scale,payer==TENANT and p!='P1' and not req.tenant_consent,duplicates or [])
def triage_all(ds,now):
    active=[q for q in ds.requests if q.status!=DONE]
    scales,dups=group_duplicates(active,ds.units)
    result=[classify(q,ds,scales[q.id],[k for k,v in dups.items() if v==q.id]) for q in active if q.id in scales]
    return sorted(result,key=lambda t:(t.priority,t.resolve_due>=now,t.resolve_due,t.request.id)),dups

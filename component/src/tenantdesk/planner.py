from .model import *
def working_days(now,n):
    day=now.date(); days=[]
    while len(days)<n:
        if day.weekday()<5: days.append(day)
        day+=timedelta(days=1)
    return days
def earliest_slot(busy: list[Interval], lo: datetime, hi: datetime, duration: timedelta) -> datetime | None:
    """Самое раннее начало в [lo, hi], при котором работа не пересекается с занятыми интервалами."""
    start = lo
    for b0, b1 in sorted(busy):
        if b1 <= start:
            continue
        if start + duration <= b0:
            break
        start = max(start, b1)
    return start if start + duration <= hi else None


def candidates(tr: Triage, ds: Dataset) -> tuple[list[Technician], str]:
    skilled = [t for t in ds.technicians if tr.category.skill in t.skills]
    if not skilled:
        return [], f"в штате нет техника с навыком «{tr.category.skill}» — передать подрядчику"
    local = [t for t in skilled if t.property_id in (None, tr.unit.property_id)]
    if not local:
        return [], f"нет техника с навыком «{tr.category.skill}», допущенного на объект"
    return local, ""


def build_plan(triaged: list[Triage], ds: Dataset, now: datetime, horizon_days: int = 3,
               busy: dict[int, list[Interval]] | None = None) -> Plan:
    plan = Plan(now=now, days=working_days(now, horizon_days))
    busy = defaultdict(list, {k: list(v) for k, v in (busy or {}).items()})
    for tr in triaged:
        if tr.request.status == ASSIGNED:
            continue
        if tr.needs_consent:
            plan.waiting.append(tr)
            continue
        techs, why = candidates(tr, ds)
        if not techs:
            plan.unassigned.append((tr, why))
            continue
        duration = timedelta(hours=tr.request.est_hours or tr.category.est_hours)
        best = None
        for t in techs:
            for d in plan.days:
                lo = max(datetime.combine(d, t.day_start), now)
                hi = datetime.combine(d, t.day_end)
                if tr.lease is not None and tr.priority != "P1":  # при аварии доступ обеспечивается сразу
                    lo = max(lo, datetime.combine(d, tr.lease.access_from))
                    hi = min(hi, datetime.combine(d, tr.lease.access_to))
                start = earliest_slot(busy[t.id], lo, hi, duration) if lo < hi else None
                if start is not None:
                    key = (start + duration, 0 if t.property_id == tr.unit.property_id else 1,
                           sum((b1 - b0).total_seconds() for b0, b1 in busy[t.id]), t.id)
                    if best is None or key < best[0]:
                        best = (key, t, start)
                    break
        if best is None:
            plan.unassigned.append((tr, f"нет свободного времени у техников с навыком «{tr.category.skill}» "
                                        f"в горизонте {horizon_days} раб. дн."))
            continue
        _, t, start = best
        busy[t.id].append((start, start + duration))
        plan.assigned.append(Assignment(tr, t, start, start + duration))
    return plan

from dataclasses import dataclass, field
from datetime import datetime, date, time, timedelta
from collections import defaultdict
DONE = 'выполнена'
ASSIGNED = 'назначена'
TENANT = 'арендатор'
OWNER = 'собственник'
PRIORITIES = ['P1','P2','P3','P4']
BASE_PRIORITY = {'авария':0,'инженерные системы':1,'помещение':2,'отделка':3}
DUPLICATE_WINDOW = timedelta(hours=48)
REPEAT_WINDOW = timedelta(days=30)
Interval = tuple[datetime, datetime]
@dataclass
class Unit:
    id:int; property_id:int; code:str; floor:int; kind:str; area_m2:float
    @property
    def common(self): return self.kind == 'общее'
@dataclass
class Lease:
    id:int; tenant_id:int; unit_id:int; starts_on:date; ends_on:date; sla_class:str; repair_terms:str; access_from:time; access_to:time
@dataclass
class Category:
    code:str; name:str; kind:str; skill:str; part:str; est_hours:float
@dataclass
class Request:
    id:int; created_at:datetime; unit_id:int; category:str; scale:str; channel:str; status:str; tenant_fault:bool; tenant_consent:bool; closed_at:datetime|None
    priority:str|None=None; responsible:str|None=None; resolve_due:datetime|None=None; est_hours:float|None=None
@dataclass
class Technician:
    id:int; code:str; property_id:int|None; day_start:time; day_end:time; skills:set=field(default_factory=set)
@dataclass
class Dataset:
    units:dict; leases:list; categories:dict; rules:dict; technicians:list; requests:list; assignments:list
@dataclass
class Triage:
    request:Request; unit:Unit; lease:Lease|None; category:Category; priority:str; reasons:list; responsible:str; responsibility_reason:str; reaction_due:datetime; resolve_due:datetime; scale:str; needs_consent:bool; duplicates:list
@dataclass
class Assignment:
    triage:Triage; technician:Technician; starts_at:datetime; ends_at:datetime
@dataclass
class Plan:
    now:datetime; days:list; assigned:list=field(default_factory=list); waiting:list=field(default_factory=list); unassigned:list=field(default_factory=list)

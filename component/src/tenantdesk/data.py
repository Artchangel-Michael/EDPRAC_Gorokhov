import csv, os
from pathlib import Path
from .model import *
TABLES=['property','unit','tenant','lease','category','sla_rule','technician','technician_skill','service_request','assignment']
DATA=Path(os.getenv('TENANTDESK_DATA', str(Path(__file__).resolve().parents[2]/'data'/'sample')))
def convert(row):
    out={}
    for k,v in row.items():
        if v in ('',None): out[k]=None
        elif k in ('id','property_id','tenant_id','unit_id','technician_id','request_id','floor','floors'): out[k]=int(v)
        elif k in ('area_m2','est_hours','reaction_h','resolve_h'): out[k]=float(v)
        elif k in ('tenant_fault','tenant_consent'): out[k]=str(v).lower()=='true'
        elif k in ('created_at','closed_at','resolve_due','starts_at','ends_at','approved_at'): out[k]=datetime.fromisoformat(str(v))
        elif k in ('starts_on','ends_on'): out[k]=date.fromisoformat(str(v))
        elif k in ('access_from','access_to','day_start','day_end'): out[k]=time.fromisoformat(str(v))
        else: out[k]=v
    return out
def connect():
    import psycopg
    from psycopg.rows import dict_row
    return psycopg.connect(os.environ['TENANTDESK_DSN'],row_factory=dict_row)
def load(conn=None):
    if conn is None and os.getenv('TENANTDESK_DSN'):
        with connect() as c: return load(c)
    def read(name):
        if conn is not None: return [convert(x) for x in conn.execute('SELECT * FROM '+name).fetchall()]
        with (DATA/(name+'.csv')).open(encoding='utf-8',newline='') as f: return [convert(x) for x in csv.DictReader(f)]
    skills=defaultdict(set)
    for x in read('technician_skill'): skills[x['technician_id']].add(x['skill'])
    return Dataset({x['id']:Unit(**x) for x in read('unit')},[Lease(**x) for x in read('lease')],{x['code']:Category(**x) for x in read('category')},{(x['sla_class'],x['priority']):(x['reaction_h'],x['resolve_h']) for x in read('sla_rule')},[Technician(**x,skills=skills[x['id']]) for x in read('technician')],[Request(**x) for x in read('service_request')],read('assignment'))
def seed_sql():
    def lit(v):
        if v=='': return 'NULL'
        return "'"+v.replace("'","''")+"'"
    from .triage import classify
    ds=load()
    lines=['BEGIN;']
    for name in TABLES:
        with (DATA/(name+'.csv')).open(encoding='utf-8',newline='') as f:
            reader=csv.DictReader(f); keys=reader.fieldnames
            for row in reader:
                if name=='service_request':
                    q=next(q for q in ds.requests if q.id==int(row['id'])); t=classify(q,ds)
                    row.update(priority=t.priority,responsible=t.responsible,resolve_due=str(t.resolve_due))
                lines.append(f"INSERT INTO {name} ({', '.join(keys)}) VALUES ({', '.join(lit(row[k]) for k in keys)});")
        if 'id' in keys: lines.append(f"SELECT setval(pg_get_serial_sequence('{name}','id'), COALESCE((SELECT max(id) FROM {name}),1), EXISTS(SELECT 1 FROM {name}));")
    return '\n'.join(lines+['COMMIT;'])

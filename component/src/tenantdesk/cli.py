import argparse,json,sys
from .data import load,seed_sql
from .service import *
from .energy import calculate
def main():
    p=argparse.ArgumentParser(); subs=p.add_subparsers(dest='cmd',required=True)
    pl=subs.add_parser('plan'); pl.add_argument('--approve',action='store_true')
    subs.add_parser('triage'); subs.add_parser('energy'); subs.add_parser('seed-sql'); s=subs.add_parser('serve'); s.add_argument('--port',type=int,default=8000)
    a=p.parse_args()
    if a.cmd=='serve':
        from .server import serve
        serve(a.port)
    elif a.cmd=='seed-sql': print(seed_sql())
    elif a.cmd=='energy':
        for n in (200,2000,20000): print(json.dumps(calculate(n),ensure_ascii=False))
    elif a.cmd=='triage': print(json.dumps([triage_json(t) for t in triage_all(load(),clock())[0]],ensure_ascii=False,indent=2))
    elif a.approve:
        if not os.getenv('TENANTDESK_DSN'): p.error('--approve требует PostgreSQL')
        print('утверждено назначений:',approve())
    else:
        result=plan_json(plan_for(load(),clock()))
        for a in result['assigned']: print(a['id'],a['priority'],a['unit'],a['technician'],a['starts_at'],a['ends_at'],a['responsible'])
        for t in result['waiting_consent']: print(t['id'],'ЖДЕТ СОГЛАСИЯ АРЕНДАТОРА')
        for t in result['unassigned']: print(t['id'],'НЕ РАСПРЕДЕЛЕНА:',t['reason'])
        print('распределено:',len(result['assigned']),'ждут согласия:',len(result['waiting_consent']),'не распределено:',len(result['unassigned']))
if __name__=='__main__': main()

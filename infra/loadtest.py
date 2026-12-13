"""Учебный замер CPU и задержек. POST не используется, чтобы не изменять исходный журнал.
Нагрузка отличается от сценария регистрации в отчете: четыре GET на обращение.
"""
import argparse, concurrent.futures, subprocess, time, urllib.request, statistics
from pathlib import Path
DIR=Path(__file__).resolve().parent

def compose(*args):
    return subprocess.check_output(['docker','compose',*args],cwd=DIR,text=True).strip()
def cpu():
    total=0
    for cid in compose('ps','-q').splitlines():
        raw=subprocess.check_output(['docker','exec',cid,'cat','/sys/fs/cgroup/cpu.stat'],text=True)
        total+=int(next(line.split()[1] for line in raw.splitlines() if line.startswith('usage_usec ')))
    return total/1e6

def main():
    p=argparse.ArgumentParser();p.add_argument('--idle',type=int,default=120);p.add_argument('--count',type=int,default=600);p.add_argument('--workers',type=int,default=8);a=p.parse_args()
    if min(a.idle,a.count,a.workers)<1: p.error('positive values required')
    x=cpu();start=time.monotonic();time.sleep(a.idle);y=cpu();idle=(y-x)/(time.monotonic()-start)
    def task(_):
        delays=[]
        for path in ['/requests/201','/requests/202','/requests/203','/requests/204']:
            t=time.monotonic()
            with urllib.request.urlopen('http://127.0.0.1:8081'+path,timeout=30) as response: response.read()
            delays.append(time.monotonic()-t)
        return delays
    x=cpu();start=time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as pool: delays=[v for row in pool.map(task,range(a.count)) for v in row]
    elapsed=time.monotonic()-start;y=cpu(); dynamic=max(0,y-x-idle*elapsed)
    print(f'background CPU s/s: {idle:.6f}\nbackground CPU s/day: {idle*86400:.2f}\nrequests: {len(delays)}\nelapsed s: {elapsed:.3f}\nCPU s/group of 4 GET: {dynamic/a.count:.6f}\nmedian ms: {statistics.median(delays)*1000:.2f}\np95 ms: {sorted(delays)[int(.95*(len(delays)-1))]*1000:.2f}')
    print('Сценарий только чтения: нельзя выдавать этот замер за POST + 3 GET.')
if __name__=='__main__':main()

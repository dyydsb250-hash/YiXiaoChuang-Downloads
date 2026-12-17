import sys, time, os, json, statistics, subprocess
from pathlib import Path
root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
if len(sys.argv)>1:
    start = time.perf_counter()
    def audit(event,args):
        if event in ('socket.connect','socket.getaddrinfo'):
            raise AssertionError('network access in offline mode')
    sys.addaudithook(audit)
    from translation import Request, TranslationCoordinator
    src,dst=sys.argv[1].split('_')
    texts = ['这本书在桌子上。','火车六点到站。','我每天早上喝咖啡。'] if src=='zh' else [
        'The book is on the table.', 'The train arrives at six.', 'I drink coffee every morning.']
    engine = TranslationCoordinator(cache_size=0)
    rows=[]
    for text in texts+texts:
        result=engine.translate(Request(text,src,dst))
        end=time.perf_counter()
        rows.append([text,result,round(1000*(end-start),1)])
        start=time.perf_counter()
    print(json.dumps(rows))
else:
    from models import CATALOG
    records={}
    for key in CATALOG:
        rows=json.loads(subprocess.check_output([sys.executable,__file__,key]))
        records[key]=dict(cold_ms=rows[0][2],warm_median_ms=statistics.median(r[2] for r in rows[1:]),rows=rows)
        print(key,records[key],flush=True)
    (root/'docs'/'benchmark.json').write_text(json.dumps(records,indent=2,ensure_ascii=False),encoding='utf8')

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from fundpilot.sources import SnapshotClient,dump_json

if __name__=='__main__':
    from io import StringIO
    import pandas as pd
    client=SnapshotClient(ROOT/'tmp/missing-fields/raw')
    result={}
    for key,code in [('dividend','003358'),('fee','110022')]:
        url=f'https://fundf10.eastmoney.com/fhsp_{code}.html' if key=='dividend' else f'https://api.efunds.com.cn/owch/oURL/app/fee_m.shtml?fundcode={code}'
        try:
            html=client.text(key,url)
            result[key]=[{'columns':[str(c) for c in f.columns],'rows':__import__('json').loads(f.to_json(orient='values',force_ascii=False))} for f in pd.read_html(StringIO(html))]
        except Exception as exc: result[key]={'error':type(exc).__name__,'message':str(exc)[:150]}
    for size in (200,20):
        try:
            data=client.json(f'money-{size}','https://api.fund.eastmoney.com/f10/lsjz',{'fundCode':'000198','pageIndex':1,'pageSize':size,'startDate':'2023-01-01','endDate':'2026-12-09'},{'Referer':'https://fundf10.eastmoney.com/jjjz_000198.html'})
            result[f'money-{size}']={'total':data.get('TotalCount'),'sample':(data.get('Data') or {}).get('LSJZList',[])[:2],'pageSize':data.get('PageSize')}
            if data.get('Data'): break
        except Exception as exc: result[f'money-{size}']={'error':type(exc).__name__}
    dump_json(ROOT/'tmp/missing-fields/result.json',result)
    print('Missing field probes saved.')

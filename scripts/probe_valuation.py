import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from fundpilot.sources import SnapshotClient,dump_json

if __name__=='__main__':
    import akshare as ak
    client=SnapshotClient(ROOT/'tmp/valuation-probe/raw')
    out={}
    for key,fn,kwargs in [('csi300_pe',ak.stock_index_pe_lg,{'symbol':'沪深300'}),('industry_summary',ak.stock_board_industry_summary_ths,{})]:
        try:
            rows=client.ak_call(key,fn,**kwargs)
            out[key]={'rows':len(rows),'sample':rows[:2]+rows[-2:]}
            print(key,len(rows),'ok',flush=True)
        except Exception as exc:
            out[key]={'error':type(exc).__name__,'message':str(exc)[:160]}
            print(key,type(exc).__name__,flush=True)
        dump_json(ROOT/'tmp/valuation-probe/result.json',out)

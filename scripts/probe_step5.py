"""Bounded public-source discovery for broader coverage and fund look-through."""
import sys,re,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from fundpilot.sources import SnapshotClient,dump_json,js_json

if __name__=='__main__':
    client=SnapshotClient(ROOT/'tmp/step5-probe/raw')
    script=client.text('registry','https://fund.eastmoney.com/js/fundcode_search.js')
    registry=js_json(script,'r')
    dump_json(ROOT/'tmp/step5-probe/registry.json',registry)
    wanted='000961 001052 001549 001550 001594 001595 001631 110003 110009 110011 161725 160222 001632 001593 000248 000071 006327 006328 164906 161129 161130 050024 050013 003376 006598 000217 002611 000218 000307 000308 000001 000083 005827 163406 161005 163402 003095 001717 005911 000478 000311'.split()
    print('Registry:',len(registry),'share-class codes',flush=True)
    lookup={row[0]:row for row in registry}
    dump_json(ROOT/'tmp/step5-probe/chosen-identities.json',[lookup[c] for c in wanted if c in lookup])
    for key,url in [('holdings-page','https://fundf10.eastmoney.com/ccmx_110020.html'),
                    ('fund-report','https://dataclouds.cninfo.com.cn/sjother2/fund/2026/20261027/317d7ef2504d682e7625fd2ecf8939ca.pdf')]:
        raw=client.get(key,url)
        if key=='holdings-page':
            text=raw.decode('utf-8')
            hits=re.findall(r'.{0,100}(?:FundArchives|ccmx|基金投资|type=).{0,200}',text)
            dump_json(ROOT/'tmp/step5-probe/holdings-page-hints.json',hits)
        print(key,len(raw),'bytes',flush=True)

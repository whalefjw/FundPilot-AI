"""Resolve actual ETF links using issuer-authored periodic reports and holdings."""

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime,timedelta,timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from fundpilot.sources import SnapshotClient,dump_json
from fundpilot.validation import ValidationError,load_json
from fundpilot.lookthrough import direct_rows


def periodic_report(client, code, root):
    data=client.json('periodic-'+code,'https://api.fund.eastmoney.com/f10/JJGG',
        {'fundcode':code,'pageIndex':1,'pageSize':20,'type':'3'},
        {'Referer':f'https://fundf10.eastmoney.com/jjgg_{code}_3.html'})
    today=datetime.now(timezone(timedelta(hours=8))).date().isoformat()
    reports=[]
    for item in data['Data']:
        match=re.search(r'(20\d{2})年?\s*第\s*([1-4一二三四])\s*季度报告',item['TITLE'])
        if match and item['PUBLISHDATEDesc']<=today:
            number=int(match.group(2)) if match.group(2).isdigit() else '一二三四'.index(match.group(2))+1
            reports.append((int(match.group(1)),number,item))
    if not reports:raise ValidationError('No current-quarter issuer report')
    year,quarter,report=max(reports,key=lambda item:(item[0],item[1],item[2]['PUBLISHDATEDesc']))
    period=str(year)+('-03-31','-06-30','-09-30','-12-31')[quarter-1]
    url=f"https://pdf.dfcfw.com/pdf/H2_{report['ID']}_1.pdf"
    raw=client.get('quarter-pdf-'+code,url)
    if not raw.startswith(b'%PDF-'):raise ValidationError('Periodic report is not a PDF')
    destination=root/'lookthrough/reports'/f'{code}.pdf'
    destination.parent.mkdir(parents=True,exist_ok=True);destination.write_bytes(raw)
    text=subprocess.run(['pdftotext','-layout',str(destination),'-'],capture_output=True,check=True,timeout=30).stdout.decode('utf-8')
    if code not in text:raise ValidationError('Report does not disclose the requested fund identity')
    with destination.with_suffix('.txt').open('w',encoding='utf-8',newline='\n') as stream:
        stream.write(text)
    return text,{'source_url':url,'announcement_id':report['ID'],'published_at':report['PUBLISHDATEDesc'],
                 'as_of_date':period,'title':report['TITLE']}


def parent_edge(text):
    target=re.search(r'目标基金基本情况(.*?)(?:目标基金产品说明|2\.1\.2)',text,re.S)
    if not target:raise ValidationError('Target ETF identity section unavailable')
    child=re.search(r'基金主代码\s*(\d{6})',target.group(1))
    if not child:raise ValidationError('Target ETF code missing')
    table=re.search(r'^\s*5\.\d+\s*[^\n]*(?:目标基金|基金投资)[^\n]*明细(.*?)(?=^\s*5\.\d+)',text,re.S|re.M)
    if not table or '净' not in table.group(1):raise ValidationError('Target ETF NAV-weight disclosure missing')
    values=[value for value in re.findall(r'(?<![\d.,])(\d{1,3}\.\d{1,4})\s*$',table.group(1),re.M) if 50 < float(value) <= 100]
    if not values:raise ValidationError('Target ETF weight could not be parsed')
    weight=float(values[0])/100
    if not .5 < weight <= 1:raise ValidationError('Ambiguous target ETF weight; manual source review required')
    return {'fund_id':child.group(1),'nav_weight':weight,'weight_basis':'NAV'}


def gold_contracts(text):
    table=re.search(r'^\s*5\.\d+\s*[^\n]*贵金属投资明[\s\S]*?(?=^\s*5\.\d+)',text,re.M)
    if not table or '净' not in table.group(0):raise ValidationError('Gold NAV-weight table unavailable')
    rows=[]
    for line in table.group(0).splitlines():
        if not re.search(r'Au(?:99\.99|9999)',line,re.I):continue
        value=re.search(r'(?<![\d.,])(\d{1,3}\.\d{1,4})\s*$',line)
        if value:
            rows.append({'security_id':'gold:SGE:AU9999','name':'上海黄金交易所 Au99.99 现货合约',
                         'kind':'gold','nav_weight':float(value.group(1))/100})
    if len(rows)!=1 or not .5<rows[0]['nav_weight']<=1:raise ValidationError('Ambiguous gold contract table')
    return rows


def collect(root):
    import akshare as ak
    root=Path(root)
    if (root/'sealed.json').exists():raise ValidationError('Sealed snapshot is immutable')
    client=SnapshotClient(root/'raw')
    catalogue={r['fund_id']:r for r in load_json(root/'fund-catalogue.json')['rows']}
    specs=load_json(root/'snapshot-request.json')['fund_specs']
    roots=[c for c,_,peer in specs if '联接' in catalogue[c]['name']]
    result={'as_of_date':'per_node_disclosure_date','nodes':{},'failures':[],'scope':'issuer-authored quarter reports plus same-quarter published securities; partial coverage only'}
    destination=root/'lookthrough.json'
    if destination.exists():result=load_json(destination)
    result['failures']=[]
    for code in roots:
        if code in result['nodes']:continue
        try:
            text,source=periodic_report(client,code,root)
            edge=parent_edge(text)
            profile=load_json(root/'funds'/f'{code}.json')
            direct,period=direct_rows(profile)
            omitted_period=None
            if direct and period!=source['as_of_date']:
                omitted_period=period
                direct=[]
            result['nodes'][code]={'as_of_date':source['as_of_date'],'name':catalogue[code]['name'],
                                  'securities':direct,'children':[edge],'source':source,
                                  'omitted_direct_holdings_period':omitted_period}
            print('parent',code,edge['fund_id'],edge['nav_weight'],flush=True)
        except Exception as exc:
            result['failures'].append({'fund_id':code,'stage':'parent_link','reason':str(exc)[:180]})
            print('parent gap',code,type(exc).__name__,flush=True)
        dump_json(destination,result)
    children={edge['fund_id'] for node in result['nodes'].values() for edge in node.get('children',[])}
    for code in sorted(children):
        if code in result['nodes']:continue
        try:
            if code in {'159934','518800','518880','159937'}:
                text,source=periodic_report(client,code,root)
                result['nodes'][code]={'as_of_date':source['as_of_date'],'name':catalogue.get(code,{}).get('name',code),
                    'securities':gold_contracts(text),'children':[],'source':source}
                print('target gold',code,flush=True)
                dump_json(destination,result)
                continue
            # Stock ETFs expose published top holdings. A gold ETF needs its gold-contract table.
            expected_periods={node['as_of_date'] for node in result['nodes'].values() for edge in node.get('children',[]) if edge['fund_id']==code}
            year=max(expected_periods)[:4]
            rows=client.ak_call('target-stocks-'+code,ak.fund_portfolio_hold_em,symbol=code,date=year)
            securities,period=direct_rows({'reported_holdings':rows})
            if period not in expected_periods:raise ValidationError('Target ETF holdings period mismatch')
            result['nodes'][code]={'as_of_date':period,'name':catalogue.get(code,{}).get('name',code),
                'securities':securities,'children':[],
                'source':{'source_url':f'https://fundf10.eastmoney.com/ccmx_{code}.html','scope':'published securities, not full current holdings'}}
            print('target stocks',code,len(securities),flush=True)
        except Exception as exc:
            result['failures'].append({'fund_id':code,'stage':'target_securities','reason':str(exc)[:180]})
            print('target gap',code,type(exc).__name__,flush=True)
        dump_json(destination,result)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--snapshot',type=Path,required=True)
    args=parser.parse_args();collect(args.snapshot)

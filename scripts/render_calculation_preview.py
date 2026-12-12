"""Offline calculations-only HTML; never manufactures a model audit or acceptance."""

import argparse
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from fundpilot.sources import dump_json
from fundpilot.validation import load_json
from fundpilot.research import verify_evidence
from fundpilot.html_report import render_html


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--evidence',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    evidence=load_json(args.evidence);verify_evidence(evidence)
    facts=evidence['facts'];p=evidence['presentation'];request=evidence['request']
    research={'role':'calculation_preview_not_agent_research','data_kind':evidence['data_kind'],
        'evidence_sha256':evidence['evidence_sha256'],
        'client_fit':f"本页是冻结数据的计算研究，输入资金{request['capital']:,.2f}元，期限{request['investment_horizon_years']}年。" + ("本次使用课程验证参数。" if request["is_fictional"] else "本次按用户输入计算。"),
        'market_view':'公开宏观与估值资料已保存。这里未生成新的市场研究判断；资料观察期不同，不能直接拼成同一时点交易信号。',
        'rotation_view':'图中展示程序计算的行业相对强弱和趋势条件。它们用于观察，不是上涨概率；本页未据此改变战略权重。',
        'allocation_view':'候选来自公开战略模板及核心同类组内的费用、历史波动排序，不是最优组合证明。当前申购受限资金先留客户现金，临时现金情景另行计算；尚未经过本轮独立审核。',
        'fund_selection':[], 'claims':[],
        'limits':['本页仅展示冻结真实数据的程序计算，不能当作已独立审核的研究报告。',
                  '持仓为披露时点的部分证券，未知部分不归一化、不视为现金；并未完整覆盖期货名义敞口。',
                  '当前目标权重重放历史与零收益现金情景均不是策略回测，不预测未来亏损上限。'],
        'missing_data':list(facts['scope.missing_data'])+['本轮模型研究与独立审核待完成。']}
    by_code={row['fund_id']:row for row in p['funds']}
    for code in facts['portfolio.weights']:
        item=by_code[code];metrics=item['metrics']
        ids=[f'fund.{code}.cumulative_return',f'fund.{code}.max_drawdown']
        key=f'fund.{code}.selection_comparison'
        if key in facts:
            ids.append(key)
        research['fund_selection'].append({'fund_id':code,
            'assessment':f"在{metrics['start_date']}至{metrics['end_date']}的共同样本中，该份额累计收益{metrics['cumulative_return']:.2%}，历史最大回撤{metrics['max_drawdown']:.2%}。正文逐项列出配置权重和同目标备选。",
            'evidence_ids':ids})
    review={'role':'no_critic_run','verdict':'not_reviewed','summary':'本页展示真实数据支持的计算研究，尚无与这份证据配套的独立审核结论。',
            'coverage':{},'findings':[]}
    args.output.mkdir(parents=True,exist_ok=False)
    dump_json(args.output/'calculation-preview.json',research)
    dump_json(args.output/'preview-status.json',{'status':'CALCULATIONS_ONLY_NOT_AGENT_REVIEWED','human_accepted':False,
        'market_data_kind':evidence['data_kind'],'evidence_sha256':evidence['evidence_sha256'],
        'note':'No completed model research or independent review is asserted.'})
    with (args.output/'report.html').open('w',encoding='utf-8',newline='\n') as stream:
        stream.write(render_html(evidence,research,review))
    print('CALCULATIONS_ONLY_NOT_AGENT_REVIEWED:',args.output/'report.html')


if __name__=='__main__':main()

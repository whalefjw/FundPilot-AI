"""Arithmetic unit cases are test inputs, never substitutes for public market data."""
import sys
import unittest
import importlib.util
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from fundpilot.lookthrough import expand_fund,portfolio_exposure
from fundpilot.validation import ValidationError


class LookThroughTests(unittest.TestCase):
    def node(self,securities=None,children=None,period='2026-09-30'):
        return {'as_of_date':period,'securities':securities or [],'children':children or []}

    def stock(self,weight):
        return {'security_id':'stock:TEST','name':'arithmetic unit security','kind':'stock','nav_weight':weight}

    def edge(self,code,weight):
        return {'fund_id':code,'nav_weight':weight,'weight_basis':'NAV'}

    def test_two_levels_keep_undisclosed_mass(self):
        nodes={'a':self.node([self.stock(.01)],[self.edge('b',.9)]),'b':self.node([self.stock(.2)])}
        result=expand_fund('a',{},nodes)
        self.assertAlmostEqual(result['resolved_nav_weight'],.19)
        self.assertAlmostEqual(result['unresolved_nav_weight'],.81)
        self.assertAlmostEqual(result['securities'][0]['nav_weight'],.19)
        self.assertEqual(len(result['paths']),2)

    def test_mismatched_period_is_unresolved(self):
        nodes={'a':self.node(children=[self.edge('b',.9)]),'b':self.node([self.stock(.2)],period='2026-06-30')}
        result=expand_fund('a',{},nodes)
        self.assertEqual(result['resolved_nav_weight'],0)
        self.assertIn('missing_or_mismatched_period:b',result['issues'])

    def test_cycle_and_depth_cannot_create_assets(self):
        nodes={'a':self.node(children=[self.edge('b',1)]),'b':self.node(children=[self.edge('a',1)])}
        result=expand_fund('a',{},nodes)
        self.assertIn('cycle:a',result['issues'])
        self.assertEqual(result['unresolved_nav_weight'],1)
        self.assertIn('depth_limit:b',expand_fund('a',{},nodes,max_depth=0)['issues'])

    def test_total_asset_denominator_is_rejected(self):
        edge=self.edge('b',.9);edge['weight_basis']='total_assets'
        with self.assertRaises(ValidationError):expand_fund('a',{}, {'a':self.node(children=[edge])})

    def test_overallocation_is_not_normalized(self):
        with self.assertRaises(ValidationError):
            expand_fund('a',{}, {'a':self.node([self.stock(.3)],[self.edge('b',.9)])})

    def test_portfolio_overlap_is_measured_in_original_nav(self):
        nodes={'a':self.node([self.stock(.2)]),'b':self.node([self.stock(.4)])}
        result=portfolio_exposure({},nodes,{'a':.5,'b':.5})
        self.assertAlmostEqual(result['resolved_portfolio_nav_weight'],.3)
        self.assertAlmostEqual(result['unresolved_portfolio_nav_weight'],.7)
        self.assertAlmostEqual(result['repeated_disclosed_exposure_nav'],.1)

    def test_actual_issuer_report_parsers_use_nav_not_total_assets(self):
        spec=importlib.util.spec_from_file_location('look_sources',ROOT/'scripts/collect_lookthrough.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        reports=ROOT/'data/real/2026-12-10-expanded/lookthrough/reports'
        edge=module.parent_edge((reports/'110020.txt').read_text(encoding='utf-8'))
        self.assertEqual(edge['fund_id'],'510310')
        self.assertAlmostEqual(edge['nav_weight'],.9258)  # total-assets ratio is 92.37%, deliberately different.
        self.assertAlmostEqual(module.parent_edge((reports/'000961.txt').read_text(encoding='utf-8'))['nav_weight'],.9023)
        self.assertAlmostEqual(module.gold_contracts((reports/'159937.txt').read_text(encoding='utf-8'))[0]['nav_weight'],1)


if __name__=='__main__':unittest.main()

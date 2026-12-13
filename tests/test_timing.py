import copy
import json
import sys
import unittest
import contextlib
import io
from unittest.mock import patch
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from fundpilot.timing import fundamentals, market_context, conditions, technical, apply_timing
from fundpilot.rotation import sector_rotation
from fundpilot.investor_decision import price_position
from fundpilot.validation import ValidationError, load_json
sys.path.insert(0,str(ROOT/"scripts"))
from collect_factor_inputs import peer_groups, collect_factors
from fundpilot.sources import SnapshotClient


class TimingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snapshot=ROOT/"data/real/2026-12-13-market"
        cls.market=load_json(cls.snapshot/"market.json")
        cls.rotation=sector_rotation(cls.snapshot/"market.json")
        cls.f=load_json(ROOT/"data/decision-inputs"/cls.snapshot.name/"2026-12-13/factors.json")
        series=json.loads((cls.snapshot/"raw/sh000001.normalized.json").read_bytes())
        cls.sh=price_position([(r["date"][:10],r["close"]) for r in series])
        cls.bank=dict(sectors=["银行"],mapping="same_industry",code="516310",reasons=[])
        cls.result=apply_timing(cls.snapshot,cls.rotation,cls.sh,cls.f,[cls.bank],"2026-12-13")

    def test_all_shortlisted_and_no_market_override(self):
        self.assertEqual((self.result["market"]["above20"],self.result["market"]["above126"]),(75,11))
        self.assertEqual(len(self.result["industries"]),11)
        self.assertTrue(self.bank["reasons"])
        self.assertFalse(any(r["ready"] for r in self.result["industries"]))
        self.assertTrue(all(r["wait"] or r["products"] or r["vehicle_wait"] for r in self.result["industries"]))

    def test_gates_can_clear_but_not_on_relative_strength_alone(self):
        r=dict(gain=.03,gap=.03,ma20=100.,above_yesterday=True,rsi=65,vol=.3,votes=2,percentile=.75,
               growth_n=10,companies=10,growth=.01,improving=.5,profitable=.9,stale=False,measure="PE")
        self.assertEqual(conditions(r),[])
        for k,v in [('gain',-.03),('gap',.051),('gap',0),('rsi',71),('votes',1),('vol',.401),
                    ('percentile',None),('percentile',.76),('growth',-.02),('improving',.4),('stale',True)]:
            self.assertTrue(conditions(dict(r,**{k:v})),k)

    def test_missing_positive_values_never_imply_cheap(self):
        self.assertIsNone(fundamentals(self.f,"养殖业")["percentile"])
        self.assertIsNone(fundamentals(self.f,"影视院线")["percentile"])
        self.assertIsNone(fundamentals(self.f,"未知行业")["growth"])
        self.assertEqual(fundamentals(self.f,"银行")["measure"],"PB")
        self.assertEqual(fundamentals(self.f,"白酒")["percentile"],1)

    def test_future_data_rejected(self):
        bad=copy.deepcopy(self.f)
        bad["statements"][bad["members"]["银行"][0]]["NOTICE_DATE"]="2026-12-12"
        with self.assertRaises(ValidationError):
            fundamentals(bad,"银行")
        with self.assertRaises(ValidationError):
            market_context(self.market,self.sh,dict(self.f,as_of="2026-12-12"),"2026-12-13")
        self.assertTrue(any("更新" in r for r in market_context(self.market,self.sh,self.f,"2026-12-15")["wait"]))

    def test_mismatched_live_summary_not_counted(self):
        stats=technical(list(range(1,31)),[{"成交额":1e8}]*30,
                        {"涨跌幅":99,"总成交额":1,"净流入":1,"上涨家数":12,"下跌家数":0})
        self.assertIsNone(stats["flow"])
        self.assertIsNone(stats["advancing"])
        self.assertEqual(stats["votes"],1)

    def test_new_sectors_use_exact_peers_not_similar_names(self):
        groups=peer_groups(["半导体","游戏","未知"],{"半导体","游戏Ⅱ","未知产业","半导体设备"})
        self.assertEqual(groups,{"半导体":["半导体"],"游戏":["游戏Ⅱ"],"未知":[]})

    def test_dated_raw_sources_reproduce_factors_offline(self):
        client=SnapshotClient(ROOT/"data/decision-inputs"/self.snapshot.name/"2026-12-13/raw")
        dates=[r["date"][:10] for r in json.loads((self.snapshot/"benchmark.json").read_bytes())]
        names=[s["name"] for s in self.rotation["sectors"] if s["watchlist_eligible"]]
        with patch.object(client.session,"get",side_effect=AssertionError("No live inputs")),contextlib.redirect_stdout(io.StringIO()):
            actual=collect_factors(client,dates,self.f["period"],names)
        self.assertEqual(actual,self.f)

"""Find public fund leads from the actual rotation result; names alone never confer eligibility."""

import re
from .validation import ValidationError


# Products frequently use a broader index name than the THS industry.
# These are retrieval terms only. Assess the published mandate separately.
RELATED = {
    "银行": ("商业银行",), "保险": ("非银", "非银行金融", "证券保险"),
    "白酒": ("酒",),
    "半导体": ("芯片", "集成电路"), "多元金融": ("非银",), "证券": ("券商", "非银"),
    "黑色家电": ("家电", "家用电器", "视听器材"), "白色家电": ("家电", "家用电器"),
    "小家电": ("家电", "家用电器"), "厨卫电器": ("家电", "家用电器"),
    "光伏设备": ("光伏", "太阳能"), "风电设备": ("风电", "风能"),
    "电网设备": ("电网", "电力设备"), "电池": ("锂电", "储能"),
    "电机": ("机器人",), "其他电源设备": ("储能", "电力设备"),
    "房地产": ("地产", "不动产"), "军工电子": ("军工", "国防"),
    "军工装备": ("军工", "国防", "航空航天"), "轨交设备": ("轨道交通", "高铁"),
    "机场航运": ("航空", "机场", "交通运输"), "港口航运": ("港口", "航运"),
    "公路铁路运输": ("高速公路", "交通运输"), "能源金属": ("有色", "稀有金属", "锂矿"),
    "工业金属": ("有色", "铜铝"), "小金属": ("稀土", "稀有金属", "有色"),
    "贵金属": ("黄金股", "黄金产业"), "金属新材料": ("新材料", "稀土"),
    "煤炭开采加工": ("煤炭",), "油气开采及服务": ("油气", "石油"),
    "石油加工贸易": ("石油", "石化"), "化学制药": ("创新药", "医药"),
    "医药商业": ("医药",), "医疗服务": ("医疗",), "生物制品": ("生物医药", "疫苗"),
    "化学原料": ("化工",), "化学制品": ("化工",), "化学纤维": ("化工", "化纤"),
    "电子化学品": ("电子材料", "半导体材料"), "塑料制品": ("化工",),
    "光学光电子": ("光学", "电子"), "其他电子": ("电子",), "元件": ("电子", "PCB"),
    "IT服务": ("计算机", "云计算", "信息技术"), "计算机设备": ("计算机", "信创"),
    "软件开发": ("软件", "信创"), "通信设备": ("通信", "5G"), "通信服务": ("通信", "运营商"),
    "文化传媒": ("传媒",), "影视院线": ("影视", "传媒"), "互联网电商": ("电商", "互联网"),
    "旅游及酒店": ("旅游", "酒店"), "其他社会服务": ("社会服务",), "美容护理": ("美妆", "美容"),
    "建筑材料": ("建材",), "建筑装饰": ("建筑", "基建"), "非金属材料": ("新材料",),
    "自动化设备": ("机器人", "智能制造"), "专用设备": ("机械", "高端装备"),
    "通用设备": ("工业母机", "机械"), "环保设备": ("环保",), "环境治理": ("环保", "低碳"),
    "汽车整车": ("汽车", "新能源车"), "汽车服务及其他": ("汽车",),
    "汽车零部件": ("汽车配件", "智能车"), "养殖业": ("养殖", "畜牧"),
    "农化制品": ("农业", "化肥"), "农产品加工": ("农业", "农产品"),
    "种植业与林业": ("农业", "种业", "粮食"), "饮料制造": ("饮料", "食品饮料"),
    "食品加工制造": ("食品",), "服装家纺": ("纺织", "服装"), "纺织制造": ("纺织",),
}


def search_catalogue(rotation, catalogue, *, watch_only=True):
    watch = [row for row in rotation["sectors"] if not watch_only or row["watchlist_eligible"]]
    terms = {r["name"]: (r["name"], *RELATED.get(r["name"], ())) for r in watch}
    leads = {}
    for fund in catalogue:
        code, name = fund["fund_id"], fund["name"]
        if not re.fullmatch(r"[0-9]{6}", code):
            raise ValidationError("Invalid catalogue code")
        if re.search("债|货币|REIT|同业存单", name+(fund.get("source_type") or ""), re.I):
            continue
        hits = [sector for sector, words in terms.items() if any(w in name for w in words)]
        if "银行" in hits and re.search("非银行|银行业(?!指数|ETF)|银行间", name):
            hits.remove("银行")
        if hits:
            leads[code] = {**fund, "sectors":hits}
    return leads


def vehicle(fields):
    title = fields["基金全称"]
    if "联接" in title:
        return "ETF联接"
    if "交易型开放式" in title and "ETF" in fields["基金简称"].upper():
        return "ETF"
    if "增强" in title:
        return "指数增强"
    if "LOF" in title.upper() or "LOF" in fields["基金简称"].upper():
        return "LOF"
    if "指数" in title:
        return "指数基金"
    return "主动基金"


# A known index identity permits retrieval of its price history. Unknown mandates
# remain in discovery regardless of whether this data adapter supports them.
INDEX_IDS = {
    "中证旅游主题指数":"930633", "中证影视主题指数":"930781", "中证畜牧养殖指数":"930707",
    "中证传媒指数":"399971", "中证全指运输指数":"H30171", "中证食品饮料指数":"930653",
    "细分食品":"000815",
    "中证银行指数":"399986", "中证酒指数":"399987", "中证全指家用电器指数":"930697",
    "中证全指半导体产品与设备指数":"H30184", "中证全指证券公司指数":"399975",
    "中证光伏产业指数":"931151", "沪深300非银行金融指数":"H30035",
    "中证800证券保险指数":"399966", "中证方正富邦保险主题指数":"399809",
    "中证证券保险指数":"H30588", "中证白酒指数":"399997",
}
DIRECT = {"中证银行指数":"银行", "中证白酒指数":"白酒",
          "中证全指证券公司指数":"证券", "中证全指半导体产品与设备指数":"半导体"}


def relevance(sector, mandate):
    if not mandate or mandate in ("该基金无跟踪标的", "无", "---", "nan"):
        return "待核持仓"
    if re.search("港股|香港|恒生|AH|海外|全球|美股", mandate, re.I):
        return "跨市场"
    if DIRECT.get(mandate) == sector:
        return "行业对应"
    if sector == "保险" and mandate == "中证方正富邦保险主题指数":
        return "保险主题"
    words = (sector, *RELATED.get(sector, ()))
    if any(word in mandate for word in words):
        return "宽口径代理"
    return "标的待核"


def discovery_groups(rotation, leads):
    """Same legal fund title across classes counts once, even if several terms matched."""
    groups = []
    for signal in rotation["sectors"]:
        if not signal["watchlist_eligible"]:
            continue
        name = signal["name"]
        products = {}
        missing = []
        for code, lead in leads.items():
            if name not in lead["sectors"]:
                continue
            if "error" in lead:
                missing.append(code)
                continue
            fields = lead["profile"]
            title = fields["基金全称"]
            mandate = lead.get("mandate")
            key = (title, mandate)
            product = products.setdefault(key, {
                "title":title, "vehicle":vehicle(fields), "mandate":mandate,
                "relation":relevance(name,mandate), "classes":[],
            })
            product["classes"].append({"code":code, "name":fields["基金简称"], "url":lead["source"]})
        for product in products.values():
            product["classes"].sort(key=lambda r:(not r["name"].endswith("A"),r["code"]))
        groups.append({"signal":signal, "products":list(products.values()), "missing":missing})
    return groups


def research_discovery(presentation, inputs, etfs):
    rotation = presentation["rotation"]
    catalogue = presentation["catalogue"]
    leads = search_catalogue(rotation, catalogue)
    watch = [r for r in rotation["sectors"] if r["watchlist_eligible"]]
    groups = inputs.get("discovery") if inputs else None
    verified = groups is not None
    if not verified:
        groups = [{"signal":signal, "products":[],
                   "missing":[c for c,r in leads.items() if signal["name"] in r["sectors"]]}
                  for signal in watch]
    if [g["signal"] for g in groups] != watch:
        raise ValidationError("Discovery watchlist differs from frozen rotation")

    products = set()
    classes = set()
    mandates = set()
    screened = {r["code"]:r for r in etfs}
    summaries = []
    for group in groups:
        name = group["signal"]["name"]
        expected = {c for c,r in leads.items() if name in r["sectors"]}
        found = set(group["missing"])
        by_index = {}
        exposures = []
        for product in group["products"]:
            title, index = product["title"], product["mandate"]
            products.add(title)
            if index and product["relation"] != "待核持仓":
                mandates.add(index)
            codes = [share["code"] for share in product["classes"]]
            if found.intersection(codes) or len(codes) != len(set(codes)):
                raise ValidationError("Duplicate sector share class")
            found.update(codes)
            classes.update(codes)
            by_index.setdefault(index or "未核实",[]).append(codes)
            exposure = product.get("exposure")
            if exposure:
                exposures.append({k:exposure[k] for k in ("code","period","weight","url")})
        if found != expected:
            raise ValidationError("Discovery candidates differ from catalogue matches")
        summaries.append({"name":name, "rank":group["signal"]["rank"], "leads":len(found),
                          "products":len(group["products"]), "index_share_groups":by_index,
                          "unverified":group["missing"], "insurer_positions":exposures,
                          "screened":[c for c in screened if c in found],
                          "passed":[c for c in screened if c in found and not screened[c]["reasons"]]})
    presentation["discovery"] = groups
    return {"verified_run":verified, "examined_sectors":len(rotation["sectors"]),
            "catalogue_size":len(catalogue), "lead_count":len(leads), "verified_codes":len(classes),
            "products":len(products), "mandates":len(mandates), "watchlist":summaries,
            "method":"Screen THS industries first. Search names and related terms, verify disclosed mandates, group share classes by fund title. Counts overlap across industries. Only independently screened exchange ETFs may enter the sector scenario. Insurance weights count five identified issuers among the top ten as a fraction of NAV, not total industry exposure."}

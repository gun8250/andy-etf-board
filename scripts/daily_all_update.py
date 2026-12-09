import datetime
import io
import json
import math
import os
import re
import statistics
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile

REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX_PATH = os.path.join(REPO_DIR, "index.html")
CUMDAYS_PATH = os.path.join(REPO_DIR, "cumdays.json")
DATA_DIR = os.path.join(REPO_DIR, "data")
IND_HIST_PATH = os.path.join(DATA_DIR, "leverage_ind_hist.json")

SYNC_ETFS = [
    "sh510300", "sh510310", "sh510050", "sh563360", "sz159352",
    "sh588000", "sh588080", "sh588190", "sz159915", "sz159949",
    "sh510500", "sh512100", "sz159845", "sh563000", "sh510210",
    "sh512890", "sh510880", "sh512880", "sh560010", "sz159919"
]

# Complete 127 Shenwan Level-2 (Eastmoney BOARD_TYPE_CODE=005) -> 31 Shenwan Level-1 mapping
SW2_TO_SW1 = {
    # 电子
    "半导体": "电子", "消费电子": "电子", "光学光电子": "电子",
    "电子化学品Ⅱ": "电子", "元件": "电子", "其他电子Ⅱ": "电子",
    # 非银金融
    "证券Ⅱ": "非银金融", "保险Ⅱ": "非银金融", "多元金融": "非银金融",
    # 电力设备
    "电机Ⅱ": "电力设备", "光伏设备": "电力设备", "风电设备": "电力设备",
    "电池": "电力设备", "其他电源设备Ⅱ": "电力设备", "电网设备": "电力设备",
    # 计算机
    "IT服务Ⅱ": "计算机", "计算机设备": "计算机", "软件开发": "计算机",
    # 医药生物
    "中药Ⅱ": "医药生物", "医疗器械": "医药生物", "医药商业": "医药生物",
    "生物制品": "医药生物", "化学制药": "医药生物", "医疗服务": "医药生物",
    # 机械设备
    "专用设备": "机械设备", "轨交设备Ⅱ": "机械设备", "自动化设备": "机械设备",
    "工程机械": "机械设备", "通用设备": "机械设备",
    # 有色金属
    "能源金属": "有色金属", "小金属": "有色金属", "工业金属": "有色金属",
    "金属新材料": "有色金属", "贵金属": "有色金属",
    # 基础化工
    "橡胶": "基础化工", "化学原料": "基础化工", "非金属材料Ⅱ": "基础化工",
    "塑料": "基础化工", "化学制品": "基础化工", "化学纤维": "基础化工", "农化制品": "基础化工",
    # 通信
    "通信设备": "通信", "通信服务": "通信",
    # 汽车
    "汽车服务": "汽车", "乘用车": "汽车", "摩托车及其他": "汽车",
    "商用车": "汽车", "汽车零部件": "汽车",
    # 国防军工
    "军工电子Ⅱ": "国防军工", "地面兵装Ⅱ": "国防军工", "航海装备Ⅱ": "国防军工",
    "航空装备Ⅱ": "国防军工", "航天装备Ⅱ": "国防军工",
    # 银行
    "银行Ⅱ": "银行",
    # 公用事业
    "燃气Ⅱ": "公用事业", "电力": "公用事业",
    # 传媒
    "出版": "传媒", "广告营销": "传媒", "影视院线": "传媒",
    "数字媒体": "传媒", "游戏Ⅱ": "传媒", "电视广播Ⅱ": "传媒",
    # 食品饮料
    "休闲食品": "食品饮料", "白酒Ⅱ": "食品饮料", "调味发酵品Ⅱ": "食品饮料",
    "非白酒": "食品饮料", "食品加工": "食品饮料", "饮料乳品": "食品饮料",
    # 交通运输
    "物流": "交通运输", "航空机场": "交通运输", "航运港口": "交通运输", "铁路公路": "交通运输",
    # 建筑装饰
    "专业工程": "建筑装饰", "基础建设": "建筑装饰", "工程咨询服务Ⅱ": "建筑装饰",
    "房屋建设Ⅱ": "建筑装饰", "装修装饰Ⅱ": "建筑装饰",
    # 家用电器
    "厨卫电器": "家用电器", "家电零部件Ⅱ": "家用电器", "小家电": "家用电器",
    "照明设备Ⅱ": "家用电器", "白色家电": "家用电器", "黑色家电": "家用电器",
    # 房地产
    "房地产开发": "房地产", "房地产服务": "房地产",
    # 农林牧渔
    "养殖业": "农林牧渔", "农业综合Ⅱ": "农林牧渔", "农产品加工": "农林牧渔",
    "动物保健Ⅱ": "农林牧渔", "林业Ⅱ": "农林牧渔", "渔业": "农林牧渔",
    "种植业": "农林牧渔", "饲料": "农林牧渔",
    # 商贸零售
    "一般零售": "商贸零售", "互联网电商": "商贸零售", "专业连锁Ⅱ": "商贸零售",
    "旅游零售Ⅱ": "商贸零售", "贸易Ⅱ": "商贸零售",
    # 环保
    "环保设备Ⅱ": "环保", "环境治理": "环保",
    # 石油石化
    "油服工程": "石油石化", "油气开采Ⅱ": "石油石化", "炼化及贸易": "石油石化",
    # 建筑材料
    "水泥": "建筑材料", "玻璃玻纤": "建筑材料", "装修建材": "建筑材料",
    # 钢铁
    "冶钢原料": "钢铁", "普钢": "钢铁", "特钢Ⅱ": "钢铁",
    # 轻工制造
    "包装印刷": "轻工制造", "家居用品": "轻工制造", "文娱用品": "轻工制造", "造纸": "轻工制造",
    # 煤炭
    "焦炭Ⅱ": "煤炭", "煤炭开采": "煤炭",
    # 社会服务
    "专业服务": "社会服务", "体育Ⅱ": "社会服务", "教育": "社会服务",
    "旅游及景区": "社会服务", "酒店餐饮": "社会服务",
    # 纺织服饰
    "服装家纺": "纺织服饰", "纺织制造": "纺织服饰", "饰品": "纺织服饰",
    # 美容护理
    "个护用品": "美容护理", "化妆品": "美容护理", "医疗美容": "美容护理",
    # 综合
    "综合Ⅱ": "综合",
}


def http_get_bytes(url, referer=None, timeout=15, retries=3):
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    if referer:
        headers["Referer"] = referer
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:
            if attempt == retries - 1:
                raise e
            time.sleep(0.8)
    return b""


def http_get_text(url, encoding="utf-8", referer=None, timeout=15):
    return http_get_bytes(url, referer=referer, timeout=timeout).decode(encoding, errors="ignore")


def http_get_json(url, referer=None, timeout=15):
    return json.loads(http_get_text(url, encoding="utf-8", referer=referer, timeout=timeout))


def make_slots():
    slots = []
    h, m = 9, 30
    for _ in range(121):
        slots.append(f"{h:02d}:{m:02d}")
        m += 1
        if m == 60:
            m = 0
            h += 1
    h, m = 13, 1
    for _ in range(120):
        slots.append(f"{h:02d}:{m:02d}")
        m += 1
        if m == 60:
            m = 0
            h += 1
    return slots


SLOTS = make_slots()


def fetch_sina_kline(sym, scale=240, datalen=120):
    url = f"https://quotes.sina.cn/cn/api/jsonp_v2.php/var%20_{sym}=/CN_MarketDataService.getKLineData?symbol={sym}&scale={scale}&datalen={datalen}"
    txt = http_get_text(url, encoding="gbk", timeout=12)
    s_idx = txt.find("[")
    e_idx = txt.rfind("]")
    if s_idx == -1 or e_idx == -1:
        return []
    return json.loads(txt[s_idx:e_idx + 1])


def is_day_closed(date_str):
    now = datetime.datetime.now()
    today = now.strftime("%Y-%m-%d")
    if date_str < today:
        return True
    if date_str > today:
        return False
    return (now.hour * 60 + now.minute) >= 902  # 15:02+


# ==============================================================================
# 1. Update Tab 1: cumdays.json & window.__CUMDAYS & cumData.avg20
# ==============================================================================
def update_cumdays(html):
    print("\n[Tab 1] Updating 20-ETF minute cumulative turnover...")
    day_minute_turnover = {}
    ok = 0
    for sym in SYNC_ETFS:
        try:
            bars = fetch_sina_kline(sym, scale=1, datalen=1023)
            if bars:
                ok += 1
                for item in bars:
                    dt = item.get("day", "")
                    if not dt:
                        continue
                    d, t = dt[:10], dt[11:16]
                    amt = float(item.get("amount", 0)) / 1e8
                    day_minute_turnover.setdefault(d, {})
                    day_minute_turnover[d][t] = day_minute_turnover[d].get(t, 0.0) + amt
            time.sleep(0.05)
        except Exception as e:
            print(f"  [Warn] ETF {sym}: {e}")

    if ok < 15:
        print(f"  [Skip] Only {ok}/20 ETFs succeeded.")
        return html

    with open(CUMDAYS_PATH, "r", encoding="utf-8") as f:
        cumdays = json.load(f)

    new_days = 0
    for d, m_map in sorted(day_minute_turnover.items()):
        if not is_day_closed(d):
            continue
        if len(m_map) >= 180 and d not in cumdays:
            acc = 0.0
            curve = []
            for s in SLOTS:
                acc += m_map.get(s, 0.0)
                curve.append(round(acc))
            cumdays[d] = curve
            new_days += 1
            print(f"  Added cumdays {d}: final={curve[-1]}亿")

    for k, v in cumdays.items():
        if len(v) == 240:
            cumdays[k].append(v[-1])

    sorted_keys = sorted(cumdays.keys())
    last20 = sorted_keys[-20:]
    avg_from, avg_to = last20[0], last20[-1]
    avg20 = [round(sum(cumdays[k][i] for k in last20) / 20.0, 2) for i in range(241)]

    with open(CUMDAYS_PATH, "w", encoding="utf-8") as f:
        json.dump(cumdays, f, ensure_ascii=False)

    m = re.search(r"window\.__CUMDAYS\s*=\s*\{", html)
    if m:
        start_pos = m.start()
        end_pos = html.find("};\n", start_pos)
        if end_pos == -1:
            end_pos = html.find("};", start_pos)
        end_pos += 2
        cumdays_str = json.dumps(cumdays, ensure_ascii=False, separators=(",", ":"))
        html = html[:start_pos] + f"window.__CUMDAYS = {cumdays_str};" + html[end_pos:]

    avg20_str = json.dumps(avg20, separators=(",", ":"))
    m_avg = re.search(r'"avgDays":\d+,"avgFrom":"[^"]+","avgTo":"[^"]+","avg20":\[[^\]]+\]', html)
    if m_avg:
        new_sub = f'"avgDays":20,"avgFrom":"{avg_from}","avgTo":"{avg_to}","avg20":{avg20_str}'
        html = html[:m_avg.start()] + new_sub + html[m_avg.end():]
    else:
        m_alt = re.search(r'"avg20":\[[^\]]+\],"avgDays":\d+,"avgFrom":"[^"]+","avgTo":"[^"]+"', html)
        if m_alt:
            new_sub = f'"avg20":{avg20_str},"avgDays":20,"avgFrom":"{avg_from}","avgTo":"{avg_to}"'
            html = html[:m_alt.start()] + new_sub + html[m_alt.end():]

    print(f"  [Tab 1 Done] total days={len(cumdays)}, new={new_days}, latest={sorted_keys[-1]}")
    return html


# ==============================================================================
# Helper: Parse csdata.cn daily margin Excel
# ==============================================================================
def parse_xlsx_bytes(b):
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        shared = []
        if "xl/sharedStrings.xml" in z.namelist():
            root = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in root:
                shared.append("".join(t.text or "" for t in si.iter() if t.tag.endswith("}t")))
        sheet = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
        rows = []
        for row_el in sheet.iter():
            if row_el.tag.endswith("}row"):
                r = {}
                for c in row_el:
                    if c.tag.endswith("}c"):
                        ref = c.attrib.get("r", "")
                        t = c.attrib.get("t", "")
                        col = "".join(ch for ch in ref if ch.isalpha())
                        v_el = next((x for x in c if x.tag.endswith("}v")), None)
                        if v_el is not None and v_el.text is not None:
                            val = shared[int(v_el.text)] if t == "s" else v_el.text
                            r[col] = val
                if r:
                    rows.append(r)
        return rows


def fetch_csdata_daily_map():
    base_url = "https://www.csdata.cn/cmsmc/cgfb/rzrqsj/rzrqscmrsjtj/index.html"
    out = {}
    try:
        page_html = http_get_text(base_url, referer="https://www.csdata.cn/")
        links = re.findall(r'<a[^>]+href=["\']([^"\']*\.xlsx)["\'][^>]*>(.*?)</a>', page_html, re.S)
        for href, title in links:
            clean_title = re.sub(r"\s+", "", re.sub(r"<[^>]+>", "", title))
            dm = re.search(r"(20\d{2})(\d{2})(\d{2})", clean_title)
            if not dm:
                continue
            d_str = f"{dm.group(1)}-{dm.group(2)}-{dm.group(3)}"
            xlsx_url = urllib.parse.urljoin(base_url, href)
            b = http_get_bytes(xlsx_url, referer=base_url)
            rows = parse_xlsx_bytes(b)
            kv = {}
            for r in rows:
                if "B" in r and "C" in r:
                    kv[str(r["B"]).strip()] = float(r["C"])
            indiv = kv.get("个人投资者数量（万名）", 0.0) * 10000.0
            inst = kv.get("机构投资者数量（家）", 0.0)
            tot_inv = indiv + inst
            if tot_inv <= 0:
                continue
            tr_inv = kv.get("参与交易的投资者数量（名）", 0.0)
            debt_inv = kv.get("有融资融券负债的投资者数量（名）", 0.0)
            rz_buy = kv.get("融资买入额（亿）", 0.0)
            rzrq_amt = kv.get("融资融券交易额（亿）", 0.0)
            rzrq_pct_a = kv.get("两融交易额占A股交易额比重", 0.0)
            a_turnover = (rzrq_amt / rzrq_pct_a) if rzrq_pct_a > 0 else 0.0
            cash_col = kv.get("担保资金（亿元）", 0.0)
            maint = kv.get("平均维持担保比例", 0.0)
            out[d_str] = {
                "act0": round(tr_inv / tot_inv, 6),
                "act1": round(debt_inv / tot_inv, 6),
                "lev1": round(rz_buy / a_turnover, 6) if a_turnover > 0 else None,
                "gua0": round(cash_col, 2),
                "gua1": round(maint * 100.0, 2),
                "rzrq_bal": round(kv.get("融资融券余额（亿）", 0.0), 1),
            }
            time.sleep(0.05)
    except Exception as e:
        print(f"  [Warn] csdata fetch error: {e}")
    return out


def append_series_point(series, d, v):
    if v is None:
        return
    if not series["d"] or d > series["d"][-1]:
        series["d"].append(d)
        series["v"].append(v)
    elif d == series["d"][-1]:
        series["v"][-1] = v


# ==============================================================================
# 2. Update Tab 2: window.DASH_DATA (Leverage Dashboard)
# ==============================================================================
def update_leverage_data(html):
    print("\n[Tab 2] Updating Leverage (RZRQ) Dashboard data...")
    m = re.search(r"window\.DASH_DATA\s*=\s*(\{.*?\});", html, re.S)
    if not m:
        print("  [Warn] window.DASH_DATA not found")
        return html
    D = json.loads(m.group(1))
    D["source"] = "沪深交易所 / 中证数据 / 东方财富两融统计"

    # 2.1 Index (sh000001)
    try:
        sh_bars = fetch_sina_kline("sh000001", scale=240, datalen=120)
        for bar in sh_bars:
            d_str = bar["day"][:10]
            if is_day_closed(d_str):
                append_series_point(D["index"], d_str, round(float(bar["close"]), 2))
        print(f"  Index latest: {D['index']['d'][-1]} = {D['index']['v'][-1]}")
    except Exception as e:
        print(f"  [Warn] sh000001 update failed: {e}")

    # 2.2 Eastmoney RPTA_RZRQ_LSHJ (net, bal, lev0)
    em_rows = []
    try:
        u = "https://datacenter-web.eastmoney.com/api/data/v1/get?reportName=RPTA_RZRQ_LSHJ&columns=ALL&source=WEB&pageNumber=1&pageSize=60&sortColumns=DIM_DATE&sortTypes=-1"
        res = http_get_json(u)
        em_rows = sorted(res["result"]["data"], key=lambda r: r["DIM_DATE"][:10])
        for r in em_rows:
            d_str = r["DIM_DATE"][:10]
            rzjme = round(float(r["RZJME"]) / 1e8, 2) if r.get("RZJME") is not None else None
            rzye = round(float(r["RZYE"]) / 1e8, 2) if r.get("RZYE") is not None else None
            rzyezb = round(float(r["RZYEZB"]) / 100.0, 6) if r.get("RZYEZB") is not None else None
            append_series_point(D["net"], d_str, rzjme)
            append_series_point(D["bal"], d_str, rzye)
            append_series_point(D["leverage"][0], d_str, rzyezb)
        print(f"  EM RZRQ latest: {D['net']['d'][-1]} (net={D['net']['v'][-1]}亿, bal={D['bal']['v'][-1]}亿)")
    except Exception as e:
        print(f"  [Warn] EM RPTA_RZRQ_LSHJ failed: {e}")

    # 2.3 CSData daily excel (act0, act1, lev1, gua0, gua1)
    cs_map = fetch_csdata_daily_map()
    if cs_map:
        # Also fill lev1 for any gap date in em_rows using csindex 000985 if needed
        em_by_d = {r["DIM_DATE"][:10]: r for r in em_rows}
        csi_tot = {}
        try:
            start_d = D["leverage"][1]["d"][-1].replace("-", "")
            end_d = datetime.datetime.now().strftime("%Y%m%d")
            u_csi = f"https://www.csindex.com.cn/csindex-home/perf/index-perf?indexCode=000985&startDate={start_d}&endDate={end_d}"
            for it in http_get_json(u_csi).get("data", []):
                td = it["tradeDate"]
                csi_tot[f"{td[:4]}-{td[4:6]}-{td[6:8]}"] = float(it.get("tradingValue") or 0.0)
        except Exception:
            pass

        all_dates = sorted(set(list(cs_map.keys()) + list(em_by_d.keys())))
        for d_str in all_dates:
            if d_str in cs_map:
                c = cs_map[d_str]
                append_series_point(D["activity"][0], d_str, c["act0"])
                append_series_point(D["activity"][1], d_str, c["act1"])
                append_series_point(D["leverage"][1], d_str, c["lev1"])
                append_series_point(D["guarantee"][0], d_str, c["gua0"])
                append_series_point(D["guarantee"][1], d_str, c["gua1"])
            elif d_str > D["leverage"][1]["d"][-1] and d_str in em_by_d and csi_tot.get(d_str, 0) > 0:
                rzmre_yi = float(em_by_d[d_str].get("RZMRE") or 0) / 1e8
                if rzmre_yi > 0:
                    append_series_point(D["leverage"][1], d_str, round(rzmre_yi / (csi_tot[d_str] * 1.05), 6))
        print(f"  CSData latest: act={D['activity'][0]['d'][-1]} ({D['activity'][0]['v'][-1]*100:.2f}%), gua1={D['guarantee'][1]['v'][-1]}%")

    # 2.4 Industry RZRQ (RPTA_WEB_BKJYMXN 005 -> Shenwan 31)
    try:
        flt = urllib.parse.quote('(BOARD_TYPE_CODE="005")')
        u_bk = f"https://datacenter-web.eastmoney.com/api/data/v1/get?reportName=RPTA_WEB_BKJYMXN&columns=TRADE_DATE,BOARD_NAME,FIN_NETBUY_AMT&source=WEB&pageNumber=1&pageSize=200&filter={flt}"
        bk_rows = http_get_json(u_bk).get("result", {}).get("data", [])
        if bk_rows:
            cur_date = bk_rows[0]["TRADE_DATE"][:10]
            sw1_cur = {sw1: 0.0 for sw1 in set(SW2_TO_SW1.values())}
            for r in bk_rows:
                sw1 = SW2_TO_SW1.get(r["BOARD_NAME"])
                if sw1:
                    sw1_cur[sw1] += float(r.get("FIN_NETBUY_AMT") or 0) / 1e8
            sw1_cur = {k: round(v, 2) for k, v in sw1_cur.items()}

            os.makedirs(DATA_DIR, exist_ok=True)
            hist = {}
            if os.path.exists(IND_HIST_PATH):
                with open(IND_HIST_PATH, "r", encoding="utf-8") as f:
                    hist = json.load(f)
            hist[cur_date] = sw1_cur
            # keep last 30 days in hist
            hist_keys = sorted(hist.keys())[-30:]
            hist = {k: hist[k] for k in hist_keys}
            with open(IND_HIST_PATH, "w", encoding="utf-8") as f:
                json.dump(hist, f, ensure_ascii=False, indent=2)

            prev_date = hist_keys[-2] if len(hist_keys) >= 2 else None
            sw1_prev = hist[prev_date] if prev_date else None

            if sw1_prev is None:
                # Bootstrap prev from 3日 average minus today
                flt3 = urllib.parse.quote('(BOARD_TYPE_CODE="005")(INTERVAL_TYPE="3日")')
                u_3d = f"https://datacenter-web.eastmoney.com/api/data/v1/get?reportName=RPTA_WEB_BKQJYMXN&columns=BOARD_NAME,FIN_NETBUY_AMT&source=WEB&pageNumber=1&pageSize=200&filter={flt3}"
                r3 = http_get_json(u_3d).get("result", {}).get("data", [])
                sw1_3d = {sw1: 0.0 for sw1 in sw1_cur}
                for r in r3:
                    sw1 = SW2_TO_SW1.get(r["BOARD_NAME"])
                    if sw1:
                        sw1_3d[sw1] += float(r.get("FIN_NETBUY_AMT") or 0) / 1e8
                sw1_prev = {k: round((sw1_3d[k] - sw1_cur[k]) / 2.0, 2) for k in sw1_cur}
                prev_short = "前2日均"
            else:
                pm = prev_date.split("-")
                prev_short = f"{int(pm[1])}/{int(pm[2])}"

            cm = cur_date.split("-")
            cur_short = f"{int(cm[1])}/{int(cm[2])}"
            D["industry"] = {
                "curLabel": f"融资净买入(亿元)：{cur_short}",
                "prevLabel": f"融资净买入(亿元)：{prev_short}",
                "items": [{"name": k, "cur": sw1_cur[k], "prev": sw1_prev.get(k, 0.0)} for k in sw1_cur]
            }
            print(f"  Industry RZRQ updated: cur={cur_short}, prev={prev_short}, {len(sw1_cur)} industries")
    except Exception as e:
        print(f"  [Warn] Industry RZRQ failed: {e}")

    new_json = json.dumps(D, ensure_ascii=False, separators=(",", ":"))
    html = html[:m.start()] + f"window.DASH_DATA = {new_json};" + html[m.end():]
    return html


# ==============================================================================
# 3. Update Tab 3: window.XQ (Xueqiu Derivatives Monitor)
# ==============================================================================
def bs_price(S, K, T, r, sigma, is_call):
    if sigma <= 0 or T <= 0:
        return max(0.0, S - K) if is_call else max(0.0, K - S)
    d1 = (math.log(S / K) + (r + 0.5 * sigma * sigma) * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)
    N = lambda x: 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))
    if is_call:
        return S * N(d1) - K * math.exp(-r * T) * N(d2)
    return K * math.exp(-r * T) * N(-d2) - S * N(-d1)


def solve_iv(px, S, K, T, r, is_call):
    if px <= 0 or T <= 0 or S <= 0 or K <= 0:
        return None
    intrinsic = max(0.0, S - K) if is_call else max(0.0, K - S)
    if px <= intrinsic + 0.1:
        return None
    lo, hi = 0.02, 2.0
    for _ in range(36):
        mid = 0.5 * (lo + hi)
        if bs_price(S, K, T, r, mid, is_call) > px:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi) * 100.0


def third_friday(yy, mm):
    d1 = datetime.date(2000 + yy, mm, 1)
    first_fri = d1 + datetime.timedelta(days=(4 - d1.weekday()) % 7)
    return first_fri + datetime.timedelta(days=14)


def update_xueqiu_data(html):
    print("\n[Tab 3] Updating Xueqiu Derivatives Monitor data...")
    m = re.search(r"window\.XQ\s*=\s*(\{.*?\});", html, re.S)
    if not m:
        print("  [Warn] window.XQ not found")
        return html
    D = json.loads(m.group(1))

    # 3.1 Close (CSI 500 & CSI 1000) from Sina
    c500_bars = fetch_sina_kline("sh000905", scale=240, datalen=120)
    c1000_bars = fetch_sina_kline("sh000852", scale=240, datalen=120)
    c500_map = {b["day"][:10]: round(float(b["close"]), 2) for b in c500_bars if is_day_closed(b["day"][:10])}
    c1000_map = {b["day"][:10]: round(float(b["close"]), 2) for b in c1000_bars if is_day_closed(b["day"][:10])}

    common_days = sorted(set(c500_map.keys()) & set(c1000_map.keys()))
    last_close_d = D["close"]["d"][-1]
    new_days = [d for d in common_days if d > last_close_d]
    for d in new_days:
        D["close"]["d"].append(d)
        D["close"]["c500"].append(c500_map[d])
        D["close"]["c1000"].append(c1000_map[d])

    # 3.2 Speed (7-trading-day return)
    c5 = D["close"]["c500"]
    c10 = D["close"]["c1000"]
    d_all = D["close"]["d"]
    last_sp_d = D["speed"]["d"][-1]
    for i in range(7, len(d_all)):
        d = d_all[i]
        if d > last_sp_d:
            r1 = round((c10[i] / c10[i - 7] - 1.0) * 100.0, 2)
            r5 = round((c5[i] / c5[i - 7] - 1.0) * 100.0, 2)
            D["speed"]["d"].append(d)
            D["speed"]["r1000"].append(r1)
            D["speed"]["r500"].append(r5)

    # 3.3 Margin (Eastmoney RZRQYE / 1e8)
    try:
        u = "https://datacenter-web.eastmoney.com/api/data/v1/get?reportName=RPTA_RZRQ_LSHJ&columns=DIM_DATE,RZRQYE&source=WEB&pageNumber=1&pageSize=60&sortColumns=DIM_DATE&sortTypes=-1"
        em_rows = sorted(http_get_json(u)["result"]["data"], key=lambda r: r["DIM_DATE"][:10])
        for r in em_rows:
            d = r["DIM_DATE"][:10]
            val = round(float(r["RZRQYE"]) / 1e8, 1) if r.get("RZRQYE") is not None else None
            append_series_point(D["margin"], d, val)
    except Exception as e:
        print(f"  [Warn] XQ margin failed: {e}")

    # 3.4 Crowd (CSI2000 / CSIAll turnover %)
    try:
        start_d = (datetime.datetime.strptime(D["crowd"]["d"][-1], "%Y-%m-%d") + datetime.timedelta(days=1)).strftime("%Y%m%d")
        end_d = datetime.datetime.now().strftime("%Y%m%d")
        u2000 = f"https://www.csindex.com.cn/csindex-home/perf/index-perf?indexCode=932000&startDate={start_d}&endDate={end_d}"
        uall = f"https://www.csindex.com.cn/csindex-home/perf/index-perf?indexCode=000985&startDate={start_d}&endDate={end_d}"
        m2000 = {x["tradeDate"]: float(x.get("tradingValue") or 0) for x in http_get_json(u2000).get("data", [])}
        mall = {x["tradeDate"]: float(x.get("tradingValue") or 0) for x in http_get_json(uall).get("data", [])}
        for td in sorted(set(m2000.keys()) & set(mall.keys())):
            d = f"{td[:4]}-{td[4:6]}-{td[6:8]}"
            if d in c500_map and mall[td] > 0 and d > D["crowd"]["d"][-1]:
                pct = round(m2000[td] / mall[td] * 100.0, 2)
                D["crowd"]["d"].append(d)
                D["crowd"]["v"].append(pct)
                ma20 = round(sum(D["crowd"]["v"][-20:]) / min(20, len(D["crowd"]["v"])), 2)
                D["crowd"]["ma20"].append(ma20)
    except Exception as e:
        print(f"  [Warn] XQ crowd failed: {e}")

    # 3.5 CFFEX Basis, Hold, IV, Seat for every missing closed trading day
    target_days = [d for d in d_all if d > D["basis"]["d"][-1] or d > D["seat"]["d"][-1] or d > D["hold"]["d"][-1] or d > D["iv"]["d"][-1]]
    target_days = sorted(set(target_days))
    for d in target_days:
        ym, dd = d[:7].replace("-", ""), d[8:10]
        dt_obj = datetime.date.fromisoformat(d)
        s500 = c500_map.get(d)
        s1000 = c1000_map.get(d)
        # CFFEX daily settlement & options
        try:
            idx_url = f"http://www.cffex.com.cn/sj/hqsj/rtj/{ym}/{dd}/index.xml"
            idx_root = ET.fromstring(http_get_bytes(idx_url, timeout=10).decode("utf-8", errors="ignore"))
            ic_contracts, im_contracts, mo_rows = [], [], []
            for node in idx_root:
                pid_el = node.find("productid")
                pid = pid_el.text if pid_el is not None else ""
                inst = node.find("instrumentid").text
                if pid == "IC":
                    ic_contracts.append(node)
                elif pid == "IM":
                    im_contracts.append(node)
                elif pid == "MO":
                    mo_rows.append(node)

            def calc_fut(nodes, spot):
                tot_oi_mv, tot_amt = 0.0, 0.0
                best_basis, best_oi = None, -1.0
                for nd in nodes:
                    inst = nd.find("instrumentid").text
                    oi = float(nd.find("openinterest").text or 0)
                    cp = float(nd.find("closeprice").text or 0)
                    sp = float(nd.find("settlementprice").text or 0)
                    amt = float(nd.find("turnover").text or 0)
                    tot_oi_mv += oi * cp * 200.0 / 1e8
                    tot_amt += amt / 1e8
                    if oi > best_oi and spot:
                        best_oi = oi
                        exp = third_friday(int(inst[2:4]), int(inst[4:6]))
                        days = max(1, (exp - dt_obj).days)
                        best_basis = round(((sp - spot) / spot) * (365.0 / days) * 100.0, 2)
                return round(tot_oi_mv, 1), round(tot_amt, 1), best_basis

            ic_mv, ic_amt, b500 = calc_fut(ic_contracts, s500)
            im_mv, im_amt, b1000 = calc_fut(im_contracts, s1000)

            if d > D["basis"]["d"][-1] and b500 is not None and b1000 is not None:
                D["basis"]["d"].append(d)
                D["basis"]["b500"].append(b500)
                D["basis"]["b1000"].append(b1000)
            if d > D["hold"]["d"][-1]:
                D["hold"]["d"].append(d)
                D["hold"]["ic"].append(ic_mv)
                D["hold"]["im"].append(im_mv)
                D["hold"]["icAmt"].append(ic_amt)
                D["hold"]["imAmt"].append(im_amt)

            # Calculate MO ATM IV (nearest active month with >=7 days to expiry)
            if d > D["iv"]["d"][-1] and s1000 and mo_rows:
                # Find nearest MO month with T >= 7 days
                months = sorted(set(nd.find("instrumentid").text.split("-")[0] for nd in mo_rows))
                chosen_m, chosen_T = None, 0.0
                for mcode in months:
                    exp = third_friday(int(mcode[2:4]), int(mcode[4:6]))
                    days = (exp - dt_obj).days
                    if days >= 7:
                        chosen_m = mcode
                        chosen_T = days / 365.0
                        break
                if chosen_m:
                    # Find closest strike to s1000
                    strikes = {}
                    for nd in mo_rows:
                        inst = nd.find("instrumentid").text
                        if inst.startswith(chosen_m + "-"):
                            parts = inst.split("-")
                            k = float(parts[2])
                            strikes.setdefault(k, {})[parts[1]] = float(nd.find("closeprice").text or 0)
                    best_k = min(strikes.keys(), key=lambda k: abs(k - s1000))
                    ivs = []
                    for opt_type in ("C", "P"):
                        if opt_type in strikes[best_k]:
                            iv_val = solve_iv(strikes[best_k][opt_type], s1000, best_k, chosen_T, 0.015, opt_type == "C")
                            if iv_val:
                                ivs.append(iv_val)
                    if ivs:
                        D["iv"]["d"].append(d)
                        D["iv"]["v"].append(round(sum(ivs) / len(ivs), 1))
        except Exception as e:
            print(f"  [Warn] CFFEX index.xml {d}: {e}")

        # CFFEX seats (中信 + 国泰君安 top 2 contracts by volume)
        if d > D["seat"]["d"][-1]:
            try:
                def parse_seat(pid):
                    u = f"http://www.cffex.com.cn/sj/ccpm/{ym}/{dd}/{pid}.xml"
                    rt = ET.fromstring(http_get_bytes(u, timeout=10).decode("utf-8", errors="ignore"))
                    by_c = {}
                    for nd in rt:
                        inst = nd.find("instrumentid").text
                        dtid = nd.find("datatypeid").text
                        sn = nd.find("shortname").text or ""
                        vol = int(nd.find("volume").text or 0)
                        by_c.setdefault(inst, {"tot0": 0, "l": 0, "s": 0})
                        if dtid == "0":
                            by_c[inst]["tot0"] += vol
                        elif dtid in ("1", "2") and ("中信期货" in sn or "国泰君安" in sn):
                            if dtid == "1":
                                by_c[inst]["l"] += vol
                            else:
                                by_c[inst]["s"] += vol
                    top2 = sorted(by_c.values(), key=lambda x: -x["tot0"])[:2]
                    return sum(x["l"] for x in top2), sum(x["s"] for x in top2)

                iml, ims = parse_seat("IM")
                icl, ics = parse_seat("IC")
                D["seat"]["d"].append(d)
                D["seat"]["imLong"].append(iml)
                D["seat"]["imShort"].append(ims)
                D["seat"]["icLong"].append(icl)
                D["seat"]["icShort"].append(ics)
            except Exception as e:
                print(f"  [Warn] CFFEX ccpm {d}: {e}")

    # 3.6 Update summary metadata, stat.price, ladder.pt, signals, keyDates
    latest_d = D["close"]["d"][-1]
    latest_500 = D["close"]["c500"][-1]
    latest_1000 = D["close"]["c1000"][-1]

    D["asof"] = latest_d
    D["asofBy"] = {
        "close": latest_d,
        "basis": D["basis"]["d"][-1],
        "iv": D["iv"]["d"][-1],
        "seat": D["seat"]["d"][-1],
        "crowd": D["crowd"]["d"][-1],
        "margin": D["margin"]["d"][-1],
    }
    D["key"]["数据截至"] = latest_d.replace("-", "/") + " 收盘"
    D["key"]["指标卡"]["中证500"]["收盘"] = latest_500
    D["key"]["指标卡"]["中证1000"]["收盘"] = latest_1000

    for idx_key, spot in [("csi500", latest_500), ("csi1000", latest_1000)]:
        D["stat"][idx_key]["price"] = spot
        for rk, robj in D["stat"][idx_key]["r"].items():
            if robj.get("line"):
                robj["dLine"] = round((robj["line"] - spot) / spot * 100.0, 1)
            if robj.get("p50"):
                robj["dMed"] = round((robj["p50"] - spot) / spot * 100.0, 1)
            if robj.get("zHi"):
                robj["dHi"] = round((robj["zHi"] - spot) / spot * 100.0, 1)
        D["ladder"][idx_key]["pt"] = [round(spot * (1.0 - i / 100.0), 1) for i in range(len(D["ladder"][idx_key]["fall"]))]

    # Update keyDates last row
    last_kd_d = latest_d.replace("-", "/").replace("/0", "/")
    kd_row = {
        "d": latest_d.replace("-", "/"),
        "b500": D["basis"]["b500"][-1],
        "b1000": D["basis"]["b1000"][-1],
        "iv": D["iv"]["v"][-1],
        "r7": D["speed"]["r1000"][-1],
    }
    if D["keyDates"][-1]["d"] >= "2026/11/23":
        D["keyDates"][-1] = kd_row
    else:
        D["keyDates"].append(kd_row)

    # Update signals dynamically
    nearest_line = D["stat"]["csi1000"]["r"]["混合"].get("line", 5647)
    D["signals"]["pos"] = {
        "lvl": 0 if latest_1000 > nearest_line else 1,
        "txt": "两只指数都还在第一道敲入线上方" if latest_1000 > nearest_line else "中证1000已接近或跌破首道敲入线",
        "val": f"现价{int(round(latest_1000)):,}，最近一道{int(round(nearest_line)):,}"
    }
    b5, b10 = D["basis"]["b500"][-1], D["basis"]["b1000"][-1]
    D["signals"]["disc"] = {
        "lvl": 1 if min(b5, b10) <= -20 else 0,
        "txt": "贴水已触及-20%警戒" if min(b5, b10) <= -20 else "贴水未到-20%警戒",
        "val": f"IC {b5:+.2f}%｜IM {b10:+.2f}%"
    }
    last3_im = D["seat"]["imLong"][-3:]
    is_declining = len(last3_im) == 3 and last3_im[0] > last3_im[1] > last3_im[2]
    D["signals"]["seat"] = {
        "lvl": 1 if is_declining else 0,
        "txt": "中信期货、国泰君安在IM上的多单出现连续减少" if is_declining else "中信期货、国泰君安在IM上的多单没有连续减少",
        "val": "IM多单合计" + "→".join(f"{int(x):,}" for x in last3_im) + "手"
    }

    if D.get("manual", {}).get("sellNow"):
        D["manual"]["sellNow"]["amt"] = round(D["hold"]["imAmt"][-1])

    new_json = json.dumps(D, ensure_ascii=False, separators=(",", ":"))
    html = html[:m.start()] + f"window.XQ = {new_json};" + html[m.end():]
    print(f"  [Tab 3 Done] asof={D['asof']}, c500={latest_500}, c1000={latest_1000}, basis={b5}/{b10}, iv={D['iv']['v'][-1]}")
    return html


# ==============================================================================
# 4. Update Tab 4: window.PZ (Equity Pledge Monitor)
# ==============================================================================
def update_pledge_data(html):
    print("\n[Tab 4] Updating Equity Pledge Monitor data...")
    m = re.search(r"window\.PZ\s*=\s*(\{.*?\});", html, re.S)
    if not m:
        print("  [Warn] window.PZ not found")
        return html
    D = json.loads(m.group(1))

    # 4.1 Total weekly series from RPT_CSDC_STATISTICS
    latest_co_num = D["dist"]["co"][-1]
    latest_csdc_d = D["asof"]
    try:
        u_csdc = "https://datacenter-web.eastmoney.com/api/data/v1/get?reportName=RPT_CSDC_STATISTICS&columns=ALL&source=WEB&pageNumber=1&pageSize=20&sortColumns=TRADE_DATE&sortTypes=-1"
        csdc_rows = sorted(http_get_json(u_csdc)["result"]["data"], key=lambda r: r["TRADE_DATE"][:10])
        for r in csdc_rows:
            d = r["TRADE_DATE"][:10]
            mv = round(float(r["PLEDGE_MARKET_VALUE"]) / 1e8, 3)
            sh = round(float(r["TOTAL_PLEDGED_SHARES"]) / 1e4, 1)
            hs = round(float(r["CSI_300_INDEX"]), 1)
            if not D["total"]["d"] or d > D["total"]["d"][-1]:
                D["total"]["d"].append(d)
                D["total"]["mv"].append(mv)
                D["total"]["shares"].append(sh)
                D["total"]["hs300"].append(hs)
            elif d == D["total"]["d"][-1]:
                D["total"]["mv"][-1] = mv
                D["total"]["shares"][-1] = sh
                D["total"]["hs300"][-1] = hs
        latest_csdc_d = csdc_rows[-1]["TRADE_DATE"][:10]
        latest_co_num = int(csdc_rows[-1]["PLEDGE_CO_NUM"])
        print(f"  CSDC total latest: {latest_csdc_d}, MV={D['total']['mv'][-1]}万亿, co={latest_co_num}")
    except Exception as e:
        print(f"  [Warn] RPT_CSDC_STATISTICS failed: {e}")

    # 4.2 Pledge Ratio Distribution from RPTA_APP_APLEDGERATIO
    try:
        u_ratio = "https://datacenter-web.eastmoney.com/api/data/v1/get?reportName=RPTA_APP_APLEDGERATIO&columns=ALL&source=WEB&sortColumns=RATIO_PARAMETER&sortTypes=1"
        r_rows = http_get_json(u_ratio)["result"]["data"]
        over50, mid, end_d = None, None, None
        for r in r_rows:
            end_d = r["END_DATE"][:10]
            if r["PLEDGE_RATIO_INTERVAL"] == ">=50%":
                over50 = int(r["ORG_NUM"])
            elif r["PLEDGE_RATIO_INTERVAL"] == "30%-50%":
                mid = int(r["ORG_NUM"])
        if end_d and over50 is not None and mid is not None:
            ym_new = end_d[:7]
            ym_last = D["dist"]["d"][-1][:7]
            if ym_new > ym_last:
                D["dist"]["d"].append(end_d)
                D["dist"]["over50"].append(over50)
                D["dist"]["mid"].append(mid)
                D["dist"]["co"].append(latest_co_num)
            elif ym_new == ym_last:
                D["dist"]["d"][-1] = end_d
                D["dist"]["over50"][-1] = over50
                D["dist"]["mid"][-1] = mid
                D["dist"]["co"][-1] = latest_co_num
            print(f"  Dist latest: {end_d}, >=50%={over50}, 30~50%={mid}")
    except Exception as e:
        print(f"  [Warn] RPTA_APP_APLEDGERATIO failed: {e}")

    # 4.3 Unfrozen Deal Details from RPTA_APP_ACCUMDETAILS (3-year rolling window)
    latest_detail_d = latest_csdc_d
    try:
        cutoff = (datetime.date.today() - datetime.timedelta(days=3 * 365)).strftime("%Y-%m-%d")
        flt = urllib.parse.quote(f'(UNFREEZE_STATE="未解押")(PF_START_DATE>=\'{cutoff}\')')
        cols = "SECUCODE,PF_START_DATE,TRADE_DATE,PFORG_TYPE,IS_CONTROL_SHAREHOLDER,BOARD_NAME,CLOSE_FORWARD_ADJPRICE,CLOSE_FORWARD_ADJPRICE_TODAY,PF_NUM,MARKET_CAP"
        u0 = f"https://datacenter-web.eastmoney.com/api/data/v1/get?reportName=RPTA_APP_ACCUMDETAILS&columns={cols}&source=WEB&pageNumber=1&pageSize=500&filter={flt}"
        d0 = http_get_json(u0)
        pages = d0["result"]["pages"]
        all_deals = list(d0["result"]["data"])
        for p in range(2, pages + 1):
            up = f"https://datacenter-web.eastmoney.com/api/data/v1/get?reportName=RPTA_APP_ACCUMDETAILS&columns={cols}&source=WEB&pageNumber={p}&pageSize=500&filter={flt}"
            all_deals.extend(http_get_json(up)["result"]["data"])

        org_agg = {}
        ind_agg = {}
        q_agg = {}
        ladder_groups = {
            "证券公司": {"lo": [0.0] * 31, "mid": [0.0] * 31, "total": 0.0, "n": 0},
            "证券公司_控股股东": {"lo": [0.0] * 31, "mid": [0.0] * 31, "total": 0.0, "n": 0},
            "全部质权方": {"lo": [0.0] * 31, "mid": [0.0] * 31, "total": 0.0, "n": 0},
        }
        max_td = ""
        for r in all_deals:
            td = (r.get("TRADE_DATE") or "")[:10]
            if td > max_td:
                max_td = td
            ot = r.get("PFORG_TYPE") or "其他"
            is_ctrl = str(r.get("IS_CONTROL_SHAREHOLDER") or "") == "1"
            px0 = r.get("CLOSE_FORWARD_ADJPRICE") or 0.0
            px1 = r.get("CLOSE_FORWARD_ADJPRICE_TODAY") or px0
            num = r.get("PF_NUM") or 0.0
            mv = (px1 * num) / 1e8 if (px1 and num) else (r.get("MARKET_CAP") or 0.0) / 1e8
            if mv <= 0:
                continue

            org_agg.setdefault(ot, [0, 0.0])
            org_agg[ot][0] += 1
            org_agg[ot][1] += mv

            valid_rt = (px0 > 0 and px1 > 0)
            rt0 = (px1 / px0) if valid_rt else None

            def accum_ladder(gkey):
                g = ladder_groups[gkey]
                g["total"] += mv
                g["n"] += 1
                if rt0 is not None:
                    for x in range(31):
                        rtx = rt0 * (1.0 - x / 100.0)
                        if rtx < 0.56:
                            g["lo"][x] += mv
                        elif rtx < 0.64:
                            g["mid"][x] += mv

            accum_ladder("全部质权方")
            if ot == "证券公司":
                accum_ladder("证券公司")
                if is_ctrl:
                    accum_ladder("证券公司_控股股东")
                bn = r.get("BOARD_NAME") or "其他"
                ind_agg[bn] = ind_agg.get(bn, 0.0) + mv
                sdt = (r.get("PF_START_DATE") or "")[:10]
                if len(sdt) == 10 and valid_rt:
                    yy, mm = int(sdt[:4]), int(sdt[5:7])
                    qkey = f"{yy}Q{(mm - 1) // 3 + 1}"
                    q_agg.setdefault(qkey, {"n": 0, "mv": 0.0, "ratios": []})
                    q_agg[qkey]["n"] += 1
                    q_agg[qkey]["mv"] += mv
                    q_agg[qkey]["ratios"].append(rt0)

        if max_td:
            latest_detail_d = max_td

        D["org"] = sorted([[k, v[0], round(v[1], 1)] for k, v in org_agg.items()], key=lambda x: -x[2])
        D["ind"] = sorted([[k, round(v, 1)] for k, v in ind_agg.items()], key=lambda x: -x[1])[:15]
        q_keys = sorted(q_agg.keys())[-13:]
        D["quarter"] = {
            "q": q_keys,
            "n": [q_agg[k]["n"] for k in q_keys],
            "mv": [round(q_agg[k]["mv"], 1) for k in q_keys],
            "ratio": [round(statistics.median(q_agg[k]["ratios"]), 2) for k in q_keys],
        }
        for gk, g in ladder_groups.items():
            g["lo"] = [round(v, 1) for v in g["lo"]]
            g["mid"] = [round(v, 1) for v in g["mid"]]
            g["total"] = round(g["total"], 1)
        D["ladder"] = {"x": list(range(31)), "s": ladder_groups}
        print(f"  ACCUMDETAILS processed {len(all_deals)} deals (trade_date={latest_detail_d})")
    except Exception as e:
        print(f"  [Warn] RPTA_APP_ACCUMDETAILS failed: {e}")

    D["asof"] = latest_csdc_d
    D["asofBy"] = {
        "total": latest_csdc_d,
        "dist": latest_csdc_d,
        "ladder": latest_detail_d,
        "org": latest_detail_d,
        "ind": latest_detail_d,
        "quarter": latest_detail_d,
    }

    new_json = json.dumps(D, ensure_ascii=False, separators=(",", ":"))
    html = html[:m.start()] + f"window.PZ = {new_json};" + html[m.end():]
    print(f"  [Tab 4 Done] asof={D['asof']}, detail_asof={latest_detail_d}")
    return html


def main():
    with open(INDEX_PATH, "r", encoding="utf-8") as f:
        html = f.read()

    html = update_cumdays(html)
    html = update_leverage_data(html)
    html = update_xueqiu_data(html)
    html = update_pledge_data(html)

    with open(INDEX_PATH, "w", encoding="utf-8") as f:
        f.write(html)
    print("\nAll 4 tabs updated in index.html successfully!")
    return True


if __name__ == "__main__":
    main()

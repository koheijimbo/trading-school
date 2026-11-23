#!/usr/bin/env python3
"""data/market/closes.json から、日付ごとのテクニカル（SMA20/50/200の方向）・通貨の対ドル変化・
資産の騰落・4銘柄の総合採点を計算し、data/market/market.json に書く。

使い方: python3 scripts/build_market.py

- 日付は「その日のデータ（米国の終値・ECB参照レート）」の日付。ページは号の日付より前で最も新しい日を使う
- ドル円は通貨ETF FXY の逆数、ユーロドルは FXE、ポンドドルは FXB、金は GLD、ドル指数は UUP で代用する
  （ETFは信託報酬などでわずかにずれるが、移動平均の方向を見る用途では差はほぼない）
- 主要7通貨の対ドル変化は、ECB参照レートがある日はそれを使い、ない日は通貨ETF（ユーロ・ポンド・円のみ）を使う
- 採点は機械的なルールで、売買の推奨ではない
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "market" / "closes.json"
OUT = ROOT / "data" / "market" / "market.json"

INSTRUMENTS = [
    # id, 表示名, 系列, 逆数にするか, 説明
    ("usdjpy", "ドル円", "FXY", True, "通貨ETF FXY（円）の逆数"),
    ("eurusd", "ユーロドル", "FXE", False, "通貨ETF FXE（ユーロ）"),
    ("gbpusd", "ポンドドル", "FXB", False, "通貨ETF FXB（ポンド）"),
    ("gold", "金", "GLD", False, "金ETF GLD"),
    ("btc", "ビットコイン", "BTC-USD", False, "BTC-USD（毎日）"),
    ("dxy", "ドル指数", "UUP", False, "ドル指数ETF UUP"),
]
SCORED = ["usdjpy", "eurusd", "gold", "btc"]
SLOPE = 5  # 移動平均の傾きを見る本数


def series(doc, sym, invert=False):
    s = doc["series"].get(sym)
    if not s:
        return [], []
    c = [1.0 / x for x in s["c"]] if invert else list(s["c"])
    return s["d"], c


def sma(c, n, i):
    return sum(c[i - n + 1 : i + 1]) / n if i + 1 >= n else None


def direction(c, n, i):
    m, m0 = sma(c, n, i), sma(c, n, i - SLOPE)
    if m is None or m0 is None:
        return None
    up, rising = c[i] > m, m > m0
    d = "up" if up and rising else "down" if (not up and not rising) else "flat"
    return {"dir": d, "above": up, "rising": rising, "sma": round(m, 6), "gap": round((c[i] / m - 1) * 100, 2)}


def pct(c, i, k):
    return (c[i] / c[i - k] - 1) * 100 if i - k >= 0 else None


def at(dates, d):
    """d 以前で最も新しい位置"""
    idx = None
    for j, x in enumerate(dates):
        if x <= d:
            idx = j
    return idx


def band(v, a, b):
    """|v|がa以上で±1、b以上で±2"""
    if v is None:
        return None
    s = 2 if abs(v) >= b else 1 if abs(v) >= a else 0
    return s if v > 0 else -s


def chg20(doc, sym, d):
    ds, c = series(doc, sym)
    i = at(ds, d)
    return None if i is None else pct(c, i, 20)


def fundamentals(doc, d, ins_id, level):
    ief, uup, spy, tip, hyg = (chg20(doc, s, d) for s in ("IEF", "UUP", "SPY", "TIP", "HYG"))
    f = []

    def add(name, score, note):
        if score is not None:
            f.append({"name": name, "score": score, "note": note})

    def p(v):
        return "データなし" if v is None else f"{v:+.2f}%"

    if ins_id == "usdjpy":
        add("米金利の方向", None if ief is None else -band(ief, 0.5, 1.5), f"米7〜10年債ETF（IEF）20日 {p(ief)}。下落＝利回り上昇でドル高要因")
        add("ドルの地合い", band(uup, 0.5, 1.5), f"ドル指数ETF（UUP）20日 {p(uup)}")
        add("リスク選好", band(spy, 2, 5), f"S&P500（SPY）20日 {p(spy)}。株高は円売り（キャリー）を促しやすい")
        if level is not None:
            add("介入警戒", -2 if level[0] >= 160 else -1 if level[0] >= 158 else 0, f"ドル円 {level[0]:.2f}円（{level[1]} ECB参照レートから計算）。158円以上で−1、160円以上で−2")
    elif ins_id == "eurusd":
        add("米金利の方向", None if ief is None else band(ief, 0.5, 1.5), f"IEF 20日 {p(ief)}。上昇＝利回り低下でユーロ高要因")
        add("ドルの地合い", None if uup is None else -band(uup, 0.5, 1.5), f"UUP 20日 {p(uup)}")
        add("リスク選好", band(spy, 2, 5), f"SPY 20日 {p(spy)}")
    elif ins_id == "gold":
        add("実質金利", band(tip, 0.5, 1.5), f"物価連動債ETF（TIP）20日 {p(tip)}。上昇＝実質金利低下で金に追い風")
        add("ドルの地合い", None if uup is None else -band(uup, 0.5, 1.5), f"UUP 20日 {p(uup)}")
        add("リスク回避", None if spy is None else -band(spy, 2, 5), f"SPY 20日 {p(spy)}。株安は安全資産需要")
    elif ins_id == "btc":
        add("リスク選好", band(spy, 2, 5), f"SPY 20日 {p(spy)}")
        add("金利・流動性", band(ief, 0.5, 1.5), f"IEF 20日 {p(ief)}。上昇＝金利低下で追い風")
        add("ドルの地合い", None if uup is None else -band(uup, 0.5, 1.5), f"UUP 20日 {p(uup)}")
        add("信用", band(hyg, 0.5, 1.5), f"ハイイールド債ETF（HYG）20日 {p(hyg)}")
    return f


def label(total):
    if total >= 3:
        return "上昇寄り（強）"
    if total >= 1:
        return "上昇寄り"
    if total > -1:
        return "中立"
    if total > -3:
        return "下落寄り"
    return "下落寄り（強）"


def fx_moves(doc, d, prev):
    """主要通貨の対ドル変化（%、プラス＝その通貨高）"""
    ecb = doc.get("ecb", {})
    if d in ecb and prev in ecb:
        a, b = ecb[d], ecb[prev]
        out = {}
        for code in ("EUR", "JPY", "GBP", "CHF", "CNY", "AUD", "CAD"):
            # 1ユーロ＝X通貨 → 1通貨の対ドル価値 = USD/X（ユーロは USD そのもの）
            va = a["USD"] if code == "EUR" else a["USD"] / a[code]
            vb = b["USD"] if code == "EUR" else b["USD"] / b[code]
            out[code] = round((va / vb - 1) * 100, 3)
        return out, f"ECB参照レート（{prev}→{d}）"
    out = {}
    for code, sym in (("EUR", "FXE"), ("GBP", "FXB"), ("JPY", "FXY")):
        ds, c = series(doc, sym)
        if d in ds and prev in ds:
            out[code] = round((c[ds.index(d)] / c[ds.index(prev)] - 1) * 100, 3)
    return out, f"通貨ETFの終値（{prev}→{d}）。スイスフラン・人民元・豪ドル・カナダドルはこの日のECB参照レートが未取得"


def main() -> int:
    doc = json.loads(SRC.read_text(encoding="utf-8"))
    etf_dates = doc["series"]["UUP"]["d"]
    days = {}
    for i, d in enumerate(etf_dates):
        if i < 200 + SLOPE:
            continue
        prev = etf_dates[i - 1]
        entry = {"date": d, "prev": prev, "technical": [], "scores": [], "fx": {}, "assets": {}}
        for ins_id, name, sym, inv, src in INSTRUMENTS:
            ds, c = series(doc, sym, inv)
            j = at(ds, d)
            if j is None:
                continue
            row = {"id": ins_id, "label": name, "source": src, "asOf": ds[j]}
            dirs = {n: direction(c, n, j) for n in (20, 50, 200)}
            row.update({f"sma{n}": v for n, v in dirs.items()})
            got = [v for v in dirs.values() if v]
            score = sum(1 if v["dir"] == "up" else -1 if v["dir"] == "down" else 0 for v in got)
            row["techScore"] = score
            row["trend"] = ("上昇トレンド" if score == 3 else "下降トレンド" if score == -3 else
                            "上向き" if score > 0 else "下向き" if score < 0 else "もみ合い")
            row["d1"] = round(pct(c, j, 1), 2)
            entry["technical"].append(row)
        moves, basis = fx_moves(doc, d, prev)
        entry["fx"] = {"basis": basis, "pctVsUsd": moves}
        for aid, sym, note in (("credit", "HYG", "ハイイールド債ETF（HYG）"), ("crypto", "BTC-USD", "ビットコイン"), ("fx", "UUP", "ドル指数ETF（UUP）")):
            ds, c = series(doc, sym)
            j = at(ds, d)
            if j is not None and j >= 1:
                entry["assets"][aid] = {"pct": round(pct(c, j, 1), 2), "note": f"{note} {ds[j]} の騰落率"}
        days[d] = entry
    # 採点は号ごとにドル円の水準が要るので、ページ側で level を渡せるよう、ここでは水準なしで作り、
    # ドル円の介入警戒はページで最新の号の値を使う代わりに FXY から逆算した水準を使う
    for d, entry in days.items():
        for ins_id in SCORED:
            row = next((r for r in entry["technical"] if r["id"] == ins_id), None)
            if not row:
                continue
            level = None
            if ins_id == "usdjpy":
                level = usdjpy_level(doc, d)
            f = fundamentals(doc, d, ins_id, level)
            n = len(f) or 1
            fund = round(sum(x["score"] for x in f) * 3 / (2 * n), 1)
            total = round(row["techScore"] + fund, 1)
            entry["scores"].append({"id": ins_id, "label": row["label"], "tech": row["techScore"], "fund": fund,
                                    "total": total, "view": label(total), "factors": f})
    out = {"generated": doc.get("updated"), "method": METHOD, "days": days}
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    last = days[max(days)]
    print(f"OK: market.json（{len(days)} 日分、最新 {last['date']}）")
    for r in last["technical"]:
        print(" ", r["label"], r["trend"], {n: (r[f'sma{n}'] or {}).get('dir') for n in (20, 50, 200)},
              {n: (r[f'sma{n}'] or {}).get('sma') for n in (20, 50, 200)})
    for s in last["scores"]:
        print(" ", s["label"], s["tech"], s["fund"], s["total"], s["view"])
    return 0


def usdjpy_level(doc, d):
    """ECB参照レートからドル円の水準（なければ None）"""
    ecb = doc.get("ecb", {})
    keys = [k for k in ecb if k <= d]
    if not keys:
        return None
    k = max(keys)
    return ecb[k]["JPY"] / ecb[k]["USD"], k


METHOD = {
    "technical": "終値が移動平均より上で、移動平均が5本前より上がっていれば「上向き」、下で下がっていれば「下向き」、それ以外は「もみ合い」。3本（20・50・200日）の上向きを+1、下向きを−1として合計（−3〜+3）。",
    "fundamental": "市場で測れる要因を−2〜+2で採点（米金利の方向＝IEF、ドルの地合い＝UUP、リスク選好＝SPY、実質金利＝TIP、信用＝HYG、いずれも20営業日の変化。ドル円は水準による介入警戒も入れる）。合計を−3〜+3に換算。",
    "total": "テクニカルとファンダメンタルズの合計（−6〜+6）。+3以上「上昇寄り（強）」、+1以上「上昇寄り」、−1超〜+1未満「中立」、−3超「下落寄り」、それ以下「下落寄り（強）」。売買の推奨ではない。",
    "proxy": "ドル円・ユーロドル・ポンドドル・金・ドル指数は米国上場ETFの終値で代用（ドル円はFXYの逆数）。値は方向を見るためのもので、実際のレートとは少しずれる。",
}

if __name__ == "__main__":
    sys.exit(main())

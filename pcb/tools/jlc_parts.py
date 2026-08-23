#!/usr/bin/env python3
"""JLCPCB 부품 라이브러리 조회 (PCBA 주문 전 재고·Basic/Extended 확인).

    python3 jlc_parts.py C84817 C15127 ...        # LCSC 번호로 조회
    python3 jlc_parts.py --search "slide switch"  # 키워드 검색 (30개)
    python3 jlc_parts.py --json out.json C84817   # 결과 JSON 저장

JLCPCB 주문 페이지가 쓰는 공개 엔드포인트를 그대로 호출한다. 결과의
componentLibraryType: 'base' = Basic(추가비 없음), 'expand' = Extended(부품당 $3 로딩비,
preferredComponentFlag=True 면 로딩비 면제).
"""
import json
import sys
import time
import urllib.request

URL = ("https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/"
       "smtGood/selectSmtComponentList")


def query(keyword, page_size=30, library_type=None):
    body = {"currentPage": 1, "pageSize": page_size, "keyword": keyword,
            "firstSortName": "", "secondSortName": "", "searchSource": "search",
            "componentAttributes": [], "componentBrand": "", "stockFlag": None,
            "componentLibraryType": library_type, "componentSpecification": None,
            "preferredComponentFlag": None, "componentModelEn": ""}
    req = urllib.request.Request(
        URL, data=json.dumps(body).encode(), method="POST",
        headers={"Content-Type": "application/json",
                 "User-Agent": "Mozilla/5.0 (grounding-pcb-tool)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.load(r)
    info = (d.get("data") or {}).get("componentPageInfo") or {}
    return info.get("list") or []


def brief(c):
    price = c["componentPrices"][0]["productPrice"] if c["componentPrices"] else None
    return dict(code=c["componentCode"], lib=c["componentLibraryType"],
                preferred=bool(c.get("preferredComponentFlag")),
                stock=c["stockCount"], price=price,
                brand=c["componentBrandEn"], model=c["componentModelEn"],
                package=c.get("componentSpecificationEn"),
                desc=c.get("describe"), type=c.get("componentTypeEn"),
                datasheet=c.get("dataManualUrl"), image=c.get("componentImageUrl"),
                min_qty=c.get("minPurchaseNum"))


def fmt(b):
    tag = "BASIC" if b["lib"] == "base" else ("EXT*pref" if b["preferred"] else "EXT")
    return (f"{b['code']:<10} {tag:<9} stock {b['stock']:>7}  ${b['price'] or 0:<7.4f} "
            f"{b['brand']} | {b['model']} | {b['package']} | {b['desc']}")


def main(argv):
    out_json, items, search = None, [], []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--json":
            out_json = argv[i + 1]; i += 2; continue
        if a == "--search":
            search.append(argv[i + 1]); i += 2; continue
        items.append(a); i += 1
    results = {}
    for kw in search:
        print(f"\n== search: {kw}")
        for c in query(kw):
            b = brief(c); results.setdefault("search:" + kw, []).append(b); print("  " + fmt(b))
        time.sleep(0.8)
    for code in items:
        lst = [brief(c) for c in query(code, page_size=5)]
        hit = [b for b in lst if b["code"] == code]
        if hit:
            results[code] = hit[0]; print(fmt(hit[0]))
        else:
            results[code] = None; print(f"{code:<10} NOT FOUND")
        time.sleep(0.8)
    if out_json:
        json.dump(results, open(out_json, "w"), indent=1, ensure_ascii=False)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

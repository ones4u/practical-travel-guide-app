#!/usr/bin/env python3
"""
Build the offline content bundle for the Practical Travel Guide Android app.

Reads the Markdown guides that power the companion websites
(gh-pages-sites/*-practical-guide and eurorailnotes) and writes:

    app/src/main/assets/www/data/index.json      (countries, guide index, tables, utilities)
    app/src/main/assets/www/data/guides/<id>.json (rendered article HTML, one per guide)

Run from the repository root:
    python3 tools/build_content.py \
        --sites ../../gh-pages-sites \
        --eurorail ../../github-repos/eurorailnotes/content/posts \
        --out app/src/main/assets/www/data

No third-party dependencies.
"""
import argparse
import html
import json
import re
from pathlib import Path

# --------------------------------------------------------------------------- #
# Markdown -> HTML (same rules the companion static sites use)
# --------------------------------------------------------------------------- #

INLINE_CODE = re.compile(r"`([^`]+)`")


def _inline(text: str) -> str:
    stash = []

    def keep(fragment: str) -> str:
        stash.append(fragment)
        return f"\x00{len(stash) - 1}\x00"

    text = re.sub(r"<(https?://[^>\s]+)>", r"[\1](\1)", text)
    text = INLINE_CODE.sub(lambda m: keep("<code>" + html.escape(m.group(1)) + "</code>"), text)
    text = re.sub(r"<[^>\n]+>", lambda m: keep(m.group(0)), text)

    text = html.escape(text, quote=False)
    text = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)\)", r'<img src="\2" alt="\1" loading="lazy">', text)
    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2" rel="noopener">\1</a>', text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<em>\1</em>", text)

    def restore(match):
        return stash[int(match.group(1))]

    return re.sub(r"\x00(\d+)\x00", restore, text)


def _table(lines, i):
    header = [c.strip() for c in lines[i].strip().strip("|").split("|")]
    out = ['<div class="table-wrap"><table>', "<thead><tr>"]
    out += [f"<th>{_inline(c)}</th>" for c in header]
    out.append("</tr></thead><tbody>")
    i += 2
    while i < len(lines) and lines[i].strip().startswith("|"):
        cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
        # pad/trim to header length
        cells = (cells + [""] * len(header))[: len(header)]
        out.append("<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in cells) + "</tr>")
        i += 1
    out.append("</tbody></table></div>")
    return "\n".join(out), i


def markdown(text: str) -> str:
    lines = text.replace("\r\n", "\n").split("\n")
    out = []
    i = 0
    para = []

    def flush_para():
        if para:
            out.append("<p>" + _inline(" ".join(para).strip()) + "</p>")
            para.clear()

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            flush_para()
            i += 1
            continue

        if stripped.startswith("```"):
            flush_para()
            lang = stripped[3:].strip()
            i += 1
            block = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                block.append(lines[i])
                i += 1
            i += 1
            cls = f' class="language-{lang}"' if lang else ""
            out.append(f"<pre><code{cls}>" + html.escape("\n".join(block)) + "</code></pre>")
            continue

        m = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if m:
            flush_para()
            level = len(m.group(1))
            # The app renders the article title as <h1>, so headings start at <h2>
            level = max(2, min(level, 5))
            out.append(f"<h{level}>{_inline(m.group(2))}</h{level}>")
            i += 1
            continue

        if re.match(r"^(-{3,}|\*{3,}|_{3,})$", stripped):
            flush_para()
            out.append("<hr>")
            i += 1
            continue

        if stripped.startswith("|") and i + 1 < len(lines) and re.match(r"^\|?[\s:|-]+\|?$", lines[i + 1].strip()):
            flush_para()
            block, i = _table(lines, i)
            out.append(block)
            continue

        if stripped.startswith(">"):
            flush_para()
            block = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                block.append(lines[i].strip()[1:].strip())
                i += 1
            out.append("<blockquote><p>" + _inline(" ".join(block)) + "</p></blockquote>")
            continue

        if re.match(r"^[-*]\s+", stripped) or re.match(r"^\d+\.\s+", stripped):
            flush_para()
            ordered = bool(re.match(r"^\d+\.\s+", stripped))
            tag = "ol" if ordered else "ul"
            pattern = r"^\d+\.\s+" if ordered else r"^[-*]\s+"
            items = []
            while i < len(lines) and re.match(pattern, lines[i].strip()):
                items.append(re.sub(pattern, "", lines[i].strip()))
                i += 1
            out.append(f"<{tag}>" + "".join(f"<li>{_inline(it)}</li>" for it in items) + f"</{tag}>")
            continue

        if stripped.startswith("<"):
            flush_para()
            block = []
            while i < len(lines) and lines[i].strip():
                block.append(lines[i])
                i += 1
            out.append("\n".join(block))
            continue

        para.append(stripped)
        i += 1

    flush_para()
    return "\n".join(out)


def parse_front_matter(raw: str):
    meta = {}
    body = raw
    if raw.startswith("---"):
        parts = raw.split("\n---", 1)
        if len(parts) == 2:
            head = parts[0].lstrip("-").strip()
            for line in head.splitlines():
                if ":" in line:
                    key, value = line.split(":", 1)
                    value = value.strip()
                    if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'":
                        value = value[1:-1].strip()
                    if key.strip() == "tags":
                        meta["tags"] = [t.strip() for t in value.split(",") if t.strip()]
                    else:
                        meta[key.strip()] = value
            body = parts[1].lstrip("\n")
    return meta, body


# --------------------------------------------------------------------------- #
# Guide catalogue
# --------------------------------------------------------------------------- #

GUIDES = {
    "korea": {
        "source": "korea-practical-guide",
        "items": [
            "incheon-airport-to-seoul-2026-27-night-bus-limousine-taxi-exchange-cards",
            "seoul-transit-payment-cards-2026-27-arex-climate-card-tmoney-wowpass",
            "ktx-srt-merger-keta-tax-refund-2026-27-guide",
        ],
    },
    "japan": {
        "source": "japan-practical-guide",
        "items": [
            "narita-haneda-tokyo-2026-27-trains-buses-hotel-tax-luggage-yamato",
            "japan-rail-pass-break-even-smartex-oversized-baggage-2026-27",
            "japan-ic-cards-visit-japan-web-tax-free-refund-method-2026-27",
        ],
    },
    "thailand": {
        "source": "thailand-practical-guide",
        "items": [
            "thailand-dtv-vs-30-day-visa-exemption-tdac-2026-27",
            "bangkok-airport-rail-link-bts-mrt-fares-tagthai-easy-pay-esim-2026-27",
            "thailand-domestic-travel-2026-27-flights-srt-d-ticket-buses-grab-bolt-health-cover",
        ],
    },
    "europe": {
        "source": "eurorailnotes",
        "items": [
            "eurail-renamed-global-pass-2026",
            "cost-per-travel-day-rail-pass",
            "high-speed-train-reservation-fees-2026",
            "europe-night-trains-2027-price-guide",
            "airport-train-fares-heathrow-cdg-schiphol-rome-2026",
            "when-european-train-tickets-go-on-sale-2027-booking-windows-by-operator",
            "where-to-buy-european-train-tickets-fees-2026",
            "paris-london-brussels-amsterdam-pass-vs-tickets",
            "deutschland-ticket-2026-2027-guide",
            "bahncard-25-50-100-2026-27-prices-break-even-guide",
            "swiss-travel-pass-vs-half-fare-card-2026",
            "uk-railcards-break-even-2026",
            "frecciarossa-vs-italo-fares-2026",
            "spain-high-speed-renfe-ave-avlo-iryo-ouigo-2026",
            "europe-train-luggage-rules-2026",
            "europe-train-travel-roaming-esim-uk",
            "oktoberfest-2027-by-train-munich-tgv-nightjet-mvv-fares",
            "six-nations-2027-by-train-dublin-london-edinburgh-cardiff-rome-paris",
            "wimbledon-2027-by-train-tube-queue-tickets",
        ],
    },
}

# Korean title / one-line summary shown when the app language is 한국어.
KO = {
    "incheon-airport-to-seoul-2026-27-night-bus-limousine-taxi-exchange-cards": (
        "인천공항→서울: 심야버스·리무진·택시·환전 총정리 (2026/27)",
        "심야버스 4개 노선(N6000·N6002·N6701·N6703) 시간표와 요금, 주간 리무진 6001·6002·6015, 택시 미터·야간 할증·국제택시 정액요금, 공항 4.2% vs 시내 은행 1.75% vs 명동 환전소 0.5~1% 수수료 비교.",
    ),
    "seoul-transit-payment-cards-2026-27-arex-climate-card-tmoney-wowpass": (
        "서울 교통·결제 카드 비교: AREX·기후동행카드·T-money·WOWPASS",
        "AREX 직통 ₩13,000 vs 일반 ₩4,750, 지하철 ₩1,550, 기후동행카드 단기권(1일 ₩5,000~), T-money, WOWPASS(첫 카드 ₩6,000), 그리고 관광객 eSIM 요금 비교.",
    ),
    "ktx-srt-merger-keta-tax-refund-2026-27-guide": (
        "KTX·SRT 통합 이후 요금, 2개월 예매, K-ETA, 부가세 환급 (2026/27)",
        "2026년 9월 1일 고속철 통합으로 서울–부산 ₩54,400, 예매는 한국시간 07:00에 2개월 전 오픈. KORAIL+ 앱, K-ETA 수수료와 2027년 말까지 연장, 외국인 부가세 환급 3가지 경로.",
    ),
    "narita-haneda-tokyo-2026-27-trains-buses-hotel-tax-luggage-yamato": (
        "나리타·하네다→도쿄: 열차·버스, 숙박세, 짐 보관·TA-Q-BIN (2026/27)",
        "스카이라이너 ¥2,580·N'EX ¥3,140·게이큐 ¥330·모노레일 ¥520, 도쿄·교토·오사카·홋카이도 숙박세, JR 짐 보관 카운터와 야마토 TA-Q-BIN 요금.",
    ),
    "japan-rail-pass-break-even-smartex-oversized-baggage-2026-27": (
        "JR패스 vs 단권 손익분기, smartEX 예약, 대형 수하물 규정 (2026/27)",
        "2026년 10월 인상된 JR패스 가격(공식 온라인 7일 ¥50,000 유지)과 신칸센 단권 요금으로 본전 계산, NOZOMI 탑승권, smartEX 예약과 160~250cm 수하물 규칙.",
    ),
    "japan-ic-cards-visit-japan-web-tax-free-refund-method-2026-27": (
        "일본 IC카드(Suica·PASMO), Visit Japan Web, 2026년 11월부터 바뀐 면세 환급",
        "Suica·PASMO·Welcome Suica·TOURIST PASMO 비교, Visit Japan Web 입국 QR과 면세 절차, 2026년 11월 1일부터 시행된 '환급 방식' 면세 쇼핑, ¥3,000 출국세.",
    ),
    "thailand-dtv-vs-30-day-visa-exemption-tdac-2026-27": (
        "태국 입국 2026/27: 30일 무비자 vs DTV, TDAC, 450밧 관광세",
        "2026년 9월 15일 60일 무비자 폐지·30일 무비자(60개국) 전환, 5년 DTV(10,000밧·1회 180일·자금 500,000밧), 무료 TDAC 입국카드, 승인됐지만 아직 미징수인 450밧 요금.",
    ),
    "bangkok-airport-rail-link-bts-mrt-fares-tagthai-easy-pay-esim-2026-27": (
        "방콕 교통·결제: 공항철도(ARL)·BTS·MRT 요금, 관광객 QR 지갑, eSIM",
        "ARL 15~45밧 구간별 요금, 2026년 7월 개정된 BTS·MRT 블루라인 운임, 컨택리스 카드 탑승, TAGTHAi Easy Pay, AIS·True·dtac 관광 eSIM 가격.",
    ),
    "thailand-domestic-travel-2026-27-flights-srt-d-ticket-buses-grab-bolt-health-cover": (
        "방콕→치앙마이·푸켓: 항공·SRT 침대열차(D-Ticket)·버스·Grab/Bolt와 장기체류 보험",
        "방콕–치앙마이 항공·야간열차(2등 침대 ฿938~1,038)·주간열차 ฿558·버스 ฿661~771 비교, D-Ticket 90일 규칙, 방콕 택시·Grab·Bolt, 비자별 건강보험 요건과 검진 가격.",
    ),
    "eurail-renamed-global-pass-2026": (
        "유레일(Eurail) 명칭 폐지: 2026년 33개국 글로벌 패스 가격과 조건",
        "Eurail이 Interrail로 통합된 2026년 Global Pass 전 가격표(4일 €283~3개월 €956), 연령 요건, 포함·불포함 범위와 환불 규정.",
    ),
    "cost-per-travel-day-rail-pass": (
        "여행일당 비용 계산: 레일패스가 본전인지 한 번에 판단하는 법",
        "패스 가격을 실제로 쓰는 여행일 수로 나누고 예약료를 더해 단권과 비교하는 4단계 계산법과 모든 Global Pass 옵션의 일당 비용.",
    ),
    "high-speed-train-reservation-fees-2026": (
        "고속열차 예약료 2026: Eurostar·TGV·AVE·프레차로사가 패스에 더하는 비용",
        "Eurostar(€35~), TGV·TGV Lyria, AVE·iryo, Frecciarossa, Intercity 등 패스 홀더 필수 좌석 예약료와 €2 예약 수수료.",
    ),
    "europe-night-trains-2027-price-guide": (
        "2027 야간열차: 좌석 €34.90, 침대 €54.90, 패스 홀더 추가 요금",
        "Nightjet 2027 요금(좌석 €34.90·쿠셰트/미니캐빈 €54.90·슬리퍼 €89.90)과 European Sleeper 클래스, 패스 홀더 예약료 비교.",
    ),
    "airport-train-fares-heathrow-cdg-schiphol-rome-2026": (
        "공항철도 비교: 히스로·파리 CDG·스키폴·로마 피우미치노",
        "히스로 익스프레스 £26 vs 엘리자베스 라인 £14.60, CDG RER B €14, 스키폴 €5.50, 로마 레오나르도 익스프레스 €14 vs FL1 €8.",
    ),
    "when-european-train-tickets-go-on-sale-2027-booking-windows-by-operator": (
        "2027년 유럽 기차표 예매 오픈 시점: 운영사별 예매 가능 기간",
        "Eurostar 10~11개월, Nightjet 360일, DB·트레니탈리아 12개월, TGV INOUI 약 4개월 등 운영사별 예매 오픈 시점과 이미 열린 노선.",
    ),
    "where-to-buy-european-train-tickets-fees-2026": (
        "유럽 기차표 어디서 사나: 2026 수수료 비교",
        "Trainline 59p~£2.79, 해외 구간 5%, Rail Europe 최대 €30 등 판매처별 수수료와 수수료가 없는 판매처.",
    ),
    "paris-london-brussels-amsterdam-pass-vs-tickets": (
        "파리·런던·브뤼셀·암스테르담: Eurostar 패스 vs 단권 비교",
        "구간별 Eurostar 예약료와 단권 가격을 비교해 패스가 유리한지 노선별로 계산.",
    ),
    "deutschland-ticket-2026-2027-guide": (
        "도이칠란트 티켓 2027년 1월부터 월 €66.80: 규칙과 적용 범위",
        "2027년 1월 1일 €63→€66.80 인상, €49 출시 이후 가격 변천, 매달 10일 규칙과 해지, 적용되지 않는 열차.",
    ),
    "bahncard-25-50-100-2026-27-prices-break-even-guide": (
        "BahnCard 25·50·100 (2026–27): €62.90·€244·€4,899 손익분기",
        "독일 BahnCard 세 종류의 가격과 본전이 되는 티켓 금액, Probe·청년 요금, 할인되지 않는 구간.",
    ),
    "swiss-travel-pass-vs-half-fare-card-2026": (
        "스위스 트래블 패스 vs 하프페어 카드 vs 세이버 데이 패스",
        "2026년 가격과 손익분기 계산으로 스위스 여행에 맞는 패스를 고르는 법.",
    ),
    "uk-railcards-break-even-2026": (
        "영국 레일카드 2026: £20~£80 9종과 £105 손익분기",
        "£35 카드가 본전이 되는 티켓 금액과 시간대 규칙까지, 영국 레일카드 9종 비교.",
    ),
    "frecciarossa-vs-italo-fares-2026": (
        "프레차로사 vs 이탈로: 로마–밀라노 좌석 6가지 요금 비교",
        "2026년 12월 로마–밀라노 구간의 요금 6종과 변경 조건 비교.",
    ),
    "spain-high-speed-renfe-ave-avlo-iryo-ouigo-2026": (
        "스페인 고속열차: Renfe AVE·Avlo·Iryo·Ouigo 비교 (2026)",
        "운임·수하물·변경 조건과 2027년 1월 25일 개편 내용.",
    ),
    "europe-train-luggage-rules-2026": (
        "유럽 열차 수하물 규정 2026: SNCF·Eurostar·DB·트레니탈리아",
        "운영사별 허용 수량·크기·무게와 초과 요금(SNCF €50~, Eurostar €30), 국경에 따라 달라지는 Eurostar 크기 제한.",
    ),
    "europe-train-travel-roaming-esim-uk": (
        "유럽 기차여행 로밍·eSIM: 영국 통신사 EU 로밍과 Airalo vs Holafly",
        "O2·EE·Vodafone·Three의 EU 로밍 포함 여부와 일일 요금, Airalo·Holafly 유럽 eSIM 가격 비교.",
    ),
    "oktoberfest-2027-by-train-munich-tgv-nightjet-mvv-fares": (
        "옥토버페스트 2027 기차 이동: 뮌헨 TGV·Nightjet·U4/U5·MVV 요금",
        "2027년 9월 18일~10월 3일 뮌헨, 파리발 TGV 5시간 15분, 로마·베네치아발 Nightjet, 테레지엔비제 U4/U5, 2027 MVV 요금.",
    ),
    "six-nations-2027-by-train-dublin-london-edinburgh-cardiff-rome-paris": (
        "2027 식스 네이션스 기차 이동: 6개 도시 15경기",
        "2월 5일~3월 13일, DART(아비바), £5 트위크넘 셔틀, £2.40 에든버러 트램, 카디프 도심 도보, €1.50 로마 버스.",
    ),
    "wimbledon-2027-by-train-tube-queue-tickets": (
        "윔블던 2027 기차·Tube·셔틀버스와 티켓 가격표",
        "District line 사우스필즈역, £4 챔피언십 버스, 더 큐, 2027 티켓 가격표.",
    ),
}


# --------------------------------------------------------------------------- #
# Countries, comparison tables and utilities
# --------------------------------------------------------------------------- #

CHECKED = "2026-12-21"

COUNTRIES = [
    {
        "id": "korea",
        "code": "KR",
        "name": "Korea",
        "nameKo": "한국",
        "tagline": "Seoul · Transport · Payments · Entry",
        "taglineKo": "서울 · 교통 · 결제 · 입국",
        "color": "#1d4e89",
        "color2": "#c0392b",
        "intro": "Incheon Airport to Seoul after dark, the rebuilt Seoul Climate Card, T-money and WOWPASS, KTX after the SRT merger, K-ETA and the ₩15,000 tax refund — official 2026/27 figures.",
        "introKo": "자정 이후 인천공항에서 서울로, 새로 바뀐 기후동행카드 단기권, T-money·WOWPASS, SRT 통합 이후 KTX, K-ETA와 ₩15,000 부가세 환급 — 2026/27 공식 수치.",
        "currency": "KRW",
        "emergency": [
            {"number": "112", "label": "Police", "labelKo": "경찰", "note": "24h", "noteKo": "24시간"},
            {"number": "119", "label": "Fire & ambulance", "labelKo": "화재·구급", "note": "24h", "noteKo": "24시간"},
            {"number": "1330", "label": "Korea Travel Hotline", "labelKo": "한국관광공사 여행안내 (24h)", "note": "24h · English, Japanese, Chinese", "noteKo": "24시간 · 영어·일본어·중국어"},
            {"number": "1339", "label": "Emergency medical advice", "labelKo": "응급의료 상담 (24h)", "note": "24h", "noteKo": "24시간"},
            {"number": "1345", "label": "Immigration Contact Center", "labelKo": "출입국·외국인 안내", "note": "visa & stay questions", "noteKo": "비자·체류 문의"},
        ],
        "compare": [
            {
                "title": "Incheon Airport → Seoul",
                "titleKo": "인천공항 → 서울",
                "headers": ["Option", "Fare", "Time", "How"],
                "headersKo": ["수단", "요금", "시간", "이용 방법"],
                "rows": [
                    ["AREX all-stop train", "₩4,750 (T1) / ₩5,350 (T2)", "59 / 66 min", "Tap T-money at the gate"],
                    ["AREX Express", "₩13,000", "43 / 51 min", "Reserved seat, own ticket"],
                    ["Late-night bus (4 routes)", "₩17,000–18,000", "after 23:30", "N6000·N6002·N6701·N6703 · 5–6 a night"],
                    ["Airport Limousine (day) 6001·6002·6015", "₩17,000", "daytime", "T1 stops 5B / 6A"],
                    ["International Taxi (flat fare)", "₩70,000–95,000 by district", "door to door", "Tolls included"],
                    ["Street taxi (meter)", "Base ₩4,800 + 20–40% at night", "meter", "Plus tolls"],
                ],
                "rowsKo": [
                    ["AREX 일반열차", "₩4,750 (T1) / ₩5,350 (T2)", "59 / 66분", "개찰구에서 T-money 태그"],
                    ["AREX 직통열차", "₩13,000", "43 / 51분", "지정좌석, 별도 승차권"],
                    ["심야버스 (4개 노선)", "₩17,000–18,000", "23:30 이후", "N6000·N6002·N6701·N6703 · 밤 5~6회"],
                    ["공항 리무진(주간) 6001·6002·6015", "₩17,000", "주간", "T1 5B / 6A 승차장"],
                    ["국제택시(정액)", "지역별 ₩70,000–95,000", "도어투도어", "통행료 포함"],
                    ["일반 택시(미터)", "기본 ₩4,800 + 야간 20~40%", "미터", "통행료 별도"],
                ],
                "note": "Checked 2026-12-21 · Incheon Airport, Seoul Metro, KFB",
                "noteKo": "2026-12-21 확인 · 인천공항공사, 서울시, 은행연합회",
            },
            {
                "title": "Seoul city fares & visitor cards",
                "titleKo": "서울 시내 요금 & 관광객 카드",
                "headers": ["Ticket", "Price", "Break-even / note"],
                "headersKo": ["승차권", "가격", "본전·메모"],
                "rows": [
                    ["Subway (transit card)", "₩1,550", "First 10 km"],
                    ["Subway single-use card", "₩1,650 + ₩500 deposit", "Deposit refunded at destination"],
                    ["City bus", "₩1,500", "Late-night bus ₩2,500"],
                    ["Climate Card 1 day", "₩5,000", "4 subway rides"],
                    ["Climate Card 2 / 3 days", "₩8,000 / ₩10,000", "6 / 7 rides"],
                    ["Climate Card 5 / 7 days", "₩15,000 / ₩20,000", "10 / 13 rides"],
                    ["Physical card", "₩3,000 one-off", "Mobile card on Android 12+"],
                    ["T-money card", "about ₩3,000–4,000", "Not on AREX Express or KTX"],
                    ["WOWPASS", "₩6,000 first card", "Prepaid + T-money; 16 currencies"],
                ],
                "rowsKo": [
                    ["지하철(교통카드)", "₩1,550", "10km까지"],
                    ["지하철 1회권", "₩1,650 + 보증금 ₩500", "도착역 발매기에서 보증금 반환"],
                    ["시내버스", "₩1,500", "심야버스 ₩2,500"],
                    ["기후동행카드 1일", "₩5,000", "지하철 4회"],
                    ["기후동행카드 2일 / 3일", "₩8,000 / ₩10,000", "6회 / 7회"],
                    ["기후동행카드 5일 / 7일", "₩15,000 / ₩20,000", "10회 / 13회"],
                    ["실물 카드", "₩3,000 (1회성)", "모바일 카드는 안드로이드 12+ 지원"],
                    ["T-money", "약 ₩3,000–4,000", "AREX 직통·KTX 사용 불가"],
                    ["WOWPASS", "첫 카드 ₩6,000", "선불결제+T-money, 16개 통화"],
                ],
                "note": "Checked 2026-12-21 · Seoul Metropolitan Government, AREX, WOWPASS",
                "noteKo": "2026-12-21 확인 · 서울시, AREX, WOWPASS",
            },
            {
                "title": "KTX, entry & tax refund",
                "titleKo": "KTX · 입국 · 부가세 환급",
                "headers": ["Item", "2026/27 figure", "Note"],
                "headersKo": ["항목", "2026/27 수치", "메모"],
                "rows": [
                    ["Seoul – Busan (standard)", "₩54,400", "Was ₩59,800 before 1 Sep 2026"],
                    ["Yongsan – GwangjuSongjeong", "₩42,000", "Was ₩46,800"],
                    ["KTX booking window", "2 months ahead, 07:00 KST", "korail.com or KORAIL+ app"],
                    ["K-ETA", "exemption extended to 31 Dec 2027", "Check your nationality"],
                    ["Visitor VAT refund", "from ₩15,000 per receipt", "Instant, downtown or airport"],
                    ["Exchange spread", "4.20% airport / 1.75% city bank / 0.5–1% Myeongdong", "Change only the first day's cash at the airport"],
                ],
                "rowsKo": [
                    ["서울–부산 (일반실)", "₩54,400", "2026년 9월 1일 전 ₩59,800"],
                    ["용산–광주송정", "₩42,000", "이전 ₩46,800"],
                    ["KTX 예매 오픈", "2개월 전 07:00(한국시간)", "korail.com 또는 KORAIL+ 앱"],
                    ["K-ETA", "면제 2027년 12월 31일까지 연장", "국적별 확인"],
                    ["관광객 부가세 환급", "영수증 1건당 ₩15,000부터", "즉시·도심·공항 환급"],
                    ["환전 스프레드", "공항 4.20% / 시내 은행 1.75% / 명동 0.5~1%", "공항에서는 첫날 쓸 만큼만"],
                ],
                "note": "Checked 2026-12-21 · Korail, K-ETA Center, Korea Customs",
                "noteKo": "2026-12-21 확인 · 코레일, K-ETA 센터, 관세청",
            },
        ],
    },
    {
        "id": "japan",
        "code": "JP",
        "name": "Japan",
        "nameKo": "일본",
        "tagline": "Tokyo · Rail · IC cards · Tax-free",
        "taglineKo": "도쿄 · 철도 · IC카드 · 면세",
        "color": "#9e2b25",
        "color2": "#1f4e79",
        "intro": "Narita and Haneda into Tokyo, the October 2026 Japan Rail Pass prices and break-even sums, Suica, PASMO and TOURIST PASMO, Visit Japan Web, and the refund-method tax-free system that began on 1 November 2026.",
        "introKo": "나리타·하네다에서 도쿄로, 2026년 10월 인상된 JR패스 가격과 손익분기, Suica·PASMO·TOURIST PASMO, Visit Japan Web, 그리고 2026년 11월 1일부터 시작된 '환급 방식' 면세.",
        "currency": "JPY",
        "emergency": [
            {"number": "110", "label": "Police", "labelKo": "경찰", "note": "24h", "noteKo": "24시간"},
            {"number": "119", "label": "Fire & ambulance", "labelKo": "화재·구급", "note": "24h", "noteKo": "24시간"},
            {"number": "118", "label": "Japan Coast Guard", "labelKo": "해상보안청", "note": "at sea", "noteKo": "해상 사고"},
            {"number": "05038162787", "display": "050-3816-2787", "label": "Japan Visitor Hotline (JNTO)", "labelKo": "일본 관광청 방문객 핫라인", "note": "24h · English, Korean, Chinese", "noteKo": "24시간 · 영어·한국어·중국어"},
        ],
        "compare": [
            {
                "title": "Narita / Haneda → Tokyo",
                "titleKo": "나리타 / 하네다 → 도쿄",
                "headers": ["Option", "Fare", "Time / note"],
                "headersKo": ["수단", "요금", "시간·메모"],
                "rows": [
                    ["Keisei Limited Express", "¥1,060", "Cheapest from Narita"],
                    ["Keisei Access Express", "¥1,280", "Through to Haneda"],
                    ["Keisei Skyliner", "¥2,580", "36 min to Nippori, 41 to Ueno"],
                    ["JR N'EX to Tokyo", "¥3,140 (¥5,200 return ticket)", "To Shinjuku / Shibuya ¥3,330"],
                    ["Limousine bus (Narita)", "¥3,100–3,600", "Direct to hotels"],
                    ["Haneda: Keikyu line to Shinagawa", "¥330", "11 min from T3"],
                    ["Haneda: Tokyo Monorail", "¥520", "13 min from T3 · to Hamamatsucho"],
                    ["Limousine bus (Haneda)", "¥1,200–1,400", "To Tokyo hotels"],
                ],
                "rowsKo": [
                    ["게이세이 보통열차", "¥1,060", "나리타 최저가"],
                    ["게이세이 액세스 특급", "¥1,280", "하네다 직통"],
                    ["게이세이 스카이라이너", "¥2,580", "닛포리 36분, 우에노 41분"],
                    ["JR N'EX 도쿄행", "¥3,140 (왕복권 ¥5,200)", "신주쿠·시부야 ¥3,330"],
                    ["리무진 버스(나리타)", "¥3,100–3,600", "호텔 방면 직행"],
                    ["하네다: 게이큐선 시나가와행", "¥330", "T3에서 11분"],
                    ["하네다: 도쿄 모노레일", "¥520", "T3에서 13분 · 하마마쓰초"],
                    ["리무진 버스(하네다)", "¥1,200–1,400", "도쿄 시내 호텔"],
                ],
                "note": "Checked 2026-12-21 · Keisei, JR East, Keikyu, Tokyo Monorail, Airport Limousine",
                "noteKo": "2026-12-21 확인 · 게이세이, JR동일본, 게이큐, 모노레일, 리무진",
            },
            {
                "title": "Japan Rail Pass vs single tickets",
                "titleKo": "JR패스 vs 단권 요금",
                "headers": ["JR Pass (adult)", "Agency (from 1 Oct 2026)", "Official online (frozen)"],
                "headersKo": ["JR패스(성인)", "해외 대행사 (2026-10-01~)", "공식 온라인 (동결)"],
                "rows": [
                    ["Ordinary 7 days", "¥53,000", "¥50,000"],
                    ["Ordinary 14 days", "¥84,000", "¥80,000"],
                    ["Ordinary 21 days", "¥105,000", "¥100,000"],
                    ["Green Car 7 days", "¥74,000", "¥70,000"],
                    ["Tokyo – Kyoto (Nozomi, smartEX)", "¥13,970 one way", "Tokyo – Shin-Osaka ¥14,520"],
                    ["Tokyo – Hiroshima (Nozomi)", "¥19,560 one way", "Tokyo – Hakata ¥23,610"],
                    ["Break-even: Tokyo → Shin-Osaka → Hakata → Tokyo", "¥53,950 in tickets", "Pass wins by ¥3,950"],
                    ["Tokyo – Kyoto return", "¥27,940 in tickets", "Pass loses by ¥22,060"],
                ],
                "rowsKo": [
                    ["보통차 7일", "¥53,000", "¥50,000"],
                    ["보통차 14일", "¥84,000", "¥80,000"],
                    ["보통차 21일", "¥105,000", "¥100,000"],
                    ["그린차 7일", "¥74,000", "¥70,000"],
                    ["도쿄–교토 (노조미, smartEX)", "편도 ¥13,970", "도쿄–신오사카 ¥14,520"],
                    ["도쿄–히로시마 (노조미)", "편도 ¥19,560", "도쿄–하카타 ¥23,610"],
                    ["손익분기: 도쿄→신오사카→하카타→도쿄", "단권 합계 ¥53,950", "패스가 ¥3,950 이득"],
                    ["도쿄–교토 왕복", "단권 합계 ¥27,940", "패스가 ¥22,060 손해"],
                ],
                "note": "Checked 2026-12-21 · JR Group, japanrailpass.net, smartEX",
                "noteKo": "2026-12-21 확인 · JR그룹, japanrailpass.net, smartEX",
            },
            {
                "title": "IC cards, tax-free & departure tax",
                "titleKo": "IC카드 · 면세 · 출국세",
                "headers": ["Item", "Rule / price", "Note"],
                "headersKo": ["항목", "규정·가격", "메모"],
                "rows": [
                    ["Suica / PASMO", "¥500 deposit · ¥1,000–10,000", "Refund = balance + deposit − ¥220"],
                    ["Welcome Suica", "¥1,000–10,000 · 28 days", "No deposit, no refund"],
                    ["Welcome Suica Mobile", "top up via Apple Pay · 180 days", "iOS app, buy before you fly"],
                    ["TOURIST PASMO", "Narita (Keisei) ¥2,000 only · 28 days", "Haneda (Keikyu) ¥1,000–10,000"],
                    ["Tax-free shopping", "from 1 Nov 2026: refund method", "Pay tax-inclusive, refund after customs"],
                    ["Tax-free minimum", "¥5,000 excl. tax per store per day", "All goods can be combined"],
                    ["Departure tax", "¥3,000 per departure", "From 1 Jul 2026 · added to ticket"],
                ],
                "rowsKo": [
                    ["Suica / PASMO", "보증금 ¥500 · ¥1,000–10,000", "환불 = 잔액 + 보증금 − ¥220"],
                    ["Welcome Suica", "¥1,000–10,000 · 28일", "보증금 없음, 환불 불가"],
                    ["Welcome Suica Mobile", "Apple Pay 충전 · 180일", "iOS 앱, 출국 전 구매"],
                    ["TOURIST PASMO", "나리타(게이세이) ¥2,000 · 28일", "하네다(게이큐) ¥1,000–10,000"],
                    ["면세 쇼핑", "2026-11-01부터 환급 방식", "세금 포함 결제 → 세관 확인 후 환급"],
                    ["면세 최소 구매", "1일 1점포 세전 ¥5,000부터", "모든 상품 합산 가능"],
                    ["출국세", "1인 ¥3,000", "2026-07-01부터 · 항공권에 포함"],
                ],
                "note": "Checked 2026-12-21 · JR East, PASMO, Japan Customs, NTA",
                "noteKo": "2026-12-21 확인 · JR동일본, PASMO, 일본 세관, 국세청",
            },
        ],
    },
    {
        "id": "thailand",
        "code": "TH",
        "name": "Thailand",
        "nameKo": "태국",
        "tagline": "Bangkok · Visas · Rail · QR payments",
        "taglineKo": "방콕 · 비자 · 철도 · QR 결제",
        "color": "#0f6b5c",
        "color2": "#b7791f",
        "intro": "The 30-day visa exemption that replaced the 60-day rule in September 2026, DTV, TDAC and the approved 450-baht fee; Airport Rail Link, BTS and MRT fares, tourist QR wallets and tourist eSIM prices.",
        "introKo": "2026년 9월 60일 무비자를 대신한 30일 무비자, DTV, TDAC과 승인된 450밧 요금, 그리고 공항철도(ARL)·BTS·MRT 요금, 관광객 QR 지갑, 관광 eSIM 가격.",
        "currency": "THB",
        "emergency": [
            {"number": "191", "label": "Police", "labelKo": "경찰", "note": "24h", "noteKo": "24시간"},
            {"number": "1155", "label": "Tourist Police", "labelKo": "관광경찰", "note": "24h · English", "noteKo": "24시간 · 영어"},
            {"number": "1669", "label": "Emergency medical service", "labelKo": "응급의료", "note": "24h", "noteKo": "24시간"},
            {"number": "112", "label": "General emergency", "labelKo": "통합 긴급번호", "note": "24h", "noteKo": "24시간"},
        ],
        "compare": [
            {
                "title": "Suvarnabhumi → Bangkok by Airport Rail Link",
                "titleKo": "수완나품 → 방콕 (공항철도 ARL)",
                "headers": ["Station", "Fare from airport", "Minutes", "Change for"],
                "headersKo": ["역", "공항 출발 요금", "소요(분)", "환승"],
                "rows": [
                    ["Lat Krabang", "15 THB", "5", "—"],
                    ["Hua Mak", "25 THB", "14", "MRT Yellow Line"],
                    ["Makkasan", "35 THB", "22", "MRT Blue Line (Phetchaburi)"],
                    ["Ratchaprarop", "40 THB", "25", "—"],
                    ["Phaya Thai", "45 THB", "26–30", "BTS Sukhumvit Line"],
                ],
                "rowsKo": [
                    ["Lat Krabang", "15 THB", "5", "—"],
                    ["Hua Mak", "25 THB", "14", "MRT 옐로라인"],
                    ["Makkasan", "35 THB", "22", "MRT 블루라인(펫차부리)"],
                    ["Ratchaprarop", "40 THB", "25", "—"],
                    ["Phaya Thai", "45 THB", "26–30", "BTS 수쿰빗 라인"],
                ],
                "note": "Checked 2026-12-21 · Thailand.go.th, ARL",
                "noteKo": "2026-12-21 확인 · Thailand.go.th, ARL",
            },
            {
                "title": "BTS & MRT: what a ride costs",
                "titleKo": "BTS · MRT 요금",
                "headers": ["Trip", "Fare", "Note"],
                "headersKo": ["구간", "요금", "메모"],
                "rows": [
                    ["BTS Siam → Chit Lom (1 stop)", "17 THB", "Single-journey card or Rabbit"],
                    ["BTS Siam → Asok", "32 THB", "Bank cards not accepted"],
                    ["BTS Siam → Saphan Taksin (river boats)", "40 THB", ""],
                    ["BTS Siam → Mo Chit (Chatuchak)", "47 THB", ""],
                    ["MRT Blue Line, 1 stop", "17 THB", "Tap a contactless Visa / Mastercard / UnionPay"],
                    ["MRT Blue Line, 6 stops", "29 THB", "Fares revised 3 Jul 2026"],
                    ["MRT Blue Line, 12+ stops", "44 THB", ""],
                ],
                "rowsKo": [
                    ["BTS 시암 → 칫롬 (1정거장)", "17 THB", "1회권 또는 Rabbit"],
                    ["BTS 시암 → 아속", "32 THB", "은행 카드 불가"],
                    ["BTS 시암 → 사판탁신 (수상버스)", "40 THB", ""],
                    ["BTS 시암 → 모칫 (짜뚜짝)", "47 THB", ""],
                    ["MRT 블루라인 1정거장", "17 THB", "컨택리스 Visa / Mastercard / UnionPay"],
                    ["MRT 블루라인 6정거장", "29 THB", "2026-07-03 개정 운임"],
                    ["MRT 블루라인 12정거장 이상", "44 THB", ""],
                ],
                "note": "Checked 2026-12-21 · BTS, MRTA, MRTA fare regulation",
                "noteKo": "2026-12-21 확인 · BTS, MRTA",
            },
            {
                "title": "Bangkok → Chiang Mai & entry rules",
                "titleKo": "방콕 → 치앙마이 · 입국 규정",
                "headers": ["Way / rule", "Fare / detail", "Time / note"],
                "headersKo": ["수단·규정", "요금·내용", "시간·메모"],
                "rows": [
                    ["Flight (DMK/BKK → CNX)", "from ฿1,300 (typical ฿3,244)", "1 h 10–1 h 25"],
                    ["Train No. 9 CNR sleeper", "฿938 upper / ฿1,038 lower", "12 h 35 · 18:40 → 07:15"],
                    ["Train No. 7 day train", "฿558", "10 h 20"],
                    ["Transport Co. bus", "฿661 or ฿771", "about 10 h 20"],
                    ["VIP 24-seat bus", "฿924", "about 9 h 30"],
                    ["30-day visa exemption", "60 countries", "From 15 Sep 2026 · 60-day revoked"],
                    ["DTV", "฿10,000 · 180 days per entry", "5-year visa · ฿500,000 funds"],
                    ["TDAC arrival card", "Free", "Online, before arrival"],
                    ["Tourist fee", "฿450 approved", "Not yet collected"],
                    ["Tourist eSIM, 8 days", "AIS ฿499 · True from ฿449 · dtac ฿299", "dtac 15 GB"],
                ],
                "rowsKo": [
                    ["항공 (DMK/BKK → CNX)", "฿1,300~ (보통 ฿3,244)", "1시간 10~25분"],
                    ["9번 CNR 침대열차", "상단 ฿938 / 하단 ฿1,038", "12시간 35분 · 18:40 → 07:15"],
                    ["7번 주간열차", "฿558", "10시간 20분"],
                    ["Transport Co. 버스", "฿661 또는 ฿771", "약 10시간 20분"],
                    ["VIP 24석 버스", "฿924", "약 9시간 30분"],
                    ["30일 무비자", "60개국", "2026-09-15부터 · 60일 폐지"],
                    ["DTV", "฿10,000 · 1회 180일", "5년 비자 · 자금 ฿500,000"],
                    ["TDAC 입국카드", "무료", "온라인, 입국 전 작성"],
                    ["관광세", "฿450 승인", "아직 징수 안 함"],
                    ["관광 eSIM 8일", "AIS ฿499 · True ฿449~ · dtac ฿299", "dtac 15GB"],
                ],
                "note": "Checked 2026-12-21 · SRT, Transport Co., TAT, Thai MFA, AOT",
                "noteKo": "2026-12-21 확인 · SRT, Transport Co., TAT, 태국 외교부, AOT",
            },
        ],
    },
    {
        "id": "europe",
        "code": "EU",
        "name": "Europe Rail",
        "nameKo": "유럽 철도",
        "tagline": "Passes · Reservations · Airport rail",
        "taglineKo": "패스 · 예약 · 공항철도",
        "color": "#7a2231",
        "color2": "#1d6f68",
        "intro": "The 33-country Global Pass after the Eurail name retired, cost per travel day, compulsory reservation fees, 2027 night trains, airport rail into four cities and event trains — from Euro Rail Notes.",
        "introKo": "Eurail 이름이 사라진 뒤의 33개국 글로벌 패스, 여행일당 비용, 필수 예약료, 2027 야간열차, 4개 도시 공항철도, 이벤트 기차 이동 — Euro Rail Notes 기준.",
        "currency": "EUR",
        "emergency": [
            {"number": "112", "label": "EU-wide emergency", "labelKo": "EU 통합 긴급번호", "note": "Police, fire, ambulance", "noteKo": "경찰·소방·구급"},
            {"number": "999", "label": "UK emergency", "labelKo": "영국 긴급번호", "note": "112 also works in the UK", "noteKo": "영국에서도 112 사용 가능"},
            {"number": "101", "label": "UK police non-emergency", "labelKo": "영국 경찰 비긴급", "note": "UK only", "noteKo": "영국 전용"},
        ],
        "compare": [
            {
                "title": "Airport rail into the city (2026 fares)",
                "titleKo": "공항철도 요금 비교 (2026)",
                "headers": ["Airport → city", "Cheapest rail", "Fare", "Fastest / other"],
                "headersKo": ["공항 → 도시", "최저가 철도", "요금", "빠른 열차·기타"],
                "rows": [
                    ["Heathrow → London", "Elizabeth line", "£14.60 · 28 min", "Heathrow Express £26 (from £10 advance) · 15 min"],
                    ["Paris CDG → Paris", "RER B", "€14 · ~30 min", "Bus €2.05"],
                    ["Schiphol → Amsterdam", "NS train", "€5.50 · 16 min", "Paper ticket +€1.60"],
                    ["Fiumicino → Rome", "FL1", "€8 · 30 min", "Leonardo Express €14 · 32 min to Termini"],
                ],
                "rowsKo": [
                    ["히스로 → 런던", "엘리자베스 라인", "£14.60 · 28분", "히스로 익스프레스 £26 (사전 £10~) · 15분"],
                    ["파리 CDG → 파리", "RER B", "€14 · 약 30분", "버스 €2.05"],
                    ["스키폴 → 암스테르담", "NS 열차", "€5.50 · 16분", "종이 승차권 +€1.60"],
                    ["피우미치노 → 로마", "FL1", "€8 · 30분", "레오나르도 익스프레스 €14 · 테르미니 32분"],
                ],
                "note": "Checked 2026-12-18 · operator published fares",
                "noteKo": "2026-12-18 확인 · 운영사 공시 요금",
            },
            {
                "title": "Global Pass 2026 (adult 2nd class, per person)",
                "titleKo": "글로벌 패스 2026 (성인 2등석, 1인)",
                "headers": ["Pass shape", "Travel days", "2nd class", "1st class"],
                "headersKo": ["패스 종류", "여행일", "2등석", "1등석"],
                "rows": [
                    ["Flexi", "4 days in 1 month", "€283", "€367"],
                    ["Flexi", "5 days in 1 month", "€318", "€413"],
                    ["Flexi", "7 days in 1 month", "€381", "€495"],
                    ["Flexi", "10 days in 2 months", "€447", "€581"],
                    ["Flexi", "15 days in 2 months", "€553", "€718"],
                    ["Continuous", "15 days", "€476", "€618"],
                    ["Continuous", "22 days", "€586", "€761"],
                    ["Continuous", "1 month", "€696", "€904"],
                    ["Continuous", "2 months", "€826", "€1,073"],
                    ["Continuous", "3 months", "€956", "€1,242"],
                ],
                "rowsKo": [
                    ["플렉시", "1개월 내 4일", "€283", "€367"],
                    ["플렉시", "1개월 내 5일", "€318", "€413"],
                    ["플렉시", "1개월 내 7일", "€381", "€495"],
                    ["플렉시", "2개월 내 10일", "€447", "€581"],
                    ["플렉시", "2개월 내 15일", "€553", "€718"],
                    ["연속", "15일", "€476", "€618"],
                    ["연속", "22일", "€586", "€761"],
                    ["연속", "1개월", "€696", "€904"],
                    ["연속", "2개월", "€826", "€1,073"],
                    ["연속", "3개월", "€956", "€1,242"],
                ],
                "note": "Checked 2026-12-15 · Interrail Global Pass price list",
                "noteKo": "2026-12-15 확인 · Interrail Global Pass 가격표",
            },
            {
                "title": "What pass holders pay: reservations & night trains",
                "titleKo": "패스 홀더 추가 요금: 예약료 · 야간열차",
                "headers": ["Train / berth", "Pass-holder fee", "Note"],
                "headersKo": ["열차·침대", "패스 홀더 요금", "메모"],
                "rows": [
                    ["Eurostar London – Paris / Brussels", "€35 (2nd) · €40 (1st)", "Every Eurostar train is compulsory"],
                    ["Eurostar London – Amsterdam", "€35 (2nd) · €43 (1st)", "Global Pass only for UK trains"],
                    ["TGV Paris – Barcelona / Milan", "€35 / €31", "TGV Lyria €29"],
                    ["AVE domestic · Frecciarossa · Intercity", "€10 · €13 · €3", "Spain, Italy"],
                    ["Nightjet seat (from)", "€34.90", "2027 Sparschiene fare"],
                    ["Nightjet couchette / Mini Cabin (from)", "€54.90", "Bedding, lockable, breakfast"],
                    ["Nightjet sleeper (from)", "€89.90", "1–3 people, made-up bed"],
                    ["Nightjet pass-holder reservation", "seat €4.90–24.90 · couchette €19.90–64.90", "sleeper €59.90–184.90"],
                    ["Deutschland-Ticket", "€63 → €66.80/month", "From 1 Jan 2027 · local & regional only"],
                ],
                "rowsKo": [
                    ["Eurostar 런던–파리/브뤼셀", "2등 €35 · 1등 €40", "모든 Eurostar 열차 예약 필수"],
                    ["Eurostar 런던–암스테르담", "2등 €35 · 1등 €43", "영국 구간은 Global Pass만"],
                    ["TGV 파리–바르셀로나/밀라노", "€35 / €31", "TGV Lyria €29"],
                    ["AVE 국내 · 프레차로사 · Intercity", "€10 · €13 · €3", "스페인, 이탈리아"],
                    ["Nightjet 좌석(최저)", "€34.90", "2027 슈파어시네 요금"],
                    ["Nightjet 쿠셰트 / 미니캐빈(최저)", "€54.90", "침구·잠금·조식 포함"],
                    ["Nightjet 슬리퍼(최저)", "€89.90", "1~3인, 침대 정비 포함"],
                    ["Nightjet 패스 홀더 예약료", "좌석 €4.90–24.90 · 쿠셰트 €19.90–64.90", "슬리퍼 €59.90–184.90"],
                    ["도이칠란트 티켓", "월 €63 → €66.80", "2027-01-01부터 · 지역·근교 열차만"],
                ],
                "note": "Checked 2026-12-15~17 · Interrail, ÖBB Nightjet, European Sleeper, DB",
                "noteKo": "2026-12-15~17 확인 · Interrail, ÖBB Nightjet, European Sleeper, DB",
            },
        ],
    },
]

# --------------------------------------------------------------------------- #
# Utilities data
# --------------------------------------------------------------------------- #

CURRENCIES = [
    {"code": "KRW", "symbol": "₩", "name": "Korean won", "nameKo": "한국 원", "perKrw": 1},
    {"code": "USD", "symbol": "$", "name": "US dollar", "nameKo": "미국 달러", "perKrw": 1342.28},
    {"code": "JPY", "symbol": "¥", "name": "Japanese yen", "nameKo": "일본 엔", "perKrw": 8.3081},
    {"code": "EUR", "symbol": "€", "name": "Euro", "nameKo": "유로", "perKrw": 1434.72},
    {"code": "THB", "symbol": "฿", "name": "Thai baht", "nameKo": "태국 밧", "perKrw": 39.30},
    {"code": "GBP", "symbol": "£", "name": "British pound", "nameKo": "영국 파운드", "perKrw": 1718.21},
    {"code": "CHF", "symbol": "Fr", "name": "Swiss franc", "nameKo": "스위스 프랑", "perKrw": 1545.60},
    {"code": "CNY", "symbol": "¥", "name": "Chinese yuan", "nameKo": "중국 위안", "perKrw": 199.72},
    {"code": "TWD", "symbol": "NT$", "name": "Taiwan dollar", "nameKo": "대만 달러", "perKrw": 40.52},
    {"code": "SGD", "symbol": "S$", "name": "Singapore dollar", "nameKo": "싱가포르 달러", "perKrw": 1031.99},
    {"code": "VND", "symbol": "₫", "name": "Vietnamese dong", "nameKo": "베트남 동", "perKrw": 0.0515},
]

DUTY_RULES = [
    {
        "id": "korea",
        "name": "Korea",
        "nameKo": "한국",
        "currency": "KRW",
        "taxRate": 10,
        "minSpend": 15000,
        "minLabel": "₩15,000 per receipt (tax incl.)",
        "minLabelKo": "영수증 1건당 ₩15,000 이상 (세금 포함)",
        "note": "10% VAT included. Refund = VAT minus the operator fee. Instant refund up to under ₩1,000,000 per receipt; goods must leave within 3 months, unopened. Tobacco excluded.",
        "noteKo": "부가세 10% 포함 가격. 환급액 = 부가세 − 환급대행 수수료. 즉시환급은 영수증당 ₩100만 미만까지, 물품은 3개월 내 미개봉 상태로 반출. 담배 제외.",
    },
    {
        "id": "japan",
        "name": "Japan",
        "nameKo": "일본",
        "currency": "JPY",
        "taxRate": 10,
        "minSpend": 5000,
        "minExclusive": True,
        "minLabel": "¥5,000 excl. tax per store per day",
        "minLabelKo": "1일 1점포 세전 ¥5,000 이상",
        "note": "Refund method since 1 Nov 2026: pay tax-inclusive, then claim at the airport BEFORE check-in (terminal or Visit Japan Web). All items on a receipt or none.",
        "noteKo": "2026-11-01부터 환급 방식: 세금 포함 결제 후 출국 당일 체크인 전에 공항 단말기 또는 Visit Japan Web으로 신청. 영수증 1건은 전부 또는 전무.",
    },
    {
        "id": "thailand",
        "name": "Thailand",
        "nameKo": "태국",
        "currency": "THB",
        "taxRate": 7,
        "minSpend": 2000,
        "minLabel": "Typical: ฿2,000 per bill, ฿5,000 total",
        "minLabelKo": "일반 기준: 영수증당 ฿2,000, 합계 ฿5,000 이상",
        "note": "7% VAT included. Look for 'VAT Refund for Tourists' shops, keep the P.P.10 form and show goods at the airport refund counter. Estimate only.",
        "noteKo": "부가세 7% 포함. 'VAT Refund for Tourists' 매장에서 P.P.10 서류를 받아 공항 환급 카운터에 물품 제시. 참고용 추정치.",
    },
]

PHRASES = {
    "korea": {
        "name": "Korean",
        "nameKo": "한국어",
        "scriptLabel": "한국어 · romanised",
        "scriptLabelKo": "한국어 · 로마자",
        "items": [
            {"cat": "basic", "local": "안녕하세요", "roman": "an-nyeong-ha-se-yo", "en": "Hello", "ko": "안녕하세요"},
            {"cat": "basic", "local": "감사합니다", "roman": "gam-sa-ham-ni-da", "en": "Thank you", "ko": "감사합니다"},
            {"cat": "basic", "local": "죄송합니다 / 실례합니다", "roman": "joe-song-ham-ni-da", "en": "Excuse me / Sorry", "ko": "죄송합니다 / 실례합니다"},
            {"cat": "basic", "local": "잘 모르겠어요", "roman": "jal mo-reu-get-seo-yo", "en": "I don't understand", "ko": "잘 모르겠어요"},
            {"cat": "shopping", "local": "이거 얼마예요?", "roman": "i-geo eol-ma-ye-yo?", "en": "How much is this?", "ko": "이거 얼마예요?"},
            {"cat": "shopping", "local": "이거 주세요", "roman": "i-geo ju-se-yo", "en": "This one, please", "ko": "이거 주세요"},
            {"cat": "shopping", "local": "카드로 할게요", "roman": "ka-deu-ro hal-ge-yo", "en": "I'll pay by card", "ko": "카드로 할게요"},
            {"cat": "transport", "local": "역이 어디예요?", "roman": "yeok-i eo-di-ye-yo?", "en": "Where is the station?", "ko": "역이 어디예요?"},
            {"cat": "transport", "local": "화장실이 어디예요?", "roman": "hwa-jang-sil-i eo-di-ye-yo?", "en": "Where is the toilet?", "ko": "화장실이 어디예요?"},
            {"cat": "transport", "local": "서울역까지 가 주세요", "roman": "seo-ul-yeok-kka-ji ga ju-se-yo", "en": "To Seoul Station, please", "ko": "서울역까지 가 주세요"},
            {"cat": "emergency", "local": "도와주세요!", "roman": "do-wa-ju-se-yo!", "en": "Help me!", "ko": "도와주세요!"},
            {"cat": "emergency", "local": "경찰을 불러 주세요", "roman": "gyeong-chal-eul bul-leo ju-se-yo", "en": "Call the police", "ko": "경찰을 불러 주세요"},
        ],
    },
    "japan": {
        "name": "Japanese",
        "nameKo": "일본어",
        "scriptLabel": "日本語 · romaji",
        "scriptLabelKo": "일본어 · 로마자",
        "items": [
            {"cat": "basic", "local": "こんにちは", "roman": "konnichiwa", "en": "Hello", "ko": "안녕하세요"},
            {"cat": "basic", "local": "ありがとうございます", "roman": "arigatou gozaimasu", "en": "Thank you", "ko": "감사합니다"},
            {"cat": "basic", "local": "すみません", "roman": "sumimasen", "en": "Excuse me / Sorry", "ko": "실례합니다 / 죄송합니다"},
            {"cat": "basic", "local": "わかりません", "roman": "wakarimasen", "en": "I don't understand", "ko": "잘 모르겠어요"},
            {"cat": "shopping", "local": "これはいくらですか？", "roman": "kore wa ikura desu ka?", "en": "How much is this?", "ko": "이거 얼마예요?"},
            {"cat": "shopping", "local": "これをください", "roman": "kore o kudasai", "en": "This one, please", "ko": "이거 주세요"},
            {"cat": "shopping", "local": "カードでお願いします", "roman": "kaado de onegai shimasu", "en": "I'll pay by card", "ko": "카드로 할게요"},
            {"cat": "shopping", "local": "免税できますか？", "roman": "menzei dekimasu ka?", "en": "Is this tax-free?", "ko": "면세 되나요?"},
            {"cat": "transport", "local": "駅はどこですか？", "roman": "eki wa doko desu ka?", "en": "Where is the station?", "ko": "역이 어디예요?"},
            {"cat": "transport", "local": "トイレはどこですか？", "roman": "toire wa doko desu ka?", "en": "Where is the toilet?", "ko": "화장실이 어디예요?"},
            {"cat": "emergency", "local": "助けてください！", "roman": "tasukete kudasai!", "en": "Help me!", "ko": "도와주세요!"},
            {"cat": "emergency", "local": "警察を呼んでください", "roman": "keisatsu o yonde kudasai", "en": "Call the police", "ko": "경찰을 불러 주세요"},
        ],
    },
    "thailand": {
        "name": "Thai",
        "nameKo": "태국어",
        "scriptLabel": "ภาษาไทย · romanised",
        "scriptLabelKo": "태국어 · 로마자",
        "items": [
            {"cat": "basic", "local": "สวัสดี", "roman": "sawatdee khrap / kha", "en": "Hello", "ko": "안녕하세요"},
            {"cat": "basic", "local": "ขอบคุณ", "roman": "khop khun khrap / kha", "en": "Thank you", "ko": "감사합니다"},
            {"cat": "basic", "local": "ขอโทษ", "roman": "kho thot", "en": "Excuse me / Sorry", "ko": "실례합니다 / 죄송합니다"},
            {"cat": "basic", "local": "ไม่เข้าใจ", "roman": "mai khao chai", "en": "I don't understand", "ko": "잘 모르겠어요"},
            {"cat": "shopping", "local": "อันนี้เท่าไหร่", "roman": "an-ni thao-rai?", "en": "How much is this?", "ko": "이거 얼마예요?"},
            {"cat": "shopping", "local": "ขออันนี้", "roman": "kho an-ni", "en": "This one, please", "ko": "이거 주세요"},
            {"cat": "shopping", "local": "จ่ายบัตรได้ไหม", "roman": "jai bat dai mai?", "en": "Can I pay by card?", "ko": "카드로 되나요?"},
            {"cat": "shopping", "local": "รับเงินสดอย่างเดียว", "roman": "rap ngoen sot yang diao", "en": "Cash only", "ko": "현금만 받아요"},
            {"cat": "transport", "local": "สถานีอยู่ที่ไหน", "roman": "sa-tha-ni yu thi-nai?", "en": "Where is the station?", "ko": "역이 어디예요?"},
            {"cat": "transport", "local": "ห้องน้ำอยู่ที่ไหน", "roman": "hong nam yu thi-nai?", "en": "Where is the toilet?", "ko": "화장실이 어디예요?"},
            {"cat": "emergency", "local": "ช่วยด้วย!", "roman": "chuai duai!", "en": "Help me!", "ko": "도와주세요!"},
            {"cat": "emergency", "local": "เรียกตำรวจ", "roman": "riak tam-ruat", "en": "Call the police", "ko": "경찰을 불러 주세요"},
        ],
    },
    "europe": {
        "name": "English (rail)",
        "nameKo": "영어 (철도)",
        "scriptLabel": "English · rail phrases",
        "scriptLabelKo": "영어 · 철도 회화",
        "items": [
            {"cat": "rail", "local": "I have a rail pass.", "roman": "", "en": "I have a rail pass.", "ko": "레일패스가 있어요."},
            {"cat": "rail", "local": "Does this pass cover this train?", "roman": "", "en": "Does this pass cover this train?", "ko": "이 열차에 패스가 적용되나요?"},
            {"cat": "rail", "local": "I need a seat reservation.", "roman": "", "en": "I need a seat reservation.", "ko": "좌석 예약이 필요해요."},
            {"cat": "rail", "local": "Is this seat reserved?", "roman": "", "en": "Is this seat reserved?", "ko": "이 좌석 예약된 자리인가요?"},
            {"cat": "rail", "local": "Which platform for …?", "roman": "", "en": "Which platform for …?", "ko": "…행은 몇 번 승강장인가요?"},
            {"cat": "rail", "local": "Is this train delayed?", "roman": "", "en": "Is this train delayed?", "ko": "이 열차 지연됐나요?"},
            {"cat": "rail", "local": "I'd like to change my ticket.", "roman": "", "en": "I'd like to change my ticket.", "ko": "승차권을 변경하고 싶어요."},
            {"cat": "rail", "local": "Is there a night train?", "roman": "", "en": "Is there a night train?", "ko": "야간열차가 있나요?"},
            {"cat": "basic", "local": "Bonjour · Merci", "roman": "French", "en": "Hello · Thank you", "ko": "안녕하세요 · 감사합니다 (프랑스어)"},
            {"cat": "basic", "local": "Hallo · Danke", "roman": "German", "en": "Hello · Thank you", "ko": "안녕하세요 · 감사합니다 (독일어)"},
            {"cat": "basic", "local": "Ciao · Grazie", "roman": "Italian", "en": "Hello · Thank you", "ko": "안녕하세요 · 감사합니다 (이탈리아어)"},
            {"cat": "basic", "local": "Hola · Gracias", "roman": "Spanish", "en": "Hello · Thank you", "ko": "안녕하세요 · 감사합니다 (스페인어)"},
        ],
    },
}

CHECKLIST = [
    {
        "id": "before",
        "title": "Before you fly",
        "titleKo": "출국 전",
        "items": [
            {"id": "passport", "en": "Passport valid 6+ months with blank pages", "ko": "여권 유효기간 6개월 이상 + 빈 사증면"},
            {"id": "visa", "en": "Visa / K-ETA / Visit Japan Web / TDAC / DTV arranged", "ko": "비자·K-ETA·Visit Japan Web·TDAC·DTV 확인"},
            {"id": "bookings", "en": "Flight & hotel confirmations saved offline", "ko": "항공·호텔 예약 확인서 오프라인 저장"},
            {"id": "insurance", "en": "Travel insurance bought and policy saved", "ko": "여행자보험 가입·증권 저장"},
            {"id": "esim", "en": "eSIM or roaming plan installed before departure", "ko": "eSIM·로밍 출국 전 설치"},
            {"id": "money", "en": "Home cash + travel card without FX fee", "ko": "현지 통화 현금 + 해외수수료 없는 카드"},
            {"id": "adapter", "en": "Plug adapter (KR/EU Type C·F, JP Type A, TH Type A·B·C)", "ko": "플러그 어댑터 (한국·유럽 C/F, 일본 A, 태국 A·B·C)"},
            {"id": "powerbank", "en": "Power bank in cabin bag, not checked", "ko": "보조배터리 기내 수하물에 넣기"},
            {"id": "medicine", "en": "Prescription medicine + copies of prescriptions", "ko": "상비약·처방약과 처방전 사본"},
            {"id": "copies", "en": "Photo copies of passport and cards", "ko": "여권·카드 사본 사진"},
        ],
    },
    {
        "id": "korea",
        "title": "Korea",
        "titleKo": "한국",
        "items": [
            {"id": "kr_card", "en": "T-money, Climate Card short-term pass or WOWPASS decided", "ko": "T-money·기후동행카드 단기권·WOWPASS 중 선택"},
            {"id": "kr_fx", "en": "Change only ₩30,000–50,000 at the airport; city bank or Myeongdong booth for the rest", "ko": "공항에서는 ₩30,000~50,000만 환전, 나머지는 시내 은행·명동 환전소"},
            {"id": "kr_ktx", "en": "KTX ticket booked when the 2-month window opens (07:00 KST, korail.com)", "ko": "KTX는 2개월 전 07:00(한국시간) korail.com에서 예매"},
            {"id": "kr_tax", "en": "Tax refund form requested at the till (from ₩15,000 per receipt)", "ko": "계산대에서 부가세 환급 서류 받기 (영수증당 ₩15,000~)"},
        ],
    },
    {
        "id": "japan",
        "title": "Japan",
        "titleKo": "일본",
        "items": [
            {"id": "jp_ic", "en": "Suica/PASMO, Welcome Suica (28 days) or TOURIST PASMO chosen", "ko": "Suica·PASMO, Welcome Suica(28일), TOURIST PASMO 결정"},
            {"id": "jp_vjw", "en": "Visit Japan Web: arrival QR + tax-refund procedure set up", "ko": "Visit Japan Web 입국 QR·면세 절차 등록"},
            {"id": "jp_refund", "en": "Tax-free procedure terminal BEFORE baggage check-in (from 1 Nov 2026)", "ko": "면세 절차는 짐 부치기 전에! (2026-11-01~)"},
            {"id": "jp_pass", "en": "JR Pass bought online (¥50,000 / 7 days) if the trip breaks even", "ko": "본전이면 JR패스 공식 온라인(7일 ¥50,000) 구매"},
            {"id": "jp_luggage", "en": "Oversized bag (160–250 cm) seat booked on smartEX; TA-Q-BIN or locker planned", "ko": "160~250cm 대형 수하물 좌석(smartEX) 예약, TA-Q-BIN·락커 계획"},
        ],
    },
    {
        "id": "thailand",
        "title": "Thailand",
        "titleKo": "태국",
        "items": [
            {"id": "th_tdac", "en": "TDAC arrival card filled in free, online", "ko": "무료 TDAC 입국카드 온라인 작성"},
            {"id": "th_rail", "en": "ARL token or contactless card; Rabbit card for BTS", "ko": "ARL 토큰·컨택리스 카드, BTS는 Rabbit 카드"},
            {"id": "th_qr", "en": "TAGTHAi Easy Pay activated in person if paying by QR", "ko": "QR 결제하려면 TAGTHAi Easy Pay 대면 활성화"},
            {"id": "th_esim", "en": "Tourist eSIM (AIS / True / dtac) — passport registered", "ko": "관광 eSIM (AIS·True·dtac) — 여권 등록 필요"},
            {"id": "th_visa", "en": "Health cover for long-stay visas (O-A THB 3M, LTR USD 50,000)", "ko": "장기체류 비자 건강보험 (O-A ฿300만, LTR $50,000)"},
        ],
    },
    {
        "id": "europe",
        "title": "Europe by rail",
        "titleKo": "유럽 철도",
        "items": [
            {"id": "eu_pass", "en": "Rail pass vs single tickets decided (cost per travel day)", "ko": "레일패스 vs 단권 결정 (여행일당 비용 계산)"},
            {"id": "eu_res", "en": "Compulsory reservations booked (Eurostar €35, TGV, AVE…)", "ko": "필수 예약 구매 (Eurostar €35, TGV, AVE 등)"},
            {"id": "eu_window", "en": "Booking window checked (Eurostar 10–11 months, Nightjet 360 days…)", "ko": "운영사별 예매 오픈 시점 확인 (Eurostar 10~11개월, Nightjet 360일)"},
            {"id": "eu_transfer", "en": "Airport transfer train chosen (Elizabeth line £14.60, RER B €14, NS €5.50, FL1 €8)", "ko": "공항철도 선택 (엘리자베스 £14.60, RER B €14, NS €5.50, FL1 €8)"},
            {"id": "eu_passcard", "en": "Railcard / BahnCard / Half Fare Card bought only if it breaks even", "ko": "Railcard·BahnCard·하프페어 카드는 본전일 때만"},
            {"id": "eu_data", "en": "EU roaming or eSIM (Airalo / Holafly) sorted", "ko": "EU 로밍·eSIM (Airalo·Holafly) 준비"},
            {"id": "eu_bags", "en": "Luggage within limit (Eurostar 85 cm to UK, 75 cm to BE/NL/DE)", "ko": "수하물 규격 확인 (Eurostar 영국 85cm, 벨기에·네덜란드·독일 75cm)"},
            {"id": "eu_dticket", "en": "Deutschland-Ticket cancelled by the 10th if not needed next month", "ko": "도이칠란트 티켓 다음 달 불필요하면 10일까지 해지"},
        ],
    },
]


# --------------------------------------------------------------------------- #
# Build
# --------------------------------------------------------------------------- #

def load_guide(sites: Path, eurorail: Path, country: str, slug: str):
    if country == "europe":
        path = eurorail / f"{slug}.md"
    else:
        path = sites / GUIDES[country]["source"] / "content" / "posts" / f"{slug}.md"
    if not path.exists():
        raise FileNotFoundError(path)
    meta, body = parse_front_matter(path.read_text(encoding="utf-8"))
    return meta, body


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sites", default="../../gh-pages-sites")
    ap.add_argument("--eurorail", default="../../github-repos/eurorailnotes/content/posts")
    ap.add_argument("--out", default="app/src/main/assets/www/data")
    args = ap.parse_args()

    sites = Path(args.sites).resolve()
    eurorail = Path(args.eurorail).resolve()
    out = Path(args.out).resolve()
    guides_dir = out / "guides"
    guides_dir.mkdir(parents=True, exist_ok=True)
    for old in guides_dir.glob("*.json"):
        old.unlink()

    index_guides = []
    per_country_count = {}

    for country in COUNTRIES:
        cid = country["id"]
        for n, slug in enumerate(GUIDES[cid]["items"]):
            meta, body = load_guide(sites, eurorail, cid, slug)
            title = meta.get("title", slug)
            summary = meta.get("description", "")
            ko_title, ko_summary = KO.get(slug, (title, summary))
            words = len(re.findall(r"[A-Za-z0-9₩¥€£฿]+", body))
            read_min = max(2, round(words / 200))
            rendered = markdown(body)
            guide = {
                "id": slug,
                "country": cid,
                "title": title,
                "titleKo": ko_title,
                "summary": summary,
                "summaryKo": ko_summary,
                "readMin": read_min,
                "checked": meta.get("date", CHECKED),
                "tags": meta.get("tags", []),
                "html": rendered,
            }
            (guides_dir / f"{slug}.json").write_text(
                json.dumps(guide, ensure_ascii=False), encoding="utf-8"
            )
            index_guides.append(
                {
                    "id": slug,
                    "country": cid,
                    "order": n,
                    "title": title,
                    "titleKo": ko_title,
                    "summary": summary,
                    "summaryKo": ko_summary,
                    "readMin": read_min,
                    "checked": meta.get("date", CHECKED),
                    "tags": meta.get("tags", [])[:4],
                }
            )
            per_country_count[cid] = per_country_count.get(cid, 0) + 1

    index = {
        "meta": {
            "appName": "Practical Travel Guide",
            "checked": CHECKED,
            "ratesUpdated": "2026-12-21",
            "ratesSource": "open.er-api.com mid-market reference (editable in app)",
            "version": "1.0.0",
            "email": "frise4u@gmail.com",
        },
        "countries": COUNTRIES,
        "guides": index_guides,
        "currencies": CURRENCIES,
        "dutyRules": DUTY_RULES,
        "phrases": PHRASES,
        "checklist": CHECKLIST,
    }
    (out / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"guides: {len(index_guides)} {per_country_count}")
    print(f"index.json: {(out / 'index.json').stat().st_size:,} bytes")
    total = sum(p.stat().st_size for p in guides_dir.glob('*.json'))
    print(f"guide files: {total:,} bytes")


if __name__ == "__main__":
    main()

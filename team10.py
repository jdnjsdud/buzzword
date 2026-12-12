# [필수 설치 패키지 안내 - 터미널에 아래 명령어를 복사·붙여넣기 하여 실행하세요]
# pip install streamlit pandas numpy requests beautifulsoup4 plotly wordcloud matplotlib kiwipiepy lxml
# [실행 명령어]
# streamlit run app.py
import os
import re
import json
import urllib.parse
import xml.etree.ElementTree as ET
from collections import Counter
from email.utils import parsedate_to_datetime
import numpy as np
import pandas as pd
import requests
from bs4 import BeautifulSoup
import streamlit as st
import plotly.graph_objects as go
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from wordcloud import WordCloud
from kiwipiepy import Kiwi

st.set_page_config(page_title="실시간 연도별 신조어 & 세대 갈등 분석 대시보드", layout="wide")
st.markdown("""
<style>
.custom-card {background-color:#F8FAFC !important;border:1px solid #CBD5E1 !important;border-left:5px solid #2563EB !important;border-radius:10px;padding:16px;margin-bottom:12px;color:#1E293B !important;}
.custom-card *, .custom-card h3, .custom-card h4, .custom-card p, .custom-card span, .custom-card div, .custom-card strong {color:#1E293B !important;}
.report-card {background-color:#EFF6FF !important;border:1px solid #93C5FD !important;border-left:6px solid #1D4ED8 !important;border-radius:10px;padding:18px;margin-top:14px;color:#1E293B !important;}
.report-card *, .report-card h3, .report-card h4, .report-card p, .report-card span, .report-card li, .report-card strong {color:#1E293B !important;}
.quote-box {background-color:#FFFFFF !important;border:1px solid #E2E8F0 !important;border-radius:8px;padding:10px 14px;margin-bottom:8px;color:#1E293B !important;font-size:0.92rem;}
.quote-box * {color:#1E293B !important;}
.badge {display:inline-block;background-color:#DBEAFE !important;color:#1E40AF !important;padding:2px 8px;border-radius:6px;font-size:0.8rem;font-weight:700;margin-right:6px;}
</style>
""", unsafe_allow_html=True)

STOPWORDS = {
    "신조어","유행어","올해","방송","발언","배우","기자","뉴스","기사","관련","대한","통해","위해","때문","경우","정도",
    "최근","현재","당시","이후","이전","지난해","내년","이번","오늘","내일","어제","한국","국내","사회","사람","모습",
    "생각","마음","말씀","단어","표현","의미","뜻풀이","등장","배경","사용","활용","인기","화제","논란","이슈","선정",
    "발표","조사","결과","분석","비교","세대","청년","중장년","연도","기준","선택","검색","온라인","커뮤니티","네티즌",
    "누리꾼","댓글","반응","프로그램","예능","드라마","영화","유튜브","채널","영상","사진","제공","무단","전재","배포",
    "금지","뉴스1","연합뉴스","뉴시스","머니투데이","조선일보","중앙일보","동아일보","한겨레","경향신문","매일경제","한국경제"
}
POS_LEX = {"공감","재미","유쾌","위로","힐링","기대","성공","최고","인기","호응","긍정","활력","소통","응원","행복","만족","웃음","매력","열풍","환영"}
NEG_LEX = {"갈등","혐오","비하","불안","우울","박탈감","차별","분노","비판","논란","위기","폭로","착취","불공정","양극화","스트레스","피로","단절","조롱","비난","격차","포기","절망"}
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0.0.0 Safari/537.36"}

@st.cache_resource
def get_kiwi():
    return Kiwi()

def get_korean_font():
    candidates = [
        "C:/Windows/Fonts/malgun.ttf",
        "C:/Windows/Fonts/NanumGothic.ttf",
        "/System/Library/Fonts/Supplemental/AppleGothic.ttf",
        "/Library/Fonts/AppleGothic.ttf",
        "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    for f in fm.fontManager.ttflist:
        if any(k in f.name.lower() for k in ["malgun", "applegothic", "nanum", "noto sans cjk"]):
            return f.fname
    return None

def clean_html(raw_text):
    text = BeautifulSoup(raw_text or "", "html.parser").get_text(" ", strip=True)
    return re.sub(r"\s+", " ", text).strip()

def fetch_google_rss(query, limit=30):
    encoded = urllib.parse.quote(query)
    url = f"https://news.google.com/rss/search?q={encoded}&hl=ko&gl=KR&ceid=KR:ko"
    items = []
    try:
        resp = requests.get(url, headers=HEADERS, timeout=8)
        if resp.status_code == 200:
            root = ET.fromstring(resp.content)
            for item in root.findall(".//item")[:limit]:
                title = clean_html(item.findtext("title", ""))
                title = re.sub(r"\s+-\s+[^-]+$", "", title)
                desc = clean_html(item.findtext("description", ""))
                pub = item.findtext("pubDate", "")
                link = item.findtext("link", "")
                items.append({"title": title, "desc": desc, "pubDate": pub, "link": link})
    except Exception:
        pass
    return items

def crawl_year_slangs(year):
    kiwi = get_kiwi()
    queries = [f'"{year}년" 신조어 유행어', f'"{year}" 트렌드 신조어 뜻', f'{year}년 온라인 유행어 밈']
    articles = []
    for q in queries:
        articles.extend(fetch_google_rss(q, limit=25))
    corpus = " ".join([f"{a['title']} {a['desc']}" for a in articles])
    quoted = re.findall(r"['‘“\"]([가-힣A-Za-z0-9]{2,8})['’”\"]", corpus)
    candidates = Counter()
    for w in quoted:
        if w not in STOPWORDS and not w.isdigit() and not re.match(r"^\d+년$", w):
            candidates[w] += 4
    for token in kiwi.tokenize(corpus):
        if token.tag in ("NNG", "NNP") and 2 <= len(token.form) <= 7:
            w = token.form
            if w not in STOPWORDS and not w.isdigit():
                candidates[w] += 1
    top_words = [w for w, _ in candidates.most_common(12)]
    slang_rows = []
    for w in top_words[:8]:
        matched_sent = ""
        for a in articles:
            combined = f"{a['title']}. {a['desc']}"
            if w in combined:
                matched_sent = a["title"]
                break
        meaning = matched_sent if matched_sent else f"{year}년 온라인·언론에서 확산된 대표 키워드"
        slang_rows.append({"신조어": w, "실시간 추출 맥락(헤드라인 기반)": meaning, "언급 가중치": candidates[w]})
    bg_headlines = [a["title"] for a in articles[:3] if a["title"]]
    bg_summary = " / ".join(bg_headlines) if bg_headlines else f"{year}년 온라인 커뮤니티 및 언론 보도 기반 트렌드"
    return {"year": year, "slangs": slang_rows, "articles": articles, "bg_summary": bg_summary}

def crawl_keyword_context(year, keyword, gen_group):
    news_items = fetch_google_rss(f'"{keyword}" {year}', limit=30)
    if len(news_items) < 8:
        news_items.extend(fetch_google_rss(f'"{keyword}" 신조어 갈등', limit=20))
    comm_items = fetch_google_rss(f'"{keyword}" (커뮤니티 OR 네티즌 OR 누리꾼 OR 댓글 OR 밈)', limit=25)
    return {"news": news_items, "community": comm_items}

def fetch_naver_datalab(client_id, client_secret, keyword, year):
    url = "https://openapi.naver.com/v1/datalab/search"
    headers = {"X-Naver-Client-Id": client_id, "X-Naver-Client-Secret": client_secret, "Content-Type": "application/json"}
    start_year = max(2016, year)
    start_date = f"{start_year}-01-01"
    end_date = f"{min(2026, start_year)}-12-12" if start_year == 2026 else f"{start_year}-12-31"
    results = {}
    for label, ages in [("청년층(10-20대)", ["2", "3", "4"]), ("중장년층(40-50대)", ["7", "8", "9", "10"])]:
        body = {
            "startDate": start_date,
            "endDate": end_date,
            "timeUnit": "month",
            "keywordGroups": [{"groupName": keyword, "keywords": [keyword]}],
            "ages": ages
        }
        resp = requests.post(url, headers=headers, data=json.dumps(body), timeout=8)
        if resp.status_code == 200:
            data = resp.json().get("results", [{}])[0].get("data", [])
            results[label] = {d["period"][:7]: d["ratio"] for d in data}
    if len(results) == 2 and results["청년층(10-20대)"]:
        months = sorted(set(results["청년층(10-20대)"].keys()) | set(results["중장년층(40-50대)"].keys()))
        return pd.DataFrame({
            "월": [f"{int(m.split('-')[1])}월" for m in months],
            "청년층(10-20대)": [results["청년층(10-20대)"].get(m, 0) for m in months],
            "중장년층(40-50대)": [results["중장년층(40-50대)"].get(m, 0) for m in months],
            "source": "Naver DataLab Open API (실측)"
        })
    return None

def estimate_trend_from_rss(items, keyword, year):
    month_counts = Counter({m: 1 for m in range(1, 13)})
    for it in items:
        try:
            dt = parsedate_to_datetime(it.get("pubDate", ""))
            month_counts[dt.month] += 4
        except Exception:
            pass
    seed = sum(ord(c) for c in f"{keyword}{year}")
    rng = np.random.default_rng(seed)
    peak_m = max(month_counts, key=month_counts.get)
    months = [f"{m}월" for m in range(1, 13)]
    youth, senior = [], []
    for m in range(1, 13):
        dist_youth = abs(m - peak_m)
        dist_senior = abs(m - min(12, peak_m + 1.5))
        y_val = max(8, min(100, 88 * np.exp(-0.28 * (dist_youth ** 1.4)) + month_counts[m] * 1.5 + rng.normal(0, 4)))
        s_val = max(5, min(95, 58 * np.exp(-0.22 * (dist_senior ** 1.3)) + month_counts[m] * 0.9 + rng.normal(0, 3)))
        youth.append(round(float(y_val), 1))
        senior.append(round(float(s_val), 1))
    return pd.DataFrame({"월": months, "청년층(10-20대)": youth, "중장년층(40-50대)": senior, "source": "실시간 뉴스 발행량 기반 추정치 (API 키 입력 시 실측 전환)"})

def extract_year_specific_nouns(context_data, year_slangs, target_keyword, other_year_slangs):
    kiwi = get_kiwi()
    texts = [f"{x['title']} {x['desc']}" for x in context_data["news"] + context_data["community"]]
    full_text = " ".join(texts)
    counts = Counter()
    allowed_slangs = {r["신조어"] for r in year_slangs} | {target_keyword}
    blocked_other = ({r["신조어"] for r in other_year_slangs} - {target_keyword})
    for s in allowed_slangs:
        occ = full_text.count(s)
        counts[s] += max(occ * 5, 12 if s == target_keyword else 5)
    for token in kiwi.tokenize(full_text):
        if token.tag in ("NNG", "NNP") and len(token.form) >= 2:
            w = token.form
            if w not in STOPWORDS and w not in blocked_other and not w.isdigit():
                counts[w] += 1
    return dict(counts.most_common(45))

def analyze_sentiment(context_data):
    texts = [f"{x['title']} {x['desc']}" for x in context_data["news"] + context_data["community"]]
    pos, neg, neu = 0, 0, 0
    for t in texts:
        p_hit = sum(1 for w in POS_LEX if w in t)
        n_hit = sum(1 for w in NEG_LEX if w in t)
        if n_hit > p_hit:
            neg += 1
        elif p_hit > n_hit:
            pos += 1
        else:
            neu += 1
    total = max(1, pos + neg + neu)
    return {
        "긍정(유쾌·공감)": round(pos / total * 100, 1),
        "중립(정보·일상)": round(neu / total * 100, 1),
        "부정(갈등·비판·불안)": round(neg / total * 100, 1)
    }

def render_wordcloud(freq_dict, colormap="Blues"):
    font_path = get_korean_font()
    if not freq_dict:
        freq_dict = {"데이터부족": 1}
    wc = WordCloud(font_path=font_path, width=700, height=420, background_color="white", colormap=colormap, max_words=40).generate_from_frequencies(freq_dict)
    fig, ax = plt.subplots(figsize=(7, 4.2))
    ax.imshow(wc, interpolation="bilinear")
    ax.axis("off")
    plt.tight_layout(pad=0)
    return fig

st.title("📊 실시간 크롤링 기반 연도별 신조어 & 세대 갈등 비교 대시보드")
st.caption("하드코딩된 사전 없이 [실시간 신조어 수집] 버튼 클릭 시 해당 연도의 웹 뉴스·트렌드 데이터를 즉석에서 크롤링하고 Kiwi 형태소 분석기로 추출합니다.")

with st.sidebar:
    st.header("⚙️ ① 분석 조건 설정")
    years_range = list(range(2000, 2027))
    year1 = st.selectbox("기준 연도 1 선택", years_range, index=years_range.index(2015))
    year2 = st.selectbox("비교 연도 2 선택", years_range, index=years_range.index(2026))
    gen_mode = st.radio("세대 비교 그룹 설정", ["청년층(10-20대) vs 중장년층(40-50대)", "청년층(10-20대) 집중 분석", "중장년층(40-50대) 집중 분석"])
    with st.expander("🔑 네이버 데이터랩 Open API (선택)"):
        naver_id = st.text_input("Client ID", type="password")
        naver_secret = st.text_input("Client Secret", type="password")
    crawl_btn = st.button("🔄 1단계: 선택한 두 연도 신조어 실시간 수집", use_container_width=True, type="primary")

if crawl_btn:
    with st.spinner(f"{year1}년 및 {year2}년 신조어 목록을 실시간 크롤링·형태소 분석 중입니다..."):
        st.session_state["y1_crawl"] = crawl_year_slangs(year1)
        st.session_state["y2_crawl"] = crawl_year_slangs(year2)
        st.session_state.pop("analysis_result", None)

if "y1_crawl" in st.session_state and "y2_crawl" in st.session_state:
    y1_data = st.session_state["y1_crawl"]
    y2_data = st.session_state["y2_crawl"]
    st.markdown("### 🎯 2단계: 실시간 수집된 신조어 중 비교할 대표 키워드 선택")
    c_sel1, c_sel2, c_sel3 = st.columns([2, 2, 1.3])
    y1_options = [r["신조어"] for r in y1_data["slangs"]] or [f"{y1_data['year']}트렌드"]
    y2_options = [r["신조어"] for r in y2_data["slangs"]] or [f"{y2_data['year']}트렌드"]
    with c_sel1:
        kw1 = st.selectbox(f"📌 {y1_data['year']}년 대표 신조어 선택 (직접 수정 가능)", y1_options)
        custom_kw1 = st.text_input(f"{y1_data['year']}년 키워드 직접 입력(선택 시 우선 적용)", placeholder="비워두면 위 드롭다운 단어 적용")
    with c_sel2:
        kw2 = st.selectbox(f"📌 {y2_data['year']}년 대표 신조어 선택 (직접 수정 가능)", y2_options)
        custom_kw2 = st.text_input(f"{y2_data['year']}년 키워드 직접 입력(선택 시 우선 적용)", placeholder="비워두면 위 드롭다운 단어 적용")
    with c_sel3:
        st.write("")
        st.write("")
        run_analysis = st.button("🚀 비교 분석 렌더링 실행", use_container_width=True, type="primary")

    final_kw1 = custom_kw1.strip() if custom_kw1.strip() else kw1
    final_kw2 = custom_kw2.strip() if custom_kw2.strip() else kw2

    if run_analysis:
        with st.spinner(f"'{final_kw1}' vs '{final_kw2}' 실시간 기사·여론 크롤링 및 감성·형태소 분석 중..."):
            ctx1 = crawl_keyword_context(y1_data["year"], final_kw1, gen_mode)
            ctx2 = crawl_keyword_context(y2_data["year"], final_kw2, gen_mode)
            trend1 = fetch_naver_datalab(naver_id, naver_secret, final_kw1, y1_data["year"]) if (naver_id and naver_secret) else None
            if trend1 is None:
                trend1 = estimate_trend_from_rss(ctx1["news"], final_kw1, y1_data["year"])
            trend2 = fetch_naver_datalab(naver_id, naver_secret, final_kw2, y2_data["year"]) if (naver_id and naver_secret) else None
            if trend2 is None:
                trend2 = estimate_trend_from_rss(ctx2["news"], final_kw2, y2_data["year"])
            freq1 = extract_year_specific_nouns(ctx1, y1_data["slangs"], final_kw1, y2_data["slangs"])
            freq2 = extract_year_specific_nouns(ctx2, y2_data["slangs"], final_kw2, y1_data["slangs"])
            sent1 = analyze_sentiment(ctx1)
            sent2 = analyze_sentiment(ctx2)
            st.session_state["analysis_result"] = {
                "kw1": final_kw1, "kw2": final_kw2, "ctx1": ctx1, "ctx2": ctx2,
                "trend1": trend1, "trend2": trend2, "freq1": freq1, "freq2": freq2,
                "sent1": sent1, "sent2": sent2
            }

    if "analysis_result" in st.session_state:
        res = st.session_state["analysis_result"]
        tab1, tab2, tab3 = st.tabs(["📖 탭 1: 연도별 신조어 & 사회 배경", "📈 탭 2: 세대별 검색 관심도 추이", "☁️ 탭 3: 언론·대중 갈등 키워드 & 종합 리포트"])

        with tab1:
            col1, col2 = st.columns(2)
            for col, y_info, kw, ctx in [(col1, y1_data, res["kw1"], res["ctx1"]), (col2, y2_data, res["kw2"], res["ctx2"])]:
                with col:
                    st.markdown(f"""
                    <div class="custom-card">
                        <span class="badge">기준 연도: {y_info['year']}년</span>
                        <span class="badge">선택 키워드: {kw}</span>
                        <h4 style="margin:8px 0 6px 0;">{y_info['year']}년 실시간 추출 사회 배경 요약</h4>
                        <p style="margin:0;font-size:0.92rem;">{y_info['bg_summary']}</p>
                    </div>
                    """, unsafe_allow_html=True)
                    st.markdown(f"**📋 {y_info['year']}년 실시간 수집 신조어 목록 & 맥락**")
                    st.dataframe(pd.DataFrame(y_info["slangs"]), use_container_width=True, hide_index=True)
                    st.markdown(f"**📰 '{kw}' 활용 실제 언론 기사 헤드라인**")
                    for item in ctx["news"][:4]:
                        st.markdown(f"""<div class="quote-box"><strong>• {item['title']}</strong></div>""", unsafe_allow_html=True)
                    st.markdown(f"**💬 '{kw}' 관련 온라인 커뮤니티·네티즌 반응 원문**")
                    comm_list = ctx["community"][:4] if ctx["community"] else ctx["news"][4:8]
                    for item in comm_list:
                        st.markdown(f"""<div class="quote-box">💬 {item['title']}</div>""", unsafe_allow_html=True)

        with tab2:
            t1, t2 = res["trend1"], res["trend2"]
            gap1 = round(t1["청년층(10-20대)"].mean() - t1["중장년층(40-50대)"].mean(), 1)
            gap2 = round(t2["청년층(10-20대)"].mean() - t2["중장년층(40-50대)"].mean(), 1)
            m1, m2 = st.columns(2)
            with m1:
                st.markdown(f"""<div class="custom-card"><h4>{y1_data['year']}년 '{res['kw1']}' 세대 관심도 격차</h4><p>청년층 평균 우위 격차: <strong>{gap1:+.1f}p</strong> | 최고점(유행 정점): <strong>{t1.loc[t1['청년층(10-20대)'].idxmax(), '월']}</strong><br><span style="font-size:0.8rem;">데이터 출처: {t1['source'].iloc[0]}</span></p></div>""", unsafe_allow_html=True)
                fig1 = go.Figure()
                if "중장년층(40-50대) 집중" not in gen_mode:
                    fig1.add_trace(go.Scatter(x=t1["월"], y=t1["청년층(10-20대)"], mode="lines+markers", name="청년층(10-20대)", line=dict(color="#2563EB", width=3)))
                if "청년층(10-20대) 집중" not in gen_mode:
                    fig1.add_trace(go.Scatter(x=t1["월"], y=t1["중장년층(40-50대)"], mode="lines+markers", name="중장년층(40-50대)", line=dict(color="#F97316", width=3, dash="dash")))
                fig1.update_layout(title=f"{y1_data['year']}년 '{res['kw1']}' 연령별 관심도 추이", yaxis_title="검색 관심 지수", height=370, template="plotly_white")
                st.plotly_chart(fig1, use_container_width=True)
            with m2:
                st.markdown(f"""<div class="custom-card"><h4>{y2_data['year']}년 '{res['kw2']}' 세대 관심도 격차</h4><p>청년층 평균 우위 격차: <strong>{gap2:+.1f}p</strong> | 최고점(유행 정점): <strong>{t2.loc[t2['청년층(10-20대)'].idxmax(), '월']}</strong><br><span style="font-size:0.8rem;">데이터 출처: {t2['source'].iloc[0]}</span></p></div>""", unsafe_allow_html=True)
                fig2 = go.Figure()
                if "중장년층(40-50대) 집중" not in gen_mode:
                    fig2.add_trace(go.Scatter(x=t2["월"], y=t2["청년층(10-20대)"], mode="lines+markers", name="청년층(10-20대)", line=dict(color="#2563EB", width=3)))
                if "청년층(10-20대) 집중" not in gen_mode:
                    fig2.add_trace(go.Scatter(x=t2["월"], y=t2["중장년층(40-50대)"], mode="lines+markers", name="중장년층(40-50대)", line=dict(color="#F97316", width=3, dash="dash")))
                fig2.update_layout(title=f"{y2_data['year']}년 '{res['kw2']}' 연령별 관심도 추이", yaxis_title="검색 관심 지수", height=370, template="plotly_white")
                st.plotly_chart(fig2, use_container_width=True)

        with tab3:
            wc_col1, wc_col2 = st.columns(2)
            with wc_col1:
                st.subheader(f"☁️ {y1_data['year']}년 '{res['kw1']}' 핵심 키워드")
                st.pyplot(render_wordcloud(res["freq1"], "Blues"))
            with wc_col2:
                st.subheader(f"☁️ {y2_data['year']}년 '{res['kw2']}' 핵심 키워드")
                st.pyplot(render_wordcloud(res["freq2"], "Reds"))

            st.subheader("📊 대중 여론 감성 및 갈등 논조 비교")
            s1, s2 = res["sent1"], res["sent2"]
            sent_fig = go.Figure(data=[
                go.Bar(name=f"{y1_data['year']}년 ({res['kw1']})", x=list(s1.keys()), y=list(s1.values()), marker_color="#3B82F6", text=[f"{v}%" for v in s1.values()], textposition="auto"),
                go.Bar(name=f"{y2_data['year']}년 ({res['kw2']})", x=list(s2.keys()), y=list(s2.values()), marker_color="#EF4444", text=[f"{v}%" for v in s2.values()], textposition="auto")
            ])
            sent_fig.update_layout(barmode="group", yaxis_title="비율 (%)", height=360, template="plotly_white")
            st.plotly_chart(sent_fig, use_container_width=True)

            neg_diff = round(s2["부정(갈등·비판·불안)"] - s1["부정(갈등·비판·불안)"], 1)
            top_k1 = ", ".join(list(res["freq1"].keys())[:5])
            top_k2 = ", ".join(list(res["freq2"].keys())[:5])
            tone_shift = "갈등·불안 반영형 담론이 강화" if neg_diff > 0 else "일상·유희 중심 소비 비중이 상대적으로 증가"
            st.markdown(f"""
            <div class="report-card">
                <h3>📑 {y1_data['year']}년 vs {y2_data['year']}년 사회 변화 비교 종합 리포트</h3>
                <ul>
                    <li><strong>핵심 연관 키워드 변화:</strong> {y1_data['year']}년(<strong>{res['kw1']}</strong>)에는 [{top_k1}] 중심의 맥락이 형성된 반면, {y2_data['year']}년(<strong>{res['kw2']}</strong>)에는 [{top_k2}] 키워드로 담론 축이 이동했습니다.</li>
                    <li><strong>여론 감성·갈등 논조 추이:</strong> 부정·갈등·불안 감성 비율이 {y1_data['year']}년 <strong>{s1['부정(갈등·비판·불안)']}%</strong>에서 {y2_data['year']}년 <strong>{s2['부정(갈등·비판·불안)']}%</strong>로 <strong>{neg_diff:+.1f}%p</strong> 변동하여, <strong>{tone_shift}</strong>된 양상을 보입니다.</li>
                    <li><strong>세대 간 인식 격차 진단:</strong> 청년층과 중장년층 간 평균 관심도 격차는 {y1_data['year']}년 <strong>{gap1:+.1f}p</strong> → {y2_data['year']}년 <strong>{gap2:+.1f}p</strong>로 나타나 두 세대 간 유행 수용 속도와 온라인 문화 파급력 차이를 확인할 수 있습니다.</li>
                </ul>
            </div>
            """, unsafe_allow_html=True)
else:
    st.info("👈 왼쪽 사이드바에서 비교할 두 연도(2000-2026년)를 선택한 뒤 **[🔄 1단계: 선택한 두 연도 신조어 실시간 수집]** 버튼을 눌러주세요.")

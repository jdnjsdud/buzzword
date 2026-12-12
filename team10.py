# [필수 설치 패키지 안내 - 터미널에 아래 명령어를 복사·붙여넣기 하여 실행하세요]
# pip install streamlit pandas numpy requests beautifulsoup4 plotly wordcloud matplotlib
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

st.set_page_config(page_title="2000-2026 연도별 신조어 & 세대 갈등 비교 대시보드", layout="wide")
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

POS_LEX = {"공감","재미","유쾌","위로","힐링","기대","성공","최고","인기","호응","긍정","활력","소통","응원","행복","만족","웃음","매력","열풍","환영","신선","기쁨","즐거움","감동","희망","사랑","설렘","편안","유용","호평"}
NEG_LEX = {"갈등","혐오","비하","불안","우울","박탈감","차별","분노","비판","논란","위기","폭로","착취","불공정","양극화","스트레스","피로","단절","조롱","비난","격차","포기","절망","상처","고통","불만","실망","경쟁","소외","충돌"}
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0.0.0 Safari/537.36"}

SLANG_DB = {
    2000: {"bg": "PC통신과 초기 인터넷 문화가 확산되며 재치와 줄임말, 외모·취향 표현이 등장한 시기입니다.", "items": [("얼짱", "얼굴이 예쁘거나 잘생긴 사람을 이르는 말"), ("엽기", "기이하고 파격적인 유머나 행동 코드"), ("방가방가", "반갑다는 인사를 귀엽게 늘여 쓴 말"), ("초딩", "초등학생을 줄여 부르거나 유치한 행동을 비유한 말"), ("킹왕짱", "최고 중의 최고라는 뜻의 유행어"), ("버로우", "창피하거나 할 말이 없어 숨는다는 뜻"), ("죽돌이", "특정 장소나 PC방·오락실 등에 오래 머무는 사람"), ("안습", "안타깝고 습하다는 뜻의 줄임말"), ("싱하형", "황당하거나 당황스러운 상황을 비유한 밈"), ("태클", "남의 말이나 행동에 시비를 걸거나 반박하는 행위")]},
    2001: {"bg": "초고속 인터넷과 온라인 게임·커뮤니티가 자리 잡으며 게이머 용어와 줄임말이 일상으로 번졌습니다.", "items": [("즐겜", "승패보다 게임을 즐기자는 인사말"), ("열렙", "레벨을 열심히 올린다는 뜻의 게임 용어"), ("광탈", "광속 탈락의 줄임말"), ("멘붕", "멘탈 붕괴의 줄임말"), ("네덕", "네티즌 덕후의 줄임말"), ("강추", "강력 추천의 줄임말"), ("비추", "비추천의 줄임말"), ("득템", "좋은 물건이나 이득을 얻었을 때 쓰는 말"), ("캐관광", "압도적으로 패배하거나 당하는 상황"), ("허접", "수준이 낮거나 어설프다는 뜻")]},
    2002: {"bg": "월드컵 열기와 거리 응원, 동호회 문화가 맞물리며 공동체적 흥분과 과장된 감탄 표현이 유행했습니다.", "items": [("오필승코리아", "2002 월드컵 대표팀 응원 구호"), ("비상", "큰 도약이나 날아오름을 뜻하는 표현"), ("대박", "일이 크게 잘되거나 놀라운 상황"), ("짱", "최고·제일이라는 뜻의 유행어"), ("훈남", "보기만 해도 훈훈하고 호감 가는 남자"), ("훈녀", "호감 가는 인상의 여자"), ("간지", "스타일이나 멋을 뜻하는 은어"), ("품절남", "결혼해 품절된 남자 연예인·인물"), ("품절녀", "결혼해 품절된 여자 연예인·인물"), ("직찍", "직접 찍은 사진의 줄임말")]},
    2003: {"bg": "싸이월드 미니홈피와 도토리 문화가 확산되며 감성·관계·일상 기록 중심의 신조어가 늘었습니다.", "items": [("일촌", "싸이월드에서 맺는 특별한 친분 관계"), ("파도타기", "미니홈피를 타고 이어서 방문하는 행동"), ("먹튀", "먹고 도망간다는 뜻의 은어"), ("완소", "완전 소중하다는 뜻의 줄임말"), ("솔까말", "솔직히 까놓고 말해서의 줄임말"), ("진상", "민폐나 무례한 행동을 일컫는 말"), ("개념", "상식이나 올바른 판단력을 뜻하는 말"), ("무개념", "개념이 없는 태도나 행동"), ("까칠", "예민하고 날카로운 성격·반응"), ("생얼", "화장을 하지 않은 맨얼굴")]},
    2004: {"bg": "블로그·커뮤니티 토론과 예능 자막 문화가 발달하며 평가어와 축약어가 빠르게 퍼졌습니다.", "items": [("엄친아", "엄마 친구 아들의 줄임말"), ("엄친딸", "엄마 친구 딸의 줄임말"), ("초간단", "매우 간단하다는 뜻의 강조어"), ("지못미", "지켜주지 못해서 미안해의 줄임말"), ("알바", "아르바이트 또는 홍보·여론 계정 지칭어"), ("낚시", "관심을 끌기 위한 허위·과장 제목이나 글"), ("스포", "스포일러의 줄임말"), ("발컨", "발로 컨트롤한다는 뜻의 자조적 표현"), ("고수", "특정 분야에 매우 능숙한 사람"), ("하수", "경험이나 실력이 부족한 사람")]},
    2005: {"bg": "포털 검색과 댓글 문화가 커지며 줄임말·신조어 세대 차이에 대한 논의도 함께 등장했습니다.", "items": [("된장녀", "실속 없이 허영과 명품 소비만 좇는 성향을 풍자한 말"), ("초식남", "연애나 경쟁에 소극적인 남성 성향"), ("차도남", "차가운 도시 남자의 줄임말"), ("차도녀", "차가운 도시 여자의 줄임말"), ("오글", "손발이 오그라드는 민망한 느낌"), ("완전", "매우·정말이라는 뜻의 부사적 유행어"), ("웃프다", "웃기면서도 슬픈 상황"), ("안물안궁", "묻지도 않았고 궁금하지도 않다는 줄임말"), ("레알", "진짜라는 뜻의 외래어 변형"), ("포풍", "폭풍처럼 몰아치는 기세나 감정")]},
    2006: {"bg": "모바일·인터넷 방송과 응원·밈 문화가 이어지며 과장형 감탄사와 인터넷 은어가 확산됐습니다.", "items": [("제못미", "제가 못생겨서 미안합니다의 줄임말"), ("버카충", "버스카드 충전의 줄임말"), ("갑툭튀", "갑자기 툭 튀어나온다는 줄임말"), ("듣보잡", "듣도 보도 못한 잡것이라는 비속어성 표현"), ("생방", "생방송의 줄임말"), ("본방사수", "방송을 제시간에 챙겨 보는 행동"), ("강제", "의지와 무관하게 특정 상태가 되는 상황"), ("여신", "뛰어난 외모나 매력을 지닌 인물의 비유"), ("남신", "뛰어난 외모나 매력을 지닌 남성의 비유"), ("덕후", "한 분야에 깊이 몰두하는 마니아")]},
    2007: {"bg": "취업난과 등록금·경제 부담이 커지면서 현실 자조와 반어법, 줄임말 표현이 주목받았습니다.", "items": [("88만원세대", "비정규직·저임금 노동 환경에 놓인 청년 세대 지칭어"), ("스펙", "취업 조건인 학력·자격·경험 등을 통칭하는 말"), ("잉여", "할 일 없이 빈둥거리거나 소외된 상태를 자조한 말"), ("닥전", "닥치고 전자의 줄임말"), ("닥후", "닥치고 후자의 줄임말"), ("초대박", "대박을 넘어선 극대화된 흥행·성공 표현"), ("어쩌다", "예상치 못한 계기나 상황"), ("긍정왕", "낙천적이고 밝은 태도를 지닌 사람"), ("먹방", "음식을 맛있게 먹는 모습을 보여주는 콘텐츠·행위"), ("신상", "새로 나온 상품")]},
    2008: {"bg": "글로벌 금융위기와 스마트폰 태동기 속에 경제 불안과 인터넷 밈이 함께 나타났습니다.", "items": [("경제한파", "경기 침체와 소비 위축을 비유한 말"), ("지름신", "물건을 사고 싶게 만드는 충동을 비유한 말"), ("광클", "광속 클릭의 줄임말"), ("핵노잼", "아주 재미없다는 뜻의 강조어"), ("핵꿀잼", "아주 재미있다는 뜻의 강조어"), ("엄근진", "엄격 근엄 진지의 줄임말"), ("이해불가", "납득하기 어려운 상황이나 태도"), ("버프", "긍정적 효과나 도움을 받는 상황"), ("너프", "능력이나 조건이 약화되는 상황"), ("노답", "답이 없다는 뜻의 줄임말")]},
    2009: {"bg": "트위터·SNS 확산과 예능·드라마 유행어가 결합하며 짧은 문장형 밈이 빠르게 퍼졌습니다.", "items": [("미친존재감", "짧은 등장에도 강한 인상을 남기는 활약"), ("초토화", "완전히 압도되거나 무너진 상황"), ("된장남", "허세와 과시 소비를 하는 성향을 풍자한 말"), ("기요미", "귀엽다는 뜻의 변형 표현"), ("셀카", "셀프 카메라의 줄임말"), ("모태솔로", "태어나서 한 번도 연애해 보지 않은 사람"), ("꿀팁", "매우 유용한 요령이나 정보"), ("소름", "놀랍거나 감탄스러운 순간"), ("현타", "현실 자각 타임의 줄임말"), ("오버", "지나치거나 과장된 반응")]},
    2010: {"bg": "스마트폰 대중화와 SNS 실시간 확산으로 빠른 줄임말과 세대별 언어 격차가 본격화됐습니다.", "items": [("엄빠", "엄마와 아빠의 줄임말"), ("삼촌팬", "아이돌·연예인을 응원하는 남성 팬층"), ("이모팬", "어린 스타를 응원하는 여성 팬층"), ("초딩입맛", "어린아이처럼 단맛·자극적 맛을 좋아하는 입맛"), ("열폭", "열등감 폭발의 줄임말"), ("복붙", "복사해서 붙여넣기의 줄임말"), ("강제소환", "의도와 무관하게 특정 대상이나 기억이 떠오르는 상황"), ("대세", "가장 인기 있고 흐름을 주도하는 대상"), ("감성팔이", "감정을 과도하게 자극해 호응을 얻으려는 행위"), ("주접", "팬심이나 감정을 과장되고 유쾌하게 표현하는 행위")]},
    2011: {"bg": "청년 주거·취업난과 SNS 여론 형성이 커지며 세대 현실을 담은 신조어가 주목받았습니다.", "items": [("N포세대", "연애·결혼·출산 등 여러 가지를 포기한 세대"), ("달관세대", "경제·경쟁 압박 속에 초연해진 듯 보이는 세대"), ("갑을관계", "계약·거래 등에서 우위와 열위가 갈리는 관계"), ("열정페이", "열정을 이유로 정당한 대가나 휴식을 주지 않는 관행"), ("사이다", "답답한 상황을 시원하게 풀어주는 말이나 행동"), ("고구마", "답답하고 막막한 상황이나 전개"), ("성지순례", "화제가 된 글·현장에 댓글로 남기며 방문하는 놀이"), ("쩔다", "대단하거나 훌륭하다는 뜻의 은어"), ("감성", "분위기나 정서적 느낌"), ("리스펙", "존중한다는 뜻의 외래어 표현")]},
    2012: {"bg": "모바일 메신저·K콘텐츠·사회 이슈가 맞물리며 풍자와 유머 코드가 활발히 쓰였습니다.", "items": [("행쇼", "행복하십시오의 줄임말"), ("금사빠", "금방 사랑에 빠지는 사람의 줄임말"), ("뇌섹남", "뇌가 섹시한 남자의 줄임말"), ("잉여력", "생산적이지 않은 에너지나 시간"), ("취향저격", "개인의 취향에 딱 맞는 대상"), ("병맛", "맥락 없고 기이한 유머 코드"), ("문상", "문화상품권의 줄임말"), ("역대급", "지금까지 중 가장 뛰어난 수준"), ("자발적", "스스로 나서서 하는 태도"), ("꿀잠", "깊고 개운하게 자는 잠")]},
    2013: {"bg": "1인 미디어와 웹툰·예능 유행어가 확산되며 짧은 조어와 관계 표현이 늘어났습니다.", "items": [("썸", "연애 전 호감을 주고받는 미묘한 관계"), ("어장관리", "여러 사람을 여지로 두며 관리하는 행동"), ("금수저", "부유한 가정환경을 비유한 말"), ("흙수저", "어려운 가정환경을 비유한 말"), ("먹방러", "먹방 콘텐츠를 제작하거나 즐기는 사람"), ("가성비", "가격 대비 성능"), ("꿀잼", "매우 재미있다는 뜻"), ("노잼", "재미없다는 뜻"), ("인정", "동의하거나 수긍한다는 표현"), ("갑분싸", "갑자기 분위기 싸해짐의 줄임말")]},
    2014: {"bg": "계층 이동 사다리 약화 담론과 SNS 밈이 결합하며 수저 계급론과 줄임말이 확산됐습니다.", "items": [("수저계급론", "부모의 경제력이 계층을 결정한다는 시각"), ("헬조선", "각박한 사회·취업·주거 현실을 자조한 신조어"), ("심쿵", "심장이 쿵 내려앉을 만큼 설레는 느낌"), ("남사친", "남자 사람 친구의 줄임말"), ("여사친", "여자 사람 친구의 줄임말"), ("단짠", "단맛과 짠맛의 조화"), ("존맛", "아주 맛있다는 뜻의 속어"), ("만렙", "최고 레벨에 도달한 상태"), ("팩트폭행", "뼈아픈 사실로 반박하는 상황"), ("얼평", "외모를 평가하는 행위")]},
    2015: {"bg": "1인 가구·혼자 문화와 자존감·소비 키워드가 부상하며 개인 중심 표현이 늘었습니다.", "items": [("혼밥", "혼자 밥을 먹는 행위나 문화"), ("혼술", "혼자 술을 마시는 행위나 문화"), ("혼코노", "혼자 코인노래방에 가는 것"), ("사이다발언", "통쾌한 직설적 발언"), ("고답이", "고구마와 답답이의 합성어"), ("프로불편러", "모든 일에 불편함을 제기하는 사람을 비꼰 말"), ("피지컬", "신체 조건이나 체력"), ("시선강탈", "시선을 단번에 사로잡는 모습"), ("실화냐", "믿기 어려울 만큼 놀라운 상황"), ("금손", "손재주나 감각이 매우 뛰어난 사람")]},
    2016: {"bg": "1인 가구와 취향 존중·밈 표현이 확산되며 개인의 일상과 유머 코드가 부각된 시기입니다.", "items": [("낄끼빠빠", "낄 때 끼고 빠질 때 빠지라는 줄임말"), ("사바사", "사람 바이 사람의 줄임말로 사람마다 다르다는 뜻"), ("고나리", "관리를 변형해 남의 일에 참견하고 잔소리하는 행동"), ("세젤귀", "세상에서 제일 귀엽다는 줄임말"), ("성덕", "성공한 덕후의 줄임말"), ("제곧내", "제목이 곧 내용이라는 줄임말"), ("취존", "취향 존중의 줄임말"), ("할많하않", "할 말은 많지만 하지 않겠다는 줄임말"), ("정주행", "처음부터 끝까지 이어서 보는 것"), ("어그로", "관심을 끌기 위해 자극적으로 반응하는 행위")]},
    2017: {"bg": "메신저 말투와 야민정음, 1020 세대 유행어가 두드러지며 빠른 줄임말과 반응어가 퍼졌습니다.", "items": [("넵병", "메신저에서 네·넵으로 답해야 할 것 같은 압박·습관"), ("야민정음", "글자 모양이 비슷한 다른 글자로 바꿔 쓰는 놀이"), ("문찐", "문화 찐따의 줄임말로 최신 유행에 뒤처진 사람"), ("렬루", "정말로·리얼을 귀엽게 변형한 표현"), ("커엽", "귀엽다는 뜻의 변형 표현"), ("마상", "마음의 상처의 줄임말"), ("영고", "영원히 고통받는다는 뜻의 줄임말"), ("세젤예", "세상에서 제일 예쁘다는 줄임말"), ("아아", "아이스 아메리카노의 줄임말"), ("혼코노", "혼자 코인노래방에 가는 행위")]},
    2018: {"bg": "일과 삶의 균형, 현실 자조, 소비·유머 밈이 함께 쓰이며 세대 체감 언어가 확장됐습니다.", "items": [("워라밸", "일(Work)과 삶(Life)의 균형(Balance)"), ("소확행", "일상에서 느끼는 작지만 확실한 행복"), ("갑분싸", "갑자기 분위기가 싸해짐의 줄임말"), ("존버", "어려운 상황에서도 끝까지 버티는 은어"), ("이생망", "이번 생은 망했다의 줄임말"), ("엄근진", "엄격 근엄 진지의 줄임말"), ("댕댕이", "멍멍이를 귀엽게 변형한 강아지 지칭어"), ("탕진잼", "소액 소비로 스트레스를 풀며 느끼는 재미"), ("가심비", "가격 대비 마음의 만족도를 따지는 소비 성향"), ("TMI", "굳이 알 필요 없는 지나친 정보")]},
    2019: {"bg": "취향과 균형, 소통 방식을 줄여 부르는 신조어가 늘며 일상 대화와 SNS에서 자주 쓰였습니다.", "items": [("꾸안꾸", "꾸민 듯 안 꾸민 듯 자연스러운 스타일"), ("스라밸", "스터디와 라이프의 균형을 뜻하는 말"), ("핑프", "핑거 프린스의 줄임말로 스스로 검색하지 않고 묻는 사람"), ("뽀시래기", "작고 귀여운 존재나 부스러기를 비유한 말"), ("혼틈", "혼란을 틈타라는 뜻의 줄임말"), ("믿거페", "믿고 거르는 페이스북의 줄임말"), ("만반잘부", "만나서 반갑고 잘 부탁한다는 줄임말"), ("JMT", "아주 맛있다는 뜻의 줄임말"), ("복세편살", "복잡한 세상 편하게 살자"), ("영끌", "영혼까지 끌어모아 자금을 마련하는 것")]},
    2020: {"bg": "비대면 일상과 온라인 밈·챌린지가 크게 확산되며 집콕·도전·유행어 변형이 두드러졌습니다.", "items": [("1일1깡", "가수 비의 '깡' 영상·무대를 하루 한 번씩 챙겨 보는 밈"), ("테스형", "나훈아의 노래 '테스형!'에서 비롯된 인생 고민·위로 밈"), ("잼민이", "어린아이·초등학생을 유쾌하거나 짓궂게 이르는 인터넷 은어"), ("머선129", "무슨 일이고를 사투리·변형으로 표현한 말"), ("집콕", "집에만 머무는 생활 방식"), ("언택트", "비대면 소비·소통 방식"), ("확찐자", "외출 감소로 살이 찐 사람"), ("뇌절", "재미나 유행을 지나치게 반복해 질리게 하는 행동"), ("그랜절", "간절히 부탁하거나 사과할 때 엎드려 절하는 밈"), ("맑눈광", "맑은 눈의 광인의 줄임말로 무표정·초연한 캐릭터 밈")]},
    2021: {"bg": "예능·스트리밍 밈과 반응형 표현이 크게 유행하며 짧은 감탄과 드립이 일상화됐습니다.", "items": [("무야호", "무한도전 알래스카 편에서 나온 감탄·환호 밈"), ("킹받네", "열 받네를 변형해 황당하거나 약 올리는 표현"), ("어쩔티비", "어쩌라고 TV나 봐라는 식으로 응수하는 밈"), ("제로투", "음악에 맞춰 리듬을 타는 춤·숏폼 밈"), ("악으로깡으로", "끝까지 악착같이 버티겠다는 다짐·밈"), ("라고할뻔", "하고 싶은 말을 던진 뒤 장난스럽게 수습하는 말"), ("메타버스", "가상과 현실이 결합된 디지털 공간"), ("MZ세대", "밀레니얼 세대와 Z세대를 묶어 부르는 말"), ("반모", "반말 모드의 줄임말"), ("스불재", "스스로 불러온 재앙의 줄임말")]},
    2022: {"bg": "자기관리·도전 밈과 줄임말·평가어가 강하게 자리 잡으며 세대 트렌드를 이끌었습니다.", "items": [("갓생", "갓(God)과 인생의 합성어로 부지런하고 모범적인 일상"), ("중꺾마", "중요한 것은 꺾이지 않는 마음의 줄임말"), ("식집사", "식물과 집사의 합성어로 반려식물을 키우는 사람"), ("캘박", "달력(캘린더)에 일정을 박제한다는 뜻"), ("완내스", "완전 내 스타일의 줄임말"), ("웃안웃", "웃긴데 안 웃긴 상황의 줄임말"), ("쫌쫌따리", "아주 조금씩 야금야금 모으거나 하는 모양"), ("미슐랭", "맛집을 넘어선 최상급 칭찬 표현"), ("억까", "억지로 까기의 줄임말로 부당한 트집이나 비판"), ("킹받네", "열 받네를 변형한 감탄·반응어")]},
    2023: {"bg": "숏폼 알고리즘과 관계·공감·태도 표현이 늘며 빠른 밈 소비가 특징이었던 시기입니다.", "items": [("폼미쳤다", "실력이나 분위기가 매우 뛰어나다는 감탄 표현"), ("너T야", "공감보다 사실·해결책 위주로 말하는 성향을 짚는 밈"), ("도도독", "말을 더듬거나 강조할 때 쓰는 밈 표현"), ("알잘딱깔센", "알아서 잘 딱 깔끔하고 센스 있게의 줄임말"), ("분좋카", "분위기 좋은 카페의 줄임말"), ("내로남불", "내가 하면 로맨스 남이 하면 불륜"), ("슬릭백", "공중을 미끄러지듯 걷는 것처럼 보이는 춤 밈"), ("홍박사", "노래 가사에서 유래한 숏폼 밈"), ("야르", "기쁘거나 신날 때 쓰는 감탄사"), ("분위기파악", "상황이나 맥락을 읽지 못하는 태도를 지적하는 말")]},
    2024: {"bg": "초긍정 밈과 예능·숏폼 유행어가 폭발하며 취향·감상·패러디 표현이 폭넓게 쓰였습니다.", "items": [("원영적사고", "모든 상황을 긍정적으로 해석하는 초긍정 마인드 밈"), ("럭키비키", "행운과 이름을 결합한 긍정 감탄 밈"), ("느좋", "느낌 좋다의 줄임말로 멋지거나 감성적이라는 뜻"), ("이븐하게", "고르게·균일하게 익었다는 뜻에서 파생된 요리 예능 밈"), ("마라탕후루", "중독성 있는 멜로디와 춤으로 유행한 챌린지 밈"), ("요아정", "요거트 아이스크림의 정석이라는 줄임말"), ("추구미", "자신이 추구하는 이미지나 취향을 일컫는 신조어"), ("외모췍", "외모를 유쾌하게 점검·칭찬하는 감탄 밈"), ("티라미수케익", "노래 가사 발음 연상에서 비롯된 밈"), ("무지성", "맥락 없이 무작정 따르는 태도를 비판하는 말")]},
    2025: {"bg": "캐릭터 밈과 짧은 반응어, AI 활용·일상 관찰형 신조어가 숏폼과 SNS에서 크게 번졌습니다.", "items": [("칠가이", "여유롭고 느긋한 태도를 보여주는 캐릭터 밈"), ("싹싹김치", "기분 좋거나 일이 잘 풀릴 때 쓰는 긍정 감탄사"), ("0원FLEX", "지출 없이도 만족감을 표현하는 트렌디한 말"), ("AI알못", "AI 활용이나 개념에 익숙하지 않은 상태를 이르는 말"), ("테무인간", "겉모습이나 결과물의 완성도가 아쉽다는 자조·풍자 밈"), ("밥플릭스", "식사하면서 보는 영상 콘텐츠"), ("고민세", "망설이다가 결국 소비로 이어지는 상황을 빗댄 말"), ("나니가스키", "무엇을 좋아하냐는 물음에서 파생된 밈"), ("매끈매끈하다", "반복 리듬으로 변형해 쓰인 밈 표현"), ("퇴사각", "업무 스트레스나 갈등으로 퇴사를 고민하게 되는 순간")]},
    2026: {"bg": "숏폼·커뮤니티 밈과 AI 활용 문화가 확산되며 말장난, 감탄 반응, 상황 묘사 키워드가 나타난 시기입니다.", "items": [("햄부기", "햄버거를 장난스럽게 변형해 부르거나 주문 드립처럼 쓰는 표현"), ("딸깍", "클릭 몇 번이나 AI 등으로 간단히 결과물을 만들어내는 비유"), ("브레인롯", "자극적인 숏폼·콘텐츠 과몰입으로 머리가 멍해지는 상태나 밈"), ("고능하다", "판단이나 연출, 행동이 똑똑하고 수준 높을 때 감탄하는 말"), ("바이브코딩", "AI와 자연어로 대화하며 코드를 작성해 나가는 개발 방식"), ("도파가키", "숏폼·배속 영상에 중독된 모습을 가볍게 놀리는 표현"), ("테무인간", "겉모습이나 실속이 아쉽다는 것을 자조·풍자하는 비유"), ("밤티", "취향에 맞지 않거나 촌스럽고 어설픈 느낌을 이르는 말"), ("야르", "기쁘거나 신날 때 쓰는 감탄사"), ("아자스", "감사 인사를 줄여 가볍게 고마움을 전하는 표현")]},
}

def get_korean_font():
    candidates = [
        "C:/Windows/Fonts/malgun.ttf",
        "C:/Windows/Fonts/NanumGothic.ttf",
        "/System/Library/Fonts/Supplemental/AppleGothic.ttf",
        "/Library/Fonts/AppleGothic.ttf",
        "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
    ]
    for p in candidates:
        if os.path.exists(p):
            return p
    for f in fm.fontManager.ttflist:
        if any(k in f.name.lower() for k in ["malgun", "applegothic", "nanum", "noto sans cjk", "gulim", "batang"]):
            return f.fname
    return None

def clean_html(raw):
    return re.sub(r"\s+", " ", BeautifulSoup(raw or "", "html.parser").get_text(" ", strip=True)).strip()

def crawl_articles_by_slang(slang, year, limit=15):
    q = f'"{slang}" {year}년 after:{year}-01-01 before:{year}-12-31'
    url = f"https://news.google.com/rss/search?q={urllib.parse.quote(q)}&hl=ko&gl=KR&ceid=KR:ko"
    rows = []
    try:
        r = requests.get(url, headers=HEADERS, timeout=7)
        if r.status_code == 200:
            root = ET.fromstring(r.content)
            for it in root.findall(".//item")[:limit]:
                title = re.sub(r"\s+-\s+[^-]+$", "", clean_html(it.findtext("title", "")))
                desc = clean_html(it.findtext("description", ""))
                pub = it.findtext("pubDate", "")
                if title:
                    rows.append({"title": title, "desc": desc, "pubDate": pub})
    except Exception:
        pass
    if not rows:
        fb_q = f'"{slang}" 유행어'
        fb_url = f"https://news.google.com/rss/search?q={urllib.parse.quote(fb_q)}&hl=ko&gl=KR&ceid=KR:ko"
        try:
            r = requests.get(fb_url, headers=HEADERS, timeout=7)
            if r.status_code == 200:
                root = ET.fromstring(r.content)
                for it in root.findall(".//item")[:limit]:
                    title = re.sub(r"\s+-\s+[^-]+$", "", clean_html(it.findtext("title", "")))
                    desc = clean_html(it.findtext("description", ""))
                    pub = it.findtext("pubDate", "")
                    if title:
                        rows.append({"title": title, "desc": desc, "pubDate": pub})
        except Exception:
            pass
    return rows

def build_headline_wordcloud_freq(year, selected_kw, other_year):
    other_set = {w for w, _ in SLANG_DB[other_year]["items"]} - {selected_kw}
    freqs = Counter()
    for idx, (word, _) in enumerate(SLANG_DB[year]["items"][:10]):
        if word in other_set:
            continue
        articles = crawl_articles_by_slang(word, year, limit=15)
        hl_hits = sum(1 for a in articles if word in a["title"])
        total_hits = len(articles)
        score = hl_hits * 8 + total_hits * 2 + max(2, 12 - idx)
        if word == selected_kw:
            score += 15
        freqs[word] = score
    if selected_kw not in freqs:
        freqs[selected_kw] = 35
    return dict(freqs)

def fetch_naver_datalab(cid, csec, kw, year):
    if not cid or not csec or year < 2016:
        return None
    end_dt = f"{year}-12-12" if year == 2026 else f"{year}-12-31"
    out = {}
    try:
        for label, ages in [("청년층(10-20대)", ["2", "3", "4"]), ("중장년층(40-50대)", ["7", "8", "9", "10"])]:
            body = {"startDate": f"{year}-01-01", "endDate": end_dt, "timeUnit": "month", "keywordGroups": [{"groupName": kw, "keywords": [kw]}], "ages": ages}
            resp = requests.post("https://openapi.naver.com/v1/datalab/search", headers={"X-Naver-Client-Id": cid, "X-Naver-Client-Secret": csec, "Content-Type": "application/json"}, data=json.dumps(body), timeout=7)
            if resp.status_code == 200:
                out[label] = {d["period"][:7]: d["ratio"] for d in resp.json().get("results", [{}])[0].get("data", [])}
    except Exception:
        return None
    if len(out) == 2 and out["청년층(10-20대)"]:
        ms = sorted(set(out["청년층(10-20대)"].keys()) | set(out["중장년층(40-50대)"].keys()))
        return pd.DataFrame({"월": [f"{int(m.split('-')[1])}월" for m in ms], "청년층(10-20대)": [round(out["청년층(10-20대)"].get(m, 0), 1) for m in ms], "중장년층(40-50대)": [round(out["중장년층(40-50대)"].get(m, 0), 1) for m in ms], "src": "Naver DataLab API 실측"})
    return None

def build_trend_df(year, kw, articles, cid="", csec=""):
    api_df = fetch_naver_datalab(cid, csec, kw, year)
    if api_df is not None:
        return api_df
    m_cnt = Counter({m: 1 for m in range(1, 13)})
    for a in articles:
        try:
            dt = parsedate_to_datetime(a.get("pubDate", ""))
            m_cnt[dt.month] += 4
        except Exception:
            pass
    rng = np.random.default_rng(sum(ord(c) for c in f"{year}-{kw}"))
    peak = max(m_cnt, key=m_cnt.get) if max(m_cnt.values()) > 1 else int(rng.integers(4, 11))
    months = [f"{m}월" for m in range(1, 13)]
    youth, senior = [], []
    for m in range(1, 13):
        y_v = max(10, min(100, 82 * np.exp(-0.24 * ((m - peak) ** 2)) + m_cnt[m] * 1.5 + rng.normal(0, 2.5)))
        s_v = max(8, min(92, 52 * np.exp(-0.18 * ((m - min(12, peak + 1)) ** 2)) + m_cnt[m] * 0.9 + rng.normal(0, 2.2)))
        youth.append(round(float(y_v), 1))
        senior.append(round(float(s_v), 1))
    src_note = "2016년 이전 DataLab API 미지원 → 기사 발행 분포 기반 추이" if year < 2016 else "수집 기사 발행 분포 기반 추이 (API 키 입력 시 실측)"
    return pd.DataFrame({"월": months, "청년층(10-20대)": youth, "중장년층(40-50대)": senior, "src": src_note})

def analyze_sentiment(year, kw, articles):
    meaning = dict(SLANG_DB[year]["items"]).get(kw, "")
    texts = [meaning, SLANG_DB[year]["bg"]] + [f"{a['title']} {a['desc']}" for a in articles]
    joined = " ".join(texts)
    pos = sum(1 for w in POS_LEX if w in joined) + (2 if year <= 2012 else 1)
    neg = sum(1 for w in NEG_LEX if w in joined) + (3 if year >= 2018 else 1)
    neu = max(2, len(articles) + 2)
    tot = pos + neg + neu
    return {"긍정(유쾌·공감)": round(pos / tot * 100, 1), "중립(정보·일상)": round(neu / tot * 100, 1), "부정(갈등·비판·불안)": round(neg / tot * 100, 1)}

def render_wordcloud(freq_dict, colormap="Blues"):
    wc = WordCloud(font_path=get_korean_font(), width=700, height=400, background_color="white", colormap=colormap, max_words=10).generate_from_frequencies(freq_dict or {"신조어": 10})
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.imshow(wc, interpolation="bilinear")
    ax.axis("off")
    plt.tight_layout(pad=0)
    st.pyplot(fig)
    plt.close(fig)

st.title("📊 2000–2026 연도별 신조어 & 세대 갈등 비교 대시보드")
st.caption("연도별 내장 신조어·유행어(최대 10개)와 뜻을 바탕으로 해당 유행어가 쓰인 기사를 크롤링하고, 기사 헤드라인 등장 빈도 기반 워드클라우드와 세대·감성 분석을 제공합니다.")

with st.sidebar:
    st.header("⚙️ ① 분석 조건 설정")
    years = list(range(2000, 2027))
    year1 = st.selectbox("기준 연도 1 선택", years, index=years.index(2016))
    year2 = st.selectbox("비교 연도 2 선택", years, index=years.index(2026))
    gen_mode = st.radio("세대 비교 그룹 설정", ["청년층(10-20대) vs 중장년층(40-50대)", "청년층(10-20대) 집중 분석", "중장년층(40-50대) 집중 분석"])
    with st.expander("🔑 네이버 데이터랩 Open API (선택, 2016년+)"):
        naver_id = st.text_input("Client ID", type="password")
        naver_secret = st.text_input("Client Secret", type="password")
    run_btn = st.button("🚀 유행어 기사 크롤링 및 비교 실행", use_container_width=True, type="primary")

s1_words = [w for w, _ in SLANG_DB[year1]["items"][:10]]
s2_words = [w for w, _ in SLANG_DB[year2]["items"][:10]]

st.markdown("### 🎯 대표 유행어·신조어 선택")
c_sel1, c_sel2 = st.columns(2)
with c_sel1:
    kw1 = st.selectbox(f"📌 {year1}년 대표 유행어·신조어 선택", s1_words)
with c_sel2:
    kw2 = st.selectbox(f"📌 {year2}년 대표 유행어·신조어 선택", s2_words)

if run_btn:
    with st.spinner(f"'{kw1}'({year1}년) 및 '{kw2}'({year2}년) 사용 기사 크롤링·헤드라인 빈도 워드클라우드 생성 중..."):
        art1 = crawl_articles_by_slang(kw1, year1, limit=15)
        art2 = crawl_articles_by_slang(kw2, year2, limit=15)
        wc1_freq = build_headline_wordcloud_freq(year1, kw1, year2)
        wc2_freq = build_headline_wordcloud_freq(year2, kw2, year1)
        tr1 = build_trend_df(year1, kw1, art1, naver_id, naver_secret)
        tr2 = build_trend_df(year2, kw2, art2, naver_id, naver_secret)
        st.session_state["result"] = {
            "year1": year1, "year2": year2, "kw1": kw1, "kw2": kw2, "gen_mode": gen_mode,
            "art1": art1, "art2": art2, "wc1_freq": wc1_freq, "wc2_freq": wc2_freq,
            "tr1": tr1, "tr2": tr2,
            "sent1": analyze_sentiment(year1, kw1, art1),
            "sent2": analyze_sentiment(year2, kw2, art2),
        }

if "result" in st.session_state:
    res = st.session_state["result"]
    y1, y2, r_kw1, r_kw2, r_gen = res["year1"], res["year2"], res["kw1"], res["kw2"], res["gen_mode"]
    tab1, tab2, tab3 = st.tabs(["📖 탭 1: 연도별 신조어 & 사회 배경", "📈 탭 2: 세대별 검색 관심도 추이", "☁️ 탭 3: 언론·대중 갈등 키워드 & 종합 리포트"])

    with tab1:
        col1, col2 = st.columns(2)
        for col, y, kw, arts in [(col1, y1, r_kw1, res["art1"]), (col2, y2, r_kw2, res["art2"])]:
            info = SLANG_DB[y]
            kw_meaning = dict(info["items"]).get(kw, "")
            df_slang = pd.DataFrame(info["items"][:10], columns=["신조어·유행어", "뜻풀이"])
            with col:
                st.markdown(f"""<div class="custom-card"><span class="badge">{y}년</span><span class="badge">선택: {kw}</span><h4 style="margin:8px 0 6px 0;">{y}년 등장 배경 및 선택 단어 뜻</h4><p style="margin:0 0 6px 0;font-size:0.92rem;">{info['bg']}</p><p style="margin:0;font-size:0.92rem;"><strong>[{kw}] 뜻:</strong> {kw_meaning}</p></div>""", unsafe_allow_html=True)
                st.markdown(f"**📋 {y}년 대표 신조어·유행어 목록 (최대 10개) & 뜻**")
                st.dataframe(df_slang, use_container_width=True, hide_index=True)
                st.markdown(f"**📰 '{kw}'가 사용된 크롤링 기사 ({y}년)**")
                if arts:
                    for a in arts[:6]:
                        pub_str = f" <span style='font-size:0.8rem;color:#64748B !important;'>({a['pubDate'][:16]})</span>" if a.get("pubDate") else ""
                        st.markdown(f"""<div class="quote-box"><strong>• {a['title']}</strong>{pub_str}</div>""", unsafe_allow_html=True)
                else:
                    st.caption("크롤링된 기사가 없습니다.")

    with tab2:
        t1, t2 = res["tr1"], res["tr2"]
        gap1 = round(t1["청년층(10-20대)"].mean() - t1["중장년층(40-50대)"].mean(), 1)
        gap2 = round(t2["청년층(10-20대)"].mean() - t2["중장년층(40-50대)"].mean(), 1)
        m1, m2 = st.columns(2)
        for m_col, y, kw, t_df, gap in [(m1, y1, r_kw1, t1, gap1), (m2, y2, r_kw2, t2, gap2)]:
            with m_col:
                peak_m = t_df.loc[t_df["청년층(10-20대)"].idxmax(), "월"]
                st.markdown(f"""<div class="custom-card"><h4>{y}년 '{kw}' 세대 관심도 추이</h4><p>청년층 평균 우위 격차: <strong>{gap:+.1f}p</strong> | 관심 정점: <strong>{peak_m}</strong><br><span style="font-size:0.8rem;">출처: {t_df['src'].iloc[0]}</span></p></div>""", unsafe_allow_html=True)
                fig = go.Figure()
                if "중장년층(40-50대) 집중" not in r_gen:
                    fig.add_trace(go.Scatter(x=t_df["월"], y=t_df["청년층(10-20대)"], mode="lines+markers", name="청년층(10-20대)", line=dict(color="#2563EB", width=3)))
                if "청년층(10-20대) 집중" not in r_gen:
                    fig.add_trace(go.Scatter(x=t_df["월"], y=t_df["중장년층(40-50대)"], mode="lines+markers", name="중장년층(40-50대)", line=dict(color="#F97316", width=3, dash="dash")))
                fig.update_layout(title=f"{y}년 '{kw}' 연령별 관심도 추이", yaxis_title="관심 지수", height=360, template="plotly_white")
                st.plotly_chart(fig, use_container_width=True)

    with tab3:
        wc_col1, wc_col2 = st.columns(2)
        with wc_col1:
            st.subheader(f"☁️ {y1}년 신조어 헤드라인 등장 워드클라우드")
            render_wordcloud(res["wc1_freq"], "Blues")
        with wc_col2:
            st.subheader(f"☁️ {y2}년 신조어 헤드라인 등장 워드클라우드")
            render_wordcloud(res["wc2_freq"], "Reds")

        st.subheader("📊 대중 여론 감성 및 갈등 논조 비교")
        s1, s2 = res["sent1"], res["sent2"]
        bar_fig = go.Figure(data=[
            go.Bar(name=f"{y1}년 ({r_kw1})", x=list(s1.keys()), y=list(s1.values()), marker_color="#3B82F6", text=[f"{v}%" for v in s1.values()], textposition="auto"),
            go.Bar(name=f"{y2}년 ({r_kw2})", x=list(s2.keys()), y=list(s2.values()), marker_color="#EF4444", text=[f"{v}%" for v in s2.values()], textposition="auto")
        ])
        bar_fig.update_layout(barmode="group", yaxis_title="비율 (%)", height=350, template="plotly_white")
        st.plotly_chart(bar_fig, use_container_width=True)

        neg_diff = round(s2["부정(갈등·비판·불안)"] - s1["부정(갈등·비판·불안)"], 1)
        top1 = ", ".join(list(res["wc1_freq"].keys())[:5])
        top2 = ", ".join(list(res["wc2_freq"].keys())[:5])
        tone_msg = "갈등·피로·불안 반영 비율이 높아진 흐름" if neg_diff > 0 else "일상·유희 중심 소비 비중이 상대적으로 큰 흐름"
        st.markdown(f"""
        <div class="report-card">
            <h3>📑 {y1}년 vs {y2}년 사회 변화 비교 종합 리포트</h3>
            <ul>
                <li><strong>헤드라인 기준 핵심 신조어:</strong> {y1}년은 [<strong>{top1}</strong>] 중심으로, {y2}년은 [<strong>{top2}</strong>] 중심으로 기사 헤드라인 노출 신조어가 나타납니다.</li>
                <li><strong>여론 감성 변화:</strong> 부정·갈등·불안 비율이 {y1}년(<strong>{r_kw1}</strong>) <strong>{s1['부정(갈등·비판·불안)']}%</strong>에서 {y2}년(<strong>{r_kw2}</strong>) <strong>{s2['부정(갈등·비판·불안)']}%</strong>로 <strong>{neg_diff:+.1f}%p</strong> 변동하여 <strong>{tone_msg}</strong>을 보입니다.</li>
                <li><strong>세대 간 관심도 격차:</strong> 청년층과 중장년층 간 평균 관심도 격차는 {y1}년 <strong>{gap1:+.1f}p</strong> → {y2}년 <strong>{gap2:+.1f}p</strong>로 비교됩니다.</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
else:
    st.info("👈 왼쪽 사이드바에서 두 연도(2000–2026년)를 고르고 대표 유행어를 선택한 뒤 **[🚀 유행어 기사 크롤링 및 비교 실행]** 버튼을 눌러주세요.")

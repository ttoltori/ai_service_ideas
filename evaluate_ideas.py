# -*- coding: utf-8 -*-
"""
output 폴더의 기획서 MD를 분석하여 TSV로 요약 및 평가.
평가 기준 (각 20점, 총 100점):
  A. 반복 업무 자동화 가능성
  B. 작은 인원으로 운영 가능성
  C. 명확한 고객 문제 해결 여부
  D. 빠른 MVP 제작 가능성
  E. 지속적 수익 구조 (구독/사용량)
"""
import os
import re
import glob
import csv

OUTPUT_DIR = r"c:\project_j\ai 스몰 비즈니스 아이디어\output"
TSV_PATH = r"c:\project_j\ai 스몰 비즈니스 아이디어\기획서_평가요약.tsv"

def read_md(path):
    with open(path, 'r', encoding='utf-8') as f:
        return f.read()

def extract_section(text, header_pattern, max_lines=20):
    """특정 헤더 다음 본문 추출"""
    m = re.search(header_pattern, text, re.MULTILINE)
    if not m:
        return ""
    start = m.end()
    # 다음 ##/### 헤더까지
    next_h = re.search(r'\n#{1,3}\s+', text[start:])
    end = start + next_h.start() if next_h else len(text)
    section = text[start:end].strip()
    return section

def extract_one_line(text):
    """한 줄 소개"""
    # > "..." 패턴
    m = re.search(r'^>\s*["""]?(.+?)["""]?\s*$', text, re.MULTILINE)
    if m:
        return m.group(1).strip()[:200]
    # 한 줄 소개 헤더 다음
    s = extract_section(text, r'^###?\s*\d*\.?\d*\s*한\s*줄\s*소개')
    if s:
        first = s.split('\n')[0].strip().lstrip('>').strip().strip('"""').strip()
        return first[:200]
    return ""

def extract_service_name(text):
    """서비스명"""
    s = extract_section(text, r'^###?\s*\d*\.?\d*\s*서비스명')
    if s:
        # 굵게 표시된 이름
        m = re.search(r'\*\*(.+?)\*\*', s)
        if m:
            return m.group(1).strip()
        return s.split('\n')[0].strip()[:80]
    # 첫 줄 제목
    m = re.search(r'^#\s+(.+)$', text, re.MULTILINE)
    if m:
        return m.group(1).strip()[:80]
    return ""

def extract_target(text):
    """타겟 사용자"""
    s = extract_section(text, r'^###?\s*\d*\.?\d*\s*타겟(\s*사용자|\s*고객)?')
    if not s:
        s = extract_section(text, r'^##?\s*\d*\.?\d*\s*타겟\s*시장')
    if not s:
        return ""
    # 첫 3줄 정도 요약
    lines = [l.strip().lstrip('-').lstrip('*').strip() for l in s.split('\n') if l.strip() and not l.strip().startswith('#')]
    return ' / '.join(lines[:3])[:200]

def extract_revenue(text):
    """수익 모델"""
    s = extract_section(text, r'^##?\s*\d*\.?\d*\s*(사업\s*모델|수익\s*(구조|모델)|비즈니스\s*모델)')
    if not s:
        return ""
    # 표에서 단가 찾기 또는 키워드
    prices = re.findall(r'(\d[\d,]*\s*원[/·]?(?:월|년|건|회|개)?)', s)
    keywords = []
    if '구독' in s: keywords.append('구독')
    if 'SaaS' in s or 'saas' in s: keywords.append('SaaS')
    if 'B2B' in s: keywords.append('B2B')
    if 'B2C' in s: keywords.append('B2C')
    if 'API' in s: keywords.append('API')
    if '광고' in s: keywords.append('광고')
    if '커미션' in s or '수수료' in s: keywords.append('수수료')
    summary = ','.join(keywords)
    if prices:
        summary += ' | ' + ', '.join(prices[:4])
    return summary[:200]

def extract_purpose(text):
    """서비스 목적 (간단 요약)"""
    s = extract_section(text, r'^###?\s*\d*\.?\d*\s*서비스\s*목적')
    if not s:
        return ""
    first_para = s.split('\n\n')[0].replace('\n', ' ')
    return first_para[:300]

# 평가 가중치 사전: 카테고리/키워드 기반 점수 보정
def score_idea(title, full_text):
    """5개 기준별 0~20점"""
    t = (title + ' ' + full_text).lower()
    
    # A. 반복 업무 자동화 가능성 (0~20)
    a = 10
    auto_kw = ['자동', '요약', '분류', '추출', '크롤링', '모니터', '감시', '취합', '리포트', 
               '문서', '메일', '영수증', '번역', '문제 출제', '평가', '라벨', '스크래퍼']
    for kw in auto_kw:
        if kw in title: a += 2
    if any(k in t for k in ['반복', '자동화', '에이전트', '백그라운드']): a += 3
    if any(k in t for k in ['하드웨어', '디바이스', '인공지능 노미', '라즈베리']): a -= 3
    a = max(5, min(20, a))

    # B. 작은 인원으로 운영 가능성 (0~20)
    b = 12
    if any(k in t for k in ['saas', 'api', '클라우드', '웹앱', '플러그인', '확장프로그램', 'chrome', 'pdf']): b += 3
    if any(k in title for k in ['크롤링', '요약', '번역', '문서', 'PDF', '메일', '명함', 'QR', '데이터']): b += 2
    if any(k in t for k in ['하드웨어', '디바이스', '로봇', '센서 설치', '오프라인 설치', '카메라 설치', 'iot']): b -= 5
    if any(k in title for k in ['무인매장', '비전', '인테리어', '농업', '제조', '운송', '물류', '환경', '에너지', '인공지능 노미']): b -= 3
    if any(k in t for k in ['컨설팅', '오프라인 영업', '대면 상담']): b -= 3
    b = max(4, min(20, b))

    # C. 명확한 고객 문제 해결 여부 (0~20)
    c = 12
    pain_kw_high = ['업무', '메일', '회의', '계약', '법무', '재무', '영수증', '이력서', '입찰', 
                    '명함', '특허', '뉴스', '학습', '시험', '문제', '번역', '커리큘럼',
                    '상권', '인터뷰', '채용', '암묵지', 'pdf', '문서']
    for kw in pain_kw_high:
        if kw in title.lower(): c += 2; break
    if any(k in t for k in ['생산성', '시간 단축', '비용 절감', '효율']): c += 2
    if any(k in title for k in ['시화', '동아리', '문학', '시', '커뮤니티', '재미', '엔터테인먼트', '인공지능 노미']): c -= 4
    c = max(5, min(20, c))

    # D. 빠른 MVP 제작 가능성 (0~20)
    d = 12
    if any(k in t for k in ['gpt', 'openai', 'claude', 'api', 'rag', 'chromadb', '임베딩']): d += 3
    if any(k in title for k in ['요약', '번역', '크롤링', 'PDF', '문서', '메일', 'QR', '명함', '뉴스', '팩트']): d += 3
    if any(k in title for k in ['무인매장', '비전', '인테리어', '농업', '제조', '운송', '물류', '에너지', '하드웨어', '인공지능 노미', '데이터라벨링']): d -= 4
    if any(k in title for k in ['일타강사', '입찰', '흥신', '심리상담', '법률자문', '법률', '의료', '헬스']): d -= 2
    if any(k in t for k in ['fastapi', 'react', 'flutter', '주말', '단순']): d += 1
    d = max(4, min(20, d))

    # E. 지속적 수익 구조 (0~20)
    e = 10
    if '구독' in full_text: e += 4
    if 'saas' in full_text.lower() or 'SaaS' in full_text: e += 2
    if 'API' in full_text and ('과금' in full_text or '단가' in full_text): e += 2
    if 'B2B' in full_text: e += 2
    if any(k in full_text for k in ['월', '연간 구독', '월 구독', '월·']): e += 2
    if any(k in title for k in ['시화', '동아리', '문학', '인공지능 노미', '데이터라벨링']): e -= 4
    e = max(4, min(20, e))

    return a, b, c, d, e

# ============================
# 글로벌/일본어/영어 활용도 보정 점수 (별도 컬럼)
def score_global_jp_en(title, full_text):
    """일본어/영어 능통자에게 유리한지 0~10"""
    t = (title + ' ' + full_text).lower()
    s = 5
    if '일본' in title or '일본' in full_text[:1000]: s += 3
    if '글로벌' in title or '글로벌' in full_text[:1500]: s += 1
    if '번역' in title: s += 2
    if '영어' in title: s += 2
    if '뉴스' in title and ('미국' in full_text or '일본' in full_text or '중국' in full_text): s += 2
    if any(k in title for k in ['해외', '외국어', '글로벌', 'API', 'PDF', '문서', '특허', '오디오북']): s += 1
    return min(10, s)

def extract_summary_features(text):
    """핵심 차별화 1줄"""
    s = extract_section(text, r'^###?\s*\d*\.?\d*\s*차별화\s*요소')
    if s:
        # 첫 번째 굵게 키워드
        m = re.search(r'\*\*(.+?)\*\*', s)
        if m:
            return m.group(1)[:80]
        first = s.split('\n')[0].strip().lstrip('-').lstrip('1').lstrip('.').strip()
        return first[:100]
    return ""

def main():
    md_files = sorted(glob.glob(os.path.join(OUTPUT_DIR, '*.md')),
                      key=lambda p: int(re.match(r'(\d+)', os.path.basename(p)).group(1)) if re.match(r'(\d+)', os.path.basename(p)) else 9999)
    
    rows = []
    for path in md_files:
        fname = os.path.basename(path)
        text = read_md(path)
        no_match = re.match(r'(\d+)', fname)
        no = no_match.group(1) if no_match else ''
        
        service_name = extract_service_name(text)
        one_line = extract_one_line(text)
        purpose = extract_purpose(text)
        target = extract_target(text)
        revenue = extract_revenue(text)
        diff = extract_summary_features(text)
        
        a, b, c, d, e = score_idea(service_name, text)
        total = a + b + c + d + e
        jp_en = score_global_jp_en(service_name, text)
        
        rows.append({
            'No': no,
            '파일명': fname,
            '서비스명': service_name,
            '한줄소개': one_line,
            '서비스목적요약': purpose,
            '타겟': target,
            '수익모델': revenue,
            '차별화': diff,
            'A_반복자동화(20)': a,
            'B_소수운영(20)': b,
            'C_고객문제(20)': c,
            'D_MVP속도(20)': d,
            'E_지속수익(20)': e,
            '총점(100)': total,
            '글로벌_일영활용도(10)': jp_en,
        })
    
    # TSV 출력
    with open(TSV_PATH, 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()), delimiter='\t')
        writer.writeheader()
        for r in rows:
            # 셀 내 탭/줄바꿈 제거
            cleaned = {k: (str(v).replace('\t', ' ').replace('\n', ' ').replace('\r', ' ') if v is not None else '') for k, v in r.items()}
            writer.writerow(cleaned)
    
    # 총점 내림차순 출력
    sorted_rows = sorted(rows, key=lambda r: (-r['총점(100)'], -r['글로벌_일영활용도(10)']))
    sorted_path = TSV_PATH.replace('.tsv', '_총점순.tsv')
    with open(sorted_path, 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(sorted_rows[0].keys()), delimiter='\t')
        writer.writeheader()
        for r in sorted_rows:
            cleaned = {k: (str(v).replace('\t', ' ').replace('\n', ' ').replace('\r', ' ') if v is not None else '') for k, v in r.items()}
            writer.writerow(cleaned)
    
    print(f'생성 완료: {TSV_PATH}')
    print(f'생성 완료: {sorted_path}')
    print(f'총 {len(rows)}개 기획서 처리')
    print('\n=== TOP 20 (총점순) ===')
    for r in sorted_rows[:20]:
        print(f"{r['총점(100)']:3d}점 | 일영{r['글로벌_일영활용도(10)']:2d} | {r['No']:>3} | {r['서비스명'][:30]:<30} | A{r['A_반복자동화(20)']} B{r['B_소수운영(20)']} C{r['C_고객문제(20)']} D{r['D_MVP속도(20)']} E{r['E_지속수익(20)']}")

if __name__ == '__main__':
    main()

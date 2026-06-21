# -*- coding: utf-8 -*-
import os
import re
import glob

OUTPUT_DIR = r"c:\project_j\ai 스몰 비즈니스 아이디어\output"
HTML_DIR = r"c:\project_j\ai 스몰 비즈니스 아이디어\html"

def ensure_dir(path):
    if not os.path.exists(path):
        os.makedirs(path)

def extract_title(md_text, filename):
    # 첫 번째 # 제목 추출
    m = re.search(r'^#\s+(.+)$', md_text, re.MULTILINE)
    if m:
        return m.group(1).strip()
    # 파일명에서 추출
    base = os.path.splitext(os.path.basename(filename))[0]
    base = re.sub(r'^\d+_', '', base)
    base = base.replace('_서비스기획서', '')
    return base

def md_to_html(md_text):
    # 간단한 마크다운 -> HTML 변환 (표, 코드, 제목, 목록, 인용, 강조 등)
    text = md_text

    # HTML 특수문자 이스케이프 (코드 블록 내부 제외 처리를 위해 placeholder 사용)
    def escape_html(s):
        return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

    # 코드 블록 보존
    code_blocks = []
    def save_code(m):
        lang = m.group(1) or ''
        code = m.group(2)
        idx = len(code_blocks)
        code_blocks.append((lang, code))
        return f"<<<CODE_BLOCK_{idx}>>>"
    text = re.sub(r'```(\w*)\n(.*?)```', save_code, text, flags=re.DOTALL)

    # 인라인 코드 보존
    inline_codes = []
    def save_inline(m):
        idx = len(inline_codes)
        inline_codes.append(m.group(1))
        return f"<<<INLINE_CODE_{idx}>>>"
    text = re.sub(r'`([^`]+)`', save_inline, text)

    # 제목
    text = re.sub(r'^######\s+(.+)$', r'<h6>\1</h6>', text, flags=re.MULTILINE)
    text = re.sub(r'^#####\s+(.+)$', r'<h5>\1</h5>', text, flags=re.MULTILINE)
    text = re.sub(r'^####\s+(.+)$', r'<h4>\1</h4>', text, flags=re.MULTILINE)
    text = re.sub(r'^###\s+(.+)$', r'<h3>\1</h3>', text, flags=re.MULTILINE)
    text = re.sub(r'^##\s+(.+)$', r'<h2>\1</h2>', text, flags=re.MULTILINE)
    text = re.sub(r'^#\s+(.+)$', r'<h1>\1</h1>', text, flags=re.MULTILINE)

    # 수평선
    text = re.sub(r'^---+\s*$', '<hr>', text, flags=re.MULTILINE)

    # 굵게
    text = re.sub(r'\*\*\*(.+?)\*\*\*', r'<strong><em>\1</em></strong>', text)
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
    text = re.sub(r'__(.+?)__', r'<strong>\1</strong>', text)
    # 기울임
    text = re.sub(r'\*(.+?)\*', r'<em>\1</em>', text)
    text = re.sub(r'_(.+?)_', r'<em>\1</em>', text)
    # 취소선
    text = re.sub(r'~~(.+?)~~', r'<del>\1</del>', text)

    # 인용문
    def blockquote_replace(m):
        lines = m.group(0).split('\n')
        inner = '\n'.join(line.lstrip().lstrip('>').lstrip() for line in lines)
        inner = inner.strip()
        return f'<blockquote>\n{inner}\n</blockquote>'
    text = re.sub(r'(^>\s+.+\n?)+', blockquote_replace, text, flags=re.MULTILINE)

    # 테이블
    def table_replace(m):
        lines = m.group(0).strip().split('\n')
        if len(lines) < 2:
            return m.group(0)
        html = ['<table>']
        # 헤더
        header_cells = [c.strip() for c in lines[0].split('|') if c.strip()]
        html.append('<thead><tr>')
        for cell in header_cells:
            html.append(f'<th>{cell}</th>')
        html.append('</tr></thead>')
        # 구분선 건너뛰기
        body_lines = lines[2:] if len(lines) > 2 else []
        if body_lines:
            html.append('<tbody>')
            for line in body_lines:
                cells = [c.strip() for c in line.split('|') if c.strip()]
                if not cells:
                    continue
                html.append('<tr>')
                for cell in cells:
                    html.append(f'<td>{cell}</td>')
                html.append('</tr>')
            html.append('</tbody>')
        html.append('</table>')
        return '\n'.join(html)
    # 테이블 패턴: | ... | 형태의 연속된 줄
    text = re.sub(r'(\|.+\|.*\n)+', table_replace, text)

    # 순서 없는 목록
    def ul_replace(m):
        lines = m.group(0).strip().split('\n')
        items = []
        for line in lines:
            line = line.strip()
            if re.match(r'[-*+]\s+', line):
                items.append(line[2:].strip())
        if not items:
            return m.group(0)
        lis = '\n'.join(f'<li>{item}</li>' for item in items)
        return f'<ul>\n{lis}\n</ul>'
    text = re.sub(r'(^[-*+]\s+.+\n?)+', ul_replace, text, flags=re.MULTILINE)

    # 순서 있는 목록
    def ol_replace(m):
        lines = m.group(0).strip().split('\n')
        items = []
        for line in lines:
            line = line.strip()
            mm = re.match(r'\d+\.\s+(.+)', line)
            if mm:
                items.append(mm.group(1))
        if not items:
            return m.group(0)
        lis = '\n'.join(f'<li>{item}</li>' for item in items)
        return f'<ol>\n{lis}\n</ol>'
    text = re.sub(r'(^(\d+)\.\s+.+\n?)+', ol_replace, text, flags=re.MULTILINE)

    # 단락
    paragraphs = text.split('\n\n')
    new_paras = []
    for p in paragraphs:
        p = p.strip()
        if not p:
            continue
        if p.startswith('<') and p.endswith('>'):
            new_paras.append(p)
        else:
            new_paras.append(f'<p>{p}</p>')
    text = '\n\n'.join(new_paras)

    # 인라인 코드 복원
    for i, code in enumerate(inline_codes):
        text = text.replace(f"<<<INLINE_CODE_{i}>>>", f"<code>{escape_html(code)}</code>")

    # 코드 블록 복원
    for i, (lang, code) in enumerate(code_blocks):
        escaped = escape_html(code)
        text = text.replace(f"<<<CODE_BLOCK_{i}>>>", f"<pre class=\"code-block\"><code class=\"language-{lang}\">{escaped}</code></pre>")

    return text

def wrap_template(title, body):
    return f'''<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<style>
/* 기본 리셋 및 폰트 */
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@300;400;500;700&display=swap');
:root {{
  --bg: #f5f7fa;
  --surface: #ffffff;
  --text: #2d3748;
  --text-light: #718096;
  --border: #e2e8f0;
  --primary: #3182ce;
  --primary-light: #63b3ed;
  --accent: #805ad5;
  --code-bg: #1a202c;
  --blockquote-bg: #edf2f7;
  --table-header: #edf2f7;
  --table-stripe: #f7fafc;
  --shadow: 0 4px 6px -1px rgba(0,0,0,0.1), 0 2px 4px -1px rgba(0,0,0,0.06);
}}
* {{ box-sizing: border-box; }}
body {{
  font-family: 'Noto Sans KR', -apple-system, BlinkMacSystemFont, sans-serif;
  margin: 0;
  padding: 0;
  background: var(--bg);
  color: var(--text);
  line-height: 1.7;
  font-size: 15px;
}}
.container {{
  max-width: 960px;
  margin: 0 auto;
  padding: 40px 24px;
}}
h1 {{
  font-size: 2.2rem;
  font-weight: 700;
  color: var(--primary);
  border-bottom: 3px solid var(--primary-light);
  padding-bottom: 12px;
  margin-top: 0;
  margin-bottom: 32px;
}}
h2 {{
  font-size: 1.6rem;
  font-weight: 600;
  color: var(--text);
  margin-top: 48px;
  margin-bottom: 16px;
  padding-left: 12px;
  border-left: 5px solid var(--primary);
}}
h3 {{
  font-size: 1.25rem;
  font-weight: 600;
  color: var(--accent);
  margin-top: 32px;
  margin-bottom: 12px;
}}
h4 {{
  font-size: 1.1rem;
  font-weight: 600;
  color: var(--text);
  margin-top: 24px;
  margin-bottom: 8px;
}}
p {{
  margin: 0 0 16px 0;
}}
a {{
  color: var(--primary);
  text-decoration: none;
}}
a:hover {{
  text-decoration: underline;
}}
hr {{
  border: none;
  border-top: 2px solid var(--border);
  margin: 40px 0;
}}
blockquote {{
  background: var(--blockquote-bg);
  border-left: 5px solid var(--primary-light);
  margin: 20px 0;
  padding: 16px 20px;
  border-radius: 0 8px 8px 0;
  font-style: italic;
  color: var(--text-light);
}}
ul, ol {{
  margin: 12px 0;
  padding-left: 24px;
}}
li {{
  margin-bottom: 6px;
}}
table {{
  width: 100%;
  border-collapse: collapse;
  margin: 20px 0;
  font-size: 14px;
  box-shadow: var(--shadow);
  border-radius: 8px;
  overflow: hidden;
}}
th, td {{
  padding: 12px 16px;
  text-align: left;
  border-bottom: 1px solid var(--border);
}}
th {{
  background: var(--table-header);
  font-weight: 600;
  color: var(--text);
}}
tr:nth-child(even) {{
  background: var(--table-stripe);
}}
tr:hover {{
  background: #ebf8ff;
}}
code {{
  background: #edf2f7;
  color: #c53030;
  padding: 2px 6px;
  border-radius: 4px;
  font-family: 'SFMono-Regular', Consolas, Monaco, monospace;
  font-size: 0.9em;
}}
pre.code-block {{
  background: var(--code-bg);
  color: #e2e8f0;
  padding: 20px;
  border-radius: 8px;
  overflow-x: auto;
  margin: 20px 0;
  box-shadow: var(--shadow);
}}
pre.code-block code {{
  background: transparent;
  color: inherit;
  padding: 0;
  font-size: 13px;
  line-height: 1.6;
}}
strong {{
  color: var(--text);
}}
h1 + p em {{
  display: block;
  font-size: 1.1rem;
  color: var(--text-light);
  background: var(--blockquote-bg);
  padding: 16px 20px;
  border-radius: 8px;
  margin-bottom: 32px;
  border-left: 4px solid var(--accent);
}}
@media (max-width: 640px) {{
  .container {{ padding: 20px 16px; }}
  h1 {{ font-size: 1.7rem; }}
  h2 {{ font-size: 1.3rem; }}
  body {{ font-size: 14px; }}
}}
</style>
</head>
<body>
<div class="container">
{body}
</div>
</body>
</html>'''

def generate_index(pages):
    # pages: list of (html_filename, title)
    links = '\n'.join(
        f'      <li><a href="{fn}" target="content-frame" onclick="setActive(this)">{title}</a></li>'
        for fn, title in pages
    )
    return f'''<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>AI 비즈니스 아이디어</title>
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@300;400;500;700&display=swap');
:root {{
  --bg: #f5f7fa;
  --sidebar-bg: #1a202c;
  --sidebar-text: #cbd5e0;
  --sidebar-hover: #2d3748;
  --sidebar-active: #3182ce;
  --header-bg: linear-gradient(135deg, #3182ce 0%, #805ad5 100%);
  --header-text: #fff;
  --border: #e2e8f0;
}}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
html, body {{
  height: 100%;
  font-family: 'Noto Sans KR', sans-serif;
  overflow: hidden;
}}
.header {{
  height: 60px;
  background: var(--header-bg);
  color: var(--header-text);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.4rem;
  font-weight: 700;
  box-shadow: 0 4px 6px rgba(0,0,0,0.1);
  position: relative;
  z-index: 10;
}}
.header::before {{
  content: "⚡";
  margin-right: 10px;
  font-size: 1.6rem;
}}
.main {{
  display: flex;
  height: calc(100% - 60px);
}}
.sidebar {{
  width: 320px;
  min-width: 260px;
  background: var(--sidebar-bg);
  color: var(--sidebar-text);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}}
.sidebar-header {{
  padding: 16px 20px;
  font-size: 0.85rem;
  font-weight: 500;
  color: #a0aec0;
  border-bottom: 1px solid var(--sidebar-hover);
  display: flex;
  align-items: center;
  gap: 8px;
}}
.sidebar-header::before {{
  content: "📋";
}}
.sidebar-search {{
  padding: 12px 16px;
  border-bottom: 1px solid var(--sidebar-hover);
}}
.sidebar-search input {{
  width: 100%;
  padding: 10px 14px;
  border-radius: 6px;
  border: 1px solid var(--sidebar-hover);
  background: var(--sidebar-hover);
  color: var(--sidebar-text);
  font-size: 0.9rem;
  outline: none;
}}
.sidebar-search input::placeholder {{
  color: #718096;
}}
.sidebar-list {{
  flex: 1;
  overflow-y: auto;
  padding: 8px 0;
}}
.sidebar-list ul {{
  list-style: none;
}}
.sidebar-list li a {{
  display: block;
  padding: 10px 20px;
  color: var(--sidebar-text);
  text-decoration: none;
  font-size: 0.9rem;
  border-left: 3px solid transparent;
  transition: all 0.2s;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}}
.sidebar-list li a:hover {{
  background: var(--sidebar-hover);
  color: #fff;
}}
.sidebar-list li a.active {{
  background: var(--sidebar-hover);
  color: #fff;
  border-left-color: var(--sidebar-active);
  font-weight: 500;
}}
.content {{
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}}
.content iframe {{
  flex: 1;
  width: 100%;
  border: none;
  background: var(--bg);
}}
.footer-bar {{
  height: 8px;
  background: var(--header-bg);
}}
/* 스크롤바 */
.sidebar-list::-webkit-scrollbar {{
  width: 6px;
}}
.sidebar-list::-webkit-scrollbar-track {{
  background: var(--sidebar-bg);
}}
.sidebar-list::-webkit-scrollbar-thumb {{
  background: #4a5568;
  border-radius: 3px;
}}
@media (max-width: 768px) {{
  .sidebar {{ width: 100%; position: absolute; z-index: 5; transform: translateX(-100%); transition: transform 0.3s; }}
  .sidebar.open {{ transform: translateX(0); }}
}}
</style>
</head>
<body>
<div class="header">AI 비즈니스 아이디어</div>
<div class="main">
  <nav class="sidebar">
    <div class="sidebar-header">기획서 목록 ({len(pages)}개)</div>
    <div class="sidebar-search">
      <input type="text" id="search" placeholder="서비스명 검색..." onkeyup="filterList()">
    </div>
    <div class="sidebar-list">
      <ul id="list">
{links}
      </ul>
    </div>
  </nav>
  <div class="content">
    <iframe name="content-frame" src="about:blank"></iframe>
    <div class="footer-bar"></div>
  </div>
</div>
<script>
function setActive(el) {{
  document.querySelectorAll('.sidebar-list li a').forEach(a => a.classList.remove('active'));
  el.classList.add('active');
}}
function filterList() {{
  const q = document.getElementById('search').value.toLowerCase();
  document.querySelectorAll('#list li').forEach(li => {{
    const a = li.querySelector('a');
    li.style.display = a.textContent.toLowerCase().includes(q) ? '' : 'none';
  }});
}}
// 첫 항목 자동 선택
window.onload = function() {{
  const first = document.querySelector('.sidebar-list li a');
  if (first) {{ first.click(); }}
}};
</script>
</body>
</html>'''

def main():
    ensure_dir(HTML_DIR)
    md_files = sorted(glob.glob(os.path.join(OUTPUT_DIR, '*.md')))
    pages = []

    for md_path in md_files:
        with open(md_path, 'r', encoding='utf-8') as f:
            md_text = f.read()
        title = extract_title(md_text, md_path)
        body = md_to_html(md_text)
        html = wrap_template(title, body)
        base = os.path.splitext(os.path.basename(md_path))[0] + '.html'
        html_path = os.path.join(HTML_DIR, base)
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html)
        pages.append((base, title))
        print(f'Generated: {base} -> {title}')

    # index.html
    index_html = generate_index(pages)
    index_path = os.path.join(HTML_DIR, 'index.html')
    with open(index_path, 'w', encoding='utf-8') as f:
        f.write(index_html)
    print(f'\nGenerated index.html with {len(pages)} pages.')

if __name__ == '__main__':
    main()

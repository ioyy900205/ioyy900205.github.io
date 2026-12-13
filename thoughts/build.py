#!/usr/bin/env python3
"""Build the whole site from source. Python 3 standard library only.

Sources
  thoughts/content/*.md             札记与随笔（JSON front matter + Markdown）
  thoughts/ai/articles/*/index.html 技术笔记归档（已迁移的静态页面；本脚本同步页眉页脚与样式）
  The PROFILE section below          研究方向、论文、开源工具与履历

Run from the repository root:  python3 thoughts/build.py
"""
from pathlib import Path
from html import escape, unescape
from email.utils import format_datetime
from datetime import datetime, timezone
import re
import json
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
BASE = 'https://ioyy900205.github.io'
NAME = '刘亮'
NAME_EN = 'Liang Liu'
BRAND_TITLE = '刘亮 · Liang Liu'
CSS = '/thoughts/style.css?v=9'
AVATAR = '/thoughts/avatar.jpg?v=1'
EMAIL = 'ioyy900205@gmail.com'
GITHUB = 'https://github.com/ioyy900205'
ISSUES = 'https://github.com/ioyy900205/ioyy900205.github.io/issues'

# ---------- PROFILE ----------
ROLE = '语音分离与增强研究'
ROLE_EN = 'Speech Separation & Enhancement'
AFFIL = '云知声'
AFFIL_EN = 'Unisound'
WORK = [('云知声 · 语音分离与增强研究（当前）', 'Unisound · Researcher, Speech Separation & Enhancement')]

HERO_ZH = ('专注于车载多通道场景下的语音分离、目标说话人提取、降噪与去混响，'
           '关注声学前端在严格因果、低延迟预算与真实远场环境下的落地表现，以及它与下游语音识别的耦合边界。')
HERO_EN = ('Working on in-car multi-channel speech separation, target speaker extraction, and front-end enhancement—'
           'bridging acoustic modeling with causal, low-latency deployment and downstream ASR.')

ABOUT_ZH = ('我在云知声从事语音分离与增强方向的研究与工程落地，日常打交道最多的是车载多通道场景：'
            '多说话人分离、目标说话人提取、音视频多模态分离、车内多音区隔离，以及面向识别前端的降噪与去混响。'
            '相关算法已在车载语音与语音增强产品中量产交付。更早之前，我做过几年计算机视觉（分类、检测与图像复原）。')
ABOUT_EN = ('I work on speech separation and enhancement at Unisound, focusing on multi-channel in-car acoustics: '
            'multi-speaker and zone separation, target speaker extraction, audio-visual speech separation, '
            'noise suppression, and dereverberation, with models shipped in production in-car voice systems. '
            'Earlier, I worked on computer vision.')

RESEARCH_NOW = [
    ('车载多通道语音分离与分音区提取（抗车内非平稳噪声与串扰）',
     'In-car multi-channel speech & zone separation under non-stationary cabin noise'),
    ('多说话人分离、目标说话人提取与音视频多模态融合',
     'Multi-speaker separation, target speaker extraction, and audio-visual fusion'),
    ('面向语音识别（ASR）的降噪、去混响与线性空间滤波约束',
     'ASR-oriented noise suppression, dereverberation, and distortionless spatial filtering'),
    ('严格因果、低算法延迟与边缘端高效推理部署',
     'Strictly causal, low-latency streaming inference and efficient edge deployment'),
]
SHIPPED = ('车载多通道语音前端、单/多麦语音增强量产方案', 'Production in-car multi-channel front-ends & speech enhancement')
RESEARCH_BEFORE = ('图像分类、目标检测与图像复原（2021–2022 技术笔记保留了当时的推导与代码记录）',
                   'Image classification, object detection, and image restoration')

HONORS = [
    ('国家奖学金', 'National Scholarship'),
    ('优秀博士毕业生', 'Outstanding Ph.D. Graduate'),
    ('优秀研究生', 'Outstanding Graduate Student'),
    ('研究生特等奖学金', 'Graduate Special-Class Scholarship'),
    ('第 22 届国际核工程大会（捷克布拉格，2014）最佳海报奖', 'Best Poster Award, ICONE-22 (Prague, 2014)'),
]
EDUCATION = [
    ('博士 · 华北电力大学（2017）', 'Ph.D., North China Electric Power University, 2017'),
    ('学士（双学位） · 武汉大学 / 武汉理工大学（2012）', 'B.S. (Dual Degree), Wuhan University & Wuhan University of Technology, 2012'),
]

PAPER = dict(
    venue='INTERSPEECH 2023',
    title='A Mask Free Neural Network for Monaural Speech Enhancement',
    short='MFNet',
    desc='绕开复数掩码间接估计，以轻量级全局-局部特征块（GLFB）直接在复数谱域学习目标语音映射，在压低参数与计算开销的同时保持谐波结构。',
    desc_en='Direct complex spectral mapping via lightweight Global-Local Feature Blocks (GLFB), avoiding indirect mask estimation overhead.',
    links=[
        ('ISCA 论文', 'https://www.isca-archive.org/interspeech_2023/liu23c_interspeech.html'),
        ('arXiv:2306.04286', 'https://arxiv.org/abs/2306.04286'),
        ('音频样例 Samples', 'https://github.com/ioyy900205/MFNet'),
    ],
)

PROJECTS = [
    ('PaperDeck',
     '结论先行的 4 页论文组会幻灯片构建器。内置独立数字账本与 6 道硬核验门禁，任何指标若无法回溯至原 PDF 页码与表格即阻断构建。',
     '4-slide conclusion-first paper deck builder enforced by a source-traced numeric ledger and 6 build-blocking verification gates.',
     'paperdeck'),
    ('Research Agent Skills',
     '面向算法实验与工程研发的 Agent 协作规范：约束单变量基线对齐、训练日志审计与实验结论的证据复核。',
     'Verification-driven agent workflows for controlled ablations, experiment auditing, and research engineering.',
     'skills'),
]

TECH_PICKS = ['visual-audio-enhancement', 's-dccrn', 'residual-unet', 'conv-tasnet', 'onnx-imagenet']
HOME_NOTES = 6

NAV = [
    ('/thoughts/research/', '研究', 'Research', 'research'),
    ('/thoughts/notes/', '札记', 'Essays', 'notes'),
    ('/thoughts/ai/', '技术归档', 'Archive', 'ai'),
    ('/thoughts/about/', '关于', 'About', 'about'),
]
CATS = {'research': '研究与工程', 'thoughts': '随笔', 'reading': '阅读', 'business': '商业'}
CATS_EN = {'research': 'Research & Engineering', 'thoughts': 'Personal', 'reading': 'Reading', 'business': 'Business'}
TECH_GROUPS = {
    'speech': '语音与音频',
    'models': '深度学习与模型机制',
    'engineering': '工程、训练与推理部署',
    'vision': '计算机视觉',
    'foundations': '编程与算法基础',
    'other': '其他记录',
}
TECH_GROUPS_EN = {
    'speech': 'Speech & Audio',
    'models': 'Deep Learning & Mechanisms',
    'engineering': 'Engineering & Deployment',
    'vision': 'Computer Vision',
    'foundations': 'Programming & Algorithms',
    'other': 'Misc',
}


def e(s):
    return escape(str(s), quote=True)


def inline_md(s):
    """Render inline code and bold safely after HTML escaping."""
    t = e(s)
    t = re.sub(r'`([^`]+)`', r'<code>\1</code>', t)
    t = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', t)
    return t


def write(path, text):
    p = ROOT / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding='utf-8')


def en(s):
    return '<span class="en">' + e(s) + '</span>'


def header(active=''):
    links = ''.join('<a href="' + u + '"' + (' aria-current="page"' if active == k else '') + '>' + zh + '<small>' + en_ +
                    '</small></a>' for u, zh, en_, k in NAV)
    return ('<header class="top"><div class="top-inner"><a class="brand" href="/">' + BRAND_TITLE +
            '<span>Speech Separation &amp; Enhancement · 语音分离与增强</span></a><nav aria-label="主导航 Main">' + links + '</nav></div></header>')


FOOTER = ('<footer class="foot"><div><span>' + BRAND_TITLE + '</span><span class="foot-en">' +
          ROLE + ' · ' + ROLE_EN + '</span></div><div class="foot-links"><a href="mailto:' + EMAIL + '">邮箱 Email</a>'
          '<a href="/thoughts/feed.xml">RSS</a><a href="' + GITHUB + '">GitHub</a>'
          '<a href="' + ISSUES + '">讨论 Discuss</a></div></footer>')


def shell(title, description, body, active='', path='/', head_extra=''):
    return ('<!doctype html>\n<html lang="zh-CN"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<title>' + e(title) + '</title><meta name="description" content="' + e(description) + '">'
            '<meta name="author" content="' + BRAND_TITLE + '"><meta name="theme-color" content="#f6f6f3">'
            '<meta property="og:type" content="website"><meta property="og:title" content="' + e(title) + '">'
            '<meta property="og:description" content="' + e(description) + '"><meta property="og:url" content="' + BASE + path + '">'
            '<meta property="og:image" content="' + BASE + '/thoughts/avatar.jpg"><meta name="twitter:card" content="summary">'
            '<link rel="canonical" href="' + BASE + path + '"><link rel="icon" href="/favicon.png">'
            '<link rel="alternate" type="application/rss+xml" title="' + BRAND_TITLE + '" href="/thoughts/feed.xml">'
            '<link rel="stylesheet" href="' + CSS + '">' + head_extra + '</head>\n<body>' + header(active) +
            '<main class="wrap">' + body + '</main>' + FOOTER + '</body></html>\n')


def redirect(path, to):
    write(path, '<!doctype html>\n<html lang="zh-CN"><head><meta charset="utf-8"><title>' + BRAND_TITLE +
          '</title><link rel="canonical" href="' + BASE + to + '"><meta name="robots" content="noindex">'
          '<meta http-equiv="refresh" content="0; url=' + to + '"></head><body><p>页面已移动至 <a href="' +
          to + '">' + to + '</a>。</p></body></html>\n')


def sec_head(zh, en_='', more_href='', more_text=''):
    more = '<a class="more" href="' + more_href + '">' + more_text + ' →</a>' if more_href else ''
    return '<div class="sec-head"><h2>' + e(zh) + (en(en_) if en_ else '') + '</h2>' + more + '</div>'


def page_intro(eyebrow, zh, en_, p_zh, p_en=''):
    en_block = '<p class="intro-en">' + p_en + '</p>' if p_en else ''
    return ('<section class="page-intro"><div class="eyebrow">' + eyebrow + '</div><h1>' + e(zh) + en(en_) + '</h1><p>' +
            p_zh + '</p>' + en_block + '</section>')


def bi_table(rows, head=('研究主题', 'Topic')):
    return ('<table class="bi"><thead><tr><th>' + head[0] + '</th><th>' + head[1] + '</th></tr></thead><tbody>' +
            ''.join('<tr><td>' + e(z) + '</td><td>' + e(x) + '</td></tr>' for z, x in rows) + '</tbody></table>')


# ---------- 札记 Markdown 渲染 ----------
def md(text):
    out = []
    for b in re.split(r'\n\s*\n', text.strip()):
        b = b.strip()
        if not b:
            continue
        lines = [l.strip() for l in b.splitlines() if l.strip()]
        if b.startswith('### '):
            out.append('<h3>' + inline_md(b[4:]) + '</h3>')
        elif b.startswith('## '):
            out.append('<h2>' + inline_md(b[3:]) + '</h2>')
        elif all(l.startswith('- ') for l in lines):
            out.append('<ul>' + ''.join('<li>' + inline_md(l[2:]) + '</li>' for l in lines) + '</ul>')
        elif all(re.match(r'^\d+\.\s+', l) for l in lines):
            out.append('<ol>' + ''.join('<li>' + inline_md(re.sub(r'^\d+\.\s+', '', l)) + '</li>' for l in lines) + '</ol>')
        elif all(l.startswith('> ') for l in lines):
            out.append('<blockquote>' + ' '.join(inline_md(l[2:]) for l in lines) + '</blockquote>')
        else:
            out.append('<p>' + inline_md(b.replace('\n', ' ')) + '</p>')
    return '\n'.join(out)


def read_notes():
    notes = []
    for p in sorted((ROOT / 'thoughts/content').glob('*.md')):
        _, front, body = p.read_text(encoding='utf-8').split('---\n', 2)
        meta = json.loads(front)
        if meta.get('draft'):
            continue
        meta.update(slug=p.stem, body=body.strip())
        notes.append(meta)
    return sorted(notes, key=lambda x: (x['date'], x.get('order', 0)), reverse=True)


def note_url(n):
    return '/thoughts/notes/' + n['slug'] + '/'


def note_rows(notes):
    return ''.join('<a class="entry" href="' + note_url(n) + '"><span class="entry-meta">' + e(n['date']) +
                   '<br>' + e(n.get('status', CATS[n['category']])) + '</span><span class="entry-main"><strong>' +
                   e(n['title']) + '</strong><span>' + e(n['summary']) + '</span></span></a>' for n in notes)


# ---------- 早期技术笔记归档 ----------
def read_articles():
    arts = []
    for p in sorted((ROOT / 'thoughts/ai/articles').glob('*/index.html')):
        s = p.read_text(encoding='utf-8')
        title = unescape(re.search(r'<h1>(.*?)</h1>', s, re.S).group(1))
        date = re.search(r'class="technical-date">初稿 (\d{4}-\d{2}-\d{2})', s).group(1)
        group = re.search(r'<a class="back" href="/thoughts/ai/#(\w+)"', s).group(1)
        arts.append(dict(slug=p.parent.name, title=title, date=date, group=group, file=p))
    return sorted(arts, key=lambda x: (x['date'], x['title']), reverse=True)


def art_url(a):
    return '/thoughts/ai/articles/' + a['slug'] + '/'


def reshell_article(a):
    """Keep the article body; refresh header, footer, stylesheet and title suffix."""
    s = a['file'].read_text(encoding='utf-8')
    s = re.sub(r'<header class="top">.*?</header>', lambda m: header('ai'), s, count=1, flags=re.S)
    s = re.sub(r'<footer class="foot">.*?</footer>', lambda m: FOOTER, s, count=1, flags=re.S)
    s = re.sub(r'<link rel="stylesheet" href="/thoughts/style\.css[^"]*">',
               lambda m: '<link rel="stylesheet" href="' + CSS + '">', s, count=1)
    s = re.sub(r'<title>(.*) · [^<·]*</title>', lambda m: '<title>' + m.group(1) + ' · ' + NAME + '</title>', s, count=1)
    a['file'].write_text(s, encoding='utf-8')


def tech_rows(arts):
    return ''.join('<a class="entry" href="' + art_url(a) + '"><time class="entry-meta" datetime="' + a['date'] + '">' +
                   a['date'] + '</time><span class="entry-main"><strong>' + e(a['title']) + '</strong><span>' +
                   e(TECH_GROUPS[a['group']]) + ' · ' + e(TECH_GROUPS_EN[a['group']]) + '</span></span></a>' for a in arts)


SEARCH_JS = ("<script>const f=document.getElementById('archive-filter'),a=[...document.querySelectorAll('.archive-row')],"
             "g=[...document.querySelectorAll('.archive-group')],n=document.getElementById('archive-count');"
             "f.addEventListener('input',()=>{const q=f.value.trim().toLowerCase();let k=0;a.forEach(x=>{x.hidden=!x.textContent"
             ".toLowerCase().includes(q);if(!x.hidden)k++});g.forEach(x=>x.hidden=![...x.querySelectorAll('.archive-row')]"
             ".some(y=>!y.hidden));n.textContent=q?k+' 篇匹配':''})</script>")


def tech_page(arts):
    chips = ''.join('<a class="topic-chip" href="#' + k + '">' + e(v) + ' · ' + str(sum(a['group'] == k for a in arts)) + '</a>'
                    for k, v in TECH_GROUPS.items() if any(a['group'] == k for a in arts))
    groups = ''
    for k, v in TECH_GROUPS.items():
        g = [a for a in arts if a['group'] == k]
        if not g:
            continue
        groups += ('<section class="archive-group" id="' + k + '"><div class="sec-head"><h2>' + e(v) + en(TECH_GROUPS_EN[k]) +
                   '</h2><span class="muted">' + str(len(g)) + ' 篇</span></div>' + ''.join(
                       '<article class="archive-row"><time datetime="' + a['date'] + '">' + a['date'] + '</time><a href="' +
                       art_url(a) + '">' + e(a['title']) + '</a></article>' for a in g) + '</section>')
    n = str(len(arts))
    return (page_intro('ARCHIVE · 2021 — 2023', '技术笔记归档', 'Tech Notes Archive',
                       '2021 至 2023 年间写下的 ' + n + ' 篇学习与实践记录，涵盖语音增强与分离、早期计算机视觉模型、PyTorch 机制及 ONNX/NCNN 推理验证。'
                       '均保留原始写作日期；近期关于算法机制与实验方法论的总结见<a href="/thoughts/notes/">札记</a>。',
                       n + ' working notes written between 2021 and 2023 on speech enhancement, deep learning mechanisms, and inference deployment.') +
            '<div class="archive-search"><label for="archive-filter">按标题检索</label><input id="archive-filter" '
            'type="search" placeholder="例如 Conv-TasNet, S-DCCRN, ONNX, ResNet"><span id="archive-count" aria-live="polite"></span></div>'
            '<div class="topic-chips">' + chips + '</div>' + groups + SEARCH_JS)


# ---------- 论文与项目组件 ----------
def feature_card():
    links = ''.join('<a href="' + u + '">' + t + ' ↗</a>' for t, u in PAPER['links'])
    return ('<article class="feature"><div class="eyebrow">' + PAPER['venue'] + ' · 第一作者 First Author</div><h3>' +
            PAPER['short'] + '：' + e(PAPER['title']) + '</h3><p>' + e(PAPER['desc']) + '</p><p class="p-en">' +
            e(PAPER['desc_en']) + '</p><div class="feature-links">' + links + '</div></article>')


def project_grid(items):
    return '<div class="project-grid">' + ''.join(
        '<a class="project" href="' + GITHUB + '/' + e(repo) + '"><strong>' + e(name) + ' ↗</strong><p>' + e(zh) +
        '</p><p class="p-en">' + e(en_) + '</p></a>' for name, zh, en_, repo in items) + '</div>'


def research_block():
    return (bi_table(RESEARCH_NOW, ('当前主线：语音分离与增强', 'Current Focus')) +
            '<p class="before"><strong>量产落地</strong> · ' + e(SHIPPED[0]) + '<br><span class="p-en"><strong>Shipped</strong> · ' +
            e(SHIPPED[1]) + '</span></p><p class="before"><strong>早期经历</strong> · ' + e(RESEARCH_BEFORE[0]) + '</p>')


# ---------- build ----------
notes = read_notes()
arts = read_articles()
by_slug = {a['slug']: a for a in arts}
for a in arts:
    reshell_article(a)

# 1. 首页
hero = ('<section class="hero"><img class="avatar" src="' + AVATAR + '" alt="' + BRAND_TITLE + '" width="112" height="112" '
        'fetchpriority="high"><div class="hero-copy"><h1>' + NAME + en(NAME_EN) + '</h1><p class="hero-role">' + ROLE + ' · ' + AFFIL +
        '<span class="hero-role-en">' + ROLE_EN + ' · ' + AFFIL_EN + '</span></p><p class="hero-desc">' + HERO_ZH + '</p>'
        '<p class="hero-desc p-en">' + HERO_EN + '</p><div class="hero-links">'
        '<a href="/thoughts/notes/">研究札记 Essays</a>'
        '<a href="' + PAPER['links'][1][1] + '">MFNet 论文 ↗</a>'
        '<a href="' + GITHUB + '">GitHub ↗</a>'
        '<a href="/thoughts/about/">关于与履历</a></div></div></section>')

picks = [by_slug[s] for s in TECH_PICKS if s in by_slug]
home = (hero +
        '<section class="section">' + sec_head('研究与开源工具', 'Selected Work', '/thoughts/research/', '完整研究方向') +
        feature_card() + project_grid(PROJECTS) + '</section>' +
        '<section class="section">' + sec_head('研究札记与随笔', 'Essays & Notes', '/thoughts/notes/', '全部札记') +
        '<p class="sec-note">记录算法实验、前端落地与工程工具设计里反复遇到的问题与边界判断。</p>'
        '<div class="entries">' + note_rows(notes[:HOME_NOTES]) + '</div></section>' +
        '<section class="section">' + sec_head('早期技术归档', 'Tech Archive (2021–2023)', '/thoughts/ai/', '全部 ' + str(len(arts)) + ' 篇') +
        '<p class="sec-note">早期论文精读、网络结构拆解与部署对齐笔记选摘。</p>'
        '<div class="entries">' + tech_rows(picks) + '</div></section>')

write('index.html', shell(BRAND_TITLE + ' · ' + ROLE, HERO_ZH, home, 'home', '/'))

# 2. 研究
rnotes = [n for n in notes if n['category'] == 'research']
speech_arts = [by_slug[s] for s in ['visual-audio-enhancement', 's-dccrn', 'residual-unet', 'conv-tasnet'] if s in by_slug]
research = (page_intro('RESEARCH & ENGINEERING', '研究与工程', 'Research',
                       '工作重心在车载多通道声学环境下的语音分离与增强。除网络结构本身外，我更关心两件事：'
                       '一是增强前端在严格因果流式约束下与下游语音识别的真实交互机制；二是如何用硬核验门禁把实验复核与文献溯源流程固化下来。',
                       'Focusing on in-car multi-channel speech separation, causal front-ends for ASR, and verification-gated research workflows.') +
            '<section class="section">' + sec_head('研究课题', 'Topics') + research_block() + '</section>' +
            '<section class="section">' + sec_head('代表论文', 'Publication') + feature_card() + '</section>' +
            '<section class="section">' + sec_head('研究工程开源', 'Open-Source Tooling', GITHUB, 'GitHub') + project_grid(PROJECTS) + '</section>')
if rnotes:
    research += ('<section class="section">' + sec_head('相关研究札记', 'Research Notes', '/thoughts/notes/#research', '全部') +
                 '<div class="entries">' + note_rows(rnotes) + '</div></section>')
research += ('<section class="section">' + sec_head('早期语音论文笔记', 'Archive Picks', '/thoughts/ai/#speech', '全部语音归档') +
             '<div class="entries">' + tech_rows(speech_arts) + '</div></section>')

write('thoughts/research/index.html', shell('研究 · ' + BRAND_TITLE,
                                            '车载多通道语音分离与增强研究、MFNet 论文及科研工程开源工具。',
                                            research, 'research', '/thoughts/research/'))

# 3. 技术笔记归档
write('thoughts/ai/index.html', shell('技术笔记归档 · ' + BRAND_TITLE,
                                      '2021–2023 年间关于语音增强、深度学习机制与推理部署的 71 篇技术笔记。',
                                      tech_page(arts), 'ai', '/thoughts/ai/'))

# 4. 札记与随笔
nbody = page_intro('ESSAYS & NOTES', '札记与随笔', 'Essays',
                   '这里放的是做完实验、踩过坑或读完书之后真正想明白了一部分的记录。重点不在罗列结论，而在把推理链条与成立的边界写清楚。')
for k, v in CATS.items():
    g = [n for n in notes if n['category'] == k]
    if g:
        nbody += ('<section class="section" id="' + k + '">' + sec_head(v, CATS_EN[k]) + '<div class="entries">' +
                  note_rows(g) + '</div></section>')
write('thoughts/notes/index.html', shell('札记 · ' + BRAND_TITLE,
                                         '关于语音前端机制、实验归因、工程门禁与个人体验的札记与随笔。',
                                         nbody, 'notes', '/thoughts/notes/'))
for k in ('thoughts', 'reading', 'business'):
    redirect('thoughts/' + k + '/index.html', '/thoughts/notes/#' + k)

for n in notes:
    meta_label = e(n['date']) + ' · ' + e(n.get('status', CATS[n['category']]))
    body = ('<article class="article"><a class="back" href="/thoughts/notes/#' + n['category'] + '">← 返回札记 · ' +
            CATS[n['category']] + '</a><div class="eyebrow article-meta">' + meta_label + '</div><h1>' + e(n['title']) +
            '</h1><p class="article-deck">' + e(n['summary']) + '</p><div class="prose">' + md(n['body']) +
            '</div><div class="article-end"><a href="' + ISSUES + '">参与讨论 Discuss ↗</a>'
            '<a href="https://github.com/ioyy900205/ioyy900205.github.io/commits/main/thoughts/content/' +
            n['slug'] + '.md">修订记录 History ↗</a></div></article>')
    write('thoughts/notes/' + n['slug'] + '/index.html', shell(n['title'] + ' · ' + NAME, n['summary'], body, 'notes', note_url(n)))

# 5. 关于与履历
paper_links = ' · '.join('<a href="' + u + '">' + t + '</a>' for t, u in PAPER['links'])
about = ('<article class="article"><div class="eyebrow">ABOUT</div><h1>关于' + en('About') + '</h1>'
         '<p class="article-deck">' + BRAND_TITLE + ' · ' + ROLE + '（' + AFFIL + '）'
         '<span class="p-en">' + ROLE_EN + ' Researcher at ' + AFFIL_EN + '</span></p><div class="prose">'
         '<h2>背景与方向' + en('Background') + '</h2><p>' + ABOUT_ZH + '</p><p class="p-en">' + ABOUT_EN + '</p>' +
         research_block() +
         '<h2>代表论文' + en('Publication') + '</h2><p><strong>' + PAPER['short'] + '：' + e(PAPER['title']) + '</strong><br>' +
         PAPER['venue'] + ' · 第一作者 First Author · ' + paper_links + '</p><p>' + e(PAPER['desc']) + '</p>'
         '<h2>工作与教育' + en('Experience & Education') + '</h2>' +
         bi_table(WORK + EDUCATION, ('履历', 'Experience & Degree')) +
         '<h2>曾获奖项' + en('Honors') + '</h2>' + bi_table(HONORS, ('奖项', 'Award')) +
         '<h2>联系与交流' + en('Contact') + '</h2><p>学术与技术交流可直接发邮件至 <a href="mailto:' + EMAIL + '">' + EMAIL + '</a>；'
         '开源代码见 <a href="' + GITHUB + '">GitHub</a>；对某篇札记有不同判断或补充反例，欢迎在'
         '<a href="' + ISSUES + '">仓库 Issues</a> 公开讨论。</p>'
         '<h2>关于本站' + en('Colophon') + '</h2><p>本站使用纯静态 HTML 与无第三方依赖的 Python 标准库脚本构建。'
         '「技术归档」保留了 2021–2023 年间的原始学习推导与代码验证记录；「札记」则专门收录近年在算法机制、实验口径与工程落地上经过反复推敲的判断。</p>'
         '</div></article>')
write('thoughts/about/index.html', shell('关于 · ' + BRAND_TITLE,
                                         '刘亮（Liang Liu）的研究方向、代表论文、教育工作履历与联系方式。',
                                         about, 'about', '/thoughts/about/'))
redirect('about/index.html', '/thoughts/about/')

# RSS
rss = ET.Element('rss', version='2.0')
ch = ET.SubElement(rss, 'channel')
for k, v in [('title', BRAND_TITLE), ('link', BASE + '/'), ('description', ROLE + ' · ' + ROLE_EN), ('language', 'zh-CN')]:
    ET.SubElement(ch, k).text = v
for n in notes:
    i = ET.SubElement(ch, 'item')
    for k, v in [('title', n['title']), ('link', BASE + note_url(n)), ('guid', BASE + note_url(n)),
                 ('description', n['summary'] + '\n\n' + n['body']),
                 ('pubDate', format_datetime(datetime.fromisoformat(n['date']).replace(tzinfo=timezone.utc))),
                 ('category', CATS[n['category']])]:
        ET.SubElement(i, k).text = v
write('thoughts/feed.xml', '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(rss, encoding='unicode'))

# Sitemap
urls = ['/', '/thoughts/research/', '/thoughts/ai/', '/thoughts/notes/', '/thoughts/about/'] + \
       [note_url(n) for n in notes] + [art_url(a) for a in arts]
write('sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
      ''.join('  <url><loc>' + BASE + u + '</loc></url>\n' for u in urls) + '</urlset>\n')

print('Built', len(notes), 'notes,', len(arts), 'articles')

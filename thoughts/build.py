#!/usr/bin/env python3
"""Build the whole site from source. Python 3 standard library only.

Sources
  thoughts/content/*.md             随想（JSON front matter + simple Markdown）
  thoughts/ai/articles/*/index.html 技术笔记正文（已迁移的静态页面；本脚本只更新页眉页脚）
  The PROFILE section below          个人信息、研究方向、论文、荣誉、教育、项目（中英双语，与 GitHub 封面一致）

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
NAME = 'liuliang'
CSS = '/thoughts/style.css?v=8'
AVATAR = '/thoughts/avatar.jpg?v=1'
EMAIL = 'ioyy900205@gmail.com'
GITHUB = 'https://github.com/ioyy900205'
ISSUES = 'https://github.com/ioyy900205/ioyy900205.github.io/issues'

# ---------- PROFILE (keep in sync with the GitHub profile README) ----------
ROLE = '语音分离与增强研究者'
ROLE_EN = 'Speech Separation & Enhancement Researcher'
AFFIL = '云知声'
AFFIL_EN = 'Unisound'
WORK = [('云知声，语音分离与增强（当前）', 'Unisound, speech separation and enhancement (current)')]
FOCUS_ZH = ('多说话人分离、目标说话人提取、音视频语音分离、车载多音区分离，以及降噪与去混响')
FOCUS_EN = ('multi-speaker separation, target speaker extraction, audio-visual speech separation, in-car zone separation, '
            'plus noise suppression and dereverberation')
INTRO = ('目前在云知声，主要做语音分离与增强，重点是车载多通道场景：' + FOCUS_ZH + '。车载和语音增强方向都有产品落地。'
         '早年做图像方向的 AI。Interspeech 2023 论文 MFNet 第一作者。')
INTRO_EN = ('I work at Unisound on speech separation and enhancement, with a focus on in-car multi-channel audio: ' + FOCUS_EN +
            '. My work has shipped in in-car and speech enhancement products. Before speech, I worked on image AI. '
            'First author of MFNet (Interspeech 2023).')
ABOUT_ZH = ('我是刘亮，目前在云知声工作，主要做语音分离与增强，重点是车载多通道场景：' + FOCUS_ZH +
            '。车载和语音增强方向都有产品落地。早年做的是图像方向的 AI。我也用 AI Agent 把科研流程做得更可复用。')
ABOUT_EN = ('I am Liang Liu (liuliang), currently at Unisound, working on speech separation and enhancement with a focus on '
            'in-car multi-channel audio: ' + FOCUS_EN + '. My work has shipped in in-car and speech enhancement products. '
            'Before moving to speech, I worked on image AI. I also use AI agents to make research workflows reproducible.')
RESEARCH_NOW = [('语音分离：多说话人分离、目标说话人提取', 'Speech separation: multi-speaker separation, target speaker extraction'),
                ('音视频语音分离', 'Audio-visual speech separation'),
                ('车载多通道语音分离（分音区、抗车内噪声）', 'In-car multi-channel speech separation (zone separation, in-cabin noise)'),
                ('降噪与语音增强', 'Noise suppression and speech enhancement'),
                ('去混响', 'Dereverberation'),
                ('面向语音识别的前端', 'Front-ends for speech recognition'),
                ('实时、因果与高效部署', 'Real-time, causal and efficient deployment')]
SHIPPED = ('车载语音、语音增强', 'In-car voice and speech enhancement products')
RESEARCH_BEFORE = ('图像分类、目标检测、图像复原', 'Image classification, object detection, image restoration')
HONORS = [('国家奖学金', 'National Scholarship'),
          ('优秀博士', 'Outstanding Ph.D. Graduate'),
          ('优秀研究生', 'Outstanding Graduate Student'),
          ('研究生特等奖学金', 'Graduate Special-Class Scholarship'),
          ('第 22 届国际核工程大会（捷克布拉格，2014）最佳海报奖', 'Best Poster Award, ICONE-22 (Prague, Czech Republic, 2014)')]
EDUCATION = [('博士，华北电力大学，2017', 'Ph.D., North China Electric Power University, 2017'),
             ('学士（双学位），武汉大学 / 武汉理工大学，2012', 'B.S. (dual degree), Wuhan University & Wuhan University of Technology, 2012')]
PAPER = dict(
    venue='INTERSPEECH 2023',
    title='A Mask Free Neural Network for Monaural Speech Enhancement',
    short='MFNet',
    desc='不依赖掩码、直接做谱映射的单通道语音增强网络，由轻量的 GLFB 模块堆叠而成。',
    desc_en='A simple, direct mapping network for single-channel speech enhancement, built from lightweight GLFB blocks.',
    links=[('论文 Paper', 'https://www.isca-archive.org/interspeech_2023/liu23c_interspeech.html'),
           ('arXiv', 'https://arxiv.org/abs/2306.04286'),
           ('音频样例 Samples', 'https://github.com/ioyy900205/MFNet')],
)
PROJECTS = [
    ('PaperDeck', '把论文做成 4 页结论先行的组会 PPT，每个数字都回溯到原文', 'Conclusion-first 4-slide paper decks; every number traced to the source PDF', 'paperdeck'),
    ('Research agent skills', '可复用的 AI Agent 科研与工程工作流', 'Reusable AI agent workflows for research and engineering', 'skills'),
]
TECH_PICKS = ['speech-enhancement-survey', 'conv-tasnet', 'audio-visual-separation', 'gfnet', 'bce-loss']
HOME_NOTES = 4

NAV = [('/thoughts/research/', '研究', 'Research', 'research'), ('/thoughts/ai/', '技术笔记', 'Tech Notes', 'ai'),
       ('/thoughts/notes/', '随想', 'Essays', 'notes'), ('/thoughts/about/', '关于', 'About', 'about')]
CATS = {'thoughts': '随笔', 'reading': '阅读', 'research': '研究', 'business': '商业'}
CATS_EN = {'thoughts': 'Thoughts', 'reading': 'Reading', 'research': 'Research', 'business': 'Business'}
STATUS = {'种子': '待展开', '笔记': '笔记', '文章': '文章'}
TECH_GROUPS = {'speech': '语音与音频', 'vision': '计算机视觉', 'models': '深度学习与模型机制',
               'engineering': '工程、训练与部署', 'foundations': '编程与算法基础', 'other': '其他技术记录'}
TECH_GROUPS_EN = {'speech': 'Speech & Audio', 'vision': 'Computer Vision', 'models': 'Deep Learning & Mechanisms',
                  'engineering': 'Engineering & Deployment', 'foundations': 'Programming & Algorithms', 'other': 'Other'}


def e(s):
    return escape(str(s), quote=True)


def write(path, text):
    p = ROOT / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding='utf-8')


def en(s):
    """English companion text, rendered smaller and muted next to Chinese."""
    return '<span class="en">' + e(s) + '</span>'


def header(active=''):
    links = ''.join('<a href="' + u + '"' + (' aria-current="page"' if active == k else '') + '>' + zh + '<small>' + en_ +
                    '</small></a>' for u, zh, en_, k in NAV)
    return ('<header class="top"><div class="top-inner"><a class="brand" href="/">' + NAME +
            '<span>Speech Separation · 语音分离与增强</span></a><nav aria-label="主导航 Main">' + links + '</nav></div></header>')


FOOTER = ('<footer class="foot"><div><span>' + NAME + ' · 保持好奇，允许修正。</span><span class="foot-en">Stay curious, '
          'stay open to correction.</span></div><div class="foot-links"><a href="mailto:' + EMAIL + '">邮箱 Email</a>'
          '<a href="/thoughts/feed.xml">RSS</a><a href="' +
          GITHUB + '">GitHub</a><a href="' + ISSUES + '">交流 Discuss</a></div></footer>')


def shell(title, description, body, active='', path='/', head_extra=''):
    return ('<!doctype html>\n<html lang="zh-CN"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<title>' + e(title) + '</title><meta name="description" content="' + e(description) + '">'
            '<meta name="author" content="' + NAME + '"><meta name="theme-color" content="#f6f6f3">'
            '<meta property="og:type" content="website"><meta property="og:title" content="' + e(title) + '">'
            '<meta property="og:description" content="' + e(description) + '"><meta property="og:url" content="' + BASE + path + '">'
            '<meta property="og:image" content="' + BASE + '/thoughts/avatar.jpg"><meta name="twitter:card" content="summary">'
            '<link rel="canonical" href="' + BASE + path + '"><link rel="icon" href="/favicon.png">'
            '<link rel="alternate" type="application/rss+xml" title="' + NAME + '" href="/thoughts/feed.xml">'
            '<link rel="stylesheet" href="' + CSS + '">' + head_extra + '</head>\n<body>' + header(active) +
            '<main class="wrap">' + body + '</main>' + FOOTER + '</body></html>\n')


def redirect(path, to):
    write(path, '<!doctype html>\n<html lang="zh-CN"><head><meta charset="utf-8"><title>' + NAME +
          '</title><link rel="canonical" href="' + BASE + to + '"><meta name="robots" content="noindex">'
          '<meta http-equiv="refresh" content="0; url=' + to + '"></head><body><p>页面已移动到 Moved to <a href="' +
          to + '">' + to + '</a>。</p></body></html>\n')


def sec_head(zh, en_='', more_href='', more_text=''):
    more = '<a class="more" href="' + more_href + '">' + more_text + ' →</a>' if more_href else ''
    return '<div class="sec-head"><h2>' + e(zh) + (en(en_) if en_ else '') + '</h2>' + more + '</div>'


def page_intro(eyebrow, zh, en_, p_zh, p_en):
    return ('<section class="page-intro"><div class="eyebrow">' + eyebrow + '</div><h1>' + e(zh) + en(en_) + '</h1><p>' +
            p_zh + '</p><p class="intro-en">' + p_en + '</p></section>')


def bi_table(rows, head=('中文', 'English')):
    return ('<table class="bi"><thead><tr><th>' + head[0] + '</th><th>' + head[1] + '</th></tr></thead><tbody>' +
            ''.join('<tr><td>' + e(z) + '</td><td>' + e(x) + '</td></tr>' for z, x in rows) + '</tbody></table>')


# ---------- 随想 ----------
def md(text):
    out = []
    for b in re.split(r'\n\s*\n', text.strip()):
        if not b.strip():
            continue
        if b.startswith('## '):
            out.append('<h2>' + e(b[3:]) + '</h2>')
        elif all(l.startswith('- ') for l in b.splitlines()):
            out.append('<ul>' + ''.join('<li>' + e(l[2:]) + '</li>' for l in b.splitlines()) + '</ul>')
        else:
            out.append('<p>' + e(b).replace('\n', ' ') + '</p>')
    return '\n'.join(out)


def read_notes():
    notes = []
    for p in sorted((ROOT / 'thoughts/content').glob('*.md')):
        _, front, body = p.read_text(encoding='utf-8').split('---\n', 2)
        meta = json.loads(front)
        if meta.get('draft'):          # "draft": true → 不发布，写好后改成 false 或删掉这一行
            continue
        meta.update(slug=p.stem, body=body.strip())
        notes.append(meta)
    return sorted(notes, key=lambda x: (x['date'], x.get('order', 0)), reverse=True)


def note_url(n):
    return '/thoughts/notes/' + n['slug'] + '/'


def note_rows(notes):
    return ''.join('<a class="entry" href="' + note_url(n) + '"><span class="entry-meta">' + e(CATS[n['category']]) +
                   ' · ' + e(STATUS.get(n['status'], n['status'])) + '</span><span class="entry-main"><strong>' +
                   e(n['title']) + '</strong><span>' + e(n['summary']) + '</span></span></a>' for n in notes)


# ---------- 技术笔记 ----------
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
             ".some(y=>!y.hidden));n.textContent=q?k+' 篇匹配 matches':''})</script>")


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
    return (page_intro('TECH NOTES · 2021 — NOW', '技术笔记', 'Tech Notes',
                       n + ' 篇学习与研究笔记，从早年的计算机视觉、深度学习与工程实践，到现在的语音分离与增强。保留初稿日期；早期内容未全面重新审校。'
                       '公开代码与论文见<a href="/thoughts/research/">研究</a>。',
                       n + ' study and research notes, from early work on computer vision, deep learning and engineering to '
                       'today\'s speech separation and enhancement. Written in Chinese; original draft dates are kept.') +
            '<div class="archive-search"><label for="archive-filter">搜索标题 Search titles</label><input id="archive-filter" '
            'type="search" placeholder="例如 e.g. Conv-TasNet, ResNet, ONNX"><span id="archive-count" aria-live="polite"></span></div>'
            '<div class="topic-chips">' + chips + '</div>' + groups + SEARCH_JS)


# ---------- 论文与项目 ----------
def feature_card():
    links = ''.join('<a href="' + u + '">' + t + ' ↗</a>' for t, u in PAPER['links'])
    return ('<article class="feature"><div class="eyebrow">' + PAPER['venue'] + ' · 第一作者 First author</div><h3>' +
            PAPER['short'] + '：' + e(PAPER['title']) + '</h3><p>' + e(PAPER['desc']) + '</p><p class="p-en">' +
            e(PAPER['desc_en']) + '</p><div class="feature-links">' + links + '</div></article>')


def project_grid(items):
    return '<div class="project-grid">' + ''.join(
        '<a class="project" href="' + GITHUB + '/' + e(repo) + '"><strong>' + e(name) + ' ↗</strong><p>' + e(zh) +
        '</p><p class="p-en">' + e(en_) + '</p></a>' for name, zh, en_, repo in items) + '</div>'


def honors_list():
    return '<ul class="honors">' + ''.join('<li><strong>' + e(z) + '</strong>' + en(x) + '</li>' for z, x in HONORS) + '</ul>'


def research_block():
    return (bi_table(RESEARCH_NOW, ('当前：语音分离与增强', 'Now: Speech separation & enhancement')) +
            '<p class="before"><strong>产品落地</strong> · ' + e(SHIPPED[0]) + '<br><span class="p-en"><strong>Shipped</strong> · ' +
            e(SHIPPED[1]) + '</span></p><p class="before"><strong>过去：图像方向的 AI</strong> · ' + e(RESEARCH_BEFORE[0]) +
            '<br><span class="p-en"><strong>Before: Image AI</strong> · ' + e(RESEARCH_BEFORE[1]) + '</span></p>')


# ---------- build ----------
notes = read_notes()
arts = read_articles()
by_slug = {a['slug']: a for a in arts}
for a in arts:
    reshell_article(a)

# 首页
hero = ('<section class="hero"><img class="avatar" src="' + AVATAR + '" alt="' + NAME + '" width="112" height="112" '
        'fetchpriority="high"><div class="hero-copy"><h1>' + NAME + '</h1><p class="hero-role">' + ROLE + ' · ' + AFFIL +
        '<span class="hero-role-en">' + ROLE_EN + ' · ' + AFFIL_EN + '</span></p><p class="hero-desc">' + INTRO + '</p><p class="hero-desc p-en">' +
        INTRO_EN + '</p><div class="hero-links"><a href="' + GITHUB + '">GitHub ↗</a><a href="' + PAPER['links'][1][1] +
        '">论文 Paper ↗</a><a href="/thoughts/about/">关于 About</a><a href="/thoughts/feed.xml">RSS</a></div></div></section>')
picks = sorted((by_slug[s] for s in TECH_PICKS if s in by_slug), key=lambda a: a['date'], reverse=True)
home = (hero +
        '<section class="section">' + sec_head('研究', 'Research', '/thoughts/research/', '全部 All') + feature_card() +
        project_grid(PROJECTS) + '</section>'
        '<section class="section">' + sec_head('荣誉', 'Honors', '/thoughts/about/', '更多 More') + honors_list() + '</section>'
        '<section class="section">' + sec_head('技术笔记', 'Tech Notes', '/thoughts/ai/', '全部 ' + str(len(arts)) + ' 篇') +
        '<div class="entries">' + tech_rows(picks) + '</div></section>'
        '<section class="section">' + sec_head('随想', 'Essays', '/thoughts/notes/', '全部 All') +
        '<p class="sec-note">尚在展开的问题，会随阅读和经验持续修订。<span class="p-en">Open questions, written in Chinese '
        'and revised over time.</span></p><div class="entries">' + note_rows(notes[:HOME_NOTES]) + '</div></section>')
write('index.html', shell(NAME + ' · ' + ROLE + ' · ' + ROLE_EN, INTRO_EN, home, 'home', '/'))

# 研究
research = (page_intro('RESEARCH', '研究', 'Research',
                       '目前主要做语音分离与增强，重点是车载多通道场景：' + FOCUS_ZH + '。车载和语音增强方向都有产品落地。'
                       '早年做图像方向的 AI，技术笔记里保留了这部分记录。也关心模型里真正起作用的机制，以及如何用 AI 工具把科研流程做得更可复用。',
                       'I work on speech separation and enhancement, with a focus on in-car multi-channel audio: ' + FOCUS_EN +
                       '. My work has shipped in in-car and speech enhancement products. Earlier I worked on image AI. I also care '
                       'about which mechanisms actually make models work, and about reproducible, AI-assisted research workflows.') +
            '<section class="section">' + sec_head('研究方向', 'Directions') + research_block() + '</section>'
            '<section class="section">' + sec_head('论文', 'Publication') + feature_card() + '</section>'
            '<section class="section">' + sec_head('开源项目', 'Projects', GITHUB, 'GitHub') + project_grid(PROJECTS) + '</section>')
speech = [a for a in arts if a['group'] == 'speech'][:4]
research += ('<section class="section">' + sec_head('语音相关笔记', 'Speech notes', '/thoughts/ai/#speech', '全部 All') +
             '<div class="entries">' + tech_rows(speech) + '</div></section>')
rnotes = [n for n in notes if n['category'] == 'research']
if rnotes:
    research += ('<section class="section">' + sec_head('研究随想', 'Research essays') + '<div class="entries">' +
                 note_rows(rnotes) + '</div></section>')
write('thoughts/research/index.html', shell('研究 Research · ' + NAME, 'Speech separation and enhancement research, publication and projects. '
                                            '语音分离与增强研究、论文与开源项目。', research, 'research', '/thoughts/research/'))

# 技术笔记
write('thoughts/ai/index.html', shell('技术笔记 Tech Notes · ' + NAME, '语音分离与增强、深度学习与工程实践的技术笔记。 '
                                      'Technical notes on speech, deep learning and engineering.', tech_page(arts), 'ai', '/thoughts/ai/'))

# 随想
nbody = page_intro('ESSAYS', '随想', 'Essays',
                   '读书、工作和生活中值得追问的问题。「待展开」表示还只是一个问题，「笔记」有了初步判断，「文章」是经过修正的完整论述。',
                   'Questions from reading, work and life, written in Chinese. Each one grows from an open question to a note to a '
                   'finished essay as it gets revised.')
for k, v in CATS.items():
    g = [n for n in notes if n['category'] == k]
    if g:
        nbody += ('<section class="section" id="' + k + '">' + sec_head(v, CATS_EN[k]) + '<div class="entries">' +
                  note_rows(g) + '</div></section>')
write('thoughts/notes/index.html', shell('随想 Essays · ' + NAME, '关于阅读、人性、研究与商业的问题与笔记。 Essays and open questions.',
                                         nbody, 'notes', '/thoughts/notes/'))
for k in ('thoughts', 'reading', 'business'):
    redirect('thoughts/' + k + '/index.html', '/thoughts/notes/#' + k)

for n in notes:
    draft = ('<aside class="draft">待展开的问题：初稿由 AI 协助整理，之后会依据我自己的阅读与判断修订。<br>'
             'An open question: the first draft was organised with AI help and will be revised from my own reading and judgement.</aside>'
             if n['status'] == '种子' else '')
    body = ('<article class="article"><a class="back" href="/thoughts/notes/#' + n['category'] + '">← 随想 · ' +
            CATS[n['category']] + '</a><div class="eyebrow article-meta">' + e(n['date']) + ' · ' +
            e(STATUS.get(n['status'], n['status'])) + '</div><h1>' + e(n['title']) + '</h1><p class="article-deck">' +
            e(n['summary']) + '</p>' + draft + '<div class="prose">' + md(n['body']) + '</div><div class="article-end"><a href="' +
            ISSUES + '">参与讨论 Discuss ↗</a><a href="https://github.com/ioyy900205/ioyy900205.github.io/commits/main/thoughts/content/' +
            n['slug'] + '.md">修改记录 History ↗</a></div></article>')
    write('thoughts/notes/' + n['slug'] + '/index.html', shell(n['title'] + ' · ' + NAME, n['summary'], body, 'notes', note_url(n)))

# 关于
paper_links = ' · '.join('<a href="' + u + '">' + t + '</a>' for t, u in PAPER['links'])
about = ('<article class="article"><div class="eyebrow">ABOUT</div><h1>关于 ' + NAME + en('About') + '</h1>'
         '<p class="article-deck">' + ROLE + ' · ' + AFFIL + '<span class="p-en">' + ROLE_EN + ' · ' + AFFIL_EN + '</span></p><div class="prose">'
         '<h2>关于我' + en('About me') + '</h2><p>' + ABOUT_ZH + '</p><p class="p-en">' + ABOUT_EN + '</p>'
         '<h2>研究方向' + en('Research') + '</h2>' + research_block() +
         '<h2>论文' + en('Publication') + '</h2><p><strong>' + PAPER['short'] + '：' + e(PAPER['title']) + '</strong><br>' +
         PAPER['venue'] + ' · 第一作者 First author<br>' + paper_links + '</p><p>' + e(PAPER['desc']) + '</p><p class="p-en">' +
         e(PAPER['desc_en']) + '</p>'
         '<h2>荣誉' + en('Honors') + '</h2>' + bi_table(HONORS, ('奖项', 'Award')) +
         '<h2>工作' + en('Work') + '</h2>' + bi_table(WORK, ('单位', 'Affiliation')) +
         '<h2>教育' + en('Education') + '</h2>' + bi_table(EDUCATION, ('学位', 'Degree')) +
         '<h2>联系' + en('Contact') + '</h2><p>邮件联系：<a href="mailto:' + EMAIL + '">' + EMAIL + '</a>；代码与项目见 <a href="' + GITHUB + '">GitHub</a>；对文章有不同看法，欢迎在<a href="' +
         ISSUES + '">公开讨论区</a>留言。</p><p class="p-en">Email: <a href="mailto:' + EMAIL + '">' + EMAIL + '</a>. Code and projects are on <a href="' + GITHUB + '">GitHub</a>. '
         'Different views on any note are welcome in the <a href="' + ISSUES + '">public discussion</a>.</p>'
         '<h2>关于这个网站' + en('About this site') + '</h2><p>研究和技术笔记记录做过的事；随想记录还没想清楚的问题，'
         '并希望多年后回看，仍能辨认自己曾经相信什么，又因为什么改变了看法。部分随想的初稿由 AI 协助整理，之后以我自己的阅读、经验和判断修订，'
         '事实、猜测与观点尽量分开。</p><p class="p-en">Research and tech notes record what I have done; essays record questions I '
         'have not settled yet, so that years from now I can still see what I once believed and why I changed my mind. Some essay '
         'drafts were organised with AI help and are revised from my own reading, experience and judgement.</p>'
         '</div></article>')
write('thoughts/about/index.html', shell('关于 About · ' + NAME, ROLE_EN + '. ' + ROLE + '。研究方向、论文、荣誉、教育与联系方式。',
                                         about, 'about', '/thoughts/about/'))
redirect('about/index.html', '/thoughts/about/')

# RSS
rss = ET.Element('rss', version='2.0')
ch = ET.SubElement(rss, 'channel')
for k, v in [('title', NAME), ('link', BASE + '/'), ('description', ROLE_EN + ' · ' + ROLE), ('language', 'zh-CN')]:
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

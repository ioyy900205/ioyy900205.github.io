#!/usr/bin/env python3
"""Build the whole site from source. Python 3 standard library only.

Sources
  thoughts/content/*.md            随想（JSON front matter + simple Markdown）
  thoughts/ai/articles/*/index.html 技术笔记正文（已迁移的静态页面；本脚本只更新页眉页脚）
  PROFILE / PAPER / PROJECTS       本文件中的个人信息与项目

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
CSS = '/thoughts/style.css?v=5'
AVATAR = '/thoughts/avatar.jpg?v=1'
GITHUB = 'https://github.com/ioyy900205'
ISSUES = 'https://github.com/ioyy900205/ioyy900205.github.io/issues'

ROLE = '语音增强与音频 AI 研究者'
INTRO = ('研究语音增强、信号处理与机器学习，Interspeech 2023 论文 MFNet 第一作者。'
         '这里整理我的研究、技术笔记，以及关于阅读、人性和商业的思考。')

PAPER = dict(
    venue='INTERSPEECH 2023',
    title='A Mask Free Neural Network for Monaural Speech Enhancement',
    short='MFNet',
    desc='不依赖掩码、直接做谱映射的单通道语音增强网络，由轻量的 GLFB 模块堆叠而成。',
    links=[('论文', 'https://www.isca-archive.org/interspeech_2023/liu23c_interspeech.html'),
           ('arXiv', 'https://arxiv.org/abs/2306.04286'),
           ('音频样例', 'https://github.com/ioyy900205/MFNet')],
)
PROJECTS = [
    ('DNN separation mechanisms', '核心神经网络机制的最小实现与原理解读', 'DNN-separation-mechanisms'),
    ('Room impulse response', '房间脉冲响应生成方法总结', 'About-Room-Impulse-Response'),
    ('Research agent skills', '可复用的 AI Agent 科研与工程工作流', 'skills'),
    ('Audio I/O benchmarks', 'Python 音频读取性能对比', 'audio-library-speed-comparison'),
    ('arXiv paper expert', '论文搜索、分析及研究简报自动化', 'arxiv_paper_expert_liang'),
]
HOME_PROJECTS = 3
TECH_PICKS = ['speech-enhancement-survey', 'conv-tasnet', 'audio-visual-separation', 'gfnet', 'bce-loss']
HOME_NOTES = 4

NAV = [('/thoughts/research/', '研究', 'research'), ('/thoughts/ai/', '技术笔记', 'ai'),
       ('/thoughts/notes/', '随想', 'notes'), ('/thoughts/about/', '关于', 'about')]
CATS = {'thoughts': '随笔', 'reading': '阅读', 'research': '研究', 'business': '商业'}
STATUS = {'种子': '待展开', '笔记': '笔记', '文章': '文章'}
TECH_GROUPS = {'speech': '语音与音频', 'vision': '计算机视觉', 'models': '深度学习与模型机制',
               'engineering': '工程、训练与部署', 'foundations': '编程与算法基础', 'other': '其他技术记录'}


def e(s):
    return escape(str(s), quote=True)


def write(path, text):
    p = ROOT / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding='utf-8')


def header(active=''):
    links = ''.join('<a href="' + u + '"' + (' aria-current="page"' if active == k else '') + '>' + v + '</a>'
                    for u, v, k in NAV)
    return ('<header class="top"><div class="top-inner"><a class="brand" href="/">' + NAME +
            '<span>语音 · AI · 笔记</span></a><nav aria-label="主导航">' + links + '</nav></div></header>')


FOOTER = ('<footer class="foot"><div><span>' + NAME + ' · 保持好奇，允许修正。</span></div>'
          '<div class="foot-links"><a href="/thoughts/feed.xml">RSS</a><a href="' + GITHUB +
          '">GitHub</a><a href="' + ISSUES + '">交流</a></div></footer>')


def shell(title, description, body, active='', path='/', head_extra=''):
    return ('<!doctype html>\n<html lang="zh-CN"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<title>' + e(title) + '</title><meta name="description" content="' + e(description) + '">'
            '<meta name="author" content="' + NAME + '"><meta name="theme-color" content="#f6f6f3">'
            '<meta property="og:title" content="' + e(title) + '"><meta property="og:description" content="' +
            e(description) + '"><meta property="og:url" content="' + BASE + path + '">'
            '<link rel="canonical" href="' + BASE + path + '"><link rel="icon" href="/favicon.png">'
            '<link rel="alternate" type="application/rss+xml" title="' + NAME + '" href="/thoughts/feed.xml">'
            '<link rel="stylesheet" href="' + CSS + '">' + head_extra + '</head>\n<body>' + header(active) +
            '<main class="wrap">' + body + '</main>' + FOOTER + '</body></html>\n')


def redirect(path, to):
    write(path, '<!doctype html>\n<html lang="zh-CN"><head><meta charset="utf-8"><title>' + NAME +
          '</title><link rel="canonical" href="' + BASE + to + '"><meta name="robots" content="noindex">'
          '<meta http-equiv="refresh" content="0; url=' + to + '"></head><body><p>页面已移动到 <a href="' +
          to + '">' + to + '</a>。</p></body></html>\n')


def sec_head(title, more_href='', more_text=''):
    more = '<a class="more" href="' + more_href + '">' + more_text + ' →</a>' if more_href else ''
    return '<div class="sec-head"><h2>' + e(title) + '</h2>' + more + '</div>'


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
                   e(TECH_GROUPS[a['group']]) + '</span></span></a>' for a in arts)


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
        groups += ('<section class="archive-group" id="' + k + '"><div class="sec-head"><h2>' + e(v) + '</h2><span class="muted">' +
                   str(len(g)) + ' 篇</span></div>' + ''.join(
                       '<article class="archive-row"><time datetime="' + a['date'] + '">' + a['date'] + '</time><a href="' +
                       art_url(a) + '">' + e(a['title']) + '</a></article>' for a in g) + '</section>')
    return ('<section class="page-intro"><div class="eyebrow">TECH NOTES · 2021 — NOW</div><h1>技术笔记</h1><p>' +
            str(len(arts)) + ' 篇学习与研究笔记，从计算机视觉、深度学习与工程实践，到语音增强。保留初稿日期；早期内容未全面重新审校。'
            '公开代码与论文见<a href="/thoughts/research/">研究</a>。</p></section>'
            '<div class="archive-search"><label for="archive-filter">搜索标题</label><input id="archive-filter" type="search" '
            'placeholder="例如 Conv-TasNet、ResNet、ONNX"><span id="archive-count" aria-live="polite"></span></div>'
            '<div class="topic-chips">' + chips + '</div>' + groups + SEARCH_JS)


# ---------- 项目 ----------
def feature_card():
    links = ''.join('<a href="' + u + '">' + t + ' ↗</a>' for t, u in PAPER['links'])
    return ('<article class="feature"><div class="eyebrow">' + PAPER['venue'] + ' · 第一作者</div><h3>' + PAPER['short'] +
            '：' + e(PAPER['title']) + '</h3><p>' + e(PAPER['desc']) + '</p><div class="feature-links">' + links +
            '</div></article>')


def project_grid(items):
    return '<div class="project-grid">' + ''.join(
        '<a class="project" href="' + GITHUB + '/' + e(repo) + '"><strong>' + e(name) + ' ↗</strong><p>' + e(desc) + '</p></a>'
        for name, desc, repo in items) + '</div>'


# ---------- build ----------
notes = read_notes()
arts = read_articles()
by_slug = {a['slug']: a for a in arts}
for a in arts:
    reshell_article(a)

# 首页
hero = ('<section class="hero"><img class="avatar" src="' + AVATAR + '" alt="' + NAME + ' 的头像" width="112" height="112" '
        'fetchpriority="high"><div class="hero-copy"><h1>' + NAME + '</h1><p class="hero-role">' + ROLE + '</p>'
        '<p class="hero-desc">' + INTRO + '</p><div class="hero-links"><a href="' + GITHUB + '">GitHub ↗</a><a href="' +
        PAPER['links'][1][1] + '">论文 ↗</a><a href="/thoughts/about/">关于我</a><a href="/thoughts/feed.xml">RSS</a>'
        '</div></div></section>')
home = (hero +
        '<section class="section">' + sec_head('研究', '/thoughts/research/', '全部项目') + feature_card() +
        project_grid(PROJECTS[:HOME_PROJECTS]) + '</section>'
        '<section class="section">' + sec_head('技术笔记', '/thoughts/ai/', '全部 ' + str(len(arts)) + ' 篇') +
        '<div class="entries">' + tech_rows(sorted((by_slug[s] for s in TECH_PICKS if s in by_slug), key=lambda a: a['date'], reverse=True)) + '</div></section>'
        '<section class="section">' + sec_head('随想', '/thoughts/notes/', '全部随想') +
        '<p class="sec-note">尚在展开的问题，会随阅读和经验持续修订。</p><div class="entries">' +
        note_rows(notes[:HOME_NOTES]) + '</div></section>')
write('index.html', shell(NAME + ' · ' + ROLE, INTRO, home, 'home', '/'))

# 研究
research = ('<section class="page-intro"><div class="eyebrow">RESEARCH</div><h1>研究</h1><p>主要方向是单通道语音增强与语音分离，'
            '也关心模型里真正起作用的机制，以及如何用 AI 工具把科研流程做得更可复用。</p></section>'
            '<section class="section">' + sec_head('论文') + feature_card() + '</section>'
            '<section class="section">' + sec_head('开源项目', GITHUB, 'GitHub') + project_grid(PROJECTS) + '</section>')
speech = [a for a in arts if a['group'] == 'speech'][:4]
research += ('<section class="section">' + sec_head('语音相关笔记', '/thoughts/ai/#speech', '全部语音笔记') +
             '<div class="entries">' + tech_rows(speech) + '</div></section>')
rnotes = [n for n in notes if n['category'] == 'research']
if rnotes:
    research += '<section class="section">' + sec_head('研究随想') + '<div class="entries">' + note_rows(rnotes) + '</div></section>'
write('thoughts/research/index.html', shell('研究 · ' + NAME, '语音增强研究、论文与开源项目。', research, 'research', '/thoughts/research/'))

# 技术笔记
write('thoughts/ai/index.html', shell('技术笔记 · ' + NAME, '语音增强、深度学习与工程实践的技术笔记。', tech_page(arts), 'ai', '/thoughts/ai/'))

# 随想
nbody = ('<section class="page-intro"><div class="eyebrow">NOTES</div><h1>随想</h1><p>读书、工作和生活中值得追问的问题。'
         '「待展开」表示还只是一个问题，「笔记」有了初步判断，「文章」是经过修正的完整论述。</p></section>')
for k, v in CATS.items():
    g = [n for n in notes if n['category'] == k]
    if g:
        nbody += '<section class="section" id="' + k + '">' + sec_head(v) + '<div class="entries">' + note_rows(g) + '</div></section>'
write('thoughts/notes/index.html', shell('随想 · ' + NAME, '关于阅读、人性、研究与商业的问题与笔记。', nbody, 'notes', '/thoughts/notes/'))
for k in ('thoughts', 'reading', 'business'):
    redirect('thoughts/' + k + '/index.html', '/thoughts/notes/#' + k)

for n in notes:
    draft = ('<aside class="draft">待展开的问题：初稿由 AI 协助整理，之后会依据我自己的阅读与判断修订。</aside>'
             if n['status'] == '种子' else '')
    body = ('<article class="article"><a class="back" href="/thoughts/notes/#' + n['category'] + '">← 随想 · ' +
            CATS[n['category']] + '</a><div class="eyebrow article-meta">' + e(n['date']) + ' · ' +
            e(STATUS.get(n['status'], n['status'])) + '</div><h1>' + e(n['title']) + '</h1><p class="article-deck">' +
            e(n['summary']) + '</p>' + draft + '<div class="prose">' + md(n['body']) + '</div><div class="article-end"><a href="' +
            ISSUES + '">参与讨论 ↗</a><a href="https://github.com/ioyy900205/ioyy900205.github.io/commits/main/thoughts/content/' +
            n['slug'] + '.md">修改记录 ↗</a></div></article>')
    write('thoughts/notes/' + n['slug'] + '/index.html', shell(n['title'] + ' · ' + NAME, n['summary'], body, 'notes', note_url(n)))

# 关于
about = ('<article class="article"><div class="eyebrow">ABOUT</div><h1>关于 ' + NAME + '</h1><p class="article-deck">' + ROLE +
         '。</p><div class="prose">'
         '<h2>研究方向</h2><ul><li>单通道语音增强与语音分离</li><li>信号处理与深度学习模型的机制理解</li>'
         '<li>AI 辅助的科研与工程工作流</li></ul>'
         '<h2>论文</h2><p><strong>' + PAPER['short'] + '：' + e(PAPER['title']) + '</strong><br>' + PAPER['venue'] +
         '，第一作者 · ' + ' · '.join('<a href="' + u + '">' + t + '</a>' for t, u in PAPER['links']) + '</p>'
         '<h2>教育</h2><ul><li>博士，华北电力大学，2017</li><li>学士，武汉大学 / 武汉理工大学（双学位），2012</li></ul>'
         '<h2>荣誉</h2><ul><li>国家奖学金</li><li>Distinguished Graduate Scholarship</li><li>ICONE-22 Best Paper Award</li></ul>'
         '<h2>联系</h2><p>代码与项目见 <a href="' + GITHUB + '">GitHub</a>；对文章有不同看法，欢迎在<a href="' + ISSUES +
         '">公开讨论区</a>留言。</p>'
         '<h2>关于这个网站</h2><p>研究和技术笔记记录做过的事；随想记录还没想清楚的问题，并希望多年后回看，仍能辨认自己曾经相信什么，'
         '又因为什么改变了看法。部分随想的初稿由 AI 协助整理，之后以我自己的阅读、经验和判断修订，事实、猜测与观点尽量分开。</p>'
         '</div></article>')
write('thoughts/about/index.html', shell('关于 · ' + NAME, ROLE + '。研究方向、论文、教育与联系方式。', about, 'about', '/thoughts/about/'))
redirect('about/index.html', '/thoughts/about/')

# RSS
rss = ET.Element('rss', version='2.0')
ch = ET.SubElement(rss, 'channel')
for k, v in [('title', NAME), ('link', BASE + '/'), ('description', ROLE + '的研究、技术笔记与随想。'), ('language', 'zh-CN')]:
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

#!/usr/bin/env python3
"""Build the public notebook from Markdown. Python 3 standard library only."""
from pathlib import Path
from html import escape
from email.utils import format_datetime
from datetime import datetime, timezone
import re
import json
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
BASE = 'https://ioyy900205.github.io'
SITE = '思考的痕迹'
SECTIONS = {'thoughts':'随笔','reading':'阅读','research':'研究','business':'商业'}
EN = {'thoughts':'THOUGHTS','reading':'READING','research':'RESEARCH','business':'BUSINESS'}
def e(s): return escape(str(s), quote=True)
def write(path, text):
    p=ROOT/path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding='utf-8')
def md(text):
    blocks=re.split(r'\n\s*\n',text.strip())
    out=[]
    for b in blocks:
        if not b.strip():continue
        if b.startswith('## '):out.append('<h2>'+e(b[3:])+'</h2>')
        elif b.startswith('- ') and all(l.startswith('- ') for l in b.splitlines()):
            out.append('<ul>'+''.join('<li>'+e(l[2:])+'</li>' for l in b.splitlines())+'</ul>')
        else:out.append('<p>'+e(b).replace('\n',' ')+'</p>')
    return '\n'.join(out)
def read_notes():
    notes=[]
    for p in sorted((ROOT/'thoughts/content').glob('*.md')):
        raw=p.read_text(encoding='utf-8')
        _,front,body=raw.split('---\n',2)
        meta=json.loads(front)
        meta.update(slug=p.stem,body=body.strip())
        notes.append(meta)
    return sorted(notes,key=lambda x:(x['date'],x.get('order',0)),reverse=True)
def shell(title,description,body,active='',path='/'):
    nav=[('/','首页','home')]+[('/thoughts/'+k+'/',''+v,k) for k,v in SECTIONS.items()]+[('/thoughts/ai/','AI 技术','ai'),('/thoughts/about/','关于','about')]
    links=''.join('<a href="'+u+'"'+(' aria-current="page"' if active==k else '')+'>'+v+'</a>' for u,v,k in nav)
    return '''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>'''+e(title)+'''</title><meta name="description" content="'''+e(description)+'''">
<meta name="theme-color" content="#f6f6f3"><meta property="og:title" content="'''+e(title)+'''"><meta property="og:description" content="'''+e(description)+'''"><meta property="og:url" content="'''+BASE+path+'''">
<link rel="canonical" href="'''+BASE+path+'''"><link rel="alternate" type="application/rss+xml" title="思考的痕迹" href="/thoughts/feed.xml"><link rel="stylesheet" href="/thoughts/style.css"></head>
<body><header class="top"><div class="top-inner"><a class="brand" href="/">思考的痕迹<span>TRACES OF THOUGHT</span></a><nav aria-label="主导航">'''+links+'''</nav></div></header><main class="wrap">'''+body+'''</main><footer class="foot"><div><span>保持好奇，允许修正。</span><span class="foot-en">A notebook in progress.</span></div><div class="foot-links"><a href="/thoughts/feed.xml">RSS</a><a href="https://github.com/ioyy900205">GitHub</a><a href="/legacy.html">旧站</a></div></footer></body></html>'''
def note_url(n):return '/thoughts/notes/'+n['slug']+'/'
def rows(notes):
    return ''.join('''<article class="note"><div class="note-meta"><span>'''+e(SECTIONS[n['category']])+'''</span><span> · </span><span>'''+e(n['status'])+'''</span></div><div><h3><a href="'''+note_url(n)+'''">'''+e(n['title'])+'''</a></h3><p>'''+e(n['summary'])+'''</p></div><a class="arrow" href="'''+note_url(n)+'''" aria-label="阅读：'''+e(n['title'])+'''">↗</a></article>''' for n in notes)
notes=read_notes()

from urllib.parse import urlsplit
from email.utils import parsedate_to_datetime
TECH_GROUPS={'speech':'语音与音频','vision':'计算机视觉','models':'深度学习与模型机制','engineering':'工程、训练与部署','foundations':'编程与算法基础','other':'其他技术记录'}
def tech_group(title):
    rules=[('speech',r'语音|音视觉|音频|speaker|speech|denoiser|dccrn|convtasnet|vase|时频通道|残差unet'),('engineering',r'lightning|cuda|onnx|ncnn|部署|推理验证|调试|conda|vscode|自动化|多进程|框架|model.train|tqdm|timm|内存占用'),('vision',r'目标检测|faster|ssd|nms|图像|计算机视觉大类|类脑视觉|gfnet|nbnet|voc2012|imagenet'),('models',r'resnet|resnext|senet|shufflenet|轻量级|nfnnet|msdnet|bottleneck|noisy student|lstm|gru|优化器|强化学习|bceloss|论文阅读bn|如何写模型|nn.module'),('foundations',r'torch|binary|二分|递归树|装饰器|迭代|list|avg_pool|python|tensor')]
    return next((k for k,p in rules if re.search(p,title.lower())), 'other')
TECH=[];seen=set()
for item in ET.parse(ROOT/'index.xml').findall('./channel/item'):
    title=(item.findtext('title') or '').strip()
    path=urlsplit(item.findtext('link') or '').path
    if not path.startswith('/post/') or path in seen or not title:continue
    seen.add(path)
    date=parsedate_to_datetime(item.findtext('pubDate')).date().isoformat()
    TECH.append(dict(title=title,path=path,date=date,group=tech_group(title)))
PROJECTS=[('MFNet','Interspeech 2023 · 单通道语音增强论文音频样例','MFNet'),('DNN separation mechanisms','核心神经网络机制的最小实现与原理解读','DNN-separation-mechanisms'),('Room impulse response','房间脉冲响应生成方法总结','About-Room-Impulse-Response'),('Audio I/O benchmarks','Python 音频读取性能对比','audio-library-speed-comparison'),('Research agent skills','可复用的 AI Agent 科研与工程工作流','skills'),('arXiv paper expert','论文搜索、分析及研究简报自动化','arxiv_paper_expert_liang')]
def project_grid():
    return '<div class="project-grid">'+''.join('<a class="project" href="https://github.com/ioyy900205/'+e(repo)+'"><strong>'+e(name)+' ↗</strong><p>'+e(desc)+'</p></a>' for name,desc,repo in PROJECTS)+'</div>'
def tech_landing():
    anchors=''.join('<a class="topic-chip" href="#'+k+'">'+e(v)+' · '+str(sum(x['group']==k for x in TECH))+'</a>' for k,v in TECH_GROUPS.items() if any(x['group']==k for x in TECH))
    groups=''
    for key,label in TECH_GROUPS.items():
        entries=[x for x in TECH if x['group']==key]
        if not entries:continue
        groups+='<section class="archive-group" id="'+key+'"><div class="section-heading"><h2>'+e(label)+'</h2><span class="muted">'+str(len(entries))+' 篇</span></div>'+''.join('<article class="archive-row"><time datetime="'+e(x['date'])+'">'+e(x['date'])+'</time><a href="'+e(x['path'])+'">'+e(x['title'])+' <span>↗</span></a></article>' for x in entries)+'</section>'
    return '<section class="page-intro"><div class="eyebrow">AI &amp; ENGINEERING / 2021 — NOW</div><h1>AI 技术笔记</h1><p>从早期计算机视觉、深度学习与工程实践，到语音增强和 AI 辅助科研。保留原始文章与日期，也为持续更新的技术思考留出空间。</p></section><section class="tech-section"><div class="section-heading"><div><div class="eyebrow">SELECTED PROJECTS</div><h2>公开研究与工具</h2></div></div>'+project_grid()+'</section><section class="tech-section"><div class="section-heading"><div><div class="eyebrow">TECHNICAL ARCHIVE</div><h2>历史技术文章</h2></div><span class="muted">'+str(len(TECH))+' 篇</span></div><p class="muted">以下为旧站文章索引，保留原文与原发布日期。部分内容可能未完成或已过时，未重新进行技术审校。</p><div class="topic-chips">'+anchors+'</div>'+groups+'</section>'
write('thoughts/ai/index.html',shell('AI 技术笔记 · '+SITE,'AI 技术笔记、公开研究与历史技术文章。',tech_landing(),'ai','/thoughts/ai/'))

hero='''<section class="hero"><img class="personal-avatar" src="/thoughts/rabbit-avatar.jpg" alt="个人头像" width="104" height="104"><div class="eyebrow"><span class="dot"></span> 独立笔记 · 持续更新</div><h1>思考的痕迹<span class="period">.</span></h1><p class="hero-sub">关于技术、人性、商业与生活。</p><p class="hero-desc">把读过的书、遇到的问题和反复修正的判断，留在一个可以长期回看的地方。也希望借此遇见对同样问题感兴趣的人。</p><div class="hero-actions"><a class="primary" href="#latest">开始阅读 <span>↓</span></a><a class="subtle" href="/thoughts/about/">为什么写作 <span>↗</span></a></div></section>'''
cats=''.join('<a class="category" href="/thoughts/'+k+'/"><span class="cat-en">'+EN[k]+'</span><strong>'+v+'</strong><span class="cat-count">'+str(sum(n['category']==k for n in notes))+' 篇笔记 ↗</span></a>' for k,v in SECTIONS.items())
home=hero+'<section class="category-grid" aria-label="栏目">'+cats+'</section><section id="latest" class="notes"><div class="section-heading"><div><div class="eyebrow">THE NOTEBOOK</div><h2>最近的思考</h2></div><span class="muted">初版 · 问题种子</span></div>'+rows(notes)+'</section><section class="dialogue"><div class="eyebrow">OPEN QUESTIONS</div><h2>欢迎不同的答案。</h2><p>如果你读过同一本书、遇到过相似的问题，或对某个观点有不同理解，欢迎留下你的思考。</p><a class="subtle" href="https://github.com/ioyy900205/ioyy900205.github.io/issues">公开交流 ↗</a></section>'
home=home.replace('<section id="latest"', '<section class="home-tech"><div class="section-heading"><div><div class="eyebrow">AI &amp; ENGINEERING</div><h2>技术与研究</h2></div><a class="subtle" href="/thoughts/ai/">全部技术笔记 ↗</a></div><p>'+str(len(TECH))+' 篇历史技术文章 · '+str(len(PROJECTS))+' 个公开项目 · 持续积累</p>'+project_grid()+'</section><section id="latest"',1)
write('index.html',shell(SITE,'关于技术、人性、商业与生活的独立笔记。',home,'home'))
descs={'thoughts':'从日常观察出发，追问现象背后的原因。','reading':'不止记录读过什么，更关注一本书留下了什么问题。','research':'关注算法的本质、研究方法与技术变化。','business':'关于企业价值、财富增长和长期判断。'}
for k,v in SECTIONS.items():
    body='<section class="page-intro"><div class="eyebrow">'+EN[k]+'</div><h1>'+v+'</h1><p>'+descs[k]+'</p></section><section class="notes">'+rows([n for n in notes if n['category']==k])+'</section>'
    if k=='research':body+='<section class="tech-section"><div class="section-heading"><h2>公开研究与技术积累</h2></div>'+project_grid()+'<p><a class="subtle" href="/thoughts/ai/">浏览历史 AI 技术文章 ↗</a></p></section>'
    write('thoughts/'+k+'/index.html',shell(v+' · '+SITE,descs[k],body,k,'/thoughts/'+k+'/'))
for n in notes:
    body='<article class="article"><a class="back" href="/thoughts/'+n['category']+'/">← '+SECTIONS[n['category']]+'</a><div class="eyebrow article-meta">'+e(n['date'])+' / '+e(n['status'])+'</div><h1>'+e(n['title'])+'</h1><p class="article-deck">'+e(n['summary'])+'</p><aside class="draft">这是一条待展开的问题种子，由站点初版整理而来，并非已经定稿的个人结论。</aside><div class="prose">'+md(n['body'])+'</div><div class="article-end"><a href="https://github.com/ioyy900205/ioyy900205.github.io/issues">参与讨论 ↗</a><a href="https://github.com/ioyy900205/ioyy900205.github.io/commits/main/thoughts/content/'+n['slug']+'.md">修改记录 ↗</a></div></article>'
    write('thoughts/notes/'+n['slug']+'/index.html',shell(n['title']+' · '+SITE,n['summary'],body,n['category'],note_url(n)))
about='''<article class="article"><div class="eyebrow">ABOUT THIS NOTEBOOK</div><h1>为什么写作</h1><p class="article-deck">记录自己，也寻找同样愿意思考的人。</p><div class="prose"><p>这个网站并不以完整的知识总结为目标。读书、工作和生活中出现的问题，都可以成为思考的起点。希望多年后回看，仍然能辨认自己曾经相信什么，又因为什么改变了看法。</p><h2>这里有什么</h2><p>随笔、阅读、研究与商业四个方向，并设有 AI 技术笔记专页，串联过去的技术文章与现在的公开研究项目。内容不要求面面俱到，也不要求每一个问题都有答案。</p><h2>内容如何生长</h2><ul><li>种子：一个值得追问的问题。</li><li>笔记：一个有理由、有反例的初步判断。</li><li>文章：经过阅读、实践与修正的完整论述。</li></ul><p>初版的问题种子由 AI 协助整理，后续以作者自己的阅读、经验和判断不断修订。事实、猜测和个人观点应尽可能分开。</p><h2>交流与旧站</h2><p>技术项目见 <a href="https://github.com/ioyy900205">GitHub</a>。欢迎通过 <a href="https://github.com/ioyy900205/ioyy900205.github.io/issues">公开讨论区</a> 分享不同的理解。早期技术笔记仍保留在 <a href="/legacy.html">旧站归档</a>。</p></div></article>'''
write('thoughts/about/index.html',shell('关于 · '+SITE,'记录自己，也寻找同样愿意思考的人。',about,'about','/thoughts/about/'))
rss=ET.Element('rss',version='2.0')
ch=ET.SubElement(rss,'channel')
for k,v in [('title',SITE),('link',BASE+'/'),('description','关于技术、人性、商业与生活的独立笔记。'),('language','zh-CN')]:ET.SubElement(ch,k).text=v
for n in notes:
    i=ET.SubElement(ch,'item')
    for k,v in [('title',n['title']),('link',BASE+note_url(n)),('guid',BASE+note_url(n)),('description',n['summary']+'\n\n'+n['body']),('pubDate',format_datetime(datetime.fromisoformat(n['date']).replace(tzinfo=timezone.utc))),('category',SECTIONS[n['category']])]:ET.SubElement(i,k).text=v
write('thoughts/feed.xml','<?xml version="1.0" encoding="UTF-8"?>\n'+ET.tostring(rss,encoding='unicode'))
print('Built',len(notes),'notes')

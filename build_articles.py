#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_articles.py — สร้างหน้าบทความ หน้ารวมบทความ sitemap และ llms.txt

วิธีใช้
    python3 build_articles.py

สิ่งที่อ่าน
    articles/src/articles.json   ทะเบียนบทความทั้งหมด (เรียงใหม่สุดอยู่บน)
    articles/src/<slug>.md       เนื้อหาบทความ เขียนเป็น Markdown

สิ่งที่สร้าง
    articles/<slug>.html         หน้าบทความ พร้อม JSON-LD
    articles/index.html          หน้ารวมบทความ
    sitemap.xml                  แผนผังเว็บสำหรับ Google
    llms.txt                     สรุปเว็บสำหรับ AI ที่มาอ่าน

กฎ
    ทุกหน้าเป็น HTML ไฟล์เดียวจบ CSS ฝังในไฟล์ ไม่พึ่งไฟล์ภายนอก
    นอกจาก Google Fonts ตามที่เว็บเดิมใช้
"""
import json, os, re, sys, html
from datetime import datetime, timezone, timedelta

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, 'articles', 'src')
OUT = os.path.join(ROOT, 'articles')
SITE = 'https://kyps88.github.io/personality-test'
BRAND = 'ตามใจแม่'
TZ = timezone(timedelta(hours=7))

try:
    import markdown as md_lib
except ImportError:
    sys.stderr.write('ไม่พบ markdown — ติดตั้งด้วย: pip install --break-system-packages markdown\n')
    sys.exit(1)

TH_MONTH = ['', 'ม.ค.', 'ก.พ.', 'มี.ค.', 'เม.ย.', 'พ.ค.', 'มิ.ย.',
            'ก.ค.', 'ส.ค.', 'ก.ย.', 'ต.ค.', 'พ.ย.', 'ธ.ค.']


def thai_date(iso):
    """2026-12-23 เป็น 23 ธ.ค. 69"""
    d = datetime.strptime(iso, '%Y-%m-%d')
    return '%d %s %d' % (d.day, TH_MONTH[d.month], (d.year + 543) % 100)


def read_time(text):
    """ประมาณเวลาอ่าน ภาษาไทยอ่านราว 180 คำต่อนาที นับจากจำนวนตัวอักษร"""
    n = len(re.sub(r'\s+', '', text))
    return max(2, round(n / 700))


# ---------------------------------------------------------------- CSS ร่วม
CSS = """
:root{--ink:#0F1428;--panel:#1A2140;--paper:#F1EDE4;--dim:#9DA3BD;
  --line:rgba(241,237,228,0.11);--gold:#D9A441;--teal:#3E8E7E;--lilac:#B98CCE;--coral:#E5806F;}
*{box-sizing:border-box;}
body{margin:0;background:radial-gradient(circle at 15% -12%,#232C57 0%,var(--ink) 58%);
  background-attachment:fixed;color:var(--paper);font-family:'IBM Plex Sans Thai',sans-serif;
  min-height:100vh;-webkit-font-smoothing:antialiased;}
.wrap{max-width:720px;margin:0 auto;padding:30px 20px 80px;}
h1,h2,h3{font-family:'Noto Serif Thai',serif;line-height:1.4;}
h1{font-size:30px;margin:0 0 14px;}
h2{font-size:21px;margin:38px 0 12px;padding-top:4px;}
h3{font-size:17px;margin:26px 0 9px;}
p{font-size:15.5px;line-height:1.95;color:#D8DBE6;margin:0 0 16px;}
a{color:var(--gold);}
strong,b{color:var(--paper);font-weight:600;}
ul,ol{margin:0 0 18px;padding-left:22px;}
li{font-size:15.5px;line-height:1.95;color:#D8DBE6;margin-bottom:7px;}
blockquote{margin:20px 0;padding:14px 16px;background:rgba(255,255,255,.04);
  border-left:3px solid var(--gold);border-radius:0 11px 11px 0;}
blockquote p{margin:0;font-size:15px;color:#C8CBDA;}
hr{border:0;border-top:1px solid var(--line);margin:32px 0;}
code{font-family:'IBM Plex Mono',monospace;font-size:13.5px;
  background:rgba(255,255,255,.07);padding:2px 6px;border-radius:5px;}

/* ---------- แถบนำทาง ---------- */
.navbar{position:sticky;top:0;z-index:60;background:rgba(15,20,40,.92);
  backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);
  border-bottom:1px solid rgba(241,237,228,.09);}
.navbar .nbin{max-width:720px;margin:0 auto;padding:9px 16px;display:flex;gap:9px;align-items:center;}
.navbar .nb{display:inline-flex;align-items:center;gap:5px;text-decoration:none;
  font-family:'IBM Plex Sans Thai',sans-serif;font-size:13px;font-weight:600;
  color:#F1EDE4;background:rgba(255,255,255,.06);border:1px solid rgba(241,237,228,.12);
  padding:7px 13px;border-radius:99px;line-height:1.3;cursor:pointer;}
.navbar .nb:hover{background:rgba(255,255,255,.12);}
.navbar .nb.home{color:#D9A441;border-color:rgba(217,164,65,.35);background:rgba(217,164,65,.09);}
.navbar .sp{flex:1;}
.navbar .nb.hide{display:none;}

/* ---------- หัวบทความ ---------- */
.eyebrow{font-family:'IBM Plex Mono',monospace;font-size:11px;letter-spacing:.18em;
  text-transform:uppercase;color:var(--gold);margin-bottom:12px;display:flex;align-items:center;gap:9px;}
.eyebrow::before{content:'';width:20px;height:1px;background:var(--gold);}
.meta{font-family:'IBM Plex Mono',monospace;font-size:11.5px;color:#6E7699;
  margin:0 0 26px;display:flex;gap:14px;flex-wrap:wrap;}
.lead{font-size:16.5px;line-height:1.9;color:var(--dim);margin:0 0 8px;
  padding:16px 17px;background:rgba(255,255,255,.04);border:1px solid var(--line);border-radius:14px;}

/* ---------- สารบัญ ---------- */
.toc{background:var(--panel);border:1px solid var(--line);border-radius:14px;
  padding:16px 17px;margin:26px 0 34px;}
.toc .tt{font-family:'IBM Plex Mono',monospace;font-size:10.5px;letter-spacing:.15em;
  text-transform:uppercase;color:var(--dim);margin-bottom:10px;}
.toc ol{margin:0;padding-left:19px;}
.toc li{font-size:14px;line-height:1.85;margin-bottom:3px;}
.toc a{color:#C8CBDA;text-decoration:none;}
.toc a:hover{color:var(--gold);}

/* ---------- กล่องชวนทำแบบทดสอบ ---------- */
.cta{background:linear-gradient(140deg,rgba(217,164,65,.16),rgba(26,33,64,.9));
  border:1px solid rgba(217,164,65,.4);border-radius:17px;padding:20px 18px;margin:34px 0;}
.cta .ct{font-family:'IBM Plex Mono',monospace;font-size:10.5px;letter-spacing:.15em;
  text-transform:uppercase;color:var(--gold);margin-bottom:9px;}
.cta h3{font-size:18px;margin:0 0 8px;}
.cta p{font-size:14px;color:var(--dim);line-height:1.8;margin:0 0 15px;}
.cta a.btn{display:block;text-align:center;text-decoration:none;border-radius:11px;
  padding:13px 14px;font-size:14.5px;font-weight:700;
  background:linear-gradient(135deg,var(--gold),#E9BC63);color:#231803;}

/* ---------- ตาราง ---------- */
.tablewrap{overflow-x:auto;margin:0 0 20px;-webkit-overflow-scrolling:touch;}
table{border-collapse:collapse;width:100%;min-width:420px;font-size:14px;}
th,td{text-align:left;padding:10px 12px;border-bottom:1px solid var(--line);
  line-height:1.7;vertical-align:top;}
th{font-family:'IBM Plex Sans Thai',sans-serif;font-weight:600;color:var(--gold);
  font-size:13px;white-space:nowrap;}
td{color:#D8DBE6;}

/* ---------- คำถามที่พบบ่อย ---------- */
.faq{margin:30px 0;}
.faq details{background:var(--panel);border:1px solid var(--line);border-radius:13px;
  padding:14px 16px;margin-bottom:10px;}
.faq summary{font-size:15px;font-weight:600;cursor:pointer;line-height:1.6;
  color:var(--paper);list-style:none;}
.faq summary::-webkit-details-marker{display:none;}
.faq summary::before{content:'+ ';color:var(--gold);font-family:'IBM Plex Mono',monospace;}
.faq details[open] summary::before{content:'− ';}
.faq details p{margin:11px 0 0;font-size:14.5px;}

/* ---------- ท้ายบทความ ---------- */
.foot{margin-top:46px;border-top:1px solid var(--line);padding-top:22px;}
.foot p{font-size:12.5px;color:#6E7699;line-height:1.85;margin:0 0 10px;}
.more{margin-top:34px;}
.more .mt{font-family:'Noto Serif Thai',serif;font-size:19px;margin:0 0 13px;}
.more a{display:flex;gap:13px;align-items:center;padding:15px 16px;border:1px solid var(--line);
  border-radius:14px;margin-bottom:10px;background:var(--panel);text-decoration:none;color:var(--paper);}
.more a .mi{width:7px;height:36px;border-radius:4px;flex-shrink:0;background:var(--gold);}
.more a .mb{flex:1;min-width:0;}
.more a .mb .a{font-family:'Noto Serif Thai',serif;font-size:15.5px;line-height:1.45;}
.more a .mb .b{font-size:12px;color:var(--dim);margin-top:4px;line-height:1.6;}
.more a .go{color:var(--dim);font-size:19px;}
"""

NAVBAR = """<div class="navbar"><div class="nbin">
  <a class="nb" id="nbBack">&lsaquo; ย้อนกลับ</a>
  <span class="sp"></span>
  <a class="nb home" id="nbHome" href="%s">หน้าแรก</a>
</div></div>
<script>
(function(){
  var b = document.getElementById('nbBack');
  var h = document.getElementById('nbHome');
  var shell = null;
  try{ if(window.top !== window.self && window.top.shellBack) shell = window.top; }catch(e){}
  var inShell = false;
  try{ inShell = window.top !== window.self; }catch(e){ inShell = true; }
  if(h && inShell) h.classList.add('hide');
  if(!b) return;
  var deep;
  if(shell){
    try{ deep = shell.shellCanBack(); }catch(e){ deep = false; }
  }else{
    deep = false;
    try{ deep = window.history.length > 1; }catch(e){}
  }
  if(!deep) b.classList.add('hide');
  b.addEventListener('click', function(e){
    e.preventDefault();
    if(shell){
      try{ if(shell.shellBack()) return; }catch(err){}
    }
    try{ window.history.back(); }catch(err){ window.location.href = '%s'; }
  });
})();
</script>"""

HEAD = """<!DOCTYPE html>
<html lang="th">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{url}">
<meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large">
<meta property="og:type" content="{ogtype}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{url}">
<meta property="og:site_name" content="{brand}">
<meta property="og:locale" content="th_TH">
<meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Noto+Serif+Thai:wght@500;600;700&family=IBM+Plex+Sans+Thai:wght@300;400;500;600;700&family=IBM+Plex+Mono:wght@500;600&display=swap" rel="stylesheet">
<style>{css}</style>
{jsonld}
</head>
<body>
{navbar}
<div class="wrap">
"""


def jsonld_block(obj):
    return ('<script type="application/ld+json">\n'
            + json.dumps(obj, ensure_ascii=False, indent=2)
            + '\n</script>')


def slugify_heading(text):
    s = re.sub(r'[^\w\u0E00-\u0E7F]+', '-', text).strip('-').lower()
    return s or 'h'


def render_markdown(text):
    """แปลง Markdown เป็น HTML แล้วแต่งให้เข้ากับหน้าเว็บ"""
    body = md_lib.markdown(text, extensions=['tables', 'attr_list'])
    # ห่อตารางให้เลื่อนแนวนอนได้บนมือถือ
    body = re.sub(r'<table>', '<div class="tablewrap"><table>', body)
    body = re.sub(r'</table>', '</table></div>', body)
    return body


def extract_headings(body_html):
    """ดึง h2 มาทำสารบัญ พร้อมใส่ id ให้ลิงก์ไปได้"""
    heads = []

    def add_id(m):
        tag, attrs, text = m.group(1), m.group(2), m.group(3)
        plain = re.sub(r'<[^>]+>', '', text)
        hid = slugify_heading(plain)
        n = 1
        base = hid
        while hid in [h[0] for h in heads]:
            n += 1
            hid = '%s-%d' % (base, n)
        heads.append((hid, plain))
        return '<%s id="%s"%s>%s</%s>' % (tag, hid, attrs, text, tag)

    body_html = re.sub(r'<(h2)([^>]*)>(.*?)</h2>', add_id, body_html, flags=re.S)
    return body_html, heads


def build_article(a, all_articles):
    slug = a['slug']
    src_path = os.path.join(SRC, slug + '.md')
    raw = open(src_path, encoding='utf-8').read()

    # แยกส่วนคำถามที่พบบ่อย ออกจากเนื้อหาหลัก
    faqs = a.get('faq', [])

    body_html = render_markdown(raw)
    body_html, heads = extract_headings(body_html)

    mins = read_time(raw)
    url = '%s/articles/%s.html' % (SITE, slug)

    # ---- สารบัญ ----
    toc = ''
    if len(heads) >= 3:
        items = ''.join('<li><a href="#%s">%s</a></li>' % (h, html.escape(t)) for h, t in heads)
        toc = '<div class="toc"><div class="tt">ในบทความนี้</div><ol>%s</ol></div>' % items

    # ---- กล่องชวนทำแบบทดสอบ ----
    cta = ''
    if a.get('cta'):
        c = a['cta']
        cta = ('<div class="cta"><div class="ct">ลองทำเลย ฟรี</div>'
               '<h3>%s</h3><p>%s</p><a class="btn" href="%s">%s</a></div>') % (
            html.escape(c['title']), html.escape(c['text']),
            c['href'], html.escape(c['btn']))

    # ---- คำถามที่พบบ่อย ----
    faq_html = ''
    if faqs:
        rows = ''.join(
            '<details><summary>%s</summary><p>%s</p></details>' % (
                html.escape(f['q']), f['a'])
            for f in faqs)
        faq_html = '<h2 id="faq">คำถามที่พบบ่อย</h2><div class="faq">%s</div>' % rows

    # ---- บทความอื่น ----
    others = [x for x in all_articles if x['slug'] != slug][:3]
    more = ''
    if others:
        rows = ''.join(
            '<a href="%s.html"><div class="mi" style="background:%s"></div>'
            '<div class="mb"><div class="a">%s</div><div class="b">%s</div></div>'
            '<div class="go">&rsaquo;</div></a>' % (
                o['slug'], o.get('color', '#D9A441'),
                html.escape(o['title']), html.escape(o['desc'][:85]))
            for o in others)
        more = '<div class="more"><div class="mt">อ่านต่อ</div>%s</div>' % rows

    # ---- ข้อมูลโครงสร้างสำหรับ Google และ AI ----
    ld = [{
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": a['title'],
        "description": a['desc'],
        "inLanguage": "th-TH",
        "datePublished": a['date'],
        "dateModified": a.get('updated', a['date']),
        "author": {"@type": "Organization", "name": BRAND, "url": SITE + '/'},
        "publisher": {"@type": "Organization", "name": BRAND, "url": SITE + '/'},
        "mainEntityOfPage": {"@type": "WebPage", "@id": url},
        "keywords": ', '.join(a.get('keywords', [])),
        "articleSection": a.get('cat', 'บทความ'),
        "isAccessibleForFree": True,
    }, {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "หน้าแรก", "item": SITE + '/'},
            {"@type": "ListItem", "position": 2, "name": "บทความ", "item": SITE + '/articles/'},
            {"@type": "ListItem", "position": 3, "name": a['title'], "item": url},
        ]
    }]
    if faqs:
        ld.append({
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {"@type": "Question", "name": f['q'],
                 "acceptedAnswer": {"@type": "Answer",
                                    "text": re.sub(r'<[^>]+>', '', f['a'])}}
                for f in faqs]
        })

    head = HEAD.format(
        title=html.escape(a['title'] + ' | ' + BRAND),
        desc=html.escape(a['desc']),
        url=url, ogtype='article', brand=BRAND, css=CSS,
        jsonld='\n'.join(jsonld_block(x) for x in ld),
        navbar=NAVBAR % ('../index.html', '../index.html'))

    page = head + (
        '  <div class="eyebrow">%s</div>\n'
        '  <h1>%s</h1>\n'
        '  <div class="meta"><span>%s</span><span>อ่าน %d นาที</span></div>\n'
        '  <p class="lead">%s</p>\n'
        '%s\n%s\n%s\n%s\n'
        '  <div class="foot"><p>บทความนี้เขียนขึ้นเพื่อความเข้าใจตัวเอง '
        'ไม่ใช่การวินิจฉัยทางจิตวิทยา และไม่ใช้แทนคำแนะนำจากผู้เชี่ยวชาญ</p>'
        '<p>%s · เผยแพร่ %s</p></div>\n'
    ) % (
        html.escape(a.get('cat', 'บทความ')),
        html.escape(a['title']),
        thai_date(a['date']), mins,
        html.escape(a['lead']),
        toc, body_html, faq_html, cta + more,
        BRAND, thai_date(a['date'])
    ) + '</div>\n</body>\n</html>\n'

    out_path = os.path.join(OUT, slug + '.html')
    open(out_path, 'w', encoding='utf-8').write(page)
    return out_path, mins


def build_index(articles):
    url = SITE + '/articles/'
    ld = [{
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": "บทความจิตวิทยาและแบบทดสอบบุคลิกภาพ",
        "description": "บทความภาษาไทยเรื่องบุคลิกภาพ จิตวิทยา และการเลี้ยงลูก",
        "inLanguage": "th-TH",
        "url": url,
        "hasPart": [{"@type": "Article", "headline": a['title'],
                     "url": '%s/articles/%s.html' % (SITE, a['slug']),
                     "datePublished": a['date']} for a in articles]
    }]
    head = HEAD.format(
        title=html.escape('บทความจิตวิทยาและแบบทดสอบบุคลิกภาพ | ' + BRAND),
        desc=html.escape('อ่านบทความภาษาไทยเรื่องบุคลิกภาพ จิตวิทยา และการเลี้ยงลูก '
                         'เขียนให้เข้าใจง่าย พร้อมแบบทดสอบฟรีให้ลองทำ'),
        url=url, ogtype='website', brand=BRAND, css=CSS,
        jsonld='\n'.join(jsonld_block(x) for x in ld),
        navbar=NAVBAR % ('../index.html', '../index.html'))

    rows = ''.join(
        '<a href="%s.html"><div class="mi" style="background:%s"></div>'
        '<div class="mb"><div class="a">%s</div>'
        '<div class="b">%s · %s</div></div>'
        '<div class="go">&rsaquo;</div></a>' % (
            a['slug'], a.get('color', '#D9A441'),
            html.escape(a['title']),
            html.escape(a['desc'][:95]), thai_date(a['date']))
        for a in articles)

    page = head + (
        '  <div class="eyebrow">บทความ</div>\n'
        '  <h1>อ่านเรื่องตัวเองให้ลึกขึ้น</h1>\n'
        '  <p class="lead">บทความเรื่องบุคลิกภาพ จิตวิทยา และการเลี้ยงลูก '
        'เขียนจากงานวิจัยแต่เล่าแบบคนคุยกัน อ่านจบแล้วลองทำแบบทดสอบดูได้เลย ฟรีทุกชุด</p>\n'
        '  <div class="more" style="margin-top:28px;">%s</div>\n'
        '  <div class="foot"><p>บทความทั้งหมดเขียนขึ้นเพื่อความเข้าใจตัวเอง '
        'ไม่ใช่การวินิจฉัยทางจิตวิทยา</p></div>\n'
    ) % rows + '</div>\n</body>\n</html>\n'

    open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8').write(page)


def build_sitemap(articles):
    today = datetime.now(TZ).strftime('%Y-%m-%d')
    pages = [
        ('/', '1.0', 'weekly', today),
        ('/home.html', '0.9', 'monthly', today),
        ('/shop.html', '0.8', 'monthly', today),
        ('/articles/', '0.9', 'weekly', today),
        ('/bigfive.html', '0.9', 'monthly', today),
        ('/hexaco.html', '0.9', 'monthly', today),
        ('/enneagram.html', '0.9', 'monthly', today),
        ('/sixteen.html', '0.9', 'monthly', today),
        ('/mom/', '0.9', 'monthly', today),
    ]
    for a in articles:
        pages.append(('/articles/%s.html' % a['slug'], '0.8', 'monthly',
                      a.get('updated', a['date'])))

    body = '\n'.join(
        '  <url>\n    <loc>%s%s</loc>\n    <lastmod>%s</lastmod>\n'
        '    <changefreq>%s</changefreq>\n    <priority>%s</priority>\n  </url>'
        % (SITE, p, mod, freq, pri) for p, pri, freq, mod in pages)

    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
           + body + '\n</urlset>\n')
    open(os.path.join(ROOT, 'sitemap.xml'), 'w', encoding='utf-8').write(xml)


def build_llms(articles):
    """llms.txt — ไฟล์มาตรฐานใหม่ที่บอก AI ว่าเว็บนี้มีอะไร ใช้อ้างอิงอะไรได้"""
    lines = [
        '# %s — แบบทดสอบบุคลิกภาพและบทความจิตวิทยาภาษาไทย' % BRAND,
        '',
        '> เว็บไซต์ภาษาไทยที่รวมแบบทดสอบบุคลิกภาพเชิงจิตวิทยา 5 ชุด ทำได้ฟรีไม่ต้องสมัครสมาชิก '
        'พร้อมบทความอธิบายแต่ละโมเดลให้คนทั่วไปเข้าใจ และคู่มือฉบับเต็มที่เขียนตามคะแนนของผู้ทำแต่ละคน',
        '',
        'ผลแบบทดสอบทั้งหมดเก็บไว้ในเครื่องของผู้ใช้เอง ไม่ส่งขึ้นเซิร์ฟเวอร์ ไม่เก็บสถิติผู้ทำ',
        'คะแนนที่ได้เป็นการเทียบภายในตัวผู้ทำเอง ไม่ใช่เปอร์เซ็นไทล์เทียบกับคนอื่น',
        'แบบทดสอบทุกชุดเป็นเครื่องมือทำความเข้าใจตัวเอง ไม่ใช่การวินิจฉัยทางจิตวิทยา',
        '',
        '## แบบทดสอบ',
        '',
        '- [Big Five (OCEAN)](%s/bigfive.html): 50 ข้อ วัด 5 มิติบุคลิกภาพ '
        'ตามโมเดลที่วงการวิจัยจิตวิทยาใช้เป็นมาตรฐาน' % SITE,
        '- [HEXACO](%s/hexaco.html): 60 ข้อ วัด 6 มิติ '
        'เพิ่มมิติความซื่อสัตย์-ถ่อมตัวที่ Big Five ไม่ได้แยกไว้' % SITE,
        '- [Enneagram](%s/enneagram.html): 63 ข้อ ค้นหาไทป์หลักจาก 9 ไทป์ '
        'พร้อมปีกและทิศทางเมื่อเครียดกับเมื่อเติบโต' % SITE,
        '- [16 ตัวตน](%s/sixteen.html): 60 ข้อ วัด 4 แกน '
        'ได้รหัสสี่ตัวอักษรพร้อมความเข้มของแต่ละแกน (ไม่ใช่ MBTI®)' % SITE,
        '- [แม่ 9 แบบ](%s/mom/): 36 ข้อ '
        'นำแนวคิด Enneagram มาใช้เฉพาะเรื่องการเลี้ยงลูก' % SITE,
        '',
        '## บทความ',
        '',
    ]
    for a in articles:
        lines.append('- [%s](%s/articles/%s.html): %s' % (
            a['title'], SITE, a['slug'], a['desc']))
    lines += [
        '',
        '## คู่มือฉบับเต็ม',
        '',
        '- [ร้านคู่มือ](%s/shop.html): คู่มือฉบับเต็มของแต่ละระบบ '
        'เนื้อหาปรับตามคะแนนที่ผู้ซื้อทำได้จริง' % SITE,
        '',
    ]
    open(os.path.join(ROOT, 'llms.txt'), 'w', encoding='utf-8').write('\n'.join(lines))


def main():
    reg_path = os.path.join(SRC, 'articles.json')
    articles = json.load(open(reg_path, encoding='utf-8'))
    articles.sort(key=lambda x: x['date'], reverse=True)

    print('พบบทความในทะเบียน %d เรื่อง' % len(articles))
    for a in articles:
        p, mins = build_article(a, articles)
        print('  สร้าง %-46s อ่าน %d นาที' % (os.path.basename(p), mins))

    build_index(articles)
    print('  สร้าง index.html (หน้ารวมบทความ)')
    build_sitemap(articles)
    print('  สร้าง sitemap.xml  (%d URL)' % (9 + len(articles)))
    build_llms(articles)
    print('  สร้าง llms.txt')
    print('เสร็จ')


if __name__ == '__main__':
    main()

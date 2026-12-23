#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
patch_seo.py — เติม meta ที่ขาดให้หน้าเดิม และเพิ่มข้อบทความเข้าเมนูซ้าย
รันซ้ำได้ ไม่ทำซ้ำซ้อน
"""
import os, re

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = 'https://kyps88.github.io/personality-test'
BRAND = 'ตามใจแม่'

# หน้าไหนควรมี description และ canonical อะไร
META = {
    'home.html': (
        'แบบทดสอบบุคลิกภาพภาษาไทย 5 ชุด ทำฟรีไม่ต้องสมัคร อ่านผลทันที '
        'พร้อมคำอธิบายว่าแต่ละชุดวัดอะไรและควรเริ่มจากชุดไหน',
        '/home.html'),
    'bigfive.html': (
        'แบบทดสอบ Big Five (OCEAN) 50 ข้อ วัด 5 มิติบุคลิกภาพ ตามโมเดลที่วงการวิจัยจิตวิทยาใช้เป็นมาตรฐาน '
        'อ่านผลพร้อมเรดาร์ชาร์ตได้ทันที ฟรี',
        '/bigfive.html'),
    'hexaco.html': (
        'แบบทดสอบ HEXACO 60 ข้อ วัด 6 มิติบุคลิกภาพ เพิ่มมิติความซื่อสัตย์และถ่อมตัวที่ Big Five ไม่ได้แยกไว้ '
        'อ่านผลได้ทันที ฟรี',
        '/hexaco.html'),
    'enneagram.html': (
        'แบบทดสอบ Enneagram 63 ข้อ ค้นหาไทป์หลักจาก 9 ไทป์ พร้อมปีกและทิศทางเมื่อเครียดกับเมื่อเติบโต '
        'อ่านผลได้ทันที ฟรี',
        '/enneagram.html'),
    'sixteen.html': (None, '/sixteen.html'),
    'shop.html': (None, '/shop.html'),
    'index.html': (None, '/'),
    'mom/index.html': (None, '/mom/'),
}


def patch_meta(fn, desc, path):
    p = os.path.join(ROOT, fn)
    if not os.path.exists(p):
        return 'ไม่พบไฟล์'
    s = open(p, encoding='utf-8').read()
    did = []

    m = re.search(r'<title>(.*?)</title>', s)
    title = m.group(1) if m else BRAND
    url = SITE + path

    # description
    if desc and 'name="description"' not in s:
        s = s.replace('<title>%s</title>' % title,
                      '<title>%s</title>\n<meta name="description" content="%s">' % (title, desc), 1)
        did.append('description')

    # canonical
    if 'rel="canonical"' not in s:
        anchor = re.search(r'<meta name="description" content="[^"]*">', s)
        ins = '\n<link rel="canonical" href="%s">' % url
        if anchor:
            s = s[:anchor.end()] + ins + s[anchor.end():]
        else:
            s = s.replace('<title>%s</title>' % title,
                          '<title>%s</title>%s' % (title, ins), 1)
        did.append('canonical')

    # Open Graph สำหรับตอนแชร์
    if 'property="og:title"' not in s:
        d = desc or (re.search(r'<meta name="description" content="([^"]*)"', s).group(1)
                     if 'name="description"' in s else '')
        og = ('\n<meta property="og:type" content="website">'
              '\n<meta property="og:title" content="%s">'
              '\n<meta property="og:description" content="%s">'
              '\n<meta property="og:url" content="%s">'
              '\n<meta property="og:site_name" content="%s">'
              '\n<meta property="og:locale" content="th_TH">') % (title, d, url, BRAND)
        anchor = re.search(r'<link rel="canonical" href="[^"]*">', s)
        if anchor:
            s = s[:anchor.end()] + og + s[anchor.end():]
            did.append('og')

    if did:
        open(p, 'w', encoding='utf-8').write(s)
    return ', '.join(did) if did else 'ครบอยู่แล้ว'


def patch_shell():
    """เพิ่มข้อ 'บทความ' เข้าเมนูซ้ายของเชลล์"""
    p = os.path.join(ROOT, 'index.html')
    s = open(p, encoding='utf-8').read()
    if "articles:" in s:
        return 'มีข้อบทความอยู่แล้ว'

    # 1) เพิ่มใน PAGES
    old = ("  shop:      {file:'shop.html',      title:'ร้านคู่มือ',           "
           "qs:'',        color:'#D9A441', label:'฿', sub:'ทุกเล่ม ทุกราคา', test:false}")
    new = ("  articles:  {file:'articles/',     title:'บทความ',             "
           "qs:'',        color:'#3E8E7E', label:'อ่าน', sub:'จิตวิทยาเข้าใจง่าย', test:false},\n"
           + old)
    assert old in s, 'ไม่พบ PAGES.shop'
    s = s.replace(old, new, 1)

    # 2) ให้ลิงก์ในเฟรมที่ชี้มาโฟลเดอร์บทความ วิ่งผ่านเมนู
    old2 = "  if(h === 'mom/' || h === 'mom/index.html' || h === 'mom') return 'mom';"
    new2 = (old2 + "\n  if(h === 'articles/' || h === 'articles/index.html' || h === 'articles') return 'articles';")
    assert old2 in s
    s = s.replace(old2, new2, 1)

    # 3) วางข้อบทความไว้เหนือร้านคู่มือในแถบล่าง
    old3 = '      <a class="nav shop" data-k="shop">'
    new3 = ('      <a class="nav read2" data-k="articles">\n'
            '        <div class="dot" style="background:#3E8E7E">อ่าน</div>\n'
            '        <div class="txt">\n'
            '          <div class="a">บทความ</div>\n'
            '          <div class="b">จิตวิทยาเข้าใจง่าย</div>\n'
            '        </div>\n'
            '        <div class="st new">&rsaquo;</div>\n'
            '      </a>\n' + old3)
    assert old3 in s
    s = s.replace(old3, new3, 1)

    # 4) สไตล์ของข้อใหม่ ให้ตัวอักษรในวงกลมเล็กลงเพราะเป็นคำไทย
    old4 = '.nav.read{background:rgba(62,142,126,.12);'
    new4 = ('.nav.read2{background:rgba(62,142,126,.1);border-color:rgba(62,142,126,.28);}\n'
            '.nav.read2 .dot{font-family:\'IBM Plex Sans Thai\',sans-serif;font-size:11px;font-weight:600;}\n'
            + old4)
    assert old4 in s
    s = s.replace(old4, new4, 1)

    open(p, 'w', encoding='utf-8').write(s)
    return 'เพิ่มข้อบทความแล้ว'


if __name__ == '__main__':
    print('=== เติม meta ให้หน้าเดิม ===')
    for fn, (desc, path) in META.items():
        print('  %-18s %s' % (fn, patch_meta(fn, desc, path)))
    print('=== เมนูซ้ายของเชลล์ ===')
    print('  index.html         %s' % patch_shell())

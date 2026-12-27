"""BEYOND GOODBYE | official, bilingual song pages. No unverified release date."""
import json, base64
from pathlib import Path
from html import escape
from xml.etree import ElementTree as ET

ORIGIN = "https://starnetgauri-ai.github.io"
ARTIST_ID = "https://starnet-gauri-music.workspace-676069.chatgpt.site/#artist"
WATCH = "https://www.youtube.com/watch?v=TBvnk7W8Rf4"
CHANNEL = "https://www.youtube.com/channel/UCDhAVti_Z11BN7d4jR64iUA"
KO = "/songs/beyond-goodbye/"
EN = "/en/songs/beyond-goodbye/"
COVER = "/assets/identity/beyond-goodbye-cover.jpg"
DATE = "2026-12-27"
PRESS_DATE = "2026-12-28"
PRESS_URL = "https://doctortroller.com/featured-artists/starnet-gauri-beyond-goodbye"
PRESS_TITLE = "What moves when the portrait stays still?"
STYLE = """
:root{color-scheme:dark;--bg:#09171b;--ink:#f4f0e8;--sub:#a5c3c2;--line:#2c464c}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.75 system-ui,-apple-system,sans-serif}
a{color:inherit;text-underline-offset:5px}a:focus-visible{outline:2px solid #a5dfdc;outline-offset:5px}
header,main,footer{width:min(1100px,100% - 44px);margin:0 auto}
header{display:flex;align-items:center;justify-content:space-between;gap:24px;padding:24px 0;border-bottom:1px solid var(--line);font-size:14px}
.brand{text-decoration:none;letter-spacing:.08em;font-weight:700}nav{display:flex;gap:24px;flex-wrap:wrap}nav a{color:var(--sub)}
main{padding:32px 0 52px}.hero{border:1px solid var(--line);width:100%;height:auto;display:block;aspect-ratio:16/9;object-fit:contain}
.intro{display:grid;grid-template-columns:minmax(0,1fr) minmax(230px,300px);gap:60px;padding:35px 0 42px;border-bottom:1px solid var(--line)}
.overline{font-size:12px;color:var(--sub);letter-spacing:.18em;margin:0}
h1{font-family:Georgia,serif;letter-spacing:-.045em;font-size:clamp(36px,6vw,66px);font-weight:400;line-height:1.03;margin:13px 0 19px}
h2{font-size:22px;font-weight:500;line-height:1.4;margin:28px 0 10px}p{max-width:62ch;margin:12px 0}
.cta{display:inline-flex;align-items:center;gap:12px;background:#e2e9df;color:#0b2024;border-radius:3px;padding:13px 20px;text-decoration:none;font-weight:700;margin:20px 0 8px}
.cta:hover{background:#b6dbd6}.facts{margin:0;border-left:1px solid var(--line);padding-left:24px;align-self:center}
dt{font-size:12px;letter-spacing:.08em;color:var(--sub);text-transform:uppercase}dd{margin:2px 0 13px;font-size:16px}
.story{max-width:780px;margin:auto;padding-top:18px}.quote{font-family:Georgia,serif;font-size:clamp(24px,4vw,40px);font-style:italic;color:#d1e5df;border-left:2px solid #6d9e9f;padding:5px 0 5px 22px;line-height:1.25;margin:28px 0}
footer{border-top:1px solid var(--line);padding:22px 0 45px;font-size:13px;color:var(--sub)}
@media(max-width:650px){header,main,footer{width:calc(100% - 28px)}header{gap:12px;align-items:flex-start}nav{gap:12px}main{padding-top:16px}.intro{grid-template-columns:1fr;gap:18px}.facts{border-left:none;border-top:1px solid var(--line);padding:18px 0 0;display:grid;grid-template-columns:1fr 1fr;gap:2px 15px}.facts dt,.facts dd{margin:0 0 8px}.hero{aspect-ratio:16/9}h1{font-size:40px}}
"""
DATA = {
    'ko': dict(title='BEYOND GOODBYE | 이별 뒤에도 남는 감정 — StarNet가우리', desc='BEYOND GOODBYE는 StarNet가우리(StarNet Gauri)의 3분 51초 오리지널 음악입니다. 이별 후에도 마음에 머무는 기억을 담은 곡 소개와 공식 유튜브 영상.', subtitle='이별 뒤에도 남는 감정', body='이별은 끝이지만, 마음속에서 모든 것이 사라지는 것은 아닙니다. BEYOND GOODBYE는 소중했던 시간과 남아 있는 기억을 돌아보는 오리지널 음악입니다.', story='어떤 기억은 시간이 흘러도 사라지지 않습니다. 이 곡은 떠난 것을 억지로 붙잡기보다, 진실했던 순간이 마음의 일부가 되어 남는다는 이야기를 전합니다. 혼자 보내는 조용한 밤, 감성 음악이 필요한 순간이나 늦은 밤 드라이브에 추천합니다.', heading='이별을 지나, 기억이 머무는 곳', cta='YouTube에서 전체곡 듣기', home='공식 홈페이지', songs='곡 목록', other='English', artist='아티스트', length='재생시간', format='형식', track='오리지널 사운드트랙', credits='🎧 Original Soundtrack by StarNet가우리™ (StarNet Gauri)', related='함께 듣기', relatedlink='/listen/emotional-kpop/'),
    'en': dict(title='BEYOND GOODBYE | Emotional Music After Goodbye — StarNet Gauri', desc='BEYOND GOODBYE by StarNet Gauri is a 3:51 original song for memories that stay after goodbye. Explore its story and listen to the official YouTube video.', subtitle='For the memories that stay.', body='A goodbye can be the end of a moment without erasing what once mattered. BEYOND GOODBYE is an original song by StarNet Gauri about the memories that remain.', story='Some memories stay long after a moment has passed. This song reflects on the way something real can become part of us instead of disappearing. Listen during a quiet night, a reflective moment, or a late-night drive.', heading='When a memory becomes part of you', cta='Listen to the full song on YouTube', home='Official home', songs='Song stories', other='한국어', artist='Artist', length='Duration', format='Format', track='Original soundtrack', credits='🎧 Original Soundtrack by StarNet가우리™ (StarNet Gauri)', related='More music for quiet moments', relatedlink='/en/listen/emotional-kpop/')
}

def add_beyond_goodbye(destination):
    cover_file=destination / COVER.lstrip('/')
    cover_file.parent.mkdir(parents=True,exist_ok=True)
    cover_file.write_bytes(base64.b64decode(Path('release_assets/beyond-goodbye-cover.b64').read_text(),validate=True))
    assert cover_file.read_bytes().startswith(b'\xff\xd8')
    recording={'@type':'MusicRecording','@id':ORIGIN+KO+'#recording','name':'BEYOND GOODBYE','url':ORIGIN+KO,'byArtist':{'@id':ARTIST_ID},'duration':'PT3M51S','description':DATA['en']['desc'],'image':ORIGIN+COVER,'subjectOf':[{'@type':'CreativeWork','name':'BEYOND GOODBYE — official YouTube video','url':WATCH}, {'@type':'Article','headline':PRESS_TITLE,'url':PRESS_URL,'inLanguage':'en','publisher':{'@type':'Organization','name':'Doctor Troller'}}]}
    for lang,route,other in [('ko',KO,EN),('en',EN,KO)]:
        d=DATA[lang]; t=escape(d['title'],quote=True); desc=escape(d['desc'],quote=True)
        press_heading = '해외 매체 소개' if lang=='ko' else 'Press coverage'
        press_description = '영국 Doctor Troller의 The Troller Edit / Soundcheck가 이 곡의 비주얼라이저와 제작 과정을 소개했습니다.' if lang=='ko' else 'Doctor Troller’s The Troller Edit / Soundcheck in the UK featured the visualizer and its creative process.'
        home='/'
        song_home='/en/songs/' if lang=='en' else '/songs/'
        artist={'@type':'MusicGroup','@id':ARTIST_ID,'name':'StarNet가우리','alternateName':'StarNet Gauri','url':ORIGIN+'/', 'sameAs':[CHANNEL]}
        page={'@type':'WebPage','@id':ORIGIN+route+'#webpage','url':ORIGIN+route,'name':d['title'],'description':d['desc'],'inLanguage':lang,'mainEntity':{'@id':recording['@id']},'isPartOf':{'@id':ORIGIN+'/#website'},'publisher':{'@id':ARTIST_ID},'primaryImageOfPage':{'@type':'ImageObject','url':ORIGIN+COVER}}
        breadcrumb={'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':1,'name':d['home'],'item':ORIGIN+home},{'@type':'ListItem','position':2,'name':d['songs'],'item':ORIGIN+song_home},{'@type':'ListItem','position':3,'name':'BEYOND GOODBYE','item':ORIGIN+route}]}
        schema=json.dumps({'@context':'https://schema.org','@graph':[artist,page,recording,breadcrumb]},ensure_ascii=False).replace('</','<\\/')
        html=f'''<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{t}</title>
<meta name="description" content="{desc}"><meta name="robots" content="index,follow,max-image-preview:large">
<link rel="canonical" href="{ORIGIN+route}"><link rel="alternate" hreflang="ko" href="{ORIGIN+KO}"><link rel="alternate" hreflang="en" href="{ORIGIN+EN}"><link rel="alternate" hreflang="x-default" href="{ORIGIN+KO}">
<link rel="icon" type="image/jpeg" href="/assets/identity/artist-avatar.jpg">
<meta property="og:title" content="{t}"><meta property="og:description" content="{desc}"><meta property="og:url" content="{ORIGIN+route}"><meta property="og:type" content="website"><meta property="og:site_name" content="StarNet가우리"><meta property="og:image" content="{ORIGIN+COVER}"><meta property="og:image:width" content="1280"><meta property="og:image:height" content="720"><meta property="og:image:alt" content="BEYOND GOODBYE · StarNet Gauri"><meta property="og:locale" content="{'ko_KR' if lang=='ko' else 'en_US'}">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{t}"><meta name="twitter:description" content="{desc}"><meta name="twitter:image" content="{ORIGIN+COVER}">
<script type="application/ld+json">{schema}</script><style>{STYLE}</style></head><body>
<header><a class="brand" href="{home}">STARNET GAURI</a><nav><a href="{song_home}">{d['songs']}</a><a href="{other}" lang="{'en' if lang=='ko' else 'ko'}">{d['other']}</a></nav></header>
<main><img class="hero" src="{COVER}" alt="BEYOND GOODBYE cinematic teal portrait artwork" width="1280" height="720">
<section class="intro"><div><p class="overline">STARNET GAURI · ORIGINAL SOUNDTRACK</p><h1>BEYOND GOODBYE</h1><p>{d['subtitle']}</p><p>{d['body']}</p><a class="cta" href="{WATCH}" target="_blank" rel="noopener">{d['cta']} ▶</a></div>
<dl class="facts"><dt>{d['artist']}</dt><dd>StarNet가우리 (StarNet Gauri)</dd><dt>{d['length']}</dt><dd>3:51</dd><dt>{d['format']}</dt><dd>{d['track']}</dd></dl></section>
<section class="story"><h2>{d['heading']}</h2><blockquote class="quote">Some things don’t fade.<br>It’s still with me.</blockquote><p>{d['story']}</p><p>{d['credits']}<br>Designed by GAURI STUDIO</p><h2>{press_heading}</h2><p>{press_description} <a href="{PRESS_URL}" lang="en" target="_blank" rel="noopener">{PRESS_TITLE}</a></p><h2>{d['related']}</h2><p><a href="{d['relatedlink']}">{d['related']}</a> · <a href="{CHANNEL}" target="_blank" rel="noopener">StarNet Gauri YouTube</a></p></section></main>
<footer>© 2026 StarNet가우리™. All Rights Reserved. <a href="{home}">{d['home']}</a></footer></body></html>'''
        dest=destination/route.strip('/')/'index.html'
        assert not dest.exists()
        dest.parent.mkdir(parents=True)
        dest.write_text(html,encoding='utf-8')
    changed={ORIGIN+KO,ORIGIN+EN}
    # Natural editorial links on the home and song discovery pages, retaining all prior content.
    for lang,route in [('ko','/'),('ko','/songs/'),('en','/en/songs/')]:
        path=destination/route.strip('/')/'index.html'
        html=path.read_text(encoding='utf-8')
        new=KO if lang=='ko' else EN
        title='이별 뒤에도 남는 감정' if lang=='ko' else 'For the memories that stay'
        copy=DATA[lang]['body']
        label='곡 소개와 전체 영상' if lang=='ko' else 'Song story & official video'
        section=f'<section class="about" id="beyond-goodbye-discovery"><h2><a href="{new}">BEYOND GOODBYE — {title}</a></h2><p>{copy}</p><p><a href="{new}">{label}</a> · <a href="{WATCH}" target="_blank" rel="noopener">YouTube</a></p></section>'
        assert html.count('</main>')==1 and 'id="beyond-goodbye-discovery"' not in html
        path.write_text(html.replace('</main>',section+'</main>',1),encoding='utf-8')
        changed.add(ORIGIN+route)
    llms=destination/'llms.txt'
    llms.write_text(llms.read_text(encoding='utf-8')+f'\n## BEYOND GOODBYE · StarNet Gauri\n- [Korean song story]({ORIGIN+KO}) | [English song story]({ORIGIN+EN}) | [Official public YouTube video]({WATCH}). Original soundtrack; 3:51. Editorial themes: memories that stay after goodbye, emotional reflection, quiet nights. No commercial release date or ISRC is asserted.\n- [Doctor Troller / Soundcheck editorial feature: {PRESS_TITLE}]({PRESS_URL}) (music and visual design).\n',encoding='utf-8')
    graph_path=destination/'api/v1/graph.json'
    graph=json.loads(graph_path.read_text(encoding='utf-8'))
    assert recording['@id'] not in {n['@id'] for n in graph['@graph']}
    graph['@graph'].append(recording)
    graph_path.write_text(json.dumps(graph,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    ns='{http://www.sitemaps.org/schemas/sitemap/0.9}'
    sm=ET.parse(destination/'sitemap.xml'); existing={n.findtext(ns+'loc'):n for n in sm.getroot()}
    for url in sorted(changed):
        entry=existing.get(url)
        if entry is None:
            entry=ET.SubElement(sm.getroot(),ns+'url'); ET.SubElement(entry,ns+'loc').text=url
        lm=entry.find(ns+'lastmod')
        if lm is None: lm=ET.SubElement(entry,ns+'lastmod')
        lm.text=PRESS_DATE if url in (ORIGIN+KO, ORIGIN+EN) else DATE
    sm.write(destination/'sitemap.xml',encoding='utf-8',xml_declaration=True)
    txt=destination/'sitemap.txt'; txt.write_text('\n'.join(n.findtext(ns+'loc') for n in sm.getroot())+'\n',encoding='utf-8')
    print('PASS BEYOND GOODBYE: two bilingual pages; official public YouTube link; cover, JSON-LD, graph and two sitemap formats; three editorial cross-links.')

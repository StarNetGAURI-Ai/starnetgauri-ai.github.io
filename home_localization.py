"""Build complete music homepages from a shared English base."""
from html import escape, unescape
from pathlib import Path
from xml.etree import ElementTree as ET
import json
import re

HOME_LANGUAGES = [
    ('en', 'English', '/', 'en_US'), ('ko', '한국어', '/ko/', 'ko_KR'),
    ('hi', 'हिन्दी', '/hi/', 'hi_IN'), ('id', 'Bahasa Indonesia', '/id/', 'id_ID'),
    ('vi', 'Tiếng Việt', '/vi/', 'vi_VN'), ('th', 'ไทย', '/th/', 'th_TH'),
    ('ms', 'Bahasa Melayu', '/ms/', 'ms_MY'), ('es', 'Español', '/es/', 'es_MX'),
    ('pt-BR', 'Português (Brasil)', '/pt-br/', 'pt_BR'),
    ('ar', 'العربية', '/ar/', 'ar_SA'),
]

ENGLISH_NORMALIZATION = {
    'StarNet가우리 곡 이야기': 'StarNet Gauri song stories',
    'Song story · 한국어 / English': 'Song story · Korean / English',
    '한국어 · 내 영상 만들기': 'Make a video · Korean guide',
    '노래 한 곡으로 전하는 마음': 'A song for someone on your mind',
    '누군가 생각나는 노래가 있나요?': 'Does a song make you think of someone?',
    'StarNet가우리의 오리지널 음악. 지금 내 마음에 맞는 곡을 듣고, 떠오르는 사람에게 한 곡을 보내보세요.': 'Find a StarNet Gauri original for how you feel, then share a song with the person who comes to mind.',
    '힘든 하루를 보낸 친구에게': 'For a friend who had a difficult day',
    '오늘 별일 없었냐고 묻기 전에, 이 노래부터 보내고 싶었어.': 'Before asking how your day went, I wanted to send you this song.',
    '다시 시작하려는 사람에게': 'For someone starting again',
    '돌아가고 싶은 날도 있지. 그래도 네 이야기는 아직 끝나지 않았어.': 'Some days you wish you could go back. Your story is still not over.',
    '같이 신나고 싶은 사람에게': 'For someone you want to celebrate with',
    '오늘은 생각 좀 끄고, 우리 좋아하는 노래나 틀자.': 'Let us take a break from overthinking and put on a song we love.',
    '노래 듣기': 'Listen to the song',
    '이 노래 보내기': 'Share this song',
    '이런 날 듣는 음악 더 보기': 'More music for moments like this',
    '오늘 마음에 맞는 음악 고르기': 'Find music for how you feel today',
    '발매 음악 목록': 'Released music catalog',
    'Public music data · 공개 음악 정보': 'Public music data',
    '오늘도 버틴 너에게. Still Here · StarNet가우리': 'For you, who kept going today. Still Here · StarNet Gauri',
    '네 이야기는 아직 끝나지 않았어. LOVE YOUR FATE · StarNet가우리': 'Your story is not over. LOVE YOUR FATE · StarNet Gauri',
    '오늘은 생각 좀 끄고, 음악 켜자. JUST WATCH · StarNet가우리': 'Take a break from overthinking and turn on the music. JUST WATCH · StarNet Gauri',
    '문구와 노래 링크를 복사했어요. 원하는 곳에 붙여 넣어주세요.': 'The text and song link were copied. Paste them where you want to share.',
    '자동 공유가 지원되지 않아요. 아래 링크를 길게 눌러 복사해주세요.': 'Automatic sharing is unavailable. Copy the song link below.',
}

ATTRIBUTE_NAMES = {'title', 'aria-label', 'alt', 'data-text'}
TOKENS = re.compile(r'(?P<skip><script\b.*?</script>|<style\b.*?</style>|<!--.*?-->)|(?P<tag><[^>]+>)|(?P<text>[^<]+)', re.S | re.I)
ATTRIBUTES = re.compile(r'(?P<prefix>\b(?P<name>[\w:-]+)=)(?P<quote>["\x27])(?P<value>.*?)(?P=quote)', re.S)


def apply_arabic_direction(destination):
    """Use RTL layout while isolating original song titles and language names."""
    style = '''
html[dir="rtl"]{text-align:start}
html[dir="rtl"] h1,html[dir="rtl"] h2,html[dir="rtl"] h3,
html[dir="rtl"] .eyebrow,html[dir="rtl"] .brand-tagline{letter-spacing:normal;line-height:1.6}
html[dir="rtl"] .brand-tagline{font-size:clamp(2rem,6vw,4.8rem)}
html[dir="rtl"] .brand,html[dir="rtl"] .eyebrow{unicode-bidi:isolate}
html[dir="rtl"] .brand{direction:ltr}
html[dir="rtl"] .language-guide-nav [lang]{unicode-bidi:isolate;direction:ltr}
html[dir="rtl"] .language-guide-nav [lang="ar"]{direction:rtl}
html[dir="rtl"] .language-note{border-left:0;padding-left:0;border-right:3px solid var(--accent);padding-right:18px}
html[dir="rtl"] th,html[dir="rtl"] td{text-align:start}
html[dir="rtl"] .breadcrumbs ol{padding-inline-start:0}
html[dir="rtl"] header{flex-wrap:wrap}
html[dir="rtl"] header>.brand{white-space:nowrap;flex:0 0 auto}
html[dir="rtl"] header nav{display:flex;flex-wrap:wrap;gap:10px 20px;min-width:0}
html[dir="rtl"] main,html[dir="rtl"] article,html[dir="rtl"] footer{min-width:0;overflow-wrap:break-word}
'''
    for target in (destination / 'ar').rglob('index.html'):
        text = target.read_text(encoding='utf-8')
        assert text.count('<html lang="ar">') == 1
        text = text.replace('<html lang="ar">', '<html lang="ar" dir="rtl">', 1)
        text = text.replace('</head>', '<style data-arabic-direction>' + style + '</style></head>', 1)
        # A whole Latin/Korean title is isolated from the surrounding Arabic.
        def isolate(token):
            value = token.group('text')
            if value and value.strip() and not re.search(r'[\u0600-\u06ff]', value) and any(c.isalpha() for c in value):
                return '<bdi dir="auto">' + value + '</bdi>'
            return token.group(0)
        body_start = re.search(r'<body\b[^>]*>', text).end()
        text = text[:body_start] + TOKENS.sub(isolate, text[body_start:])
        target.write_text(text, encoding='utf-8')


def english_base(text):
    text = re.sub(r'<nav class="language-guide-nav[^\"]*".*?</nav>', '', text, flags=re.S)
    text = re.sub(r'<p[^>]*>지우지 못한 사진 한 장, 있잖아\. 우리 음악과 함께 네 이야기를 만들어봐\.</p>', '', text)
    for original, translated in ENGLISH_NORMALIZATION.items():
        text = text.replace(original, translated)

    def header(match):
        value = match.group(0)
        return re.sub(r'<a\b[^>]*>(한국어|English)</a>', '', value)

    return re.sub(r'<header>.*?</header>', header, text, count=1, flags=re.S)


def copy_units(text):
    units = []
    known = set()

    def add(value, kind, context):
        value = unescape(value).strip()
        if not value or not any(char.isalpha() for char in value) or value in known:
            return
        known.add(value)
        units.append({'id': 't' + str(len(units) + 1).zfill(3), 'text': value,
                      'kind': kind, 'context': context[:200]})

    for token in TOKENS.finditer(text):
        if token.group('text'):
            add(token.group('text'), 'text', text[max(0, token.start() - 65):token.end() + 65])
        elif token.group('tag'):
            tag = token.group('tag')
            for attr in ATTRIBUTES.finditer(tag):
                name = attr.group('name').lower()
                if name in ATTRIBUTE_NAMES or (tag.startswith('<meta') and name == 'content' and re.search(r'(?:name|property)="(?:description|og:title|og:description|og:image:alt|twitter:title|twitter:description)"', tag)):
                    add(attr.group('value'), name, tag)
    for value in ENGLISH_NORMALIZATION.values():
        if value.startswith(('The text and song link', 'Automatic sharing')):
            add(value, 'share_status', 'Status shown after the share/copy button')
    add('Website language', 'language_selector', 'Label above the language buttons on the homepage')
    return units


def translate_markup(text, translations):
    def token_callback(token):
        if token.group('skip'):
            value = token.group('skip')
            if value.startswith('<script') and 'application/ld+json' not in value:
                for source in ENGLISH_NORMALIZATION.values():
                    if source in translations:
                        value = value.replace("'" + source + "'", json.dumps(translations[source], ensure_ascii=False))
            return value
        if token.group('text'):
            value = token.group('text')
            source = unescape(value).strip()
            if source not in translations:
                return value
            lead = value[:len(value) - len(value.lstrip())]
            tail = value[len(value.rstrip()):]
            return lead + escape(translations[source], quote=False) + tail
        tag = token.group('tag')

        def attribute_callback(attr):
            name = attr.group('name').lower()
            source = unescape(attr.group('value')).strip()
            if source not in translations:
                return attr.group(0)
            is_meta_copy = tag.startswith('<meta') and name == 'content' and re.search(r'(?:name|property)="(?:description|og:title|og:description|og:image:alt|twitter:title|twitter:description)"', tag)
            if name in ATTRIBUTE_NAMES or is_meta_copy:
                return attr.group('prefix') + '"' + escape(translations[source], quote=True) + '"'
            return attr.group(0)

        return ATTRIBUTES.sub(attribute_callback, tag)

    return TOKENS.sub(token_callback, text)


def add_localized_homepages(destination, origin, data_path=Path('homepage-translations.json')):
    data = json.loads(data_path.read_text(encoding='utf-8'))
    original_root = (destination / 'index.html').read_text(encoding='utf-8')
    base = english_base((destination / 'en/index.html').read_text(encoding='utf-8'))
    actual_units = copy_units(base)
    assert [(item['id'], item['text']) for item in actual_units] == [(item['id'], item['text']) for item in data['source_units']], 'Update homepage translations for the new English copy'
    expected_ids = {item['id'] for item in actual_units}
    original_verification = re.findall(r'<meta\b[^>]*(?:verification|msvalidate)[^>]*>', original_root)
    alternates = ''.join('<link rel="alternate" hreflang="' + code + '" href="' + origin + route + '">' for code, label, route, locale in HOME_LANGUAGES)
    alternates += '<link rel="alternate" hreflang="x-default" href="' + origin + '/">'
    extra_style = '<style data-home-language-style>header>.brand{flex:0 0 auto;white-space:nowrap}header>nav{min-width:0}.home-language-switch{display:block;margin:0 0 12px;background:#121b27}.home-language-switch+.hero{padding-top:32px}html[lang="hi"] .brand-tagline,html[lang="th"] .brand-tagline{letter-spacing:normal;line-height:1.5;font-size:clamp(2rem,6vw,4.8rem)}</style>'
    generated = []
    updated_urls = {origin + entry[2] for entry in HOME_LANGUAGES}

    for code, label, route, locale in HOME_LANGUAGES:
        values = data['translations'].get(code, {item['id']: item['text'] for item in actual_units})
        assert set(values) == expected_ids, code
        assert all(isinstance(value, str) and value.strip() and '<' not in value and '>' not in value for value in values.values()), code
        mapping = {item['text']: values[item['id']] for item in actual_units}
        text = translate_markup(base, mapping)
        text = re.sub(r'<html lang="[^"]+">', '<html lang="' + code + '">', text, count=1)
        text = re.sub(r'(<section id="share-music" lang=")[^"]+', lambda match: match.group(1) + code, text, count=1)
        text = re.sub(r'data-search-intro="[^"]+"', 'data-search-intro="' + code + '"', text)
        url = origin + route
        text = re.sub(r'<link rel="canonical" href="[^"]+">', '<link rel="canonical" href="' + url + '">', text, count=1)
        text = re.sub(r'(<meta property="og:url" content=")[^"]+', lambda match: match.group(1) + url, text, count=1)
        text = re.sub(r'(<meta property="og:locale" content=")[^"]+', lambda match: match.group(1) + locale, text, count=1)
        text = re.sub(r'<link\b(?=[^>]*\bhreflang=)[^>]*>', '', text)
        text = text.replace('</head>', extra_style + alternates + '</head>', 1)

        def language_buttons():
            choices = []
            for other, name, target, other_locale in HOME_LANGUAGES:
                active = ' aria-current="page"' if other == code else ''
                choices.append('<li><a lang="' + other + '" hreflang="' + other + '" href="' + target + '"' + active + '>' + escape(name) + '</a></li>')
            return '<nav class="language-guide-nav language-guide-top home-language-switch" data-home-language-switch aria-label="' + escape(mapping['Website language']) + '"><p>' + escape(mapping['Website language']) + '</p><ul>' + ''.join(choices) + '</ul></nav>'

        coverage = '<p class="guide-note" data-home-language-coverage>' + escape(data['coverage_notices'][code]) + '</p>'
        text = text.replace('<main>', '<main>' + language_buttons() + coverage, 1)
        text = text.replace('</footer>', language_buttons() + '</footer>', 1)

        # A translated homepage keeps the same content, videos, playlists and sharing controls.
        def schema_callback(match):
            schema = json.loads(match.group(1))
            nodes = schema.get('@graph', [schema])
            artist_id = next(node['@id'] for node in nodes if 'MusicGroup' in (node.get('@type') if isinstance(node.get('@type'), list) else [node.get('@type')]))
            for node in nodes:
                kind = node.get('@type')
                if kind == 'WebPage':
                    node.update({'@id': url + '#webpage', 'url': url, 'name': mapping[actual_units[0]['text']], 'inLanguage': code,
                                 'description': mapping[actual_units[1]['text']], 'isPartOf': {'@id': origin + '/#website'}})
                elif kind == 'MusicRecording' and node.get('description') in mapping:
                    node['description'] = mapping[node['description']]
                elif kind == 'ItemList':
                    if node.get('name') in mapping:
                        node['name'] = mapping[node['name']]
            if not any(node.get('@type') == 'WebSite' for node in nodes):
                nodes.append({'@type': 'WebSite', '@id': origin + '/#website', 'url': origin + '/',
                              'name': 'StarNet Gauri', 'alternateName': 'StarNet가우리',
                              'inLanguage': [entry[0] for entry in HOME_LANGUAGES], 'publisher': {'@id': artist_id}})
            return '<script type="application/ld+json">' + json.dumps(schema, ensure_ascii=False) + '</script>'

        text = re.sub(r'<script type="application/ld\+json">(.*?)</script>', schema_callback, text, flags=re.S)
        for tag in original_verification:
            if tag not in text:
                text = text.replace('</head>', tag + '</head>', 1)
        target = destination / route.lstrip('/') / 'index.html'
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding='utf-8')
        generated.append(target)

    # The old English homepage remains a working alias of the English default.
    (destination / 'en/index.html').write_text(
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>StarNet Gauri · Official Website</title><link rel="canonical" href="' + origin + '/">'
        '<meta http-equiv="refresh" content="0;url=/"></head><body><p><a href="/">Open StarNet Gauri</a></p>'
        '<script>location.replace("/"+location.search+location.hash);</script></body></html>', encoding='utf-8')

    # Keep home navigation in the page's own language where a homepage exists.
    for target in destination.rglob('index.html'):
        if target == destination / 'en/index.html':
            continue
        text = target.read_text(encoding='utf-8')
        before_navigation = text
        page_language = re.search(r'<html lang="([^"]+)"', text).group(1)
        own_home = dict((entry[0], entry[2]) for entry in HOME_LANGUAGES).get(page_language, '/')
        own_guide = '/listen/' if page_language == 'ko' else '/en/listen/' if page_language == 'en' else '/' + page_language.lower() + '/listen/'

        def anchor_callback(match):
            anchor = match.group(0)
            visible_label = unescape(re.sub(r'<[^>]*>', '', anchor)).strip()
            is_language_choice = bool(re.search(r'\b(?:hreflang|lang)="[^"]+"', anchor))
            if is_language_choice:
                return anchor
            home_target = '/' if visible_label == 'English' else '/ko/' if visible_label == '한국어' else own_home
            anchor = anchor.replace('href="/en/"', 'href="' + home_target + '"')
            anchor = anchor.replace('href="' + origin + '/en/"', 'href="' + origin + home_target + '"')
            if visible_label != 'English' and (page_language != 'en' or visible_label == '한국어'):
                anchor = anchor.replace('href="/"', 'href="' + home_target + '"').replace('href="' + origin + '/"', 'href="' + origin + home_target + '"')
            if page_language == 'ko' and visible_label != 'English':
                def korean_link(link):
                    candidate = link.group(1).removeprefix('/en')
                    korean_page = destination / candidate.lstrip('/') / 'index.html'
                    if korean_page.is_file() and '<html lang="ko"' in korean_page.read_text(encoding='utf-8'):
                        return 'href="' + candidate + '"'
                    return link.group(0)
                anchor = re.sub(r'href="(/en/[^"?#]+/)"', korean_link, anchor)
            if target in generated:
                anchor = anchor.replace('href="/en/listen/"', 'href="' + own_guide + '"').replace('href="/listen/"', 'href="' + own_guide + '"')
            if page_language not in ['en', 'ko'] and ('href="' + own_home + '"' in anchor):
                anchor = anchor.replace(' (English)', '').replace(' (en inglés)', '').replace(' (em inglês)', '')
            return anchor

        text = re.sub(r'<a\b[^>]*>.*?</a>', anchor_callback, text, flags=re.S)
        if text != before_navigation:
            updated_urls.add(origin + '/' + target.relative_to(destination).as_posix().removesuffix('index.html'))
        target.write_text(text, encoding='utf-8')

    namespace = 'http://www.sitemaps.org/schemas/sitemap/0.9'
    ET.register_namespace('', namespace)
    sitemap = ET.parse(destination / 'sitemap.xml')
    root = sitemap.getroot()
    for entry in list(root):
        loc = entry.find('{' + namespace + '}loc')
        if loc is not None and loc.text == origin + '/en/':
            root.remove(entry)
        elif loc is not None and loc.text in updated_urls:
            lastmod = entry.find('{' + namespace + '}lastmod')
            if lastmod is None:
                lastmod = ET.SubElement(entry, '{' + namespace + '}lastmod')
            lastmod.text = data['updated']
    existing = {element.text for element in root.findall('.//{' + namespace + '}loc')}
    for code, label, route, locale in HOME_LANGUAGES:
        if origin + route not in existing:
            entry = ET.SubElement(root, '{' + namespace + '}url')
            ET.SubElement(entry, '{' + namespace + '}loc').text = origin + route
            ET.SubElement(entry, '{' + namespace + '}lastmod').text = data['updated']
    sitemap.write(destination / 'sitemap.xml', encoding='utf-8', xml_declaration=True)
    return generated

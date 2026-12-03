"""Generate complete translated listening indexes alongside the verified snapshot."""
from html import escape
from pathlib import Path
from xml.etree import ElementTree as ET
import json
import re

GUIDES = [
    '/en/drive/', '/en/listen/hard-day/', '/en/listen/fresh-start/',
    '/en/listen/feel-good/', '/en/listen/emotional-kpop/',
    '/en/listen/ai-original-soundtracks/',
]
SONGS = [
    ('WHAT REMAINS', 'syP9ubX0uI4'),
    ('THE LAST CONFESSION', 'dg9y0VNYVaM'),
    ('No Need To Prove', 'm8q9w9liMfg'),
]
STYLE = '''
.language-guide-nav{margin:28px 0;padding:20px;border:1px solid #344151;border-radius:14px}
.language-guide-nav p{margin:0 0 12px;color:var(--muted);font-size:1rem}
.language-guide-nav ul{display:flex;flex-wrap:wrap;gap:10px;list-style:none;padding:0;margin:0}
.language-guide-nav a,.language-guide-nav span{display:inline-block;border:1px solid #586573;border-radius:24px;padding:8px 14px;text-decoration:none;font-size:1rem}
.language-guide-nav [aria-current]{border-color:var(--accent);color:var(--accent)}
.language-guide-top{display:block;margin:0 0 12px;padding:16px 20px;background:#121b27}
.language-guide-top+.hero{padding-top:32px}
.localized-guide .hero{padding-top:42px}.localized-guide .guide-grid article:first-child{grid-column:auto}
.localized-guide .guide-grid h3{font-size:1.35rem;line-height:1.6;letter-spacing:normal}
.localized-guide h1{font-size:clamp(2rem,5.2vw,3.75rem);line-height:1.5;letter-spacing:normal;overflow-wrap:anywhere}
.localized-guide .language-note{border-left:3px solid var(--accent);padding-left:18px;color:var(--muted)}
.localized-guide .song-cover{display:block;width:100%;height:auto;aspect-ratio:16/9;object-fit:cover;border-radius:8px}
.localized-guide .selection{padding-top:44px}.localized-guide header{flex-wrap:wrap}
.localized-guide header nav{display:flex;flex-wrap:wrap;gap:12px 20px}
.localized-guide main,.localized-guide article,.localized-guide footer{min-width:0;overflow-wrap:anywhere}
'''


def add_localized_indexes(destination, origin, data_path=Path('listening-translations.json')):
    data = json.loads(data_path.read_text(encoding='utf-8'))
    translations = data['languages']
    assert {item['code'] for item in translations} == {'hi', 'id', 'vi', 'th', 'ms', 'es', 'pt-BR'}
    assert len(translations) == 7
    variants = [('ko', '한국어', '/listen/'), ('en', 'English', '/en/listen/')]
    variants += [(item['code'], item['label'], '/' + item['code'].lower() + '/listen/') for item in translations]
    alternates = ''.join(
        '<link rel="alternate" hreflang="' + code + '" href="' + origin + route + '">'
        for code, label, route in variants
    ) + '<link rel="alternate" hreflang="x-default" href="' + origin + '/en/listen/">'

    def language_nav(current, label):
        links = []
        for code, name, route in variants:
            if code == current:
                content = '<span lang="' + code + '" aria-current="page">' + escape(name) + '</span>'
            else:
                content = '<a lang="' + code + '" hreflang="' + code + '" href="' + route + '">' + escape(name) + '</a>'
            links.append('<li>' + content + '</li>')
        return '<nav class="language-guide-nav" data-listening-languages aria-label="' + escape(label) + '"><p>' + escape(label) + '</p><ul>' + ''.join(links) + '</ul></nav>'

    def prepare_head(text):
        text = re.sub(r'<link\b(?=[^>]*\bhreflang=)[^>]*>', '', text)
        return text.replace('</head>', '<style data-listening-language-style>' + STYLE + '</style>' + alternates + '</head>', 1)

    template = (destination / 'en/listen/index.html').read_text(encoding='utf-8')
    created = []
    for item in translations:
        code = item['code']
        assert len(item['cards']) == 6 and len(item['songs']) == 3
        route = '/' + code.lower() + '/listen/'
        url = origin + route
        text = template.replace('<html lang="en">', '<html lang="' + code + '">', 1)
        text = text.replace('<body>', '<body class="localized-guide">', 1)
        text = re.sub(r'<title>.*?</title>', lambda match: '<title>' + escape(item['title']) + '</title>', text, count=1)
        text = re.sub(r'<link rel="canonical" href="[^"]+">', lambda match: '<link rel="canonical" href="' + url + '">', text, count=1)

        replacements = {'description': item['description'], 'og:title': item['title'],
                        'og:description': item['description'], 'og:url': url,
                        'og:locale': item['locale'], 'og:image:alt': item['heading'] + ' · StarNet Gauri',
                        'twitter:title': item['title'], 'twitter:description': item['description']}
        for name, value in replacements.items():
            pattern = r'(<meta (?:name|property)="' + re.escape(name) + r'" content=")[^"]*(">)'
            text, count = re.subn(pattern, lambda match: match.group(1) + escape(value, quote=True) + match.group(2), text, count=1)
            assert count == 1, (code, name)

        def localize_schema(match):
            schema = json.loads(match.group(1))
            for node in schema['@graph']:
                kind = node.get('@type')
                if kind == 'CollectionPage':
                    node.update(name=item['title'], url=url, inLanguage=code, description=item['description'])
                    node['mainEntity']['itemListElement'] = [
                        {'@type': 'ListItem', 'position': position, 'name': card[0], 'url': origin + path}
                        for position, (card, path) in enumerate(zip(item['cards'], GUIDES), 1)
                    ]
                elif kind == 'BreadcrumbList':
                    node['@id'] = url + '#breadcrumbs'
                    node['itemListElement'] = [
                        {'@type': 'ListItem', 'position': 1, 'name': 'StarNet Gauri', 'item': origin + '/en/'},
                        {'@type': 'ListItem', 'position': 2, 'name': item['heading'], 'item': url},
                    ]
            return '<script type="application/ld+json">' + json.dumps(schema, ensure_ascii=False) + '</script>'

        text = re.sub(r'<script type="application/ld\+json">(.*?)</script>', localize_schema, text, flags=re.S)
        header = '<header><a class="brand" href="/en/">StarNet가우리</a><nav aria-label="' + escape(item['nav_label']) + '">'
        for label, href in [('home', '/en/'), ('find', route), ('about', '/en/about/'), ('catalog', '/en/songs/')]:
            header += '<a href="' + href + '">' + escape(item[label]) + '</a>'
        header += '</nav></header>'
        text = re.sub(r'<header>.*?</header>', lambda match: header, text, count=1, flags=re.S)

        cards = ''.join(
            '<article class="guide-card"><h3>' + escape(card[0]) + '</h3><p>' + escape(card[1]) + '</p><a class="listen" lang="' + code + '" href="' + path + '">' + escape(item['details']) + '</a></article>'
            for card, path in zip(item['cards'], GUIDES)
        )
        song_cards = ''.join(
            '<article><img class="song-cover" loading="lazy" src="/assets/identity/' + video + '.jpg" alt="' + escape(title) + ' · StarNet Gauri"><h3 lang="en">' + escape(title) + '</h3><p>' + escape(summary) + '</p><a class="listen" href="https://www.youtube.com/watch?v=' + video + '">' + escape(item['watch']) + '</a></article>'
            for (title, video), summary in zip(SONGS, item['songs'])
        )
        main = '<main><nav class="breadcrumbs" aria-label="' + escape(item['nav_label']) + '"><ol><li><a href="/en/">StarNet Gauri</a></li><li><a href="' + route + '">' + escape(item['heading']) + '</a></li></ol></nav>'
        main += '<section class="hero"><p class="eyebrow">STARNET GAURI · ' + escape(item['label']) + '</p><h1>' + escape(item['heading']) + '</h1><p class="intro">' + escape(item['intro']) + '</p><p class="language-note">' + escape(item['language_note']) + '</p></section>'
        main += language_nav(code, item['language_label'])
        main += '<section aria-labelledby="mood-guides"><h2 id="mood-guides">' + escape(item['moods_heading']) + '</h2><div class="guide-grid">' + cards + '</div></section>'
        main += '<section class="selection" aria-labelledby="starting-songs"><h2 id="starting-songs">' + escape(item['songs_heading']) + '</h2><div class="guide-grid">' + song_cards + '</div><p class="guide-note">' + escape(item['editorial_note']) + '</p></section></main>'
        text = re.sub(r'<main>.*?</main>', lambda match: main, text, count=1, flags=re.S)
        text = text.replace('Public music information & API', escape(item['api']))
        text = text.replace('Artist introduction & media kit', escape(item['press']))
        text = prepare_head(text)
        target = destination / code.lower() / 'listen/index.html'
        assert not target.exists(), target
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding='utf-8')
        created.append(target)

    # Every version points to the same nine-page language group, including itself.
    for code, label, route in variants[:2]:
        target = destination / route.lstrip('/') / 'index.html'
        text = prepare_head(target.read_text(encoding='utf-8'))
        language_label = '감상 안내 언어 선택' if code == 'ko' else 'Choose your listening-guide language'
        text = text.replace('<section class="hero">', language_nav(code, language_label) + '<section class="hero">', 1)
        target.write_text(text, encoding='utf-8')

    # The established homepages provide crawlable entry links to the translations.
    for home, code in [('index.html', 'ko'), ('en/index.html', 'en')]:
        target = destination / home
        text = target.read_text(encoding='utf-8')
        label = '내 언어로 음악 고르기' if code == 'ko' else 'Find music in your language'
        text = text.replace('</footer>', language_nav(None, label) + '</footer>', 1)
        primary_label = '음악 안내 언어 · Music guide language' if code == 'ko' else 'Music guide language'
        primary_nav = language_nav(None, primary_label).replace(
            'class="language-guide-nav"',
            'class="language-guide-nav language-guide-top" data-primary-listening-languages',
            1,
        )
        assert text.count('<main>') == 1, home
        text = text.replace('<main>', '<main>' + primary_nav, 1)
        text = text.replace('</head>', '<style data-listening-language-style>' + STYLE + '</style></head>', 1)

        def website_languages(match):
            schema = json.loads(match.group(1))
            for node in schema.get('@graph', [schema]):
                if node.get('@type') == 'WebSite':
                    value = node.get('inLanguage', [])
                    value = [value] if isinstance(value, str) else value
                    node['inLanguage'] = list(dict.fromkeys(value + [entry[0] for entry in variants]))
            return '<script type="application/ld+json">' + json.dumps(schema, ensure_ascii=False) + '</script>'

        text = re.sub(r'<script type="application/ld\+json">(.*?)</script>', website_languages, text, flags=re.S)
        target.write_text(text, encoding='utf-8')

    namespace = 'http://www.sitemaps.org/schemas/sitemap/0.9'
    ET.register_namespace('', namespace)
    sitemap = ET.parse(destination / 'sitemap.xml')
    for item in translations:
        entry = ET.SubElement(sitemap.getroot(), '{' + namespace + '}url')
        ET.SubElement(entry, '{' + namespace + '}loc').text = origin + '/' + item['code'].lower() + '/listen/'
        ET.SubElement(entry, '{' + namespace + '}lastmod').text = data['updated']
    sitemap.write(destination / 'sitemap.xml', encoding='utf-8', xml_declaration=True)
    return created

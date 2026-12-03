"""Publish complete Spanish, Brazilian Portuguese and Arabic listening guides."""
from hashlib import sha256
from html import escape, unescape
from pathlib import Path
from xml.etree import ElementTree as ET
import json
import re

from home_localization import copy_units, translate_markup
from localize_listening import STYLE

ROUTES = ['/en/drive/', '/en/listen/hard-day/', '/en/listen/fresh-start/',
          '/en/listen/feel-good/', '/en/listen/emotional-kpop/',
          '/en/listen/ai-original-soundtracks/']
LANGUAGES = [('ko', '한국어'), ('en', 'English'), ('es', 'Español'),
             ('pt-BR', 'Português (Brasil)'), ('ar', 'العربية')]


def source_units(destination):
    values = {}

    def add(value):
        value = value.strip()
        if value and any(char.isalpha() for char in value) and value not in values:
            values[value] = 'l' + str(len(values) + 1).zfill(3)

    def schema_copy(node):
        if isinstance(node, dict):
            for key, value in node.items():
                if key in ['name', 'description'] and isinstance(value, str):
                    add(value)
                elif isinstance(value, (dict, list)):
                    schema_copy(value)
        elif isinstance(node, list):
            for value in node:
                schema_copy(value)

    for route in ROUTES:
        text = (destination / route.lstrip('/') / 'index.html').read_text(encoding='utf-8')
        for unit in copy_units(text):
            if unit['kind'] not in ['share_status', 'language_selector']:
                add(unit['text'])
        for raw in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S):
            schema_copy(json.loads(raw))
    return [{'id': identifier, 'text': value} for value, identifier in values.items()]


def render_schemas(text, transform):
    def callback(match):
        return '<script type="application/ld+json">' + json.dumps(transform(json.loads(match.group(1))), ensure_ascii=False) + '</script>'
    return re.sub(r'<script type="application/ld\+json">(.*?)</script>', callback, text, flags=re.S)


def localized_player(destination, player_labels):
    path = destination / 'assets/listening-player.js'
    script = path.read_text(encoding='utf-8')
    labels = {
        'en': {'frame': 'YouTube listening selection: ', 'selected': 'Selected: ',
               'controls': '. Use the YouTube player controls to play or pause.',
               'restart': 'Start from the first song'},
        'ko': {'frame': 'YouTube 선곡 재생: ', 'selected': '선택한 곡: ',
               'controls': '. 재생과 일시정지는 YouTube 플레이어에서 조절해줘.',
               'restart': '첫 곡부터 다시 듣기'},
        **player_labels,
    }
    replacements = {
        "  const en = document.documentElement.lang === 'en';":
            '  const language = document.documentElement.lang;\n  const messages = ' + json.dumps(labels, ensure_ascii=False) + ';\n  const labels = messages[language] || messages.en;',
        "source.searchParams.set('hl', en ? 'en' : 'ko');":
            "source.searchParams.set('hl', language.split('-')[0]);",
        "frame.title = (en ? 'YouTube listening selection: ' : 'YouTube 선곡 재생: ') + row.dataset.songTitle;":
            'frame.title = labels.frame + row.dataset.songTitle;',
        "status.textContent = en\n      ? 'Selected: ' + row.dataset.songTitle + '. Use the YouTube player controls to play or pause.'\n      : '선택한 곡: ' + row.dataset.songTitle + '. 재생과 일시정지는 YouTube 플레이어에서 조절해줘.';":
            'status.textContent = labels.selected + row.dataset.songTitle + labels.controls;',
        "section.querySelector('[data-listening-start]').textContent = en ? 'Start from the first song' : '첫 곡부터 다시 듣기';":
            "section.querySelector('[data-listening-start]').textContent = labels.restart;",
    }
    for original, replacement in replacements.items():
        assert script.count(original) == 1, 'Update player localization for changed source'
        script = script.replace(original, replacement)
    path.write_text(script, encoding='utf-8')
    version = sha256(path.read_bytes()).hexdigest()[:12]
    changed = set()
    for page in destination.rglob('index.html'):
        text = page.read_text(encoding='utf-8')
        updated = re.sub(r'(/assets/listening-player\.js\?v=)[a-f0-9]+', lambda match: match.group(1) + version, text)
        if updated != text:
            page.write_text(updated, encoding='utf-8')
            changed.add(page)
    return changed


def add_latin_guides(destination, origin, data_path=Path('latin-guide-translations.json')):
    data = json.loads(data_path.read_text(encoding='utf-8'))
    units = source_units(destination)
    assert units == data['source_units'], 'Update Latin American guide translations for changed copy'
    expected_ids = {unit['id'] for unit in units}
    assert set(data['translations']) == {'es', 'pt-BR', 'ar'}
    created = []
    changed = set()

    for original in ROUTES:
        variants = {code: original if code == 'en' else original.removeprefix('/en') if code == 'ko'
                    else '/' + code.lower() + original.removeprefix('/en') for code, label in LANGUAGES}
        alternates = ''.join('<link rel="alternate" hreflang="' + code + '" href="' + origin + route + '">'
                             for code, route in variants.items())
        alternates += '<link rel="alternate" hreflang="x-default" href="' + origin + original + '">'
        template = (destination / original.lstrip('/') / 'index.html').read_text(encoding='utf-8')

        for code, label in LANGUAGES:
            route = variants[code]
            url = origin + route
            if code in data['translations']:
                values = data['translations'][code]
                assert set(values) == expected_ids and all(isinstance(value, str) and value.strip() and '<' not in value and '>' not in value for value in values.values()), code
                mapping = {unit['text']: values[unit['id']] for unit in units}
                text = translate_markup(template, mapping)
                text = text.replace('<html lang="en">', '<html lang="' + code + '">', 1)
                text = text.replace('<body>', '<body class="latin-listening-guide">', 1)
                text = re.sub(r'(<link rel="canonical" href=")[^"]+', lambda match: match.group(1) + url, text, count=1)
                text = re.sub(r'(<meta property="og:url" content=")[^"]+', lambda match: match.group(1) + url, text, count=1)
                text = re.sub(r'(<meta property="og:locale" content=")[^"]+', lambda match: match.group(1) + {'es': 'es_MX', 'pt-BR': 'pt_BR', 'ar': 'ar_SA'}[code], text, count=1)

                def translate_schema(node):
                    if isinstance(node, dict):
                        updated = {key: translate_schema(value) for key, value in node.items()}
                        if updated.get('@type') != 'MusicRecording' and 'inLanguage' in updated:
                            updated['inLanguage'] = code
                        return updated
                    if isinstance(node, list):
                        return [translate_schema(value) for value in node]
                    if isinstance(node, str):
                        if node == origin + original or node.startswith(origin + original + '#'):
                            return node.replace(origin + original, url, 1)
                        return mapping.get(node, node)
                    return node

                text = render_schemas(text, translate_schema)
                style = STYLE + '.latin-listening-guide header{flex-wrap:wrap}.latin-listening-guide header>.brand{flex:0 0 auto;white-space:nowrap}.latin-listening-guide header nav{display:flex;flex-wrap:wrap;gap:10px 20px}.latin-listening-guide h1{overflow-wrap:anywhere}.latin-listening-guide main,.latin-listening-guide article{min-width:0}'
                text = text.replace('</head>', '<style data-latin-guide-style>' + style + '</style></head>', 1)
                text = text.replace('</main>', '<p class="guide-note" data-latin-audio-note>' + escape(data['ui'][code]['audio_note']) + '</p></main>', 1)
                target = destination / route.lstrip('/') / 'index.html'
                assert not target.exists(), target
                target.parent.mkdir(parents=True, exist_ok=True)
                created.append(target)
            else:
                target = destination / route.lstrip('/') / 'index.html'
                text = target.read_text(encoding='utf-8')

            text = re.sub(r'<link\b(?=[^>]*\bhreflang=)[^>]*>', '', text)
            if code in ['en', 'ko']:
                text = text.replace('</head>', '<style>' + STYLE + '</style></head>', 1)
            text = text.replace('</head>', alternates + '</head>', 1)
            nav_label = data['ui'].get(code, {}).get('language_label', '감상 안내 언어' if code == 'ko' else 'Listening guide language')
            nav = '<nav class="language-guide-nav" data-latin-guide-languages aria-label="' + escape(nav_label) + '"><p>' + escape(nav_label) + '</p><ul>'
            for other, name in LANGUAGES:
                current = ' aria-current="page"' if code == other else ''
                nav += '<li><a lang="' + other + '" hreflang="' + other + '" href="' + variants[other] + '"' + current + '>' + escape(name) + '</a></li>'
            nav += '</ul></nav>'
            text = text.replace('<main>', '<main>' + nav, 1)
            target.write_text(text, encoding='utf-8')
            changed.add(target)

    # Connect each native home, overview and detailed guide without changing explicit language choices.
    for code in data['translations']:
        prefix = '/' + code.lower()
        native_links = {route: prefix + route.removeprefix('/en') for route in ROUTES}
        native_links.update({route.removeprefix('/en'): native_links[route] for route in ROUTES})
        native_links.update({'/en/listen/': prefix + '/listen/', '/listen/': prefix + '/listen/',
                             '/en/': prefix + '/', '/': prefix + '/'})

        def native_href(match):
            anchor = match.group(0)
            label = unescape(re.sub(r'<[^>]*>', '', anchor)).strip()
            if ' hreflang=' in anchor or label in ['English', '한국어', 'Español', 'Português (Brasil)']:
                return anchor
            def href(match):
                value = match.group(1)
                absolute = value.startswith(origin)
                route = value.removeprefix(origin) if absolute else value
                return 'href="' + (origin if absolute else '') + native_links.get(route, route) + '"'
            return re.sub(r'href="([^"]+)"', href, anchor)

        def native_schema(node):
            if isinstance(node, dict):
                result = {key: native_schema(value) for key, value in node.items()}
                if result.get('@type') == 'BreadcrumbList':
                    result['itemListElement'][0]['item'] = origin + prefix + '/'
                return result
            if isinstance(node, list):
                return [native_schema(value) for value in node]
            if isinstance(node, str) and node.startswith(origin):
                route = node.removeprefix(origin)
                for original, localized in native_links.items():
                    if original not in ['/', '/en/'] and (route == original or route.startswith(original + '#')):
                        return origin + route.replace(original, localized, 1)
            return node

        for target in destination.rglob('index.html'):
            text = target.read_text(encoding='utf-8')
            if '<html lang="' + code + '"' not in text:
                continue
            updated = re.sub(r'<a\b[^>]*>.*?</a>', native_href, text, flags=re.S)
            updated = render_schemas(updated, native_schema)
            if updated != text:
                target.write_text(updated, encoding='utf-8')
                changed.add(target)

    changed.update(localized_player(destination, data['player_labels']))
    namespace = 'http://www.sitemaps.org/schemas/sitemap/0.9'
    ET.register_namespace('', namespace)
    sitemap = ET.parse(destination / 'sitemap.xml')
    root = sitemap.getroot()
    existing = {entry.find('{' + namespace + '}loc').text: entry for entry in root}
    for target in sorted(changed):
        url = origin + '/' + target.relative_to(destination).as_posix().removesuffix('index.html')
        if url not in existing:
            entry = ET.SubElement(root, '{' + namespace + '}url')
            ET.SubElement(entry, '{' + namespace + '}loc').text = url
        else:
            entry = existing[url]
        lastmod = entry.find('{' + namespace + '}lastmod')
        if lastmod is None:
            lastmod = ET.SubElement(entry, '{' + namespace + '}lastmod')
        lastmod.text = data['updated']
    sitemap.write(destination / 'sitemap.xml', encoding='utf-8', xml_declaration=True)
    return created

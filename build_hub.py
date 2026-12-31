#!/usr/bin/env python3
"""Validate the public music snapshot before publishing GitHub Pages."""
import hashlib
import json
import re
import shutil
from html import escape, unescape
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urljoin, urlsplit
from xml.etree import ElementTree as ET
from zipfile import ZipFile
from localize_listening import add_localized_indexes
from home_localization import add_localized_homepages, apply_arabic_direction
from localize_latin_guides import add_latin_guides

ORIGIN = 'https://starnetgauri-ai.github.io'
NAVER_BLOG = 'https://blog.naver.com/starnetgauri'
NAVER_VERIFICATION = '87b969b0642789e8200cf0a70e341e2600f5cb18'
NAVER_OWNERSHIP_FILE = 'naver263e2cedf2a4fc5ece7aef7287250f5f.html'
DAUM_OWNERSHIP_LINE = '#DaumWebMasterTool:80a5e236d8802bc9f8608f31b2d1e67955202ddc1ccd1e386781e606b35be94a:8E8zdFtPuKWBGgTlQXO7kQ=='
DESTINATION = Path('_site')
if DESTINATION.exists():
    shutil.rmtree(DESTINATION)
DESTINATION.mkdir()

with ZipFile('music-site.zip') as archive:
    assert len(archive.infolist()) < 200, 'Unexpected snapshot size'
    manifest = json.loads(archive.read('snapshot-manifest.json'))
    assert manifest['origin'] == ORIGIN
    assert set(archive.namelist()) == set(manifest['files']) | {'snapshot-manifest.json'}
    for name, digest in manifest['files'].items():
        path = PurePosixPath(name)
        assert not path.is_absolute() and '..' not in path.parts, name
        assert path.parts[0] not in ['radio', '_radio', '_metrics', 'stats', 'worker', 'content', 'dist', '.git'], name
        data = archive.read(name)
        assert len(data) < 2_000_000 and hashlib.sha256(data).hexdigest() == digest, name
        target = DESTINATION/name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)


# The former introduction playlist no longer exists. Repair only its exact URL
# and associated copy in the extracted snapshot before localized pages are built.
# WORLD POP was verified as a public playlist on the official channel on 2026-12-29.
_start_playlist_replacements = [
    [
        "https://www.youtube.com/playlist?list=PLFhDbFC5KlZ0",
        "https://www.youtube.com/playlist?list=PLZPFJGY-nsiU"
    ],
    [
        "Start here: five original songs",
        "WORLD POP | Global Music by StarNet Gauri"
    ],
    [
        "New to StarNet Gauri? Meet five original songs, from reflection to a burst of K-pop energy.",
        "Discover StarNet Gauri’s official global playlist, with original songs in different languages and moods."
    ],
    [
        "처음 만나는 StarNet가우리 · 대표곡 5곡",
        "WORLD POP | StarNet가우리 글로벌 음악"
    ],
    [
        "처음 만나는 StarNet가우리",
        "WORLD POP | StarNet가우리 글로벌 음악"
    ],
    [
        "어디서 시작할지 모르겠다면. 서로 다른 마음을 담은 다섯 곡을 한자리에서 만나봐.",
        "여러 언어와 감정의 오리지널 음악을 담은 StarNet가우리 공식 글로벌 재생목록이야."
    ],
    [
        "Start with five songs",
        "Listen to WORLD POP"
    ],
    [
        "처음이라면, 대표곡 5곡",
        "처음이라면, WORLD POP"
    ],
    [
        "The existing five-song introduction playlist below offers other moods and musical starting points; its track selection is separate from the three recordings featured on this guide.",
        "The official WORLD POP playlist below offers other moods and musical starting points. The three recordings in this guide are individually linked above."
    ],
    [
        "The five-song introduction below offers other moods when you are ready for a change.",
        "The WORLD POP playlist below offers other moods when you are ready for a change."
    ],
    [
        "Play the five-song introduction",
        "Play WORLD POP"
    ],
    [
        "아래의 기존 다섯 곡 소개 재생목록에서 또 다른 시작점을 고를 수 있어. 이 페이지의 세 곡 선택과 재생목록의 수록곡은 각각의 소개를 확인해줘.",
        "아래의 WORLD POP 재생목록에서 또 다른 시작점을 고를 수 있어. 이 페이지의 세 곡은 위의 개별 링크에서 감상할 수 있어."
    ],
    [
        "대표곡 다섯 곡을 한자리에서 들을 수 있어.",
        "WORLD POP에서 여러 언어의 오리지널 음악을 이어 들을 수 있어."
    ],
    [
        "대표곡 5곡 이어 듣기",
        "WORLD POP 이어 듣기"
    ],
    [
        "Keep listening: five original songs to introduce StarNet Gauri.",
        "Keep listening: explore WORLD POP, StarNet Gauri’s official global playlist."
    ],
    [
        "대표곡 이어 듣기 · Play the playlist",
        "WORLD POP 이어 듣기 · Play the playlist"
    ]
]
_start_playlist_old = _start_playlist_replacements[0][0]
_start_playlist_fixed = 0
for _start_file in DESTINATION.rglob('*'):
    if not _start_file.is_file() or _start_file.suffix not in ('.html', '.json'):
        continue
    _start_text = _start_file.read_text(encoding='utf-8')
    if _start_playlist_old not in _start_text:
        continue
    for _before, _after in _start_playlist_replacements:
        _start_text = _start_text.replace(_before, _after)
    _start_file.write_text(_start_text, encoding='utf-8')
    _start_playlist_fixed += 1
assert _start_playlist_fixed == 15, _start_playlist_fixed

# Keep Naver's original ownership file available after every snapshot export.
shutil.copyfile(NAVER_OWNERSHIP_FILE, DESTINATION / NAVER_OWNERSHIP_FILE)

# Keep Daum's public ownership comment when regenerating the static snapshot.
robots_path = DESTINATION / 'robots.txt'
robots_lines = [
    line for line in robots_path.read_text().splitlines()
    if not line.startswith('#DaumWebMasterTool:')
]
robots_path.write_text('\n'.join(robots_lines).rstrip() + '\n\n' + DAUM_OWNERSHIP_LINE + '\n')
assert robots_path.read_text().splitlines().count(DAUM_OWNERSHIP_LINE) == 1


def schema_types(node):
    value = node.get('@type', [])
    return [value] if isinstance(value, str) else value


class MainText(HTMLParser):
    """Read the existing article's complete visible text for its RSS entry."""
    BLOCKS = {'p', 'div', 'section', 'article', 'h1', 'h2', 'h3', 'li', 'br', 'tr'}

    def __init__(self, ignored_tags=('script', 'style')):
        super().__init__(convert_charrefs=True)
        self.in_main = False
        self.ignored = 0
        self.ignored_tags = set(ignored_tags)
        self.text = []
        self.heading = []
        self.in_h1 = False

    def handle_starttag(self, tag, attrs):
        if tag == 'main':
            self.in_main = True
        if not self.in_main:
            return
        if tag in self.ignored_tags:
            self.ignored += 1
        if self.ignored:
            return
        if tag in self.BLOCKS:
            self.text.append('\n')
        if tag == 'h1':
            self.in_h1 = True

    def handle_endtag(self, tag):
        if self.in_main and tag in self.ignored_tags:
            self.ignored -= 1
        elif self.in_main and not self.ignored and tag in self.BLOCKS:
            self.text.append('\n')
        if tag == 'h1':
            self.in_h1 = False
        if tag == 'main':
            self.in_main = False

    def handle_data(self, data):
        if self.in_main and not self.ignored:
            self.text.append(data)
            if self.in_h1:
                self.heading.append(data)

    def article_text(self):
        return '\n'.join(
            ' '.join(line.split())
            for line in ''.join(self.text).splitlines()
            if line.strip()
        )


# This host publishes its own article feed; the original music/video feed and
# existing entry identifiers remain intact in the verified snapshot.
feed = ET.Element('rss', {'version': '2.0'})
channel = ET.SubElement(feed, 'channel')
ET.SubElement(channel, 'title').text = 'StarNet가우리 · 곡 이야기와 한국어 음악 감상 안내'
ET.SubElement(channel, 'link').text = ORIGIN + '/listen/'
ET.SubElement(channel, 'description').text = '드라이브 음악, 퇴근길 위로 노래, 새 출발, K-pop과 한국어 힙합, AI 오리지널 음악의 감상 안내와 곡 이야기.'
ET.SubElement(channel, 'language').text = 'ko-kr'
article_files = sorted((DESTINATION / 'songs').glob('*/index.html'))
assert len(article_files) == 8
# Put listening notes in the article before generating the full-text feed.
listening_notes = {
    'what-remains': '이별 후 듣는 팝이 더 필요하다면 <a href="/drive/">밤에 듣는 드라이브 음악 세 곡</a>을 순서대로 들어보세요. WHAT REMAINS가 던진 질문을 THE LAST CONFESSION이 이어받아요.',
    'the-last-confession': '혼자 운전하는 밤, 미처 꺼내지 못한 말이 떠오른다면 <a href="/drive/">야간 드라이브 플레이리스트</a>의 두 번째 곡 THE LAST CONFESSION을 들어보세요. 마지막 곡은 한국어 힙합 <a href="/songs/no-need-to-prove/">증명은 끝났어</a>예요.',
    'no-need-to-prove': '퇴근길에도 오늘 들은 말이 자꾸 생각나나요? <a href="/listen/hard-day/">힘든 하루 끝에 듣는 위로 노래</a> 네 곡 중 마지막에 증명은 끝났어를 골랐어요. <a href="/drive/">밤 드라이브 선곡</a>에서는 WHAT REMAINS와 THE LAST CONFESSION에 이어 들어볼 수 있어요.',
    'still-here': 'Still Here를 듣고 조금 더 걷고 싶다면 <a href="/songs/born-to-feel/">Born to Feel</a>을 이어 들어보세요. 오늘을 어떻게 버텼는지에서 오늘 어떤 마음이었는지로 질문이 바뀌어요.',
    'just-watch': '리듬을 타며 자신감을 끌어올리고 싶은 날엔 JUST WATCH, 남의 시선에서 잠시 벗어나고 싶은 날엔 <a href="/songs/no-need-to-prove/">증명은 끝났어</a>. 같은 자신감을 K-pop 댄스와 한국어 힙합으로 다르게 풀었어요.',
}
note_routes = set()
for slug, note in listening_notes.items():
    route = '/songs/' + slug + '/'
    path = DESTINATION / route.lstrip('/') / 'index.html'
    html = path.read_text()
    marker = '<h2>이 노래와 함께 듣기 · Listening guides</h2>'
    assert html.count(marker) == 1, route
    path.write_text(html.replace(marker, marker + '<p>' + note + '</p>'))
    note_routes.add(ORIGIN + route)

for article in article_files:
    html = article.read_text()
    parser = MainText()
    parser.feed(html)
    body = parser.article_text()
    assert body and parser.heading, article
    canonical = re.findall(r'<link rel="canonical" href="([^"]+)"', html)
    assert len(canonical) == 1 and canonical[0].startswith(ORIGIN + '/songs/'), article
    item = ET.SubElement(channel, 'item')
    ET.SubElement(item, 'title').text = ' '.join(''.join(parser.heading).split())
    ET.SubElement(item, 'link').text = canonical[0]
    ET.SubElement(item, 'guid', {'isPermaLink': 'true'}).text = canonical[0]
    ET.SubElement(item, 'description').text = body

# Keep all eight story entries and their stable identifiers. Include the six
# existing Korean listening articles so both Korean crawlers can discover
# topic-led music pages through the already registered full-text feed.
listening_routes = [
    '/drive/', '/listen/hard-day/', '/listen/fresh-start/',
    '/listen/feel-good/', '/listen/emotional-kpop/',
    '/listen/ai-original-soundtracks/',
]
for route in listening_routes:
    article = DESTINATION / route.lstrip('/') / 'index.html'
    html = article.read_text()
    assert '<html lang="ko">' in html, route
    parser = MainText(ignored_tags=('script', 'style', 'nav', 'button'))
    parser.feed(html)
    body = parser.article_text()
    canonical = re.findall(r'<link rel="canonical" href="([^"]+)"', html)
    assert canonical == [ORIGIN + route] and parser.heading and len(body) > 300, route
    item = ET.SubElement(channel, 'item')
    ET.SubElement(item, 'title').text = ' '.join(''.join(parser.heading).split())
    ET.SubElement(item, 'link').text = canonical[0]
    ET.SubElement(item, 'guid', {'isPermaLink': 'true'}).text = canonical[0]
    ET.SubElement(item, 'description').text = body

feed_items = channel.findall('item')
assert len(feed_items) == 14
assert len({item.findtext('guid') for item in feed_items}) == 14

ET.indent(feed, space='  ')
naver_rss = DESTINATION / 'naver-rss.xml'
naver_rss.write_bytes(ET.tostring(feed, encoding='utf-8', xml_declaration=True) + b'\n')
assert naver_rss.stat().st_size < 10_000_000


def prepare_homepage(path):
    text = path.read_text()
    artist_count = 0

    def channel_markup(match):
        nonlocal artist_count
        data = json.loads(match.group(1))
        for node in data.get('@graph', [data]):
            if 'MusicGroup' in schema_types(node):
                artist_count += 1
                # MusicGroup is an Organization subtype. Keep the established
                # artist ID and properties, adding the explicit channel type.
                node['@type'] = list(dict.fromkeys(schema_types(node) + ['Organization']))
                assert node['url'] == ORIGIN + '/' and node['sameAs'], path
                node['sameAs'] = list(dict.fromkeys(node['sameAs'] + [NAVER_BLOG]))
        return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False) + '</script>'

    text = re.sub(r'<script type="application/ld\+json">(.*?)</script>',
                  channel_markup, text, flags=re.S)
    assert artist_count == 1, path
    if 'data-naver-rss' not in text:
        text = text.replace(
            '</head>',
            '<link data-naver-rss rel="alternate" type="application/rss+xml" '
            'title="StarNet가우리 곡 이야기" href="' + ORIGIN + '/naver-rss.xml">\n</head>',
            1,
        )
    verification_tag = (
        '<meta name="naver-site-verification" content="' + NAVER_VERIFICATION + '" />'
    )
    if verification_tag not in text:
        assert 'name="naver-site-verification"' not in text, path
        text = text.replace('</head>', verification_tag + '\n</head>', 1)
    assert text.split('</head>', 1)[0].count(verification_tag) == 1, path
    if 'data-official-blog' not in text:
        assert text.count('</footer>') == 1, path
        blog_label = (
            'Official Naver blog · Korean music notes and playlists'
            if path.relative_to(DESTINATION).as_posix().startswith('en/')
            else '공식 네이버 블로그 · 곡 이야기와 재생목록'
        )
        text = text.replace(
            '</footer>',
            '<p><a data-official-blog href="' + NAVER_BLOG + '">' + blog_label + '</a></p></footer>',
            1,
        )
    assert text.count('data-official-blog') == 1, path
    path.write_text(text)


for homepage in [DESTINATION / 'index.html', DESTINATION / 'en/index.html']:
    prepare_homepage(homepage)

localized_pages = add_localized_indexes(DESTINATION, ORIGIN)
localized_homepages = add_localized_homepages(DESTINATION, ORIGIN)
latin_guides = add_latin_guides(DESTINATION, ORIGIN)
apply_arabic_direction(DESTINATION)


def refine_search_presentation(destination):
    """Keep snippets descriptive and connect the visible songs to their artist."""
    descriptions = {
        'en': 'StarNet Gauri (StarNet가우리) official website. Discover original soul, pop, hip-hop and chanson, 4K music videos and emotional night-drive playlists.',
        'ko': 'StarNet가우리 공식 웹사이트. 소울, 팝, 힙합, 샹송을 아우르는 오리지널 음악과 4K 뮤직비디오, 감성 드라이브 플레이리스트를 만나보세요.',
    }
    intros = {
        'en': 'StarNet Gauri (StarNet가우리) official website. Discover original soul, pop, hip-hop and chanson, 4K music videos and <a href="/en/drive/">emotional night-drive playlists</a>. Find <a href="/en/listen/hard-day/">songs for a hard day</a> and <a href="/en/listen/feel-good/">feel-good K-pop</a>.',
        'ko': 'StarNet가우리(스타넷가우리 · StarNet Gauri)의 오리지널 소울, 팝, 힙합, 샹송과 4K 뮤직비디오, <a href="/drive/">감성 드라이브 플레이리스트</a>를 만나보세요. <a href="/listen/hard-day/">퇴근길 위로 노래</a>와 <a href="/listen/feel-good/">기분 전환 K-pop</a>도 함께 들어보세요.',
    }
    home_routes = {'/', '/ko/', '/hi/', '/id/', '/vi/', '/th/', '/ms/', '/es/', '/pt-br/', '/ar/'}
    recordings = {}
    for story in sorted((destination / 'songs').glob('*/index.html')):
        for raw in re.findall(r'<script type="application/ld\+json">(.*?)</script>', story.read_text(), re.S):
            schema = json.loads(raw)
            for node in schema.get('@graph', [schema]):
                if node.get('@type') == 'MusicRecording':
                    assert node['@id'] not in recordings, story
                    recordings[node['@id']] = node
    assert len(recordings) == 8
    recording_by_url = {node['url']: node for node in recordings.values()}
    updated = set()

    for page in sorted(destination.rglob('index.html')):
        route = '/' + page.relative_to(destination).as_posix().removesuffix('index.html')
        if route == '/en/':  # Keep the established English redirect alias.
            continue
        text = page.read_text()
        before = text
        language = re.search(r'<html lang="([^"]+)"', text).group(1)
        if route in home_routes:
            if language in descriptions:
                description = escape(descriptions[language], quote=True)
                for attribute in ['name="description"', 'property="og:description"', 'name="twitter:description"']:
                    text, count = re.subn(
                        r'(<meta ' + re.escape(attribute) + r' content=")[^"]*(")',
                        lambda match: match.group(1) + description + match.group(2), text,
                    )
                    assert count == 1, (route, attribute)
                text, count = re.subn(
                    r'(<p class="intro" data-search-intro="[^"]+">).*?(</p>)',
                    lambda match: match.group(1) + intros[language] + match.group(2), text, flags=re.S,
                )
                assert count == 1, route

            def connect_artist(match):
                schema = json.loads(match.group(1))
                nodes = schema.get('@graph', [schema])
                artists = [node for node in nodes if 'MusicGroup' in schema_types(node)]
                assert len(artists) == 1, route
                artist = artists[0]
                if '스타넷가우리' not in artist['alternateName']:
                    artist['alternateName'].append('스타넷가우리')
                assert all(node['byArtist']['@id'] == artist['@id'] for node in recordings.values()), route
                # Reuse the canonical recording nodes already published on the
                # eight visible song-story pages; do not invent an album.
                present = {node.get('@id') for node in nodes}
                for identifier, recording in recordings.items():
                    if identifier not in present:
                        nodes.append(json.loads(json.dumps(recording)))
                artist['track'] = [{'@id': identifier} for identifier in recordings]
                for node in nodes:
                    if node.get('@type') == 'WebPage' and language in descriptions:
                        node['description'] = descriptions[language]
                    if node.get('@type') == 'ItemList':
                        for item in node.get('itemListElement', []):
                            if item.get('url') in recording_by_url:
                                item['item'] = {'@id': recording_by_url[item['url']]['@id']}
                return '<script type="application/ld+json">' + json.dumps(schema, ensure_ascii=False) + '</script>'

            text, count = re.subn(r'<script type="application/ld\+json">(.*?)</script>', connect_artist, text, flags=re.S)
            assert count == 1, route

        # Google supports data-nosnippet on div/span/section, not on nav or
        # button. Inner wrappers preserve the existing elements and selectors.
        text = re.sub(
            r'(<nav\b[^>]*>)(.*?)(</nav>)',
            lambda match: match.group(1) + '<div data-nosnippet data-snippet-navigation style="display:contents">' + match.group(2) + '</div>' + match.group(3),
            text, flags=re.S,
        )
        text = re.sub(
            r'(<button\b[^>]*>)(.*?)(</button>)',
            lambda match: match.group(1) + '<span data-nosnippet data-snippet-control>' + match.group(2) + '</span>' + match.group(3),
            text, flags=re.S,
        )
        text = re.sub(
            r'(<p\b[^>]*\bdata-home-language-coverage[^>]*>.*?</p>)',
            lambda match: '<div data-nosnippet data-snippet-coverage style="display:contents">' + match.group(1) + '</div>',
            text, flags=re.S,
        )
        if text != before:
            page.write_text(text)
            updated.add(ORIGIN + route)

    # Keep guide previews and direct listening links aligned across locales.
    guides = {
        '/drive/': ('밤 드라이브 음악 추천 | 집에 가는 길에 듣는 3곡 · StarNet가우리',
            '차를 세우고도 한 곡 더 듣고 싶은 밤. StarNet가우리의 WHAT REMAINS와 THE LAST CONFESSION을 거쳐 한국어 힙합 증명은 끝났어까지 이어 들어보세요.'),
        '/en/drive/': ('Night Drive Playlist | 3 Songs for the Long Way Home – StarNet Gauri',
            'Taking the long way home? Play WHAT REMAINS, THE LAST CONFESSION and No Need To Prove by StarNet Gauri, a night drive mix of pop, soul and Korean hip-hop.'),
        '/es/drive/': ('Música para manejar de noche | 3 canciones de StarNet Gauri',
            '¿Una vuelta más antes de llegar a casa? Escucha WHAT REMAINS, THE LAST CONFESSION y No Need To Prove de StarNet Gauri, del soul al hip-hop coreano.'),
        '/pt-br/drive/': ('Playlist para dirigir à noite | 3 músicas de StarNet Gauri',
            'Mais uma volta antes de chegar em casa? Ouça WHAT REMAINS, THE LAST CONFESSION e No Need To Prove de StarNet Gauri, do soul ao hip-hop coreano.'),
        '/listen/emotional-kpop/': ('감성 힙합부터 신나는 K-pop까지 | 기분 전환 노래 2곡 · StarNet가우리',
            '남의 시선이 신경 쓰이는 날엔 StarNet가우리의 한국어 힙합 증명은 끝났어를, 몸을 움직이고 싶을 땐 K-pop 댄스곡 JUST WATCH를 들어보세요.'),
        '/en/listen/emotional-kpop/': ('Emotional K-pop & Korean Hip-Hop | 2 Songs by StarNet Gauri',
            'Need a quiet reset or a dance break? Try No Need To Prove for reflective Korean hip-hop or JUST WATCH for a burst of K-pop energy from StarNet Gauri.'),
        '/es/listen/emotional-kpop/': ('K-pop para bailar e hip-hop coreano | StarNet Gauri',
            '¿Necesitas un respiro o quieres bailar? Escucha el hip-hop coreano de No Need To Prove o el ritmo K-pop de JUST WATCH, dos canciones de StarNet Gauri.'),
        '/pt-br/listen/emotional-kpop/': ('K-pop para dançar e hip-hop coreano | StarNet Gauri',
            'Quer respirar fundo ou dançar? Ouça o hip-hop coreano de No Need To Prove ou sinta a energia do K-pop em JUST WATCH, duas músicas de StarNet Gauri.'),
    }
    songs = {'WHAT REMAINS': 'syP9ubX0uI4', 'THE LAST CONFESSION': 'dg9y0VNYVaM',
             'No Need To Prove': 'm8q9w9liMfg', '증명은 끝났어': 'm8q9w9liMfg', 'JUST WATCH': '7HHBTNx-eQA'}
    for route, (title, summary) in guides.items():
        page = destination / route.strip('/') / 'index.html'
        text = page.read_text()
        for pattern, value in [(r'<title>(.*?)</title>', title), (r'<meta name="description" content="([^"]+)"', summary)]:
            old = re.search(pattern, text).group(1)
            text = text.replace(old, escape(value)).replace(json.dumps(unescape(old), ensure_ascii=False), json.dumps(value, ensure_ascii=False))
        intro = escape(summary)
        for name, video in songs.items():
            if name in intro:
                url = 'https://www.youtube.com/watch?v=' + video
                assert f'href="{url}"' in text
                intro = intro.replace(name, f'<a href="{url}" target="_blank" rel="noopener" style="color:inherit;text-decoration:underline">{name}</a>')
        text, count = re.subn(r'(<p class="intro" data-search-intro="[^"]*">).*?(</p>)',
                              lambda m: m[1] + intro + m[2], text, flags=re.S)
        assert count == 1
        page.write_text(text)
        updated.add(ORIGIN + route)
    sitemap = ET.parse(destination / 'sitemap.xml')
    namespace = '{http://www.sitemaps.org/schemas/sitemap/0.9}'
    for entry in sitemap.getroot():
        location = entry.findtext(namespace + 'loc')
        if location in updated or location in note_routes:
            lastmod = entry.find(namespace + 'lastmod')
            if lastmod is None:
                lastmod = ET.SubElement(entry, namespace + 'lastmod')
            lastmod.text = '2026-12-20' if urlsplit(location).path in guides or location in note_routes or location == ORIGIN + '/ko/' else '2026-12-05'
    sitemap.write(destination / 'sitemap.xml', encoding='utf-8', xml_declaration=True)


refine_search_presentation(DESTINATION)


def apply_channel_symbol(destination):
    """Use the official YouTube avatar for site branding and browser icons."""
    avatar = '/assets/identity/artist-avatar.jpg'
    icon_links = (
        '<link rel="icon" type="image/x-icon" sizes="16x16 32x32 48x48" href="/favicon.ico">'
        '<link rel="icon" type="image/png" sizes="96x96" href="/favicon.png">'
        '<link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">'
    )
    brand_style = (
        '<style data-channel-symbol>'
        'header .brand{display:inline-flex;align-items:center;gap:12px;line-height:1.2;text-decoration:none}'
        'header .brand-symbol{display:block;width:48px;height:48px;flex:0 0 48px;object-fit:cover;border-radius:50%}'
        'header .brand-wordmark{display:block}'
        '</style>'
    )

    def artist_logo(match):
        schema = json.loads(match.group(1))
        for node in schema.get('@graph', [schema]):
            if 'MusicGroup' in schema_types(node):
                node['logo'] = {
                    '@type': 'ImageObject',
                    'url': ORIGIN + avatar,
                    'contentUrl': ORIGIN + avatar,
                    'width': 900,
                    'height': 900,
                    'caption': 'StarNet가우리 · StarNet Gauri',
                }
        return '<script type="application/ld+json">' + json.dumps(schema, ensure_ascii=False) + '</script>'

    for page in sorted(destination.rglob('*.html')):
        text = page.read_text()
        if '</head>' not in text:  # Leave crawler ownership files intact.
            continue
        text = re.sub(
            r'<link\b(?=[^>]*\brel="(?:icon|shortcut icon|apple-touch-icon)")[^>]*>',
            '', text,
        )
        text = text.replace('</head>', icon_links + brand_style + '</head>', 1)
        # The media kit uses the same home link without a brand class.
        text = text.replace('<header><a href="/">', '<header><a class="brand" href="/">', 1)
        text = re.sub(
            r'(<a\b[^>]*\bclass="brand"[^>]*>)(.*?)(</a>)',
            lambda match: (
                match.group(1) + '<img class="brand-symbol" src="' + avatar + '" '
                'width="48" height="48" alt="" decoding="async">'
                '<span class="brand-wordmark">' + match.group(2) + '</span>' + match.group(3)
            ),
            text, flags=re.S,
        )
        text = re.sub(r'<script type="application/ld\+json">(.*?)</script>', artist_logo, text, flags=re.S)
        page.write_text(text)


def publish_chanson(destination):
    """Add only the owner-confirmed public full video, with localized watch pages."""
    title = "Chanson de l’ancien palais"
    video_id = 'hyNI1BYcfac'
    watch = 'https://www.youtube.com/watch?v=' + video_id
    embed = 'https://www.youtube.com/embed/' + video_id
    thumbnail = 'https://i.ytimg.com/vi/' + video_id + '/hqdefault.jpg'
    published = '2026-12-22'
    # YouTube channel Atom feed, video hyNI1BYcfac, verified 2026-12-25.
    # Keep the calendar date for site metadata; use the exact UTC publication instant for video metadata.
    video_published_at = '2026-12-21T21:13:34+00:00'
    artist_id = json.loads((destination/'artist.json').read_text())['id']
    lang_data = {
        'fr': ('/fr/songs/chanson-de-l-ancien-palais/',
               "Chanson de l’ancien palais – chanson française nostalgique | StarNet Gauri",
               "Une chanson française originale de StarNet Gauri, pour une promenade imaginaire dans les rues de Paris, entre cafés tranquilles et lumière dorée.",
               "Une parenthèse parisienne", "La lumière d'un après-midi, les pierres anciennes et le calme d'un café : cette chanson réunit ces images dans un moment de nostalgie. Les reflets champagne et les mouvements discrets du visualiseur suivent la musique. Installez-vous, laissez passer le temps et écoutez la chanson dans son intégralité.",
               "Écouter sur YouTube", "À découvrir ensuite", "Site officiel", "Chanson française originale · 3 min 59"),
        'en': ('/en/songs/chanson-de-l-ancien-palais/',
               "Chanson de l’ancien palais – Nostalgic French Chanson | StarNet Gauri",
               "Discover an original French chanson by StarNet Gauri, inspired by quiet Parisian cafés, old streets and golden afternoon light. Watch the full 3:59 visualizer.",
               "A quiet afternoon in Paris", "Imagine a walk along an old Parisian street, ending at a café as the afternoon light turns golden. This French-language original creates a gentle, nostalgic moment, echoed by a champagne-gold visualizer. Listen when you want to slow down, read or simply enjoy a quiet moment.",
               "Listen on YouTube", "Keep listening", "Official website", "Original French chanson · 3:59"),
        'ko': ('/songs/chanson-de-l-ancien-palais/',
               "Chanson de l’ancien palais | 파리 감성 프랑스 샹송 · StarNet가우리",
               "StarNet가우리의 오리지널 프랑스어 샹송. 파리의 오래된 거리와 카페, 샴페인 골드 빛의 여운을 담은 3분 59초 풀영상.",
               "파리의 느린 오후", "고풍스러운 파리의 거리와 조용한 카페, 오후의 황금빛을 떠올리며 듣는 샹송입니다. 샴페인 골드 컬러의 비주얼라이저가 음악의 흐름에 맞춰 움직입니다. 책을 읽거나 혼자 커피를 마시며 잠시 여유를 찾고 싶을 때 한 곡을 온전히 감상해 보세요.",
               "유튜브에서 전체곡 듣기", "이어서 음악 듣기", "공식 홈페이지", "오리지널 프랑스 샹송 · 3분 59초"),
        'ja': ('/ja/songs/chanson-de-l-ancien-palais/',
               "Chanson de l’ancien palais｜パリのカフェで聴きたいフレンチシャンソン｜StarNet Gauri",
               "パリのカフェで過ごす午後を思わせる、StarNet Gauriのオリジナル・フレンチシャンソン。シャンパンゴールドの映像とともに3分59秒の全編を楽しめます。",
               "パリのカフェで、ひと息", "古い街並みを歩き、夕暮れの光の中でコーヒーを飲む。そんな時間を思わせるフランス語の一曲です。シャンパンゴールドのビジュアライザーが音楽にそっと寄り添います。読書や静かな午後のおともに、最後までゆっくり聴いてみてください。",
               "YouTubeで全曲を聴く", "次の一曲", "公式サイト（英語）", "オリジナル・フレンチシャンソン · 3分59秒"),
        'es': ('/es/songs/chanson-de-l-ancien-palais/',
               "Chanson de l’ancien palais | Chanson francesa para una tarde en París | StarNet Gauri",
               "Una chanson francesa original de StarNet Gauri para disfrutar una tarde tranquila, con el ambiente de un café parisino y un visualizador en tonos champán de 3:59.",
               "Una pausa en un café de París", "Imagina un paseo por las calles antiguas y una mesa junto a la ventana, mientras la luz de la tarde se vuelve dorada. Esta chanson en francés invita a bajar el ritmo. Escucha la versión completa y deja que el visualizador en tonos champán acompañe tu lectura o un momento de calma.",
               "Escuchar completa en YouTube", "Sigue escuchando", "Sitio oficial", "Chanson francesa original · 3:59"),
        'pt-br': ('/pt-br/songs/chanson-de-l-ancien-palais/',
               "Chanson de l’ancien palais | Chanson francesa para um café em Paris | StarNet Gauri",
               "Uma chanson francesa original de StarNet Gauri para ouvir com calma, ler ou apreciar um café, com o visualizador em tons de champanhe de 3:59.",
               "Um fim de tarde em Paris", "Imagine as ruas antigas de Paris, uma mesa de café e o último brilho dourado do dia. Esta chanson em francês convida você a desacelerar. Acompanhe a faixa completa com o visualizador em tons de champanhe: um momento para ler, tomar um café ou simplesmente respirar.",
               "Ouça a música completa no YouTube", "Continue ouvindo", "Site oficial", "Chanson francesa original · 3:59"),
    }
    alternates = ''.join(f'<link rel="alternate" hreflang="{lang}" href="{ORIGIN+v[0]}"/>' for lang,v in lang_data.items()) + f'<link rel="alternate" hreflang="x-default" href="{ORIGIN+lang_data["en"][0]}"/>'
    nav = ' · '.join(f'<a href="{v[0]}" lang="{lang}" hreflang="{lang}">{label}</a>' for lang,label in [('fr','Français'),('en','English'),('ko','한국어'),('ja','日本語'),('es','Español'),('pt-br','Português (Brasil)')] for v in [lang_data[lang]])
    # Match each translated landing page to the nearest verified editorial guide.
    # Japanese and French home/guide hubs do not exist yet: label English fallback.
    listening_routes = {
        'fr': ('/', '/en/drive/', "Écouter d’autres titres (guide en anglais)", "Site officiel (anglais)"),
        'en': ('/', '/en/drive/', "Night-drive listening guide", "Official website"),
        'ko': ('/ko/', '/drive/', "감성 드라이브 음악 가이드", "공식 홈페이지"),
        'ja': ('/', '/en/drive/', "夜のドライブ音楽（英語ガイド）", "公式サイト（英語）"),
        'es': ('/es/', '/es/drive/', "Música para conducir de noche", "Sitio oficial"),
        'pt-br': ('/pt-br/', '/pt-br/drive/', "Música para dirigir à noite", "Site oficial"),
    }
    ns = 'http://www.sitemaps.org/schemas/sitemap/0.9'
    vn = 'http://www.google.com/schemas/sitemap-video/1.1'
    ET.register_namespace('', ns)
    ET.register_namespace('video', vn)
    sitemap = ET.parse(destination/'sitemap.xml')
    for lang,(route,page_title,description,heading,paragraph,cta,next_label,home_label,kicker) in lang_data.items():
        canonical = ORIGIN + route
        schema = {'@context':'https://schema.org','@graph':[
            {'@type':'VideoObject','@id':canonical+'#video','name':title,'description':description,
             'thumbnailUrl':thumbnail,'uploadDate':video_published_at,'duration':'PT3M59S','embedUrl':embed,
             'url':watch,'inLanguage':'fr','publisher':{'@id':artist_id}},
            {'@type':'MusicRecording','@id':ORIGIN+lang_data['fr'][0]+'#recording','name':title,
             'byArtist':{'@id':artist_id},'inLanguage':'fr','duration':'PT3M59S','genre':'Chanson','url':watch,
             'video':{'@id':canonical+'#video'}},
            {'@type':'WebPage','@id':canonical,'url':canonical,'name':page_title,'description':description,
             'inLanguage':lang,'mainEntity':{'@id':canonical+'#video'}},
        ]}
        e=escape
        home_route,guide_route,guide_label,home_label = listening_routes[lang]
        page=f'''<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(page_title)}</title><meta name="description" content="{e(description,quote=True)}"><meta name="robots" content="index,follow,max-image-preview:large,max-video-preview:-1"><link rel="canonical" href="{canonical}">{alternates}<meta property="og:type" content="website"><meta property="og:title" content="{e(page_title,quote=True)}"><meta property="og:description" content="{e(description,quote=True)}"><meta property="og:url" content="{canonical}"><meta property="og:image" content="{thumbnail}"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{e(page_title,quote=True)}"><meta name="twitter:description" content="{e(description,quote=True)}"><meta name="twitter:image" content="{thumbnail}"><link rel="alternate" type="application/rss+xml" title="StarNet Gauri" href="{ORIGIN}/api/v1/feed.xml"><script type="application/ld+json">{json.dumps(schema,ensure_ascii=False)}</script><style>
        :root{{color-scheme:dark;background:#11151d;color:#f5eee1;font-family:system-ui,sans-serif;line-height:1.7}}body{{margin:0}}header,main,footer{{max-width:900px;margin:auto;padding:20px 24px}}header{{display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap;border-bottom:1px solid #534b42}}a{{color:#f3cc9a}}.brand{{font-size:1.1rem;font-weight:700}}.kicker{{color:#e1b680;font-size:.85rem;letter-spacing:.06em;text-transform:uppercase}}h1{{font-size:clamp(2.2rem,7vw,4.5rem);line-height:1.08;margin:10px 0 20px;letter-spacing:-.04em}}iframe{{display:block;width:100%;aspect-ratio:16/9;border:0;border-radius:12px;background:#222}}.cta{{display:inline-block;background:#f2cf9a;color:#21190e;font-weight:750;text-decoration:none;padding:12px 19px;border-radius:6px;margin:12px 0 8px}}article{{max-width:715px}}h2{{line-height:1.3;margin-top:30px}}footer{{color:#cbbfac;border-top:1px solid #534b42;font-size:.85rem}}nav a{{white-space:nowrap}}</style></head><body><header><a class="brand" href="{home_route}">StarNet Gauri · StarNet가우리</a><nav aria-label="Language">{nav}</nav></header><main><p class="kicker">{e(kicker)}</p><h1>{e(title)}</h1><iframe src="{embed}" title="{e(title,quote=True)}" allow="accelerometer; encrypted-media; gyroscope; picture-in-picture; web-share" allowfullscreen referrerpolicy="strict-origin-when-cross-origin"></iframe><a class="cta" href="{watch}">{e(cta)}</a><article><h2>{e(heading)}</h2><p>{e(paragraph)}</p><p>{e(description)}</p><h2>{e(next_label)}</h2><p><a href="https://www.youtube.com/watch?v=OU0z_ycRUME">La chanson sur le vent</a> · <a href="{guide_route}">{e(guide_label)}</a> · <a href="{home_route}">{e(home_label)}</a> · <a href="https://www.youtube.com/channel/UCDhAVti_Z11BN7d4jR64iUA">StarNet Gauri YouTube</a></p></article></main><footer>🎧 Original Soundtrack by StarNet가우리™ (StarNet Gauri) · Designed by GAURI STUDIO · © 2026 StarNet가우리. All Rights Reserved.</footer></body></html>'''
        f=destination/route.strip('/')/'index.html'; assert not f.exists()
        f.parent.mkdir(parents=True,exist_ok=True); f.write_text(page,encoding='utf-8')
        entry=ET.SubElement(sitemap.getroot(),'{'+ns+'}url')
        ET.SubElement(entry,'{'+ns+'}loc').text=canonical
        ET.SubElement(entry,'{'+ns+'}lastmod').text=published
        v=ET.SubElement(entry,'{'+vn+'}video')
        for k,value in [('thumbnail_loc',thumbnail),('title',title),('description',description),('player_loc',embed),('duration','239'),('publication_date',video_published_at)]:
            ET.SubElement(v,'{'+vn+'}'+k).text=value
    for path,lang,label in [('index.html','en','New French chanson'),('ko/index.html','ko','새 프랑스어 샹송'),('press/index.html','en','New French chanson · press listening reference'),('catalog/index.html','ko','오리지널 프랑스어 샹송'),('es/index.html','es','Nueva chanson francesa'),('pt-br/index.html','pt-br','Nova chanson francesa')]:
        file=destination/path; page=file.read_text()
        route=lang_data[lang][0]
        snippet=f'<section data-chanson-spotlight><h2>{escape(label)}</h2><p><a href="{route}">{escape(title)}</a> · <a href="{watch}">YouTube · 3:59</a></p><p>{nav}</p></section>'
        assert page.count('</main>')==1 and 'data-chanson-spotlight' not in page
        file.write_text(page.replace('</main>',snippet+'</main>',1))
        loc=ORIGIN+'/'+path.removesuffix('index.html')
        for entry in sitemap.getroot():
            if entry.findtext('{'+ns+'}loc')==loc:
                last=entry.find('{'+ns+'}lastmod')
                if last is None: last=ET.SubElement(entry,'{'+ns+'}lastmod')
                last.text=published
    sitemap.write(destination/'sitemap.xml',encoding='utf-8',xml_declaration=True)
    # Keep the original release count and schema; this is a verified public video, not a claimed DSP release.
    for path in ['catalog.json','api/v1/catalog.json']:
        f=destination/path; d=json.loads(f.read_text())
        assert len(d['featuredVideos'])==8
        d['metadataUpdatedOn']=published
        d['featuredVideos'].insert(0,{'id':'chanson-de-l-ancien-palais','title':title,
            'publicTitle':title+' | French Chanson · Paris Golden Hour | StarNet가우리',
            'listenUrl':watch,'language':'fr','durationSeconds':239,'genres':['Chanson'],
            'story':{'en':lang_data['en'][2],'ko':lang_data['ko'][2]},
            'listeningSuggestion':{'en':'For a quiet afternoon or a Parisian café mood.','ko':'카페에서 커피를 마시며 조용히 듣기 좋은 곡.'},
            'storyUrl':ORIGIN+lang_data['ko'][0]})
        f.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
    for path in ['index.json','api/v1/index.json']:
        f=destination/path;d=json.loads(f.read_text());d['metadataUpdatedOn']=published
        f.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
    for path in ['apis.json','.well-known/apis.json']:
        f=destination/path;d=json.loads(f.read_text());d['modified']=published
        d['apis'][0]['description']=d['apis'][0]['description'].replace('eight featured video','nine featured video')
        f.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
    for path in ['feed.json','api/v1/feed.json']:
        f=destination/path;d=json.loads(f.read_text())
        d['items'].insert(0,{'id':watch,'url':watch,'external_url':ORIGIN+lang_data['fr'][0],
            'title':title,'content_text':lang_data['fr'][2]+'\n\n'+lang_data['en'][2]+'\n\n'+lang_data['ko'][2],
            'authors':[{'name':'StarNet가우리','url':ORIGIN+'/'}]})
        f.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
    for path in ['feed.xml','api/v1/feed.xml','naver-rss.xml']:
        f=destination/path;t=ET.parse(f);chan=t.getroot().find('channel');assert chan is not None
        item=ET.Element('item'); link=ORIGIN+lang_data['ko'][0] if path=='naver-rss.xml' else watch
        for k,val in [('title',title),('link',link),('guid',link),('description',lang_data['ko'][2]+'\n'+lang_data['ko'][4] if path=='naver-rss.xml' else lang_data['fr'][2]+'\n'+lang_data['en'][2]+'\n'+lang_data['ko'][2])]:
            ET.SubElement(item,k,{'isPermaLink':'true'} if k=='guid' else {}).text=val
        chan.insert(next((i for i,child in enumerate(chan) if child.tag=='item'),len(chan)),item)
        if path!='naver-rss.xml':
            # Build date is the publication date, not an invented track creation timestamp.
            old=chan.find('lastBuildDate')
            if old is not None: old.text='Mon, 21 Dec 2026 21:33:39 +0000'
        ET.register_namespace('atom','http://www.w3.org/2005/Atom')
        t.write(f,encoding='utf-8',xml_declaration=True)
    assert len(ET.parse(destination/'naver-rss.xml').findall('./channel/item'))==15
    assert len(lang_data) == 6
    for locale,(route,*_) in lang_data.items():
        text=(destination/route.strip('/')/'index.html').read_text()
        assert f'<html lang="{locale}">' in text
        assert f'<link rel="canonical" href="{ORIGIN+route}">' in text
        assert all(f'hreflang="{lang}" href="{ORIGIN+info[0]}"' in text for lang,info in lang_data.items())
        assert text.count('src="'+embed+'"') == 1 and 'autoplay=' not in text
        assert listening_routes[locale][1] in text
    return len(lang_data)

chanson_pages = publish_chanson(DESTINATION)
apply_channel_symbol(DESTINATION)


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.canonical = []
        self.description = []
        self.h1 = 0
        self.links = []
        self.ids = []
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'h1': self.h1 += 1
        if 'id' in attrs: self.ids.append(attrs['id'])
        if tag == 'link' and attrs.get('rel') == 'canonical': self.canonical.append(attrs['href'])
        if tag == 'meta' and attrs.get('name') == 'description': self.description.append(attrs.get('content', ''))
        if tag == 'meta' and attrs.get('name') == 'robots': assert 'noindex' not in attrs.get('content', '')
        for key in ['href', 'src']:
            if attrs.get(key): self.links.append(attrs[key])

pages = sorted(path for path in DESTINATION.rglob('index.html') if path != DESTINATION / 'en/index.html')
assert manifest['pageCount'] == 36
assert len(pages) == manifest['pageCount'] - 1 + len(localized_pages) + len(localized_homepages) - 1 + len(latin_guides) + chanson_pages == 76
titles = set()
links = 0
for file in pages:
    route = '/'+file.relative_to(DESTINATION).as_posix().removesuffix('index.html')
    text = file.read_text()
    page = Page()
    page.feed(text)
    assert page.canonical == [ORIGIN+route], route
    assert len(page.description) == 1 and page.description[0], route
    assert page.h1 == 1 and len(page.ids) == len(set(page.ids)), route
    title = re.search(r'<title>(.*?)</title>', text).group(1)
    assert title not in titles, title
    titles.add(title)
    for schema in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S):
        data = json.loads(schema)
        for node in data.get('@graph', [data]):
            if 'MusicGroup' in schema_types(node):
                assert 'https://github.com/StarNetGAURI-Ai' in node['sameAs'], route
    for link in page.links:
        parsed = urlsplit(urljoin(ORIGIN+route, link))
        if parsed.netloc != 'starnetgauri-ai.github.io': continue
        path = unquote(parsed.path).lstrip('/')
        target = DESTINATION/(path or 'index.html')
        if target.is_dir(): target = target/'index.html'
        assert target.is_file(), (route, link)
        links += 1

sitemap = ET.parse(DESTINATION/'sitemap.xml')
locations = sitemap.findall('.//{http://www.sitemaps.org/schemas/sitemap/0.9}loc')
assert len(locations) == len(pages) == 76 and all(x.text.startswith(ORIGIN+'/') for x in locations)
canonical_urls = {ORIGIN + '/' + p.relative_to(DESTINATION).as_posix().removesuffix('index.html') for p in pages}
assert {loc.text for loc in locations} == canonical_urls
(DESTINATION / 'sitemap.txt').write_text(''.join(url + '\n' for url in sorted(canonical_urls)), encoding='utf-8')
assert len(json.loads((DESTINATION/'catalog.json').read_text())['featuredVideos']) == 9
assert len(json.loads((DESTINATION/'playlists.json').read_text())['playlists']) == 6
assert ORIGIN+'/sitemap.xml' in (DESTINATION/'robots.txt').read_text()
assert 'noindex' in (DESTINATION/'404.html').read_text()
print(f'PASS: {len(pages)} canonical music pages, {links} internal links, nine featured videos, six playlists, structured data, sitemap and {len(ET.parse(DESTINATION / "naver-rss.xml").findall("./channel/item"))} full-text Korean RSS entries.')


# Optional public discovery guide for readers and machine-assisted search.
# Keep established artist IDs, API contracts, and crawler rules unchanged.
discovery_links = [
    ('Official music hub', '/'),
    ('Artist identity and official profiles', '/api/v1/artist.json'),
    ('Curated catalog and featured videos', '/api/v1/catalog.json'),
    ('Official playlists', '/api/v1/playlists.json'),
    ('Listening guide metadata', '/api/v1/guides.json'),
    ('Public media information', '/api/v1/media.json'),
    ('API endpoint directory', '/api/v1/index.json'),
    ('Night drive music | 야간 드라이브 음악', '/drive/'),
    ('Songs for a hard day | 위로 음악', '/listen/hard-day/'),
    ('Songs for a fresh start | 새 출발 음악', '/listen/fresh-start/'),
    ('Feel-good K-pop | 기분 전환 음악', '/listen/feel-good/'),
    ('Emotional K-pop and Korean hip-hop | 감성 음악', '/listen/emotional-kpop/'),
    ('Sitemap', '/sitemap.xml'),
]
for label, route in discovery_links:
    target = DESTINATION / route.lstrip('/')
    if target.is_dir():
        target = target / 'index.html'
    assert target.is_file(), (label, route)
discovery = [
    '# StarNet가우리™ (StarNet Gauri)',
    '',
    '> Independent original music project from South Korea, spanning pop, soul, hip-hop, K-pop and chanson.',
    '',
    'StarNet가우리 and StarNet Gauri refer to the same artist project. The official hub and public API provide curated metadata, song stories and listening links; the catalog is not a complete discography.',
    '',
    'Official YouTube channel: https://www.youtube.com/channel/UCDhAVti_Z11BN7d4jR64iUA',
    '',
    '## Official sources and listening guides',
    '',
]
discovery.extend(f'- [{label}]({ORIGIN}{route})' for label, route in discovery_links)
discovery.extend(['', 'Listening suggestions are editorial. Public metadata does not grant audio redistribution rights.'])
(DESTINATION / 'llms.txt').write_text('\n'.join(discovery) + '\n', encoding='utf-8')
print('PASS: public discovery guide and linked local targets')


# Public third-party coverage: dated observations, not endorsements or listener counts.
coverage = [
    {'type': 'editorialReview', 'publisher': 'RenderJury', 'author': 'Adrian Bennett',
     'title': 'WHAT REMAINS', 'publishedOn': '2026-12-04', 'score': 88, 'scoreMaximum': 100,
     'sourceUrl': 'https://renderjury.com/song-reviews/starnet-gauri-what-remains/',
     'officialUrl': ORIGIN + '/songs/what-remains/'},
    {'type': 'editorialReview', 'publisher': 'RenderJury', 'author': 'Adrian Bennett',
     'title': 'No Need To Prove (증명은 끝났어)', 'publishedOn': '2026-12-04', 'score': 86, 'scoreMaximum': 100,
     'sourceUrl': 'https://renderjury.com/song-reviews/starnet-gauri-no-need-to-prove/',
     'officialUrl': ORIGIN + '/songs/no-need-to-prove/'},
    {'type': 'artistDirectory', 'publisher': 'Lunar Boom Music', 'title': 'StarNet가우리 | StarNet Gauri',
     'sourceUrl': 'https://www.lunarboommusic.com/music/artists/starnet-starnet-gauri',
     'officialUrl': ORIGIN + '/'},
    {'type': 'artistInterview', 'publisher': 'FMV FIT Radio',
     'title': 'StarNet Gauri — Chanson de l’ancien palais | Beyond the Sound',
     'publishedMonth': '2026-12', 'observedOn': '2026-12-25',
     'sourceUrl': 'https://fmvfitradio.webicdp.com/artist-starnet-gauri.html',
     'magazineUrl': 'https://fmvfitradio.webicdp.com/magazine/2026',
     'magazinePage': 78, 'officialUrl': ORIGIN + '/',
     'scope': 'Public artist interview and music introduction; no inferred audience size, radio play count or new rights grant.'},
]
coverage_path = '/api/v1/coverage.json'
for entry in coverage:
    assert entry['sourceUrl'].startswith('https://')
    assert (DESTINATION / urlsplit(entry['officialUrl']).path.lstrip('/') / 'index.html').is_file()
coverage_data = {'artist': {'name': 'StarNet가우리', 'alternateName': 'StarNet Gauri',
                            'officialUrl': ORIGIN + '/',
                            'artistMetadataUrl': ORIGIN + '/api/v1/artist.json'},
                 'observedOn': '2026-12-25', 'entries': coverage,
                 'note': 'Third-party editorial scores and directory listings are attributed to their publishers. No listener counts, rankings, endorsements or pending placements are inferred.'}
(DESTINATION / coverage_path.lstrip('/')).write_text(json.dumps(coverage_data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
with (DESTINATION / 'llms.txt').open('a', encoding='utf-8') as guide:
    guide.write('\n## Public third-party coverage (observed 2026-12-25)\n\n')
    for entry in coverage:
        label = entry['publisher'] + ' — ' + entry['title']
        if entry['type'] == 'editorialReview':
            label += ' (' + str(entry['score']) + '/100 editorial score; 2026-12-04)'
        guide.write(f"- [{label}]({entry['sourceUrl']})\n")
        if entry.get('magazineUrl'):
            guide.write(f"  - [Beyond the Sound 2026 — artist profile, p. {entry['magazinePage']}]({entry['magazineUrl']})\n")
    guide.write(f'\n[Public coverage data]({ORIGIN}{coverage_path})\n')

def add_public_coverage(route, entries, korean=False):
    path = DESTINATION / route.lstrip('/') / 'index.html'
    content = path.read_text(encoding='utf-8')
    assert content.count('</main>') == 1 and 'data-public-coverage' not in content, route
    title = '외부 음악 리뷰 및 아티스트 소개' if korean else 'Published music reviews and artist profiles'
    intro = '외부 매체의 공개 리뷰와 아티스트 소개입니다. 점수는 해당 매체의 평가입니다.' if korean else 'Public third-party sources; scores reflect the individual publisher’s assessment.'
    html = '<section data-public-coverage><h2>' + title + '</h2><p>' + intro + '</p><ul>'
    for entry in entries:
        label = entry['publisher'] + ' — ' + entry['title']
        if entry['type'] == 'editorialReview':
            label += f" · {entry['score']}/100 · {entry['publishedOn']}"
        html += '<li><a href="' + escape(entry['sourceUrl'], quote=True) + '">' + escape(label) + '</a>'
        if entry.get('magazineUrl'):
            html += ' · <a href="' + escape(entry['magazineUrl'], quote=True) + '">Beyond the Sound 2026 · p. ' + str(entry['magazinePage']) + '</a>'
        if entry['officialUrl'] != ORIGIN + route:
            html += ' · <a href="' + escape(entry['officialUrl'], quote=True) + '">' + ('공식 음악' if korean else 'Official music') + '</a>'
        html += '</li>'
    html += '</ul><p><a href="' + coverage_path + '">' + ('공개 근거 데이터' if korean else 'Public coverage data') + '</a></p></section>'
    content = content.replace('</main>', html + '</main>', 1)
    check = Page()
    check.feed(content)
    assert check.canonical == [ORIGIN + route] and check.h1 == 1 and coverage_path in check.links
    assert all(entry['sourceUrl'] in check.links for entry in entries)
    path.write_text(content, encoding='utf-8')
    for node in sitemap.getroot():
        if node.findtext('{http://www.sitemaps.org/schemas/sitemap/0.9}loc') == ORIGIN + route:
            last = node.find('{http://www.sitemaps.org/schemas/sitemap/0.9}lastmod')
            if last is None:
                last = ET.SubElement(node, '{http://www.sitemaps.org/schemas/sitemap/0.9}lastmod')
            last.text = '2026-12-24'

add_public_coverage('/', coverage)
add_public_coverage('/ko/', coverage, True)
add_public_coverage('/songs/what-remains/', coverage[:1], True)
add_public_coverage('/songs/no-need-to-prove/', coverage[1:2], True)
if (DESTINATION / 'press/index.html').is_file():
    add_public_coverage('/press/', coverage)
sitemap.write(DESTINATION / 'sitemap.xml', encoding='utf-8', xml_declaration=True)
assert len(sitemap.findall('.//{http://www.sitemaps.org/schemas/sitemap/0.9}loc')) == 76
assert len(json.loads((DESTINATION / coverage_path.lstrip('/')).read_text())['entries']) == 4
print('PASS: four public coverage entries, including the verified FMV FIT Radio interview, with discovery and visible links')


# Build GEO discovery from the deployed catalogue, preserving existing recording and artist IDs.
def public_json(name):
    return json.loads((DESTINATION / 'api/v1' / name).read_text(encoding='utf-8'))

def write_public_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

def page_schema(path):
    result = []
    for raw in re.findall(r'<script type="application/ld\+json">(.*?)</script>', path.read_text(encoding='utf-8'), re.S):
        data = json.loads(raw)
        result.extend(data.get('@graph', [data]))
    return result

artist_data = public_json('artist.json')
featured = {item['id']: item for item in public_json('catalog.json')['featuredVideos']}
playlist_data = {item['id']: item for item in public_json('playlists.json')['playlists']}
guide_data = {item['id']: item for item in public_json('guides.json')['guides']}
artist_node = next(node for node in page_schema(DESTINATION / 'index.html') if 'MusicGroup' in schema_types(node))
assert artist_node['@id'] == artist_data['id']
artist_id = artist_node['@id']
recording_refs = {}
recording_nodes = []
for slug, item in featured.items():
    story = DESTINATION / urlsplit(item['storyUrl']).path.lstrip('/') / 'index.html'
    matches = [node for node in page_schema(story) if 'MusicRecording' in schema_types(node)]
    assert len(matches) == 1, slug
    original = matches[0]
    assert original['byArtist']['@id'] == artist_id and original.get('@id'), slug
    recording_refs[slug] = original['@id']
    node = {key: original[key] for key in ('@id', '@type', 'name', 'alternateName', 'genre', 'duration', 'inLanguage', 'description', 'url') if key in original}
    node['byArtist'] = {'@id': artist_id}
    node['mainEntityOfPage'] = item['storyUrl']
    reviews = [entry['sourceUrl'] for entry in coverage if entry['type'] == 'editorialReview' and entry['officialUrl'] == item['storyUrl']]
    if reviews:
        node['subjectOf'] = [{'@type':'Review', 'url': url} for url in reviews]
    recording_nodes.append(node)
assert len(featured) == len(set(recording_refs.values())) == 9
artist_graph_node = {key: artist_node[key] for key in ('@id', '@type', 'name', 'alternateName', 'description', 'image', 'sameAs', 'url') if key in artist_node}
artist_graph_node['url'] = ORIGIN + '/'
artist_graph_node['track'] = [{'@id': ident} for ident in recording_refs.values()]
# Independent editorial coverage about the artist, not a new artist identity.
artist_graph_node['subjectOf'] = [{
    '@type': 'Article', 'headline': entry['title'], 'url': entry['sourceUrl'],
    'publisher': {'@type': 'Organization', 'name': entry['publisher']}
} for entry in coverage if entry['type'] == 'artistInterview']


# Each listening intent is an artist-curated suggestion, not measured popularity or a medical claim.
intent_specs = [
    ('comfort', '힘든 하루의 위로', 'Comfort after a hard day', ['still-here','born-to-feel','no-need-to-prove'], 'hard-day', 'comfort', '지친 하루 끝에 듣기 좋은 노래는?', 'What original songs can I listen to after a hard day?', '疲れた一日の終わりに聴きたい音楽は？'),
    ('night-drive', '감성 야간 드라이브', 'Reflective night drive', ['what-remains','the-last-confession','no-need-to-prove'], 'drive', 'drive', '혼자 밤에 운전할 때 듣기 좋은 음악은?', 'What reflective songs suit a quiet night drive?', '夜のドライブに合う音楽は？'),
    ('fresh-start', '다시 시작할 용기', 'Courage to start again', ['love-your-fate','still-here'], 'fresh-start', None, '다시 시작하고 싶을 때 듣는 노래는?', 'What songs are good for a fresh start?', '新しい一歩を踏み出すときに聴く曲は？'),
    ('mood-lift', '기분 전환과 춤', 'Dance and a change of mood', ['just-watch'], 'feel-good', 'kpop', '신나는 K-pop 댄스 음악 추천은?', 'What original K-pop dance music suits a mood change?', '気分転換に聴きたいK-popは？'),
    ('heartbreak', '이별 뒤 남은 마음', 'Reflection after a breakup', ['what-remains'], None, None, '이별 뒤 조용히 듣기 좋은 팝은?', 'What reflective pop song is about feelings after a breakup?', '別れの後に静かに聴きたい曲は？'),
    ('self-acceptance', '자기 인정과 감정의 진실함', 'Self-acceptance and emotional honesty', ['no-need-to-prove','born-to-feel','love-your-fate','the-last-confession'], None, None, '나를 있는 그대로 받아들이는 노래는?', 'What songs explore self-acceptance and being honest with yourself?', '自分をそのまま受け入れる歌は？'),
    ('korean-groove', '감성 한국어 힙합과 K-pop', 'Emotional Korean hip-hop and K-pop', ['no-need-to-prove','just-watch'], 'emotional-kpop', None, '감성 한국어 힙합과 K-pop 추천은?', 'What emotional Korean hip-hop and K-pop originals can I explore?', '感情豊かな韓国ヒップホップやK-popは？'),
    ('quiet-cafe', '조용한 카페와 프랑스 샹송', 'Quiet café and French chanson', ['chanson-de-l-ancien-palais'], None, None, '조용한 카페에서 듣기 좋은 프랑스 샹송은?', 'What French chanson fits a quiet café atmosphere?', '静かなカフェに合うフランスのシャンソンは？'),
    ('gratitude', '소방관과 헌신에 대한 감사', 'Gratitude for firefighters', ['fireborn'], None, None, '소방관에게 감사하는 헌정곡은?', 'What original song pays tribute to firefighters?', '消防士に感謝を伝える曲は？'),
]
recommendation_path = '/api/v1/recommendations.json'
graph_path = '/api/v1/graph.json'
recommendations = []
intent_nodes = []
for ident, ko, en, slugs, guide_id, playlist_id, qko, qen, qja in intent_specs:
    assert all(slug in featured for slug in slugs)
    tracks = []
    for slug in slugs:
        item = featured[slug]
        tracks.append({'catalogId': slug, 'recordingId': recording_refs[slug], 'title': item['title'],
                       'listenUrl': item['listenUrl'], 'storyUrl': item['storyUrl'],
                       'whyThisTrack': item['listeningSuggestion']})
    rec = {'id': ident, 'label': {'ko':ko, 'en':en}, 'sampleQuestions': {'ko':qko,'en':qen,'ja':qja}, 'tracks':tracks}
    if guide_id:
        rec['relatedGuide'] = guide_data[guide_id]['url']
    if playlist_id:
        item = playlist_data[playlist_id]
        rec['relatedPlaylist'] = {'id':playlist_id, 'title':item['title'], 'listenUrl':item['listenUrl'],
                                  'scope':'Related existing playlist, not an assertion of exact track membership.'}
    recommendations.append(rec)
    intent_nodes.append({'@type':'ItemList', '@id':ORIGIN + graph_path + '#intent-' + ident,
                         'name':en, 'alternateName':ko, 'numberOfItems':len(slugs),
                         'itemListElement':[{'@type':'ListItem', 'position':i+1, 'item':{'@id':recording_refs[slug]}} for i, slug in enumerate(slugs)]})
assert len({rec['id'] for rec in recommendations}) == len(recommendations) == 9
assert {track['catalogId'] for rec in recommendations for track in rec['tracks']} == set(featured)
write_public_json(DESTINATION / recommendation_path.lstrip('/'), {
    'apiVersion':'1.0', 'artistId':artist_id, 'artistName':artist_data['name'], 'artistUrl':ORIGIN+'/',
    'metadataUpdatedOn':'2026-12-24', 'scope':'Static, artist-curated listening suggestions based on the public featured catalogue. No personal profiling, ranking, treatment claim or recommendation guarantee.',
    'intents':recommendations})
playlist_nodes = [{'@type':'ItemList', '@id':item['listenUrl'], 'name':item['title']['en'],
                   'alternateName':item['title']['ko'], 'description':item['description']['en'],
                   'url':item['listenUrl']} for item in playlist_data.values()]
all_nodes = [artist_graph_node] + recording_nodes + playlist_nodes + intent_nodes
assert len({node['@id'] for node in all_nodes}) == len(all_nodes)
write_public_json(DESTINATION / graph_path.lstrip('/'), {'@context':'https://schema.org', '@graph':all_nodes})

# Discoverable, backward-compatible static endpoints; retain existing API paths.
new_endpoints = {'coverage':coverage_path, 'recommendations':recommendation_path, 'graph':graph_path}
for name in ('index.json','api/v1/index.json'):
    p = DESTINATION / name
    data = json.loads(p.read_text(encoding='utf-8'))
    for key, route in new_endpoints.items():
        assert (DESTINATION / route.lstrip('/')).is_file()
        data['endpoints'][key] = ORIGIN + route
    data['metadataUpdatedOn'] = '2026-12-24'
    write_public_json(p, data)
for name in ('openapi.json','api/v1/openapi.json'):
    p = DESTINATION / name
    if not p.is_file():
        continue
    data = json.loads(p.read_text(encoding='utf-8'))
    for key, route in new_endpoints.items():
        api_route = '/' + route.rsplit('/',1)[-1]
        data['paths'][api_route] = {'get':{'operationId':'getStarNet'+key.title(),
            'summary':{'coverage':'Attributed public third-party coverage','recommendations':'Static editorial music recommendations by listening intent','graph':'Artist and recording identity graph (JSON-LD)'}[key],
            'responses':{'200':{'description':'Public read-only metadata','content':{'application/json':{'schema':{'type':'object'}}}}}}}
    write_public_json(p, data)
with (DESTINATION / 'llms.txt').open('a', encoding='utf-8') as guide:
    guide.write(f'\n## Artist identity and editorial listening recommendations\n\n- [Artist knowledge graph (JSON-LD)]({ORIGIN}{graph_path})\n- [Listening intents and song recommendations (Korean, English, Japanese questions)]({ORIGIN}{recommendation_path})\n\n')
    guide.write('The recommendation data is artist-curated and static. Match the listener’s interests to existing songs; cite the official song story and listening link, not a claim of popularity or therapeutic benefit.\n')

# Visible links for readers, not hidden markup or new duplicate landing pages.
for route, korean in [('/',False),('/ko/',True),('/music-data/',False)]:
    p = DESTINATION / route.lstrip('/') / 'index.html'
    if not p.is_file():
        continue
    content = p.read_text(encoding='utf-8')
    assert content.count('</main>') == 1 and 'data-geo-discovery' not in content
    heading = '음악 탐색 데이터' if korean else 'Music discovery data'
    label1 = '아티스트 지식 그래프' if korean else 'Artist knowledge graph'
    label2 = '상황별 음악 추천' if korean else 'Listening recommendations'
    section = f'<section data-geo-discovery><h2>{heading}</h2><ul><li><a href="{graph_path}">{label1}</a></li><li><a href="{recommendation_path}">{label2}</a></li></ul></section>'
    content = content.replace('</main>', section+'</main>', 1)
    check = Page(); check.feed(content)
    assert check.canonical == [ORIGIN+route] and check.h1 == 1 and graph_path in check.links and recommendation_path in check.links
    p.write_text(content, encoding='utf-8')
    for entry in sitemap.getroot():
        if entry.findtext('{http://www.sitemaps.org/schemas/sitemap/0.9}loc') == ORIGIN+route:
            last = entry.find('{http://www.sitemaps.org/schemas/sitemap/0.9}lastmod')
            if last is None:
                last = ET.SubElement(entry, '{http://www.sitemaps.org/schemas/sitemap/0.9}lastmod')
            last.text = '2026-12-24'
sitemap.write(DESTINATION / 'sitemap.xml', encoding='utf-8', xml_declaration=True)
assert len(sitemap.findall('.//{http://www.sitemaps.org/schemas/sitemap/0.9}loc')) == 76
print(f'PASS: {len(all_nodes)} unique graph nodes; {len(recommendations)} listening intents; {len(recording_refs)} existing recordings; API directory and OpenAPI paths')


# Human-facing listening paths, drawn from the same validated GEO recommendations.
# No new landing pages, rankings, or changed recording identifiers.
listener_locales = {
    '/': ('en', 'Find music for your moment', 'Choose an original song for your mood.', 'Listen on YouTube', ['After a hard day', 'Night drive', 'A fresh start', 'Dance and lift your mood', 'After a breakup', 'Accept yourself', 'Korean pop and hip-hop', 'Quiet café', 'Gratitude']),
    '/ko/': ('ko', '지금 내 마음에 맞는 음악', '오늘의 기분과 상황에 맞는 오리지널 곡을 골라 들어보세요.', '유튜브에서 듣기', ['힘든 하루 끝', '야간 드라이브', '새로운 시작', '기분 전환', '이별 뒤', '나를 있는 그대로', '한국 감성 팝과 힙합', '조용한 카페', '고마운 마음']),
    '/es/': ('es', 'Música para cada momento', 'Elige una canción original según tu estado de ánimo.', 'Escuchar en YouTube', ['Después de un día difícil', 'Para conducir de noche', 'Un nuevo comienzo', 'Para bailar y animarte']),
    '/pt-br/': ('pt-br', 'Música para cada momento', 'Escolha uma música original para o seu momento.', 'Ouvir no YouTube', ['Depois de um dia difícil', 'Para dirigir à noite', 'Um novo começo', 'Para dançar e mudar o ânimo']),
    '/hi/': ('hi', 'हर पल के लिए संगीत', 'अपने मूड के अनुसार कोई मौलिक गीत चुनें।', 'YouTube पर सुनें', ['मुश्किल दिन के बाद', 'रात की ड्राइव', 'एक नई शुरुआत', 'नाचने और मन बदलने के लिए']),
    '/id/': ('id', 'Musik untuk setiap suasana', 'Pilih lagu orisinal sesuai suasana hati Anda.', 'Dengarkan di YouTube', ['Setelah hari yang berat', 'Perjalanan malam', 'Awal yang baru', 'Menari dan mengubah suasana hati']),
    '/vi/': ('vi', 'Âm nhạc cho từng khoảnh khắc', 'Chọn một ca khúc nguyên bản phù hợp với tâm trạng của bạn.', 'Nghe trên YouTube', ['Sau một ngày mệt mỏi', 'Lái xe ban đêm', 'Một khởi đầu mới', 'Nhảy và đổi tâm trạng']),
    '/th/': ('th', 'เพลงสำหรับทุกช่วงเวลา', 'เลือกฟังเพลงต้นฉบับที่เข้ากับอารมณ์ของคุณ', 'ฟังบน YouTube', ['หลังวันที่เหนื่อยล้า', 'ขับรถยามค่ำคืน', 'การเริ่มต้นใหม่', 'เต้นและเปลี่ยนอารมณ์']),
    '/ms/': ('ms', 'Muzik untuk setiap saat', 'Pilih lagu asli yang sesuai dengan suasana hati anda.', 'Dengar di YouTube', ['Selepas hari yang sukar', 'Memandu pada waktu malam', 'Permulaan baharu', 'Menari dan menceriakan hati']),
    '/ar/': ('ar', 'موسيقى لكل لحظة', 'اختر أغنية أصلية تناسب حالتك المزاجية.', 'استمع على يوتيوب', ['بعد يوم صعب', 'القيادة ليلاً', 'بداية جديدة', 'الرقص وتغيير المزاج']),
}
listener_count = 0
for route, (lang, heading, intro, listen_label, labels) in listener_locales.items():
    path = DESTINATION / route.lstrip('/') / 'index.html'
    content = path.read_text(encoding='utf-8')
    assert content.count('</main>') == 1 and 'data-listener-path' not in content, route
    section = f'<section data-listener-path lang="{lang}"><h2>{escape(heading)}</h2><p>{escape(intro)}</p><ul>'
    for index, label in enumerate(labels):
        rec = recommendations[index]
        track = rec['tracks'][0]
        assert urlsplit(track['listenUrl']).netloc in ('www.youtube.com','youtube.com','youtu.be')
        assert (DESTINATION / urlsplit(track['storyUrl']).path.lstrip('/') / 'index.html').is_file()
        section += '<li><strong>' + escape(label) + '</strong> — <a href="' + escape(track['listenUrl'], quote=True) + '" aria-label="' + escape(listen_label + ': ' + track['title'], quote=True) + '">' + escape(track['title']) + '</a>'
        if lang in ('en','ko'):
            reason = track['whyThisTrack'].get(lang)
            if reason:
                section += '<p>' + escape(reason) + '</p>'
        section += '</li>'
        listener_count += 1
    section += '</ul></section>'
    anchor = '<section data-geo-discovery>' if '<section data-geo-discovery>' in content else '</main>'
    content = content.replace(anchor, section + anchor, 1)
    check = Page(); check.feed(content)
    assert check.canonical == [ORIGIN + route] and check.h1 == 1 and len(check.ids) == len(set(check.ids))
    assert all(recommendations[index]['tracks'][0]['listenUrl'] in check.links for index in range(len(labels)))
    path.write_text(content, encoding='utf-8')
    for entry in sitemap.getroot():
        if entry.findtext('{http://www.sitemaps.org/schemas/sitemap/0.9}loc') == ORIGIN + route:
            last = entry.find('{http://www.sitemaps.org/schemas/sitemap/0.9}lastmod')
            if last is None:
                last = ET.SubElement(entry, '{http://www.sitemaps.org/schemas/sitemap/0.9}lastmod')
            last.text = '2026-12-24'
sitemap.write(DESTINATION / 'sitemap.xml', encoding='utf-8', xml_declaration=True)
assert len(sitemap.findall('.//{http://www.sitemaps.org/schemas/sitemap/0.9}loc')) == 76
assert len(listener_locales) == 10 and listener_count == 50
print(f'PASS: {listener_count} human-facing listening links on {len(listener_locales)} localized homepages; canonical URLs unchanged.')


# StarNet Music Discovery: progressive enhancement of existing listening hubs.
# Editorial choices, no profiling or external scripts. All songs remain accessible without JS.
discovery_extra = {
    'en': ([], 'Choose a listening mood', 'All moods', 'Song story'),
    'ko': ([], '지금의 마음을 선택해', '모든 감상 주제', '곡 이야기'),
    'es': (['Después de una ruptura','Aceptarte tal como eres','Pop y hip-hop coreanos','Un café tranquilo','Gratitud'], 'Elige tu estado de ánimo', 'Todas las opciones', 'Historia de la canción'),
    'pt-br': (['Depois de um término','Aceitar quem você é','Pop e hip-hop coreanos','Um café tranquilo','Gratidão'], 'Escolha seu momento', 'Todas as opções', 'História da música'),
    'hi': (['ब्रेकअप के बाद','खुद को अपनाना','कोरियाई पॉप और हिप-हॉप','शांत कैफ़े','आभार'], 'अपना मूड चुनें', 'सभी विकल्प', 'गीत की कहानी'),
    'id': (['Setelah putus cinta','Menerima diri sendiri','Pop dan hip-hop Korea','Kafe yang tenang','Rasa syukur'], 'Pilih suasana hati', 'Semua pilihan', 'Kisah lagu'),
    'vi': (['Sau khi chia tay','Chấp nhận bản thân','Pop và hip-hop Hàn Quốc','Quán cà phê yên tĩnh','Lòng biết ơn'], 'Chọn tâm trạng', 'Tất cả lựa chọn', 'Câu chuyện bài hát'),
    'th': (['หลังความรักจบลง','ยอมรับตัวเอง','ป๊อปและฮิปฮอปเกาหลี','คาเฟ่เงียบสงบ','ความขอบคุณ'], 'เลือกอารมณ์ของคุณ', 'ทุกตัวเลือก', 'เรื่องราวของเพลง'),
    'ms': (['Selepas putus cinta','Menerima diri sendiri','Pop dan hip-hop Korea','Kafe yang tenang','Kesyukuran'], 'Pilih suasana hati', 'Semua pilihan', 'Kisah lagu'),
    'ar': (['بعد الفراق','تقبّل الذات','البوب والهيب هوب الكوري','مقهى هادئ','الامتنان'], 'اختر حالتك المزاجية', 'جميع الخيارات', 'قصة الأغنية'),
}
discovery_css = '<style>#music-discovery{margin-block:2rem;padding:clamp(1rem,3vw,2rem);border:1px solid currentColor;border-radius:1rem}#music-discovery select{display:block;max-width:100%;width:100%;font:inherit;padding:.65rem;margin:.5rem 0 1rem}#music-discovery [hidden]{display:none!important}#music-discovery [data-discovery-results]{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,18rem),1fr));gap:1rem}#music-discovery [data-mood]{border:1px solid currentColor;border-radius:.75rem;padding:1rem;min-width:0}#music-discovery [data-mood] h3{margin-top:0}#music-discovery [data-mood] li{margin-bottom:.8rem}#music-discovery [data-mood] p{margin:.25rem 0}#music-discovery a{overflow-wrap:anywhere}</style>'
discovery_js = '<script>(function(){const root=document.getElementById("music-discovery");if(!root)return;const controls=root.querySelector("[data-discovery-controls]"),select=controls.querySelector("select"),cards=Array.from(root.querySelectorAll("[data-mood]")),status=root.querySelector("[data-discovery-status]");function filter(){let visible=0;cards.forEach(card=>{card.hidden=select.value!=="all"&&card.dataset.mood!==select.value;if(!card.hidden)visible++;});status.textContent=select.options[select.selectedIndex].text+" · "+visible+"/"+cards.length;}select.addEventListener("change",filter);controls.hidden=false;filter();})();</script>'
discovery_pages = 0
for home_route,(lang,heading,intro,listen_label,labels) in listener_locales.items():
    extra,prompt,all_label,story_label = discovery_extra[lang]
    labels = labels + extra
    assert len(labels) == len(recommendations) == 9
    guide_route = '/listen/' if lang == 'ko' else '/' + lang + '/listen/'
    guide_path = DESTINATION / guide_route.lstrip('/') / 'index.html'
    content = guide_path.read_text(encoding='utf-8')
    assert 'id="music-discovery"' not in content and content.count('</main>') == 1 and content.count('</head>') == 1
    part = '<section id="music-discovery" lang="'+lang+'"><h2>StarNet Music Discovery</h2><p>'+escape(intro)+'</p>'
    part += '<div data-discovery-controls hidden><label for="discovery-choice">'+escape(prompt)+'</label><select id="discovery-choice"><option value="all">'+escape(all_label)+'</option>'
    for label,rec in zip(labels,recommendations):
        part += '<option value="'+escape(rec['id'],quote=True)+'">'+escape(label)+'</option>'
    part += '</select><p data-discovery-status role="status" aria-live="polite"></p></div><div data-discovery-results>'
    for label,rec in zip(labels,recommendations):
        part += '<article data-mood="'+escape(rec['id'],quote=True)+'"><h3>'+escape(label)+'</h3><ul>'
        for track in rec['tracks']:
            part += '<li><strong>'+escape(track['title'])+'</strong><p><a href="'+escape(track['listenUrl'],quote=True)+'" aria-label="'+escape(listen_label+': '+track['title'],quote=True)+'">'+escape(listen_label)+'</a> · <a href="'+escape(track['storyUrl'],quote=True)+'" aria-label="'+escape(story_label+': '+track['title'],quote=True)+'">'+escape(story_label)+'</a></p>'
            if lang in ('en','ko') and track['whyThisTrack'].get(lang):
                part += '<p>'+escape(track['whyThisTrack'][lang])+'</p>'
            part += '</li>'
        part += '</ul></article>'
    part += '</div></section>'+discovery_js
    content = content.replace('</head>',discovery_css+'</head>',1).replace('</main>',part+'</main>',1)
    check = Page(); check.feed(content)
    assert check.canonical == [ORIGIN+guide_route] and check.h1 == 1 and len(check.ids) == len(set(check.ids))
    assert content.count('data-mood="') == 9 and all(track['listenUrl'] in check.links and track['storyUrl'] in check.links for rec in recommendations for track in rec['tracks'])
    guide_path.write_text(content,encoding='utf-8')
    home_path = DESTINATION / home_route.lstrip('/') / 'index.html'
    home_content = home_path.read_text(encoding='utf-8')
    if lang == 'en':
        home_content = home_content.replace('<section data-listener-path lang="en"><h2>Find music for your moment</h2>','<section data-listener-path lang="en"><h2>Play a song for your mood</h2>',1)
    link = guide_route+'#music-discovery'
    home_content,count = re.subn(r'(<section data-listener-path[^>]*><h2>.*?</h2>)',lambda m:m.group(1)+'<p><a href="'+link+'">StarNet Music Discovery · '+escape(prompt)+'</a></p>',home_content,count=1)
    assert count == 1,home_route
    home_check=Page(); home_check.feed(home_content); assert link in home_check.links and home_check.canonical == [ORIGIN+home_route]
    home_path.write_text(home_content,encoding='utf-8')
    discovery_pages += 1
    for entry in sitemap.getroot():
        if entry.findtext('{http://www.sitemaps.org/schemas/sitemap/0.9}loc') in (ORIGIN+guide_route,ORIGIN+home_route):
            last=entry.find('{http://www.sitemaps.org/schemas/sitemap/0.9}lastmod')
            if last is None: last=ET.SubElement(entry,'{http://www.sitemaps.org/schemas/sitemap/0.9}lastmod')
            last.text='2026-12-24'
sitemap.write(DESTINATION/'sitemap.xml',encoding='utf-8',xml_declaration=True)
assert discovery_pages == 10 and len(sitemap.findall('.//{http://www.sitemaps.org/schemas/sitemap/0.9}loc')) == 76
print(f'PASS: Music Discovery on {discovery_pages} existing localized guide pages, nine choices, {sum(len(rec["tracks"]) for rec in recommendations)} editorial suggestions per page, no new canonical URLs.')


# Music ecosystem: extend existing canonical pages, with no new rights grants.
# Public, curated recording data is distinct from the released-track catalogue.
network_routes = set()
network_css = '<style>[data-network]{margin-block:2rem;padding:clamp(1rem,3vw,2rem);border:1px solid currentColor;border-radius:1rem}[data-network] input,[data-network] select,[data-network] textarea{display:block;width:100%;max-width:100%;padding:.6rem;font:inherit;margin:.5rem 0;box-sizing:border-box}[data-network] textarea{min-height:8rem}[data-network] [hidden]{display:none!important}[data-network-grid]{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,18rem),1fr));gap:1rem}[data-network-grid] article{border:1px solid currentColor;border-radius:.7rem;padding:1rem;min-width:0}[data-network] a{overflow-wrap:anywhere}</style>'
def network_link(url,label):
    return '<a href="'+escape(url,quote=True)+'">'+escape(label)+'</a>'
def extend_network(route,section,script=''):
    path=DESTINATION/route.lstrip('/')/'index.html'
    content=path.read_text(encoding='utf-8')
    assert content.count('</main>') == 1 and content.count('</head>') == 1 and 'data-network' not in content,route
    check_new=Page(); check_new.feed(section)
    for link in check_new.links:
        parsed=urlsplit(urljoin(ORIGIN+route,link))
        if parsed.netloc == 'starnetgauri-ai.github.io':
            target=DESTINATION/(unquote(parsed.path).lstrip('/') or 'index.html')
            if target.is_dir(): target=target/'index.html'
            assert target.is_file(),(route,link)
    content=content.replace('</head>',network_css+'</head>',1).replace('</main>',section+script+'</main>',1)
    check=Page(); check.feed(content)
    assert check.canonical==[ORIGIN+route] and check.h1==1 and len(check.ids)==len(set(check.ids))
    path.write_text(content,encoding='utf-8'); network_routes.add(route)

# A searchable video collection supplements, rather than merges with, the existing 20 releases.
for lang,prefix in [('ko',''),('en','/en')]:
    ko=lang=='ko'
    heading='대표 영상 음악 라이브러리' if ko else 'Featured music video library'
    intro='공개 대표 영상 9곡 · 발매 음원 목록과 일부 버전이 겹칠 수 있어.' if ko else 'Nine featured music videos. Some versions may overlap the released-track catalog.'
    label='곡명·장르·감상 주제 검색' if ko else 'Search title, genre or listening mood'
    section='<section id="video-library" data-network><h2>'+heading+'</h2><p>'+intro+'</p><div data-library-controls hidden><label for="video-query">'+label+'</label><input id="video-query" type="search"><p role="status" data-library-status></p></div><div data-network-grid>'
    for slug,track in featured.items():
        moods=[rec['label'][lang] for rec in recommendations if any(t['catalogId']==slug for t in rec['tracks'])]
        genres=track.get('genres',[])
        searchable=' '.join([track['title'],track.get('publicTitle','')]+genres+moods).casefold()
        section += '<article data-video-search="'+escape(searchable,quote=True)+'"><h3>'+escape(track['title'])+'</h3><p>'+escape(' · '.join(genres+moods))+'</p><p>'+network_link(track['listenUrl'],'유튜브에서 듣기' if ko else 'Listen on YouTube')+' · '+network_link(track['storyUrl'],'곡 이야기' if ko else 'Song story')+'</p></article>'
    section += '</div></section>'
    script='<script>(function(){const root=document.getElementById("video-library"),controls=root.querySelector("[data-library-controls]"),q=root.querySelector("input"),status=root.querySelector("[data-library-status]"),cards=[...root.querySelectorAll("[data-video-search]")];function search(){const value=q.value.toLocaleLowerCase().trim();let count=0;cards.forEach(card=>{card.hidden=!card.dataset.videoSearch.includes(value);if(!card.hidden)count++;});status.textContent=count+" / "+cards.length;}q.addEventListener("input",search);controls.hidden=false;search();})();</script>'
    extend_network(prefix+'/catalog/',section,script)

# Creator tools: attribution for already-authorized use, not a licence or permission to redistribute.
for lang,prefix in [('ko',''),('en','/en')]:
    ko=lang=='ko'
    intro='이미 이용허락을 받은 곡 또는 플랫폼에서 이용조건이 확인된 곡에만 아래 크레딧을 사용해. 출처 표기만으로 이용허락이 생기지는 않아.' if ko else 'Use this credit only when you already have permission or the platform expressly permits the intended use. Attribution alone does not grant a licence.'
    section='<section id="creator-credit" data-network><h2>StarNet Creator Network</h2><p>'+intro+'</p><div data-credit-controls hidden><label for="credit-song">'+('곡 선택' if ko else 'Choose a song')+'</label><select id="credit-song">'
    for slug,track in featured.items():
        credit='🎧 Original Soundtrack: '+track['title']+' — StarNet가우리™ (StarNet Gauri)\n'+track['listenUrl']+'\n'+ORIGIN+'/'
        section += '<option value="'+escape(credit,quote=True)+'" data-listen="'+escape(track['listenUrl'],quote=True)+'">'+escape(track['title'])+'</option>'
    section += '</select></div><label for="credit-text">'+('영상 설명에 넣을 출처 문구' if ko else 'Attribution for your video description')+'</label><textarea id="credit-text" readonly rows="4">🎧 Original Soundtrack by StarNet가우리™ (StarNet Gauri)\n'+ORIGIN+'/</textarea><p data-credit-controls hidden><button type="button" data-credit-copy>'+('문구 복사' if ko else 'Copy credit')+'</button> · <a data-credit-listen href="'+escape(next(iter(featured.values()))['listenUrl'],quote=True)+'">'+('원곡 듣기' if ko else 'Listen to the original')+'</a></p><p role="status" data-credit-status></p><p>'+network_link(prefix+'/catalog/#video-library','대표 영상 찾아보기' if ko else 'Browse music videos')+' · '+network_link('/press/','아티스트 소개 자료' if ko else 'Artist media kit')+'</p></section>'
    copied='복사했어요.' if ko else 'Copied.'; fallback='문구를 선택했어요. 직접 복사해 주세요.' if ko else 'Text selected. Please copy it manually.'
    script='<script>(function(){const root=document.getElementById("creator-credit"),select=root.querySelector("select"),text=root.querySelector("textarea"),listen=root.querySelector("[data-credit-listen]"),status=root.querySelector("[data-credit-status]");function update(){text.value=select.value;listen.href=select.selectedOptions[0].dataset.listen;status.textContent="";}select.addEventListener("change",update);root.querySelector("[data-credit-copy]").addEventListener("click",async()=>{try{await navigator.clipboard.writeText(text.value);status.textContent='+json.dumps(copied,ensure_ascii=False)+';}catch(e){text.focus();text.select();status.textContent='+json.dumps(fallback,ensure_ascii=False)+';}});root.querySelectorAll("[data-credit-controls]").forEach(e=>e.hidden=false);update();})();</script>'
    extend_network(prefix+'/create/',section,script)

# Smart Radio is a playlist chooser. Playback stays on official YouTube, never rehosts audio.
for lang,prefix in [('ko',''),('en','/en')]:
    ko=lang=='ko'
    section='<section id="smart-radio" data-network><h2>StarNet Smart Radio</h2><p>'+('지금의 기분에 맞는 공식 유튜브 재생목록을 이어 들어봐. 실제 방송국이나 별도 스트리밍 서비스는 아니야.' if ko else 'Choose an official YouTube playlist for continuous listening. This is not a broadcast station or a separate streaming service.')+'</p><div data-network-grid>'
    for key in ('start','comfort','drive','jazz','kpop','vibes'):
        item=playlist_data[key]
        section+='<article><h3>'+escape(item['title'][lang])+'</h3><p>'+escape(item['description'][lang])+'</p><p>'+network_link(item['listenUrl'],'유튜브에서 연속 감상' if ko else 'Play the playlist on YouTube')+'</p></article>'
    section+='</div></section>'
    extend_network(prefix+'/listen/',section)

# Press references: links to existing attributed sources, ready for journalists to verify.
press_section='<section id="global-press" data-network><h2>StarNet Global Press</h2><p>Public artist information, attributed coverage and verified catalogue metadata for editorial reference.</p><ul>'
for path,label in [('/api/v1/artist.json','Artist identity and official profiles'),('/api/v1/coverage.json','Attributed public reviews and artist directory sources'),('/api/v1/catalog.json','Catalogue metadata and featured videos'),('/api/v1/media.json','Media kit data'),('/en/catalog/#video-library','Featured music video library'),('/en/create/#creator-credit','Creator attribution tools')]:
    press_section+='<li>'+network_link(path,label)+'</li>'
press_section+='</ul><p>Public information only. Contact the rights holder separately for broadcast or synchronization permission; this section does not grant it.</p></section>'
extend_network('/press/',press_section)

# Connect the primary homepages to the new tools; keep existing canonical paths.
for lang,route,prefix in [('ko','/ko/',''),('en','/','/en')]:
    ko=lang=='ko'
    section='<section id="music-ecosystem" data-network><h2>'+('더 많은 음악 경험' if ko else 'Explore more music')+'</h2><ul>'
    for path,label in [(prefix+'/catalog/#video-library','음악 라이브러리' if ko else 'Music library'),(prefix+'/create/#creator-credit','크리에이터 도구' if ko else 'Creator tools'),(prefix+'/listen/#smart-radio','연속 감상' if ko else 'Smart Radio'),('/press/#global-press','미디어 자료' if ko else 'Global Press')]:
        section+='<li>'+network_link(path,label)+'</li>'
    section+='</ul></section>'
    extend_network(route,section)
for entry in sitemap.getroot():
    if entry.findtext('{http://www.sitemaps.org/schemas/sitemap/0.9}loc') in {ORIGIN+route for route in network_routes}:
        last=entry.find('{http://www.sitemaps.org/schemas/sitemap/0.9}lastmod')
        if last is None: last=ET.SubElement(entry,'{http://www.sitemaps.org/schemas/sitemap/0.9}lastmod')
        last.text='2026-12-24'
sitemap.write(DESTINATION/'sitemap.xml',encoding='utf-8',xml_declaration=True)
assert len(network_routes)==9 and len(sitemap.findall('.//{http://www.sitemaps.org/schemas/sitemap/0.9}loc'))==76
print('PASS: video library, creator attribution, playlist chooser and press reference on nine canonical pages; existing 76 URLs preserved.')

# Standardized public song facts. Featured video versions must never be
# inferred to be the same recording as a similarly named streaming release.
# Release year/type remain explicitly unknown until version-matched evidence
# is available. The catalogue is the single source for listening links.
fact_catalog = public_json('catalog.json')
assert fact_catalog == json.loads((DESTINATION/'catalog.json').read_text(encoding='utf-8'))
fact_credit = '🎧 Original Soundtrack by StarNet가우리™ (StarNet Gauri) · Designed by GAURI STUDIO · © 2026 StarNet가우리. All Rights Reserved.'
legacy_credit = 'Designed by GAURI STUDIO · 🎧 Original Soundtrack<br>© 2026 StarNet가우리. All Rights Reserved.'
fact_data = {}
for item in fact_catalog['featuredVideos']:
    slug = item['id']
    genres = item.get('genres', [])
    # Explicitly stated in the existing official song story.
    if slug == 'just-watch':
        assert 'High-energy K-pop dance' in (DESTINATION/'songs/just-watch/index.html').read_text(encoding='utf-8')
        genres = ['K-pop dance']
    language = item.get('language')
    if slug == 'still-here':
        assert item['title'] == 'Still Here (English Ver.)'
        language = 'en'
    fact = {
        'artist': 'StarNet가우리 (StarNet Gauri)',
        'releaseYear': None,
        'releaseType': None,
        'releaseStatus': 'Release year and EP/single classification not verified for this exact video recording.',
        'genres': genres,
        'language': language,
        'durationSeconds': item.get('durationSeconds'),
        'listeningSuggestion': item['listeningSuggestion'],
        'listenUrl': item['listenUrl'],
        'officialWebsite': ORIGIN+'/',
        'credit': fact_credit,
    }
    assert urlsplit(fact['listenUrl']).netloc == 'www.youtube.com'
    item['trackFacts'] = fact
    fact_data[slug] = fact
# Existing public endpoints remain backward compatible (additive fields only).
fact_catalog['metadataUpdatedOn'] = '2026-12-25'
for path in ('catalog.json','api/v1/catalog.json'):
    write_public_json(DESTINATION/path, fact_catalog)

# Keep the existing knowledge graph consistent with known fields, without
# changing stable identifiers or creating speculative MusicRelease entities.
graph_file = DESTINATION / graph_path.lstrip('/')
fact_graph = json.loads(graph_file.read_text(encoding='utf-8'))
by_recording_id = {recording_refs[slug]: fact for slug,fact in fact_data.items()}
for node in fact_graph['@graph']:
    fact = by_recording_id.get(node['@id'])
    if fact is None:
        continue
    if fact['genres'] and 'genre' not in node:
        node['genre'] = fact['genres']
    if fact['language'] and 'inLanguage' not in node:
        node['inLanguage'] = fact['language']
assert [n['@id'] for n in fact_graph['@graph']] == [n['@id'] for n in all_nodes]
write_public_json(graph_file, fact_graph)

# Human-visible same-order fact blocks in all existing song-story locales.
# Localized labels and the French song's listening suggestion preserve the
# original title/recording ID, never overwrite production disclosures.
fact_labels = {
    'ko': ('곡 정보 · Track facts','아티스트 · Artist','발매 연도·형식 · Release year/type','장르 · Genre','언어 · Language','재생 시간 · Duration','추천 감상 상황 · Listening moment','공식 청취 · Listen','공식 홈페이지 · Official website','이 영상 버전의 음원 발매 정보 미확인 · Not verified for this video version','미확인 · Not verified','YouTube에서 듣기 · Listen on YouTube'),
    'en': ('Track facts','Artist','Release year/type','Genre','Language','Duration','Listening moment','Official listening link','Official website','Not verified for this video version','Not verified','Listen on YouTube'),
    'fr': ('Informations sur le titre','Artiste','Année et format de sortie','Genre','Langue','Durée','Moment d’écoute','Écoute officielle','Site officiel','Non vérifiés pour cette version vidéo','Non vérifié','Écouter sur YouTube'),
    'ja': ('曲の基本情報','アーティスト','発売年・発売形態','ジャンル','言語','再生時間','おすすめの聴き方','公式視聴','公式サイト','この動画版の音源発売情報は未確認','未確認','YouTubeで聴く'),
    'es': ('Datos de la canción','Artista','Año y formato de lanzamiento','Género','Idioma','Duración','Momento de escucha','Escucha oficial','Sitio oficial','No verificados para esta versión en vídeo','Sin verificar','Escuchar en YouTube'),
    'pt-br': ('Informações da faixa','Artista','Ano e formato de lançamento','Gênero','Idioma','Duração','Momento de escuta','Escuta oficial','Site oficial','Não verificados para esta versão em vídeo','Não verificado','Ouvir no YouTube'),
}
chanson_moods = {
    'fr':'Pour un après-midi tranquille ou une ambiance de café parisien.',
    'ja':'静かな午後やパリのカフェを思わせる時間に。',
    'es':'Para una tarde tranquila o un ambiente de café parisino.',
    'pt-br':'Para uma tarde tranquila ou um clima de café parisiense.',
}
localized_fr = {'ko':'프랑스어 · French','en':'French','fr':'Français','ja':'フランス語','es':'Francés','pt-br':'Francês'}
fact_routes = set()
for path in sorted(DESTINATION.glob('**/songs/*/index.html')):
    slug = path.parent.name
    assert slug in fact_data, path
    fact = fact_data[slug]
    raw = path.read_text(encoding='utf-8')
    lang = re.search(r'<html[^>]*lang="([^"]+)"', raw).group(1).lower()
    assert lang in fact_labels
    heading,artist_label,release_label,genre_label,language_label,duration_label,mood_label,listen_label,site_label,release_unknown,unknown,listen_text = fact_labels[lang]
    genre = ' / '.join(fact['genres']) or unknown
    if fact['language'] == 'fr':
        language = localized_fr[lang]
    elif fact['language'] == 'en':
        language = '영어 · English' if lang == 'ko' else 'English'
    elif fact['language'] == 'ko':
        language = '한국어 · Korean' if lang == 'ko' else 'Korean'
    else:
        language = unknown
    secs = fact['durationSeconds']
    duration = f'{secs//60}:{secs%60:02d}' if secs is not None else unknown
    assert fact['listenUrl'] in raw and '</main>' in raw and 'data-track-facts' not in raw
    rows = [(artist_label,escape(fact['artist'])),
            (release_label,escape(release_unknown)),
            (genre_label,escape(genre)),
            (language_label,escape(language)),
            (duration_label,escape(duration))]
    mood = chanson_moods.get(lang, fact['listeningSuggestion'].get(lang, fact['listeningSuggestion']['en']))
    mood_html = escape(mood)
    if lang == 'ko':
        mood_html += '<br><span lang="en">'+escape(fact['listeningSuggestion']['en'])+'</span>'
    rows.extend([(mood_label,mood_html),
                 (listen_label,network_link(fact['listenUrl'],listen_text)),
                 (site_label,network_link(ORIGIN+'/','StarNet가우리 (StarNet Gauri)'))])
    block = '<section data-track-facts><h2>'+escape(heading)+'</h2><dl>'+''.join('<dt>'+escape(label)+'</dt><dd>'+value+'</dd>' for label,value in rows)+'</dl></section>'
    # Replace the older incomplete definition lists; otherwise place the
    # block after the story without touching the existing search introduction.
    old = re.findall(r'<dl><dt>아티스트 · Artist</dt>.*?</dl>',raw,re.S)
    assert len(old) <= 1
    if old:
        # Keep the existing moment/artist section; insert the unified block
        # as a sibling rather than a nested section.
        raw = raw.replace(old[0], '', 1)
    raw = raw.replace('</main>',block+'</main>',1)
    if legacy_credit in raw:
        raw = raw.replace(legacy_credit,fact_credit,1)
    assert raw.count(fact_credit) == 1
    check = Page(); check.feed(raw)
    route = '/'+path.parent.relative_to(DESTINATION).as_posix()+'/'
    assert check.canonical == [ORIGIN+route] and check.h1 == 1
    assert fact['listenUrl'] in check.links and ORIGIN+'/' in check.links
    assert len(check.ids) == len(set(check.ids))
    path.write_text(raw,encoding='utf-8')
    fact_routes.add(route)
assert len(fact_routes)==14 and len(fact_data)==9
# Keep the existing canonical set and identify only genuinely updated pages.
for entry in sitemap.getroot():
    if entry.findtext('{http://www.sitemaps.org/schemas/sitemap/0.9}loc') in {ORIGIN+route for route in fact_routes}:
        last=entry.find('{http://www.sitemaps.org/schemas/sitemap/0.9}lastmod')
        if last is None: last=ET.SubElement(entry,'{http://www.sitemaps.org/schemas/sitemap/0.9}lastmod')
        last.text='2026-12-25'
sitemap.write(DESTINATION/'sitemap.xml',encoding='utf-8',xml_declaration=True)
assert len(sitemap.findall('.//{http://www.sitemaps.org/schemas/sitemap/0.9}loc'))==76
assert public_json('catalog.json') == json.loads((DESTINATION/'catalog.json').read_text(encoding='utf-8'))
print('PASS: unified facts and credits on 14 existing song pages, nine exact video records, unknown release data not fabricated; 76 canonical URLs preserved.')

# The added verified interview changes only these existing coverage pages.
for route in ('/','/ko/','/press/'):
    page = DESTINATION / route.lstrip('/') / 'index.html'
    raw = page.read_text(encoding='utf-8')
    assert 'https://fmvfitradio.webicdp.com/artist-starnet-gauri.html' in raw
    assert 'https://fmvfitradio.webicdp.com/magazine/2026' in raw
    for entry in sitemap.getroot():
        if entry.findtext('{http://www.sitemaps.org/schemas/sitemap/0.9}loc') == ORIGIN+route:
            last=entry.find('{http://www.sitemaps.org/schemas/sitemap/0.9}lastmod')
            if last is None: last=ET.SubElement(entry,'{http://www.sitemaps.org/schemas/sitemap/0.9}lastmod')
            last.text='2026-12-25'
sitemap.write(DESTINATION/'sitemap.xml',encoding='utf-8',xml_declaration=True)
assert len(sitemap.findall('.//{http://www.sitemaps.org/schemas/sitemap/0.9}loc'))==76
print('PASS: verified FMV artist interview and magazine references in existing public pages, no new claims or URLs.')

# 2026-12-25: Connect the existing, Studio-verified public Paris Café playlist
# to a genuinely useful French listening guide. Keep all existing entity IDs.
cafe_route = '/fr/listen/cafe-parisien/'
cafe_url = ORIGIN + cafe_route
cafe_playlist_url = 'https://www.youtube.com/playlist?list=PLbBCvvw2nN_Y'
cafe_title = 'Musique douce pour un café parisien : trois chansons originales | StarNet Gauri'
cafe_description = "Une chanson française nostalgique, une lettre restée non lue et un titre pop soul pour un après-midi calme. Trois morceaux originaux à écouter à la suite."
cafe_tracks = [
    {'title': 'Chanson de l’ancien palais', 'videoId': 'hyNI1BYcfac', 'catalogId': 'chanson-de-l-ancien-palais',
     'storyUrl': ORIGIN+'/fr/songs/chanson-de-l-ancien-palais/',
     'note': "Commencez par cette chanson en français : imaginez les pierres anciennes, la lumière de l’après-midi et une table près de la fenêtre. Elle ouvre la sélection sur une note de nostalgie."},
    {'title': '읽지않은 편지 (An Unread Letter)', 'videoId': 'sMIH4IR_4-4',
     'note': "Poursuivez avec une chanson sur les mots qui restent inexprimés. Le motif de la lettre et le décor d’une soirée pluvieuse suggèrent un moment d’introspection."},
    {'title': 'WHAT REMAINS', 'videoId': 'syP9ubX0uI4', 'catalogId': 'what-remains',
     'storyUrl': ORIGIN+'/songs/what-remains/',
     'note': "Terminez avec ce titre pop et soul sur ce qui subsiste après une histoire d’amour. Il prolonge l’écoute vers une émotion plus personnelle."},
]
for t in cafe_tracks:
    t['listenUrl'] = 'https://www.youtube.com/watch?v=' + t['videoId']
    if 'catalogId' in t:
        assert fact_data[t['catalogId']]['listenUrl'] == t['listenUrl']
# The second video is verified in the playlist; it is not yet a featured catalogue record.
ordered_videos = [{k:v for k,v in t.items() if k != 'note'} for t in cafe_tracks]
cafe_playlist = {
    'id': 'paris-cafe', 'title': {'ko':'파리 카페와 조용한 감상','en':'Paris Café & Quiet Moments | French Chanson, Emotional Songs · StarNet Gauri','fr':'Café parisien et instants de douceur'},
    'description': {'ko':'프랑스 샹송에서 비 오는 밤의 감성과 팝·소울로 이어지는 세 곡.','en':'Three public music videos: French chanson, rainy-night reflection and emotional pop/soul.','fr':cafe_description},
    'listenUrl': cafe_playlist_url, 'guideUrl': cafe_url, 'orderedPublicVideos': ordered_videos,
    'verifiedOn': '2026-12-25', 'scope':'Existing public YouTube playlist, order and three public video IDs verified in owner Studio; not three distinct released singles.'
}
cafe_playlist_data = public_json('playlists.json')
assert not any(p['id']=='paris-cafe' or p['listenUrl']==cafe_playlist_url for p in cafe_playlist_data['playlists'])
cafe_playlist_data['playlists'].append(cafe_playlist)
cafe_playlist_data['metadataUpdatedOn']='2026-12-25'
cafe_guide_data = public_json('guides.json')
assert not any(g['id']=='paris-cafe' for g in cafe_guide_data['guides'])
cafe_guide_data['guides'].append({
    'id':'paris-cafe','title':{'fr':cafe_title,'en':'Music for a quiet Parisian café','ko':'조용한 파리 카페에서 듣는 음악'},
    'url':{'fr':cafe_url}, 'featuredVideoIds':['chanson-de-l-ancien-palais','what-remains'],
    'playlistUrl':cafe_playlist_url,'orderedPublicVideos':ordered_videos
})
cafe_guide_data['metadataUpdatedOn']='2026-12-25'
for name,data in [('playlists.json',cafe_playlist_data),('guides.json',cafe_guide_data)]:
    for path in (name,'api/v1/'+name): write_public_json(DESTINATION/path,data)
cafe_recs=public_json('recommendations.json')
cafe_intent=next(i for i in cafe_recs['intents'] if i['id']=='quiet-cafe')
cafe_intent['label']['fr']='Chanson française et ambiance de café'
cafe_intent['sampleQuestions']['fr']='Quelle musique écouter dans un café parisien ou pendant un après-midi tranquille ?'
cafe_intent['tracks'][0]['whyThisTrack']['fr']='Une chanson française originale pour une pause, la lecture ou une ambiance de café parisien.'
cafe_intent['relatedGuide']={'fr':cafe_url}
cafe_intent['relatedPlaylist']={'id':'paris-cafe','title':cafe_playlist['title'],'listenUrl':cafe_playlist_url,
    'scope':'Verified three public videos; only the first is classified here as chanson française.','orderedPublicVideos':ordered_videos}
cafe_recs['metadataUpdatedOn']='2026-12-25'
write_public_json(DESTINATION/'api/v1/recommendations.json',cafe_recs)
# Do not add or rename graph nodes; associate the existing listening intent with its new guide.
graph_now = public_json('graph.json')
graph_ids = [n['@id'] for n in graph_now['@graph']]
intent_node = next(n for n in graph_now['@graph'] if n['@id'].endswith('#intent-quiet-cafe'))
intent_node['url'] = cafe_url
assert [n['@id'] for n in graph_now['@graph']] == graph_ids and len(graph_ids)==25
write_public_json(DESTINATION/'api/v1/graph.json',graph_now)
# The human-facing guide is a separate original editorial page; not a translation or new audio upload.
cafe_schema={'@context':'https://schema.org','@type':'CollectionPage','@id':cafe_url,
    'url':cafe_url,'name':cafe_title,'description':cafe_description,'inLanguage':'fr','publisher':{'@id':artist_id},
    'mainEntity':{'@type':'ItemList','numberOfItems':3,'itemListElement':[
        {'@type':'ListItem','position':i,'name':t['title'],'url':t['listenUrl']} for i,t in enumerate(cafe_tracks,1)]}}
cafe_cards=''
for i,t in enumerate(cafe_tracks,1):
    story = '<a href="'+escape(t['storyUrl'],quote=True)+'">Fiche du titre'+(' (coréen/anglais)' if t['catalogId']=='what-remains' else '')+'</a>' if 'storyUrl' in t else ''
    cafe_cards+=f'<li><h2>{escape(t["title"])}</h2><p>{escape(t["note"])}</p><a href="{t["listenUrl"]}">Écouter sur YouTube</a> {story}</li>'
cafe_html=f'''<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(cafe_title)}</title><meta name="description" content="{escape(cafe_description,quote=True)}"><meta name="robots" content="index,follow"><link rel="canonical" href="{cafe_url}"><meta property="og:title" content="{escape(cafe_title,quote=True)}"><meta property="og:description" content="{escape(cafe_description,quote=True)}"><meta property="og:url" content="{cafe_url}"><meta property="og:type" content="website"><script type="application/ld+json">{json.dumps(cafe_schema,ensure_ascii=False)}</script><style>
:root{{color-scheme:dark;background:#11151d;color:#f5eee1;font:17px/1.7 system-ui,sans-serif}}body{{margin:0}}header,main,footer{{max-width:760px;margin:auto;padding:24px}}header,footer{{border-block-end:1px solid #534b42}}a{{color:#f3cc9a}}h1{{font-size:clamp(2.2rem,6vw,3.6rem);line-height:1.06;letter-spacing:-.045em}}h2{{font-size:1.25rem;line-height:1.35}}.cta{{display:inline-block;padding:12px 18px;background:#f2cf9a;color:#21190e;border-radius:7px;font-weight:700;text-decoration:none}}ol{{padding-left:1.5rem}}li{{padding:10px 0 22px;border-bottom:1px solid #534b42}}footer{{color:#cbbfac;font-size:.85rem}}
</style></head><body><header><a href="/">StarNet Gauri · StarNet가우리 — site officiel</a></header><main><h1>Musique douce pour un café parisien</h1><p>Une pause de trois chansons originales, choisies dans le répertoire de StarNet Gauri, projet musical indépendant de Corée du Sud. À écouter avec un café, en feuilletant un livre ou en regardant la pluie tomber. Le parcours commence par une chanson française puis s’ouvre à deux titres introspectifs : il ne s’agit pas de trois chansons françaises.</p><a class="cta" href="{cafe_playlist_url}">Écouter les trois titres à la suite sur YouTube</a><ol>{cafe_cards}</ol><h2>Une pause à votre rythme</h2><p>Si vous cherchez d’abord la couleur de la chanson française, choisissez le premier titre. Si vous préférez réfléchir à une histoire passée, continuez avec les deux suivants. Pour retrouver le fil de l’écoute, ouvrez la sélection complète, sans lecture automatique sur ce site.</p><p>Pour découvrir l’univers de l’artiste, lisez aussi <a href="https://fmvfitradio.webicdp.com/artist-starnet-gauri.html">son entretien avec FMV FIT Radio</a> (en anglais).</p><p><a href="/en/listen/">Autres idées d’écoute (en anglais)</a> · <a href="https://www.youtube.com/channel/UCDhAVti_Z11BN7d4jR64iUA">Chaîne YouTube officielle</a></p></main><footer>{fact_credit}</footer></body></html>'''
cafe_page=DESTINATION/cafe_route.lstrip('/')/'index.html'
assert not cafe_page.exists()
cafe_page.parent.mkdir(parents=True,exist_ok=True); cafe_page.write_text(cafe_html,encoding='utf-8')
# Connect the guide from the French song and the primary homepage.
for route,label in [('/fr/songs/chanson-de-l-ancien-palais/','Trois chansons pour un café parisien — écoutez la sélection complète'),('/','French listening guide: three original songs for a quiet café')]:
    p=DESTINATION/route.lstrip('/')/'index.html'; raw=p.read_text(encoding='utf-8')
    assert cafe_route not in raw and raw.count('</main>')==1
    p.write_text(raw.replace('</main>',f'<p><a href="{cafe_route}">{escape(label)}</a> · <a href="{cafe_playlist_url}">Paris Café &amp; Quiet Moments — YouTube</a></p></main>',1),encoding='utf-8')
llms=DESTINATION/'llms.txt'
llms.write_text(llms.read_text(encoding='utf-8')+f'\n## French café listening guide\n\n- [Musique douce pour un café parisien (français)]({cafe_url})\n- [Paris Café & Quiet Moments — three verified public music videos]({cafe_playlist_url})\n',encoding='utf-8')
# Only the new page enters the canonical inventory; preserve both sitemap formats.
namespace='http://www.sitemaps.org/schemas/sitemap/0.9'
loc_tag='{'+namespace+'}loc'; last_tag='{'+namespace+'}lastmod'
cafe_sitemap=ET.parse(DESTINATION/'sitemap.xml'); root=cafe_sitemap.getroot()
old_urls={e.text for e in root.findall('.//'+loc_tag)}
assert len(old_urls)==76 and cafe_url not in old_urls
for entry in root:
    if entry.findtext(loc_tag) in {ORIGIN+'/',ORIGIN+'/fr/songs/chanson-de-l-ancien-palais/'}:
        last=entry.find(last_tag)
        if last is None: last=ET.SubElement(entry,last_tag)
        last.text='2026-12-25'
entry=ET.SubElement(root,'{'+namespace+'}url'); ET.SubElement(entry,loc_tag).text=cafe_url; ET.SubElement(entry,last_tag).text='2026-12-25'
cafe_sitemap.write(DESTINATION/'sitemap.xml',encoding='utf-8',xml_declaration=True)
(DESTINATION/'sitemap.txt').write_text(''.join(u+'\n' for u in sorted(old_urls|{cafe_url})),encoding='utf-8')
pcheck=Page();pcheck.feed(cafe_html)
assert pcheck.canonical==[cafe_url] and pcheck.h1==1 and len(pcheck.description)==1
for link in pcheck.links:
    parsed=urlsplit(urljoin(cafe_url,link))
    if parsed.netloc==urlsplit(ORIGIN).netloc:
        target=DESTINATION/(parsed.path.lstrip('/') or 'index.html')
        if target.is_dir(): target=target/'index.html'
        assert target.is_file(),link
assert len(cafe_playlist_data['playlists'])==7 and len(cafe_recs['intents'])==9
assert set(x.text for x in root.findall('.//'+loc_tag))==old_urls|{cafe_url}
assert len(list(DESTINATION.rglob('index.html')))-1==77
print('PASS: verified existing public café playlist, three exact video links, French listening guide, seven playlists, 77 canonical URLs, 25 unchanged graph IDs.')

# GEO housekeeping: keep machine-readable discovery aligned with the deployed catalogue.
# Do not change artist, recording, playlist or intent identifiers or the canonical URL inventory.
api_directory = public_json('index.json')
document_endpoints = len(api_directory['endpoints']) + 1  # eight data documents plus the directory
assert document_endpoints == 9
for path in ('apis.json', '.well-known/apis.json'):
    p = DESTINATION/path
    info = json.loads(p.read_text(encoding='utf-8'))
    assert len(info['apis']) == 1
    info['description'] = 'Public artist identity, a curated music catalogue, multilingual listening guides and official listening links for StarNet Gauri / StarNet가우리. No audio files or music-use licence are provided.'
    info['apis'][0]['description'] = 'Nine read-only JSON endpoints including the endpoint directory, artist identity, curated catalogue, playlists, listening guides, media kit, public coverage, editorial recommendations and a knowledge graph. No API key required.'
    info['modified'] = '2026-12-25'
    write_public_json(p, info)
# The French-language recording is already publicly listed in the catalogue.
assert any(v.get('language') == 'fr' for v in public_json('catalog.json')['featuredVideos'])
for name in ('artist.json', 'media.json'):
    data = public_json(name)
    language_holder = data if name == 'artist.json' else data['artist']
    languages = language_holder['languages']
    if 'fr' not in languages:
        languages.append('fr')
    data['metadataUpdatedOn'] = '2026-12-25'
    if name == 'artist.json':
        assert data['id'] == artist_id
    for path in (name, 'api/v1/' + name):
        write_public_json(DESTINATION/path, data)
assert len(public_json('graph.json')['@graph']) == 25
assert len(public_json('recommendations.json')['intents']) == 9
print('PASS: discovery descriptions and public recording-language metadata agree with the catalog; 25 stable graph nodes unchanged.')

# Japanese listening journey: verified release and public editorial selections, not duplicate releases.
jp_channel = 'https://www.youtube.com/channel/UCDhAVti_Z11BN7d4jR64iUA'
jp_root = ORIGIN+'/ja/'
jp_song = ORIGIN+'/ja/songs/song-on-the-wind/'
jp_drive = ORIGIN+'/ja/drive/'
jp_comfort = ORIGIN+'/ja/listen/hard-day/'
jp_dizy = 'https://dizy.ai/artists/starnet-starnet-gauri'
jp_dizy_track = 'https://dizy.ai/tracks/the-last-confession'
jp_catalog = public_json('catalog.json')
jp_release = next(x for x in jp_catalog['releases'] if x['id']=='song-on-the-wind')
assert jp_release['title']=='風に乗る歌' and jp_release['year']==2025 and jp_release['type']=='Single'
jp_album = jp_release['albumUrl']
jp_amazon = 'https://music.amazon.co.jp/albums/B0FYRSY7RW'
jp_media = public_json('media.json')
jp_ref = jp_media['japaneseListeningReference']
assert jp_ref['title']=='風に乗る歌' and jp_ref['language']=='ja'
jp_youtube = jp_ref['listenUrl']
assert jp_youtube == 'https://www.youtube.com/playlist?list=OLAK5uy_kwIqnZKXNnureRRDMW16lOMWjloiydFoQ'
jp_recs = public_json('recommendations.json')
jp_intents = {x['id']:x for x in jp_recs['intents']}
jp_playlists = {x['id']:x for x in public_json('playlists.json')['playlists']}
jp_guides = public_json('guides.json')
jp_graph = public_json('graph.json')
jp_graph_ids = [x['@id'] for x in jp_graph['@graph']]
assert len(jp_graph_ids)==len(set(jp_graph_ids))==25
jp_featured = {x['id']:x for x in jp_catalog['featuredVideos']}
jp_words = {
    'what-remains':'恋が遠ざかったあとにも残る気持ちを、静かな夜に振り返りたいときに。',
    'the-last-confession':'普段は言葉にできない思いに耳を傾けたい夜に。',
    'no-need-to-prove':'誰かに自分を証明し続けなくてもいい、と立ち止まりたいときに。韓国語のヒップホップ。',
    'still-here':'今日一日をどうにか過ごした自分に、少しだけ時間をあげたいときに。英語のバージョン。',
    'born-to-feel':'うまく説明できない感情も、そのまま受け止めたい日に。'
}
def jp_a(url,label):
    return '<a href="'+escape(url,quote=True)+'">'+escape(label)+'</a>'
def jp_cta(url,label):
    return '<p><a class="cta" href="'+escape(url,quote=True)+'">'+escape(label)+'</a></p>'
def jp_page(route,title,description,h1,body,schema):
    url=ORIGIN+route
    p=DESTINATION/route.lstrip('/')/'index.html'
    assert not p.exists(),route
    p.parent.mkdir(parents=True,exist_ok=True)
    nav=jp_a('/ja/','日本語')+' · '+jp_a('/','English')+' · '+jp_a('/ko/','한국어')+' · '+jp_a(jp_channel,'公式YouTube')
    html=f"""<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)}</title><meta name="description" content="{escape(description,quote=True)}"><meta name="robots" content="index,follow,max-image-preview:large"><link rel="canonical" href="{url}"><meta property="og:title" content="{escape(title,quote=True)}"><meta property="og:description" content="{escape(description,quote=True)}"><meta property="og:url" content="{url}"><meta property="og:type" content="website"><meta property="og:locale" content="ja_JP"><meta property="og:image" content="{ORIGIN}/assets/identity/artist-avatar.jpg"><script type="application/ld+json">{json.dumps(schema,ensure_ascii=False)}</script><style>
:root{{color-scheme:dark;background:#11151d;color:#f5eee1;font:16px/1.85 system-ui,sans-serif}}body{{margin:0}}header,main,footer{{max-width:820px;margin:auto;padding:24px}}header{{border-bottom:1px solid #393a45}}a{{color:#f3cc9a;text-underline-offset:4px}}h1{{font-size:clamp(2rem,5vw,3.4rem);line-height:1.3;letter-spacing:-.055em}}h2{{font-size:1.25rem;line-height:1.5}}.cta{{display:inline-block;padding:11px 18px;background:#f2cf9a;color:#21190e;border-radius:7px;font-weight:700;text-decoration:none}}li{{margin:0 0 1rem}}section{{margin:2rem 0;padding-bottom:1rem;border-bottom:1px solid #393a45}}footer{{color:#cbbfac;font-size:.85rem}}
</style></head><body><header><strong>StarNet Gauri · StarNet가우리</strong><nav aria-label="言語と音楽">{nav}</nav></header><main><h1>{escape(h1)}</h1>{body}</main><footer>{escape(fact_credit)} · {jp_a('/','公式サイト')}</footer></body></html>"""
    p.write_text(html,encoding='utf-8')
    check=Page();check.feed(html)
    assert check.canonical==[url] and check.h1==1 and len(check.description)==1
    return p
def jp_collection(route,title,description,items):
    return {'@context':'https://schema.org','@type':'CollectionPage','@id':ORIGIN+route,'url':ORIGIN+route,'name':title,'description':description,'inLanguage':'ja','publisher':{'@id':artist_id},'mainEntity':{'@type':'ItemList','numberOfItems':len(items),'itemListElement':[{'@type':'ListItem','position':i+1,'name':label,'url':u} for i,(label,u) in enumerate(items)]}}
jp_new = {}
jp_new['/ja/']=jp_page('/ja/','StarNet Gauri 公式日本語サイト｜帰り道に聴くオリジナル音楽','韓国発の独立音楽プロジェクト、StarNet Gauri（StarNet가우리）。日本語曲「風に乗る歌」、夜のドライブや一日の終わりに聴きたい音楽を、公式YouTubeで。','心に寄り添う音楽を、今日の気分で。',
    '<p>StarNet Gauri（StarNet가우리）は、韓国からオリジナル音楽を届ける独立音楽プロジェクトです。ポップ、ソウル、ヒップホップ、K-pop、ジャズ、シャンソンを通して、日々の感情や新しい一歩を描きます。</p>'+
    jp_cta(jp_channel,'公式YouTubeで音楽を聴く')+
    '<section><h2>日本語で聴く一曲</h2><p>「風に乗る歌」は2025年に発表されたシングル。曲名や言語、公式配信先を確認してから聴きたい方は作品ページへ。</p>'+jp_cta(jp_song,'「風に乗る歌」の作品情報と聴き方')+'</section>'+
    '<section><h2>今の気分から選ぶ</h2><ul><li>'+jp_a(jp_drive,'夜のドライブに合う音楽：帰り道の3曲')+'</li><li>'+jp_a(jp_comfort,'疲れた一日の終わりに聴きたい3曲')+'</li><li>'+jp_a('/ja/songs/chanson-de-l-ancien-palais/','静かなカフェで聴くフレンチシャンソン')+'</li></ul></section>'+
    '<p>'+jp_a('/en/catalog/','発表作品・音楽ビデオ一覧（英語）')+' · '+jp_a('/music-data/','公開音楽データ')+'</p>',
    jp_collection('/ja/','StarNet Gauri 日本語リスニングガイド','日々の気分に合うオリジナル音楽と作品情報',[('風に乗る歌',jp_song),('夜のドライブ',jp_drive),('一日の終わり',jp_comfort),('フレンチシャンソン',ORIGIN+'/ja/songs/chanson-de-l-ancien-palais/')]))
jp_song_schema={'@context':'https://schema.org','@type':'MusicRecording','@id':jp_song+'#recording','name':'風に乗る歌','url':jp_song,'inLanguage':'ja','genre':'J-Pop','duration':'PT3M19S','datePublished':'2025-11-01','byArtist':{'@id':artist_id},'sameAs':[jp_album,jp_amazon,jp_youtube],'mainEntityOfPage':jp_song}
jp_new['/ja/songs/song-on-the-wind/']=jp_page('/ja/songs/song-on-the-wind/','風に乗る歌｜StarNet Gauri（StarNet가우리）公式曲紹介','StarNet Gauriの日本語シングル「風に乗る歌」。2025年11月1日公開の発表作品。公式YouTube・Apple Music・Amazon Musicで聴く。','風に乗る歌',
    '<p>日本語の曲名「風に乗る歌」。StarNet Gauriの日本語作品を探している方や、移動中に新しい一曲を見つけたい方へ。まずは気軽に一曲、耳を傾けてみてください。</p>'+jp_cta(jp_youtube,'YouTubeで「風に乗る歌」を聴く')+
    '<section><h2>作品情報</h2><dl><dt>アーティスト</dt><dd>StarNet가우리（StarNet Gauri）</dd><dt>配信日・形態</dt><dd>2025年11月1日 · シングル</dd><dt>ジャンル</dt><dd>J-Pop（Apple Musicの分類）</dd><dt>言語</dt><dd>日本語</dd><dt>配信音源の長さ</dt><dd>3分19秒（Amazon Music掲載情報）</dd><dt>公式配信先</dt><dd>'+jp_a(jp_album,'Apple Music（米国ストア）')+' · '+jp_a(jp_amazon,'Amazon Music（日本）')+'</dd></dl></section>'+
    '<section><h2>続けて聴くなら</h2><p>次は、ポップ・ソウルや韓国語ヒップホップから、夜の帰り道に合う一曲を。曲の言語はそれぞれ異なります。</p>'+jp_cta(jp_drive,'夜のドライブ音楽を選ぶ')+'</section>',
    jp_song_schema)
for intent_id,guide_id,route,title,desc,h1,opening,ids,playlist_id in [
    ('night-drive','drive','/ja/drive/','夜のドライブに合う音楽3曲｜感性ポップ・ソウル・韓国語ヒップホップ','夜のドライブや帰り道に聴きたいStarNet Gauriのオリジナル曲3曲。WHAT REMAINSからNo Need To Proveまで公式YouTubeで。','夜のドライブに合う、3曲の音楽','街の明かりが遠ざかる帰り道。急いで気分を変えるのではなく、今日感じたことを音楽に重ねてみたい夜に。',['what-remains','the-last-confession','no-need-to-prove'],'drive'),
    ('comfort','hard-day','/ja/listen/hard-day/','疲れた一日の終わりに聴きたい音楽3曲｜StarNet Gauri','仕事や勉強の帰り道、静かに気持ちを整理したい夜に。Still Hereなど3曲のオリジナル音楽と公式YouTubeの感性プレイリスト。','疲れた一日の終わりに聴きたい3曲','帰宅して、ようやく自分の時間になったとき。言葉にできない気持ちを無理に説明せず、ゆっくり音楽を聴いてみませんか。',['still-here','born-to-feel','no-need-to-prove'],'comfort')
]:
    selected=[(jp_featured[k]['title'],jp_featured[k]['listenUrl']) for k in ids]
    playlist=jp_playlists[playlist_id]['listenUrl']
    guide_url=ORIGIN+route
    intent=jp_intents[intent_id]
    assert [t['catalogId'] for t in intent['tracks']]==ids and intent['relatedPlaylist']['listenUrl']==playlist
    intent['label']['ja']=h1
    intent['relatedGuide']['ja']=guide_url
    for t in intent['tracks']:
        t['whyThisTrack']['ja']=jp_words[t['catalogId']]
    old_guide=next(g for g in jp_guides['guides'] if g['id']==guide_id)
    old_guide['url']['ja']=guide_url
    old_guide['title']['ja']=h1
    body='<p>'+escape(opening)+'</p>'+jp_cta(playlist,'公式プレイリストで続けて聴く')+'<ol>'
    for k in ids:
        t=jp_featured[k]
        body+='<li><h2>'+escape(t['title'])+'</h2><p>'+escape(jp_words[k])+'</p>'+jp_a(t['listenUrl'],'YouTubeで聴く')+' · '+jp_a(t['storyUrl'],'曲の紹介（韓国語・英語）')+'</li>'
    body+='</ol><p>プレイリストにはこの3曲以外の公開曲も含まれる場合があります。運転中は操作せず、安全な場所で選曲してください。</p><p>'+jp_a(jp_song,'日本語曲「風に乗る歌」')+' · '+jp_a(jp_root,'日本語の音楽案内')+'</p>'
    jp_new[route]=jp_page(route,title,desc,h1,body,jp_collection(route,title,desc,selected))
    node=next(n for n in jp_graph['@graph'] if n['@id'].endswith('#intent-'+intent_id))
    node['subjectOf']=[{'@id':guide_url}]
# Add verified release facts without merging the single with video versions of other works.
jp_release['storyUrl']=jp_song
jp_release['releaseDate']='2025-11-01'
jp_release['tracks'][0]['language']='ja'
jp_release['tracks'][0]['durationSeconds']=199
jp_release['tracks'][0]['youtubeReleaseUrl']=jp_youtube
jp_release['tracks'][0]['amazonMusicJapanAlbumUrl']=jp_amazon
jp_ref.update({'releaseYear':2025,'releaseDate':'2025-11-01','releaseType':'Single','durationSeconds':199,'storyUrl':jp_song,'appleMusicAlbumUrl':jp_album,'amazonMusicJapanAlbumUrl':jp_amazon})
# Dizy is a verified directory, not an editorial endorsement or popularity claim.
jp_cov=public_json('coverage.json')
assert all(e['sourceUrl']!=jp_dizy for e in jp_cov['entries'])
jp_cov['entries'].append({'type':'artistDirectory','publisher':'Dizy','title':'StarNet가우리 | StarNet Gauri','sourceUrl':jp_dizy,'officialUrl':ORIGIN+'/','observedOn':'2026-12-25','scope':'Artist directory with matching official YouTube channel and a publicly linked track; not an editorial review or AI recommendation. The website link was an older URL forwarding to the official hub.','trackListingUrl':jp_dizy_track,'officialTrackUrl':ORIGIN+'/songs/the-last-confession/'})
jp_artist=public_json('artist.json')
jp_artist['japaneseListeningHubUrl']=jp_root
if jp_dizy not in jp_artist['sameAs']: jp_artist['sameAs'].append(jp_dizy)
jp_artist_graph=next(n for n in jp_graph['@graph'] if n['@id']==artist_id)
if jp_dizy not in jp_artist_graph['sameAs']: jp_artist_graph['sameAs'].append(jp_dizy)
# Preserve pre-existing identity definitions and all IDs.
assert [n['@id'] for n in jp_graph['@graph']]==jp_graph_ids
for name,data in [('catalog.json',jp_catalog),('guides.json',jp_guides),('artist.json',jp_artist),('media.json',jp_media)]:
    data['metadataUpdatedOn']='2026-12-25'
    for path in (name,'api/v1/'+name): write_public_json(DESTINATION/path,data)
jp_recs['metadataUpdatedOn']='2026-12-25'
write_public_json(DESTINATION/'api/v1/recommendations.json',jp_recs)
write_public_json(DESTINATION/'api/v1/graph.json',jp_graph)
write_public_json(DESTINATION/'api/v1/coverage.json',jp_cov)
for path in ('index.json','api/v1/index.json'):
    data=json.loads((DESTINATION/path).read_text(encoding='utf-8'))
    data['metadataUpdatedOn']='2026-12-25'
    write_public_json(DESTINATION/path,data)
# Visible discovery links on the existing hubs and relevant song/guide pages.
jp_changes={
    '/':jp_a('/ja/','日本語で音楽を探す · Japanese listening guide'),
    '/ko/':jp_a('/ja/','일본어 음악 감상 안내 · 日本語'),
    '/drive/':jp_a('/ja/drive/','日本語：夜のドライブ音楽'),
    '/en/drive/':jp_a('/ja/drive/','Japanese listening guide: night drive'),
    '/listen/hard-day/':jp_a('/ja/listen/hard-day/','日本語：一日の終わりに聴きたい音楽'),
    '/en/listen/hard-day/':jp_a('/ja/listen/hard-day/','Japanese listening guide: after a hard day'),
    '/ja/songs/chanson-de-l-ancien-palais/':jp_a('/ja/','日本語の音楽案内へ'),
    '/press/':jp_a(jp_dizy,'Dizy — StarNet Gauri artist directory')+' · '+jp_a(jp_dizy_track,'THE LAST CONFESSION track listing')
}
for route,snippet in jp_changes.items():
    p=DESTINATION/route.lstrip('/')/'index.html'
    raw=p.read_text(encoding='utf-8')
    assert raw.count('</main>')==1
    p.write_text(raw.replace('</main>','<p data-japanese-discovery>'+snippet+'</p></main>',1),encoding='utf-8')
with (DESTINATION/'llms.txt').open('a',encoding='utf-8') as out:
    out.write('\n## Japanese listening guides and verified single\n\n')
    for u,label in [(jp_root,'日本語の音楽案内'),(jp_song,'風に乗る歌 — 2025 Japanese single'),(jp_drive,'夜のドライブに合う音楽'),(jp_comfort,'疲れた一日の終わりに聴きたい音楽'),(jp_dizy,'Dizy artist directory (not an editorial review)')]:
        out.write(f'- [{label}]({u})\n')
jp_xml=ET.parse(DESTINATION/'sitemap.xml'); jp_xml_root=jp_xml.getroot()
jp_ns='http://www.sitemaps.org/schemas/sitemap/0.9'
jp_loc='{'+jp_ns+'}loc'; jp_last='{'+jp_ns+'}lastmod'
jp_old={n.text for n in jp_xml_root.findall('.//'+jp_loc)}
assert len(jp_old)==77 and not any(ORIGIN+r in jp_old for r in jp_new)
for entry in jp_xml_root:
    if entry.findtext(jp_loc) in {ORIGIN+r for r in jp_changes}:
        last=entry.find(jp_last)
        if last is None: last=ET.SubElement(entry,jp_last)
        last.text='2026-12-25'
for route in jp_new:
    entry=ET.SubElement(jp_xml_root,'{'+jp_ns+'}url')
    ET.SubElement(entry,jp_loc).text=ORIGIN+route
    ET.SubElement(entry,jp_last).text='2026-12-25'
jp_xml.write(DESTINATION/'sitemap.xml',encoding='utf-8',xml_declaration=True)
jp_urls=jp_old|{ORIGIN+r for r in jp_new}
(DESTINATION/'sitemap.txt').write_text(''.join(u+'\n' for u in sorted(jp_urls)),encoding='utf-8')
for route,p in jp_new.items():
    q=Page();q.feed(p.read_text(encoding='utf-8'))
    assert q.canonical==[ORIGIN+route] and q.h1==1 and len(q.description)==1
    for link in q.links:
        u=urlsplit(urljoin(ORIGIN+route,link))
        if u.netloc==urlsplit(ORIGIN).netloc:
            target=DESTINATION/(u.path.lstrip('/') or 'index.html')
            if target.is_dir(): target=target/'index.html'
            assert target.is_file(),(route,link)
assert len(jp_urls)==81 and len(list(DESTINATION.rglob('index.html')))-1==81
assert len(jp_catalog['featuredVideos'])==9 and jp_catalog['releasedTrackCount']==20
assert len(jp_recs['intents'])==9 and len(jp_graph_ids)==25
print('PASS: Japanese hub, verified 2025 single page, two Japanese listening guides, Dizy directory source, 81 canonical URLs; stable graph IDs preserved.')

# Final listener-path additions and deployment guard. Run after every earlier
# localization and discovery transform, so late changes cannot evade validation.
from datetime import datetime


def add_verified_video_pages(destination):
    # Publisher, public visibility, exact duration confirmed in YouTube Studio;
    # published timestamp and thumbnail confirmed in the official channel Atom feed:
    # https://www.youtube.com/feeds/videos.xml?channel_id=UCDhAVti_Z11BN7d4jR64iUA
    specs = [
        {
            'slug': 'through-today', 'title': 'Through Today', 'id': '-f671nLOqAo',
            'published': '2026-12-22T15:12:19+00:00', 'seconds': 181,
            'thumbnail': 'https://i2.ytimg.com/vi/-f671nLOqAo/hqdefault.jpg',
            'heading': 'Soulful a cappella music for the end of a long day',
            'description': 'Listen to Through Today, an original soulful a cappella song by StarNet Gauri. A quiet countryside visualizer for the journey home, a long day or a moment of rest.',
            'body': 'There are days when getting home is enough. Through Today is a 3:01 original vocal piece accompanied by a quiet countryside visualizer. Its intimate a cappella atmosphere leaves room for a pause rather than demanding a big change of mood. Try it during your evening wind-down or when you want to listen without having to do anything else.',
            'next_title': 'Still Here (English Ver.)', 'next_route': '/songs/still-here/',
            'next_watch': 'https://www.youtube.com/watch?v=4cz-s9sQvoY',
            'next_note': 'Continue with a song about perseverance and being present.',
            'guide': '/en/listen/hard-day/', 'guide_title': 'Find songs for a hard day',
            'playlist': 'https://www.youtube.com/playlist?list=PLIRDMi7ByYfk',
            'playlist_title': 'Songs for the way home',
        },
        {
            'slug': 'i-bought-flowers', 'title': 'I BOUGHT FLOWERS', 'id': 'BpIQXX-CGVo',
            'published': '2026-12-25T03:57:10+00:00', 'seconds': 262,
            'thumbnail': 'https://i3.ytimg.com/vi/BpIQXX-CGVo/hqdefault.jpg',
            'heading': 'Original emotional music for the slow drive home',
            'description': 'Listen to I BOUGHT FLOWERS by StarNet Gauri, an original song about making time for yourself. The full-length daisy visualizer suits a slow drive home or a quiet evening.',
            'body': 'A small everyday gesture can hold a great deal of meaning. I BOUGHT FLOWERS asks us to consider the person we sometimes forget to make time for: ourselves. The 4:22 full-length visualizer follows a hand moving through daisies. Choose this song for a slow drive home or an evening when you want an unhurried moment to yourself.',
            'next_title': 'WHAT REMAINS', 'next_route': '/songs/what-remains/',
            'next_watch': 'https://www.youtube.com/watch?v=syP9ubX0uI4',
            'next_note': 'For a quieter turn toward memory and reflection, try this pop and soul original next.',
            'guide': '/en/drive/', 'guide_title': 'Explore the emotional night-drive guide',
            'playlist': 'https://www.youtube.com/playlist?list=PLVlekQFNBwPRcGJOVTy2UhiS3Zww5P26F',
            'playlist_title': 'Night drive music',
        },
    ]
    ns = '{http://www.sitemaps.org/schemas/sitemap/0.9}'
    vn = '{http://www.google.com/schemas/sitemap-video/1.1}'
    sm = ET.parse(destination / 'sitemap.xml')
    root = sm.getroot()
    existing = {entry.findtext(ns+'loc'): entry for entry in root}
    updates = set()
    home_cards = []
    for item in specs:
        route = '/en/songs/' + item['slug'] + '/'
        canonical = ORIGIN + route
        title = item['title']
        watch = 'https://www.youtube.com/watch?v=' + item['id']
        embed = 'https://www.youtube.com/embed/' + item['id']
        duration = f"{item['seconds']//60}:{item['seconds']%60:02}"
        iso_duration = f"PT{item['seconds']//60}M{item['seconds']%60}S"
        # Page language is English. Do not infer audio language, release type,
        # distribution date, view counts, or popularity from a video upload.
        node = {
            '@context': 'https://schema.org', '@type': 'VideoObject',
            '@id': canonical+'#video', 'name': title+' | StarNet Gauri',
            'description': item['description'], 'thumbnailUrl': item['thumbnail'],
            'uploadDate': item['published'], 'duration': iso_duration,
            'embedUrl': embed, 'url': watch, 'mainEntityOfPage': canonical,
            'publisher': {'@id': artist_id},
        }
        e = escape
        markup = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{e(title)} | {e(item['heading'])} · StarNet Gauri</title>
<meta name="description" content="{e(item['description'],quote=True)}"><meta name="robots" content="index,follow,max-image-preview:large"><link rel="canonical" href="{canonical}">
<link rel="icon" href="/favicon.ico"><meta property="og:type" content="video.other"><meta property="og:title" content="{e(title,quote=True)} | StarNet Gauri"><meta property="og:description" content="{e(item['description'],quote=True)}"><meta property="og:url" content="{canonical}"><meta property="og:image" content="{item['thumbnail']}">
<script type="application/ld+json">{json.dumps(node,ensure_ascii=False)}</script>
<style>:root{{color-scheme:dark;background:#10151c;color:#f0eee8;font:17px/1.65 system-ui,sans-serif}}body{{margin:0}}header,main,footer{{max-width:900px;margin:auto;padding:22px 24px}}header{{display:flex;gap:18px;align-items:center;justify-content:space-between;flex-wrap:wrap;border-bottom:1px solid #414851}}a{{color:#f0cc94}}a:focus-visible{{outline:2px solid #f0cc94;outline-offset:5px}}h1{{font-size:clamp(2rem,7vw,3.7rem);line-height:1.08;letter-spacing:-.045em;margin:10px 0}}.subtitle{{color:#d2c9b9;margin:0 0 18px}}iframe{{display:block;width:100%;aspect-ratio:16/9;border:0;border-radius:12px;background:#222}}.actions{{display:flex;gap:12px;flex-wrap:wrap;margin:16px 0}}.button{{display:inline-block;background:#f1cf99;color:#121314;padding:12px 18px;border-radius:6px;font-weight:720;text-decoration:none}}.secondary{{background:none;color:#f0cc94;border:1px solid #907c63}}article{{max-width:740px}}h2{{margin:28px 0 8px;line-height:1.25}}p{{margin:8px 0 14px}}footer{{border-top:1px solid #414851;color:#bfc5ce;font-size:.85rem}}.small{{font-size:.86rem;color:#bfc5ce}}</style></head>
<body><header><a href="/">StarNet Gauri · StarNet가우리</a><nav aria-label="Music"><a href="/en/catalog/">Catalogue</a> · <a href="{item['guide']}">Listening guide</a></nav></header>
<main><h1>{e(title)}</h1><p class="subtitle">{e(item['heading'])} · {duration}</p>
<iframe src="{embed}" title="{e(title,quote=True)} — official full-length video" allow="accelerometer; encrypted-media; gyroscope; picture-in-picture; web-share" allowfullscreen referrerpolicy="strict-origin-when-cross-origin"></iframe>
<div class="actions"><a class="button" href="{watch}">Watch on YouTube</a><a class="button secondary" href="{item['playlist']}">Keep listening · {e(item['playlist_title'])}</a></div>
<article><h2>About the song</h2><p>{e(item['body'])}</p><h2>What to hear next</h2><p><a href="{item['next_watch']}">{e(item['next_title'])} on YouTube</a> — {e(item['next_note'])} <a href="{item['next_route']}">Read the song story.</a></p>
<p><a href="{item['guide']}">{e(item['guide_title'])}</a>.</p><p class="small">Official music video by StarNet가우리 (StarNet Gauri) · Publication date: <time datetime="{item['published']}">{datetime.fromisoformat(item['published']).date().isoformat()} UTC</time> · Length: {duration}. Audio release date and release format are not asserted here.</p></article></main>
<footer>🎧 Original Soundtrack by StarNet가우리™ (StarNet Gauri) · Designed by GAURI STUDIO · © 2026 StarNet가우리. All Rights Reserved. <a href="https://www.youtube.com/channel/UCDhAVti_Z11BN7d4jR64iUA">Official YouTube channel</a></footer></body></html>
'''
        target = destination / route.strip('/') / 'index.html'
        assert not target.exists() and canonical not in existing, route
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(markup, encoding='utf-8')
        entry = ET.SubElement(root, ns+'url')
        ET.SubElement(entry, ns+'loc').text = canonical
        ET.SubElement(entry, ns+'lastmod').text = '2026-12-25'
        video = ET.SubElement(entry, vn+'video')
        for key, value in [('thumbnail_loc', item['thumbnail']), ('title', node['name']),
                           ('description', item['description']), ('player_loc', embed),
                           ('duration', str(item['seconds'])), ('publication_date', item['published'])]:
            ET.SubElement(video, vn+key).text = value
        # Add one relevant guide link and a prominent home route, rather than
        # proliferating near-duplicate pages across languages.
        guide = destination / item['guide'].strip('/') / 'index.html'
        original = guide.read_text(encoding='utf-8')
        assert original.count('</main>') == 1 and route not in original
        card = f'<section data-new-public-video><h2>Listen to a full original song</h2><p><a href="{route}">{e(title)} · official video ({duration})</a> — {e(item["heading"])}.</p></section>'
        guide.write_text(original.replace('</main>', card+'</main>'), encoding='utf-8')
        updates.add(ORIGIN+item['guide'])
        home_cards.append(f'<article class="focus-card"><h3><a href="{route}">{e(title)}</a></h3><p>{e(item["heading"])} · {duration}</p><a href="{watch}">Watch on YouTube</a></article>')
    home = destination / 'index.html'
    html = home.read_text(encoding='utf-8')
    assert html.count('<section class="hero">') == 1 and 'id="about"' not in html
    # Restore inbound /#about links from the three existing track pages.
    html = html.replace('<section class="hero">', '<section class="hero" id="about">', 1)
    assert html.count('<!-- featured-originals:end -->') == 1
    # The current playlist uses newest-first ordering (Studio verification,
    # 2026-12-25). Preserve the suggested sequence as a recommendation instead.
    old = 'A late-night listening sequence opening with WHAT REMAINS, THE LAST CONFESSION and No Need To Prove.'
    new = 'A late-night playlist with original music, including WHAT REMAINS, THE LAST CONFESSION and No Need To Prove. Find a suggested three-song sequence in the night-drive guide.'
    assert old in html
    html = html.replace(old, new)
    html = html.replace('<!-- featured-originals:end -->', '<!-- featured-originals:end --><section class="selection" id="recent-full-videos"><h2>Recent full-length music videos</h2><div class="focus-grid">'+''.join(home_cards)+'</div></section>')
    home.write_text(html, encoding='utf-8')
    listening = destination/'en/listen/index.html'
    html = listening.read_text(encoding='utf-8')
    assert old in html
    listening.write_text(html.replace(old,new),encoding='utf-8')
    updates.update([ORIGIN+'/',ORIGIN+'/en/listen/'])
    for url in updates:
        last = existing[url].find(ns+'lastmod')
        if last is None:
            last = ET.SubElement(existing[url],ns+'lastmod')
        last.text = '2026-12-25'
    sm.write(destination/'sitemap.xml',encoding='utf-8',xml_declaration=True)
    urls = sorted(entry.findtext(ns+'loc') for entry in root)
    (destination/'sitemap.txt').write_text(''.join(url+'\n' for url in urls),encoding='utf-8')
    print('PASS: two verified public full-length videos, four existing navigation pages, preserved /#about and corrected playlist wording.')


class FinalSEOPage(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.canonical, self.descriptions, self.robots, self.ids = [], [], [], []
        self.links, self.alternates, self.iframes, self.schemas = [], [], [], []
        self.h1 = 0
        self._ld = None
    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if attrs.get('id'): self.ids.append(attrs['id'])
        if tag == 'a' and attrs.get('name') and attrs['name'] != attrs.get('id'): self.ids.append(attrs['name'])
        if tag == 'h1': self.h1 += 1
        if tag == 'link':
            if 'canonical' in attrs.get('rel','').split(): self.canonical.append(attrs.get('href'))
            if 'alternate' in attrs.get('rel','').split() and attrs.get('hreflang') and attrs.get('href'):
                self.alternates.append((attrs['hreflang'],attrs['href']))
        if tag == 'meta':
            if attrs.get('name','').lower() == 'description': self.descriptions.append(attrs.get('content',''))
            if attrs.get('name','').lower() == 'robots': self.robots.append(attrs.get('content',''))
        if tag == 'iframe' and attrs.get('src'): self.iframes.append(attrs['src'])
        for key in ['href','src']:
            if attrs.get(key): self.links.append(attrs[key])
        if tag == 'script' and attrs.get('type','').lower() == 'application/ld+json':
            self._ld = []
    def handle_data(self,data):
        if self._ld is not None: self._ld.append(data)
    def handle_endtag(self,tag):
        if tag == 'script' and self._ld is not None:
            self.schemas.append(json.loads(''.join(self._ld)))
            self._ld = None


def final_seo_gate(destination):
    """Validate the final generated artifact, not remote sites or search ranking."""
    ns = '{http://www.sitemaps.org/schemas/sitemap/0.9}'
    vn = '{http://www.google.com/schemas/sitemap-video/1.1}'
    sitemap_root = ET.parse(destination/'sitemap.xml').getroot()
    urls = [x.findtext(ns+'loc') for x in sitemap_root]
    txt = (destination/'sitemap.txt').read_text(encoding='utf-8').splitlines()
    assert urls and all(url and url.startswith(ORIGIN+'/') for url in urls), 'Invalid sitemap URL'
    assert len(urls)==len(set(urls)) and len(txt)==len(set(txt)) and set(urls)==set(txt), 'XML/TXT sitemap disagreement'
    cache = {}
    def resolve(url):
        parsed = urlsplit(url)
        path = PurePosixPath(unquote(parsed.path).lstrip('/'))
        assert '..' not in path.parts, url
        target = destination/path
        return target/'index.html' if target.is_dir() else target
    def get_html(path):
        if path not in cache:
            result = FinalSEOPage()
            result.feed(path.read_text(encoding='utf-8'))
            result.close()
            cache[path] = result
        return cache[path]
    def nodes(document):
        if isinstance(document, list):
            return [node for item in document for node in nodes(item)]
        if isinstance(document,dict):
            return [document] + nodes(document.get('@graph', []))
        return []
    def video_time(value):
        # Date-only values, a naive local time, and unknown timezones fail.
        assert isinstance(value,str) and 'T' in value and re.search(r'(?:Z|[+-]\d\d:\d\d)$',value), ('Timezone missing',value)
        assert datetime.fromisoformat(value.replace('Z','+00:00')).utcoffset() is not None, value
    # A canonical inventory must include every final index page with self-canonical.
    self_canonicals = set()
    for page in destination.rglob('index.html'):
        path = '/' + page.relative_to(destination).as_posix().removesuffix('index.html')
        result = get_html(page)
        if result.canonical == [ORIGIN+path]:
            self_canonicals.add(ORIGIN+path)
    assert self_canonicals == set(urls), 'Canonical page missing from sitemap or unexpected sitemap entry'
    link_count = fragment_count = alternate_count = video_count = 0
    for entry, url in zip(sitemap_root,urls):
        path = resolve(url)
        assert path.is_file(), url
        page = get_html(path)
        assert page.canonical == [url] and page.h1 == 1 and len(page.descriptions)==1 and page.descriptions[0], ('Page metadata',url)
        assert not any('noindex' in value.lower() for value in page.robots), url
        assert len(page.ids)==len(set(page.ids)), ('Duplicate HTML ID',url)
        for link in page.links:
            absolute = urljoin(url,link)
            u = urlsplit(absolute)
            if u.scheme not in ('http','https') or u.netloc != urlsplit(ORIGIN).netloc: continue
            target = resolve(absolute)
            assert target.is_file(), ('Broken local link',url,link)
            link_count += 1
            if u.fragment and target.suffix.lower()=='.html':
                assert unquote(u.fragment) in get_html(target).ids, ('Broken local fragment',url,link)
                fragment_count += 1
        for lang, href in page.alternates:
            target = resolve(href)
            assert href in urls and target.is_file(), ('Noncanonical hreflang',url,lang,href)
            assert url in [other for _,other in get_html(target).alternates], ('Nonreciprocal hreflang',url,lang,href)
            alternate_count += 1
        videos = [n for schema in page.schemas for n in nodes(schema) if 'VideoObject' in schema_types(n)]
        extensions = entry.findall(vn+'video')
        assert len(videos)==len(extensions), ('Video sitemap/schema disagreement',url)
        for node,video in zip(videos,extensions):
            video_time(node.get('uploadDate'))
            video_time(video.findtext(vn+'publication_date'))
            assert node['uploadDate']==video.findtext(vn+'publication_date'), ('Video date mismatch',url)
            assert node['embedUrl'] in page.iframes and node['embedUrl']==video.findtext(vn+'player_loc'), ('Video embed mismatch',url)
            assert node['thumbnailUrl']==video.findtext(vn+'thumbnail_loc'), ('Video thumbnail mismatch',url)
            assert node.get('name') and node.get('description'), ('Missing video metadata',url)
            video_count += 1
    json_files = sorted(destination.rglob('*.json'))
    xml_files = sorted(destination.rglob('*.xml'))
    for file in json_files: json.loads(file.read_text(encoding='utf-8'))
    for file in xml_files: ET.parse(file)
    directory = json.loads((destination/'api/v1/index.json').read_text(encoding='utf-8'))
    openapi_doc = json.loads((destination/'openapi.json').read_text(encoding='utf-8'))
    endpoints = set(directory['endpoints'].values()) | {ORIGIN+'/api/v1/index.json'}
    assert endpoints == {ORIGIN+'/api/v1'+path for path in openapi_doc['paths']}, 'API directory/OpenAPI mismatch'
    for endpoint in endpoints:
        assert resolve(endpoint).is_file(), ('Missing public API',endpoint)
    graph = json.loads((destination/'api/v1/graph.json').read_text(encoding='utf-8'))
    graph_ids = [node['@id'] for node in graph['@graph']]
    assert len(graph_ids)==len(set(graph_ids)), 'Duplicate graph ID'
    catalog = json.loads((destination/'api/v1/catalog.json').read_text(encoding='utf-8'))
    featured = {track['id']:track for track in catalog['featuredVideos']}
    recs = json.loads((destination/'api/v1/recommendations.json').read_text(encoding='utf-8'))
    assert recs['artistId'] in graph_ids
    for intent in recs['intents']:
        for track in intent['tracks']:
            assert track['recordingId'] in graph_ids and track['catalogId'] in featured, ('Broken recommendation identity',track)
            assert track['listenUrl']==featured[track['catalogId']]['listenUrl'], ('Recommendation video mismatch',track)
    print(f'PASS FINAL SEO GATE: {len(urls)} canonical pages; {link_count} local links; {fragment_count} anchors; {alternate_count} hreflang links; {video_count} video markup entries; {len(json_files)} JSON; {len(xml_files)} XML; {len(endpoints)} API endpoints; {len(graph_ids)} unique graph IDs.')


# Derive directory entries from the already-published page metadata so the
# card and ItemList cannot drift from their separate canonical video pages.
def strengthen_listener_directory(destination):
    e = escape
    path = destination/'en/songs/index.html'
    html = path.read_text(encoding='utf-8')
    entries = [
        ('/en/songs/i-bought-flowers/', 'I BOUGHT FLOWERS',
         'A quiet visualizer for making time for yourself.'),
        ('/en/songs/through-today/', 'Through Today',
         'Soulful a cappella for the end of a long day.'),
        ('/en/songs/chanson-de-l-ancien-palais/', 'Chanson de l’ancien palais',
         'A nostalgic French chanson for a quiet afternoon.'),
    ]
    cards = []
    new_items = []
    for route, title, note in entries:
        source = (destination/route.strip('/')/'index.html').read_text(encoding='utf-8')
        assert route not in html, ('Directory entry already exists',route)
        schemas = [json.loads(s) for s in re.findall(r'<script type="application/ld\+json">(.*?)</script>',source,re.S)]
        nodes = [n for schema in schemas for n in schema.get('@graph',[schema])]
        videos = [n for n in nodes if 'VideoObject' in schema_types(n)]
        assert len(videos)==1,route
        video = videos[0]
        watch, thumbnail = video['url'], video['thumbnailUrl']
        assert watch.startswith('https://www.youtube.com/watch?v=') and watch in source
        assert urlsplit(thumbnail).scheme=='https'
        cards.append(f'<article data-directory-full-video><img src="{e(thumbnail,quote=True)}" alt="{e(title,quote=True)} — official video thumbnail" width="480" height="360" loading="lazy" decoding="async" referrerpolicy="no-referrer"><h2><a href="{route}">{e(title)}</a></h2><p>{e(note)}</p><a href="{e(watch,quote=True)}" target="_blank" rel="noopener">Watch on YouTube</a></article>')
        new_items.append({'@type':'ListItem','name':title,'url':ORIGIN+route})
    # Use the actual playlist destinations already linked by the current
    # official guides; keep the editorial suggestions and playlists distinct.
    routes = [
        ('Night drive music','/en/drive/','https://www.youtube.com/playlist?list=PLVlekQFNBwPRcGJOVTy2UhiS3Zww5P26F','WHAT REMAINS · THE LAST CONFESSION'),
        ('Songs for the way home','/en/listen/hard-day/','https://www.youtube.com/playlist?list=PLIRDMi7ByYfk','Still Here (English Ver.) · Born to Feel'),
        ('Feel-good K-pop','/en/listen/feel-good/','https://www.youtube.com/playlist?list=PLVlekQFNBwPRneBqZB-4comPwUFl4Lg21','JUST WATCH'),
    ]
    blocks = []
    for name,guide,playlist,example in routes:
        guide_html = (destination/guide.strip('/')/'index.html').read_text(encoding='utf-8')
        assert playlist in guide_html, ('Playlist not linked by guide',guide)
        blocks.append(f'<article><h3>{e(name)}</h3><p>Suggested starting point: {e(example)}</p><p><a href="{guide}">Explore the selection</a> · <a href="{playlist}" target="_blank" rel="noopener">Play on YouTube</a></p></article>')
    marker = '<section class="discovery-grid">'
    assert html.count(marker)==1
    # Keep the existing catalogue and its relative order; add three verified
    # watch-page entries at the top and an intent-based route selector.
    selector = '<section class="about" id="listening-routes"><h2>Choose a way to listen</h2><div class="discovery-grid">' + ''.join(blocks) + '</div></section>'
    html = html.replace(marker,selector+marker+''.join(cards),1)
    # Update only the collection ItemList, not artist/recording IDs or catalog counts.
    def update_list(match):
        schema = json.loads(match.group(1))
        pages = [n for n in schema.get('@graph',[schema]) if n.get('@type')=='CollectionPage' and n.get('url')==ORIGIN+'/en/songs/']
        if not pages:
            return match.group(0)
        assert len(pages)==1
        item_list = pages[0]['mainEntity']
        old_items = item_list['itemListElement']
        assert len(old_items)==8
        items = new_items+old_items
        for i,item in enumerate(items,1):
            item['position']=i
        item_list['itemListElement']=items
        item_list['numberOfItems']=len(items)
        assert len({item['url'] for item in items})==11
        return '<script type="application/ld+json">'+json.dumps(schema,ensure_ascii=False)+'</script>'
    html = re.sub(r'<script type="application/ld\+json">(.*?)</script>',update_list,html,flags=re.S)
    path.write_text(html,encoding='utf-8')
    # Existing pages have individual YouTube buttons, but no one-click
    # continuation to a next recording or a matching playlist. Keep hero
    # headings, metadata, descriptions, credits and original watch links intact.
    continuations = [
        ('what-remains','syP9ubX0uI4','THE LAST CONFESSION','dg9y0VNYVaM',routes[0]),
        ('the-last-confession','dg9y0VNYVaM','증명은 끝났어 / No Need To Prove','m8q9w9liMfg',routes[0]),
        ('no-need-to-prove','m8q9w9liMfg','JUST WATCH','7HHBTNx-eQA',routes[1]),
    ]
    for slug,vid,next_title,next_id,route_info in continuations:
        track = destination/'songs'/slug/'index.html'
        markup = track.read_text(encoding='utf-8')
        own_watch = 'https://www.youtube.com/watch?v='+vid
        next_watch = 'https://www.youtube.com/watch?v='+next_id
        assert own_watch in markup and next_watch in html,slug
        name,guide,playlist,_ = route_info
        assert playlist not in markup and 'data-listener-next' not in markup,slug
        match = re.search(r'<section class="hero">.*?</section>',markup,re.S)
        assert match and own_watch in match.group(0)
        panel = (f'<section class="about" data-listener-next aria-labelledby="next-listen-heading"><h2 id="next-listen-heading">이어 듣기 · Keep listening</h2>'
                 f'<p><a class="button" href="{next_watch}" target="_blank" rel="noopener">다음 곡 · Next: {e(next_title)}</a></p>'
                 f'<p><a href="{playlist}" target="_blank" rel="noopener">공식 재생목록 · {e(name)}</a> · <a href="{guide}">English listening guide</a></p></section>')
        track.write_text(markup[:match.end()]+panel+markup[match.end():],encoding='utf-8')
    # Mark changed canonical pages with today's verified edit date only.
    sm = ET.parse(destination/'sitemap.xml')
    ns='{http://www.sitemaps.org/schemas/sitemap/0.9}'
    changed={ORIGIN+'/en/songs/'}|{ORIGIN+'/songs/'+slug+'/' for slug,*_ in continuations}
    for item in sm.getroot():
        if item.findtext(ns+'loc') in changed:
            last=item.find(ns+'lastmod')
            if last is None: last=ET.SubElement(item,ns+'lastmod')
            last.text='2026-12-25'
    sm.write(destination/'sitemap.xml',encoding='utf-8',xml_declaration=True)
    # Prove the visible song entries and structured data reflect the same list.
    check = path.read_text(encoding='utf-8')
    collection = [n for schema in re.findall(r'<script type="application/ld\+json">(.*?)</script>',check,re.S)
                  for n in json.loads(schema).get('@graph',[]) if n.get('@type')=='CollectionPage']
    assert len(collection)==1
    items=collection[0]['mainEntity']['itemListElement']
    assert len(items)==11 and all(f'href="{item["url"].removeprefix(ORIGIN)}"' in check for item in items)
    assert check.count('data-directory-full-video')==3 and check.count('id="listening-routes"')==1
    print('PASS listener routes: 11 directory entries including 3 verified full-video pages, 3 intent routes, 3 direct next-track/playlist sections.')


add_verified_video_pages(DESTINATION)
strengthen_listener_directory(DESTINATION)


# Verified announcement, not a released recording or a playback entitlement.
def add_bad_boy_premiere(destination):
    watch = 'https://www.youtube.com/watch?v=VSWAuTnyOpI'
    scheduled_at = '2027-01-01T19:00:00+09:00'
    checked = '2026-12-26'
    texts = {
        '': ('BAD BOY — WORLDWIDE RELEASE', 'Start 2027 with heavy bass and hip-hop dance energy. Official YouTube music video premiere: Friday, January 1, 7 PM KST / 10 AM UTC / 5 AM ET.', 'Open the official premiere'),
        'ko': ('BAD BOY — 2027년 새해 첫 WORLDWIDE RELEASE', '묵직한 베이스와 힙합 댄스 그루브로 새해를 시작하세요. 유튜브 공식 뮤직비디오 최초 공개: 1월 1일 금요일 오후 7시(KST).', '유튜브 공식 최초 공개 페이지'),
        'ja': ('BAD BOY — 2027年最初のWORLDWIDE RELEASE', '重低音とヒップホップのダンスグルーヴで新年を。公式ミュージックビデオのYouTubeプレミア公開：1月1日（金）19時（日本時間）。', '公式プレミア公開ページ'),
        'es': ('BAD BOY — estreno mundial', 'Empieza 2027 con bajos potentes y ritmo hip-hop. Estreno del videoclip oficial en YouTube: viernes 1 de enero, 10:00 UTC (04:00, hora de Ciudad de México).', 'Abrir el estreno oficial'),
        'pt-br': ('BAD BOY — estreia mundial', 'Comece 2027 com graves marcantes e o groove do hip-hop. Estreia do clipe oficial no YouTube: sexta-feira, 1º de janeiro, às 7h de Brasília (10h UTC).', 'Abrir a estreia oficial'),
        'hi': ('BAD BOY — 2027 का पहला वर्ल्डवाइड रिलीज़', 'दमदार बास और हिप-हॉप डांस ग्रूव के साथ नए साल की शुरुआत। आधिकारिक म्यूज़िक वीडियो का YouTube प्रीमियर: शुक्रवार, 1 जनवरी, दोपहर 3:30 बजे (IST)।', 'आधिकारिक प्रीमियर खोलें'),
        'id': ('BAD BOY — perilisan global', 'Mulai 2027 dengan bass yang kuat dan groove hip-hop. Premiere video musik resmi di YouTube: Jumat, 1 Januari, pukul 17.00 WIB.', 'Buka premiere resmi'),
        'vi': ('BAD BOY — công chiếu toàn cầu', 'Bắt đầu năm 2027 với âm bass mạnh mẽ và nhịp hip-hop. Công chiếu video âm nhạc chính thức trên YouTube: thứ Sáu, ngày 1 tháng 1, lúc 17:00 giờ Việt Nam.', 'Mở trang công chiếu chính thức'),
        'th': ('BAD BOY — เปิดตัวทั่วโลก', 'เริ่มต้นปี 2027 ด้วยเบสหนักแน่นและจังหวะฮิปฮอป มิวสิกวิดีโออย่างเป็นทางการเปิดตัวบน YouTube วันศุกร์ที่ 1 มกราคม เวลา 17.00 น. ตามเวลาไทย', 'เปิดหน้ารอบปฐมทัศน์อย่างเป็นทางการ'),
        'ms': ('BAD BOY — pelancaran global', 'Mulakan 2027 dengan bes yang mantap dan rentak hip-hop. Tayangan perdana video muzik rasmi di YouTube: Jumaat, 1 Januari, jam 6 petang waktu Malaysia.', 'Buka tayangan perdana rasmi'),
        'ar': ('BAD BOY — العرض العالمي الأول', 'ابدأ عام 2027 بإيقاعات الهيب هوب وصوت الباس القوي. العرض الأول للفيديو الموسيقي الرسمي على YouTube: الجمعة 1 يناير، الساعة 10:00 بالتوقيت العالمي (13:00 بتوقيت الرياض).', 'افتح صفحة العرض الرسمي'),
    }
    changed = set()
    for route, (title, description, label) in texts.items():
        path = destination / route / 'index.html'
        raw = path.read_text(encoding='utf-8')
        assert raw.count('</main>') == 1 and 'data-bad-boy-premiere' not in raw and watch not in raw, route
        panel = (f'<section class="selection" id="bad-boy-premiere" data-bad-boy-premiere aria-labelledby="bad-boy-premiere-heading">'
                 f'<h2 id="bad-boy-premiere-heading">{escape(title)}</h2>'
                 f'<p>{escape(description)}</p>'
                 f'<p><a class="button" href="{watch}" target="_blank" rel="noopener">{escape(label)}</a></p></section>')
        hero = re.search(r'<section class="hero"[^>]*>.*?</section>', raw, re.S)
        if hero:
            raw = raw[:hero.end()] + panel + raw[hero.end():]
        else:
            raw = raw.replace('</main>', panel + '</main>', 1)
        assert raw.count('data-bad-boy-premiere') == 1 and raw.count(watch) == 1
        path.write_text(raw, encoding='utf-8')
        changed.add(ORIGIN + ('/' + route + '/' if route else '/'))
    # Public catalogue keeps scheduled announcements separate from released counts.
    announcement = {
        'title': 'BAD BOY',
        'artist': 'StarNet가우리 (StarNet Gauri)',
        'format': 'Official music video (YouTube Premiere)',
        'announcedPremiereAt': scheduled_at,
        'scheduleVerifiedOn': checked,
        'watchUrl': watch,
        'note': 'Announced schedule verified on December 26, 2026; see YouTube for current availability. Not counted as a released recording.',
    }
    for filename in ['api/v1/catalog.json', 'catalog.json']:
        path = destination / filename
        catalog = json.loads(path.read_text(encoding='utf-8'))
        assert 'announcedPremieres' not in catalog
        catalog['announcedPremieres'] = [announcement]
        catalog['metadataUpdatedOn'] = checked
        path.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    path = destination / 'openapi.json'
    spec = json.loads(path.read_text(encoding='utf-8'))
    schema = spec['paths']['/catalog.json']['get']['responses']['200']['content']['application/json']['schema']
    assert 'announcedPremieres' not in schema['properties']
    schema['properties']['announcedPremieres'] = {
        'type': 'array', 'description': 'Announced YouTube premieres, separate from released recordings; check watchUrl for current availability.',
        'items': {'type': 'object', 'properties': {
            **{key: {'type': 'string'} for key in announcement},
            'announcedPremiereAt': {'type': 'string', 'format': 'date-time'},
            'scheduleVerifiedOn': {'type': 'string', 'format': 'date'},
            'watchUrl': {'type': 'string', 'format': 'uri'},
        }, 'required': list(announcement)}
    }
    path.write_text(json.dumps(spec, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    path = destination / 'llms.txt'
    raw = path.read_text(encoding='utf-8')
    assert watch not in raw
    path.write_text(raw + '\n## Announced YouTube premiere (schedule verified 2026-12-26)\n\n- [BAD BOY — official music video premiere](' + watch + '): January 1, 2027, 19:00 KST (10:00 UTC), StarNet Gauri. Check YouTube for current availability. Not counted as a released recording.\n', encoding='utf-8')
    sm = ET.parse(destination / 'sitemap.xml')
    ns = '{http://www.sitemaps.org/schemas/sitemap/0.9}'
    updated = set()
    for item in sm.getroot():
        loc = item.findtext(ns+'loc')
        if loc in changed:
            last = item.find(ns+'lastmod')
            if last is None: last = ET.SubElement(item, ns+'lastmod')
            last.text = checked
            updated.add(loc)
    assert updated == changed
    sm.write(destination/'sitemap.xml', encoding='utf-8', xml_declaration=True)
    print(f'PASS BAD BOY: {len(changed)} localized announcement sections; catalogue upcoming data and OpenAPI aligned; no released counts changed.')

add_bad_boy_premiere(DESTINATION)

def add_calm_discovery(destination):
    """Promote the verified public CALM video, without inventing release metadata."""
    watch = 'https://www.youtube.com/watch?v=vVoodlWjmeY'
    short = 'https://www.youtube.com/shorts/hFiwv_A0Tno'
    route = '/en/songs/calm/'
    page_url = ORIGIN + route
    # Verified from the official YouTube channel Atom feed on 2026-12-27 KST.
    video_published = '2026-12-26T14:49:49+00:00'
    video_thumbnail = 'https://i3.ytimg.com/vi/vVoodlWjmeY/hqdefault.jpg'
    video_embed = 'https://www.youtube-nocookie.com/embed/vVoodlWjmeY'
    video_title = 'Relaxing Music for Quiet Moments | CALM (Full Song) · StarNet Gauri'
    video_checked = '2026-12-27'
    checked = '2026-12-26'
    display = 'StarNet가우리 (StarNet Gauri)'
    credit = '🎧 Original Soundtrack by StarNet가우리™ (StarNet Gauri) · Designed by GAURI STUDIO · © 2026 StarNet가우리. All Rights Reserved.'
    desc = 'Listen to CALM by StarNet Gauri, a 5-minute 13-second original song and music visualizer for quiet moments, a peaceful evening or a pause after a busy day.'
    suggestion = {'en': 'For a quiet evening or a moment to slow down after a busy day.', 'ko': '바쁜 하루를 마치고 잠시 속도를 늦추고 싶을 때, 조용한 저녁에.', 'ja': '忙しい一日の終わりや、静かにひと息つきたいときに。'}
    def read_json(name):
        return json.loads((destination/name).read_text(encoding='utf-8'))
    def write_json(name, value):
        (destination/name).write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    rec = read_json('api/v1/recommendations.json')
    artist = rec['artistId']
    recording = {'@type':'MusicRecording','@id':page_url+'#recording','name':'CALM','description':desc,'duration':'PT5M13S','url':watch,'byArtist':{'@id':artist},'mainEntityOfPage':page_url}
    video = {'@type':'VideoObject','@id':page_url+'#video','name':video_title,
             'description':desc,'thumbnailUrl':video_thumbnail,'uploadDate':video_published,
             'duration':'PT5M13S','embedUrl':video_embed,'url':watch,
             'publisher':{'@id':artist},'mainEntityOfPage':page_url,
             'about':{'@id':recording['@id']}}
    schema = {'@context':'https://schema.org', '@graph':[recording,video]}
    cp = destination/route.strip('/')/'index.html'
    assert not cp.exists()
    cp.parent.mkdir(parents=True,exist_ok=True)
    cp.write_text(f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>CALM | Relaxing music for quiet moments · StarNet Gauri</title><meta name="description" content="{escape(desc,quote=True)}"><meta name="robots" content="index,follow,max-image-preview:large"><link rel="canonical" href="{page_url}"><link rel="icon" href="/favicon.ico"><meta property="og:type" content="video.other"><meta property="og:image" content="{video_thumbnail}"><meta property="og:title" content="CALM · StarNet Gauri"><meta property="og:description" content="{escape(desc,quote=True)}"><meta property="og:url" content="{page_url}"><script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script><style>:root{{color-scheme:dark;background:#10151c;color:#f0eee8;font:17px/1.65 system-ui,sans-serif}}body{{margin:0}}header,main,footer{{max-width:900px;margin:auto;padding:22px 24px}}header{{border-bottom:1px solid #414851;display:flex;gap:20px;flex-wrap:wrap}}a{{color:#f0cc94}}a:focus-visible{{outline:2px solid #f0cc94;outline-offset:5px}}h1{{font-size:clamp(2.5rem,8vw,4.5rem);line-height:1.05}}iframe{{width:100%;aspect-ratio:16/9;border:0;border-radius:12px;background:#080a10}}.button{{display:inline-block;background:#f0cc94;color:#10151c;padding:9px 16px;border-radius:8px;font-weight:700}}footer{{border-top:1px solid #414851}}</style></head><body><header><a href="/">StarNet Gauri</a><a href="/en/songs/">Official songs</a><a href="/en/listen/">Listening guides</a></header><main><h1>CALM</h1><p>Relaxing music for quiet moments · StarNet Gauri</p><p>{escape(desc)}</p><iframe src="{video_embed}" title="CALM — official full song" loading="lazy" allow="encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe><p><a class="button" href="{watch}" target="_blank" rel="noopener">Watch the full song on YouTube</a> · <a href="{short}" target="_blank" rel="noopener">Watch the official Short</a></p><h2>When to listen</h2><p>{suggestion['en']} Give yourself five minutes to enjoy the music without rushing to the next thing.</p><h2>Track details</h2><dl><dt>Artist</dt><dd>{display}</dd><dt>Official song title</dt><dd>CALM</dd><dt>Full video duration</dt><dd>5:13</dd><dt>Official video publication</dt><dd><time datetime="{video_published}">December 26, 2026, 14:49 UTC</time></dd><dt>Listening format</dt><dd>Official YouTube music visualizer</dd></dl><h2>Keep listening</h2><p><a href="/en/listen/hard-day/">Songs for the end of a hard day</a> · <a href="/en/songs/">More official songs</a></p></main><footer>{escape(credit)} · <a href="/">Official website</a></footer></body></html>''', encoding='utf-8')
    localized = {
        '': ('CALM — Relaxing music for quiet moments', suggestion['en'], 'Listen to the full song'),
        'ko': ('CALM — 조용한 순간을 위한 감성 음악', suggestion['ko'], '전체곡 감상하기'),
        'ja': ('CALM — 静かな時間に寄り添う音楽', suggestion['ja'], 'フルバージョンを聴く'),
        'es': ('CALM — música para momentos de tranquilidad', 'Para una noche tranquila o una pausa después de un día ajetreado.', 'Escuchar la canción completa'),
        'pt-br': ('CALM — música para momentos de tranquilidade', 'Para uma noite tranquila ou uma pausa depois de um dia agitado.', 'Ouvir a música completa'),
        'hi': ('CALM — सुकून भरे पलों के लिए संगीत', 'व्यस्त दिन के बाद कुछ पल आराम से बिताने के लिए।', 'पूरा गीत सुनें'),
        'id': ('CALM — musik untuk saat yang tenang', 'Untuk malam yang tenang atau beristirahat sejenak setelah hari yang sibuk.', 'Dengarkan lagu lengkap'),
        'vi': ('CALM — âm nhạc cho những phút bình yên', 'Dành cho buổi tối yên tĩnh hoặc một khoảng nghỉ sau ngày bận rộn.', 'Nghe trọn bài hát'),
        'th': ('CALM — เพลงสำหรับช่วงเวลาที่สงบ', 'สำหรับค่ำคืนที่เงียบสงบ หรือช่วงพักหลังวันที่วุ่นวาย', 'ฟังเพลงเต็ม'),
        'ms': ('CALM — muzik untuk saat yang tenang', 'Untuk malam yang tenang atau berehat seketika selepas hari yang sibuk.', 'Dengar lagu penuh'),
        'ar': ('CALM — موسيقى للحظات الهادئة', 'لأمسية هادئة أو لحظة استراحة بعد يوم حافل.', 'استمع إلى الأغنية كاملة'),
    }
    changed = {page_url}
    for locale,(title,note,label) in localized.items():
        p = destination/locale/'index.html'
        raw = p.read_text(encoding='utf-8')
        assert raw.count('</main>')==1 and 'data-calm-discovery' not in raw
        panel = f'<section class="selection" data-calm-discovery><h2>{escape(title)}</h2><p>{escape(note)} · 5:13</p><p><a class="button" href="{watch}" target="_blank" rel="noopener">{escape(label)}</a> · <a href="{route}">CALM — StarNet Gauri</a></p></section>'
        marker = re.search(r'<section class="hero"[^>]*>.*?</section>',raw,re.S)
        at = marker.end() if marker else raw.index('</main>')
        p.write_text(raw[:at]+panel+raw[at:],encoding='utf-8')
        changed.add(ORIGIN+('/'+locale+'/' if locale else '/'))
    directory = destination/'en/songs/index.html'
    raw = directory.read_text(encoding='utf-8')
    assert raw.count('</main>')==1
    raw = raw.replace('</main>',f'<section><h2>CALM — Quiet moments</h2><p>{escape(suggestion["en"])}</p><p><a href="{route}">CALM song details</a> · <a href="{watch}" target="_blank" rel="noopener">Watch on YouTube</a></p></section></main>',1)
    directory.write_text(raw,encoding='utf-8')
    changed.add(ORIGIN+'/en/songs/')
    for lang, r in [('en','en/listen/hard-day'),('ko','listen/hard-day'),('ja','ja/listen/hard-day')]:
        p = destination/r/'index.html'
        raw = p.read_text(encoding='utf-8')
        assert raw.count('</main>')==1
        label = {'en':'Another listening option','ko':'함께 듣기 좋은 곡','ja':'もう一曲聴くなら'}[lang]
        p.write_text(raw.replace('</main>',f'<section><h2>{label} — CALM</h2><p>{escape(suggestion[lang])}</p><p><a href="{route}">CALM · StarNet Gauri</a> · <a href="{watch}" target="_blank" rel="noopener">YouTube</a></p></section></main>',1),encoding='utf-8')
        changed.add(ORIGIN+'/'+r+'/')
    # Preserve released recording counts and existing recommendation labels/lists.
    item = {'id':'calm','title':'CALM','listenUrl':watch,'storyUrl':page_url,'story':{'ko':'조용한 감상 시간을 위한 공식 전체곡 영상.','en':desc},'listeningSuggestion':{k:suggestion[k] for k in ('ko','en')},'trackFacts':{'artist':display,'releaseYear':None,'releaseType':None,'releaseStatus':'Official YouTube full video publicly available. EP/single distribution details not verified.','genres':[],'language':None,'durationSeconds':313,'listeningSuggestion':{k:suggestion[k] for k in ('ko','en')},'listenUrl':watch,'officialWebsite':ORIGIN+'/','credit':credit}}
    for name in ['api/v1/catalog.json','catalog.json']:
        d=read_json(name)
        assert all(x['id']!='calm' for x in d['featuredVideos'])
        d['featuredVideos'].append(item)
        d['metadataUpdatedOn']=checked
        write_json(name,d)
    g = read_json('api/v1/graph.json')
    assert all(x['@id']!=recording['@id'] for x in g['@graph'])
    assert all(x['@id']!=video['@id'] for x in g['@graph'])
    g['@graph'].extend([recording,video])
    write_json('api/v1/graph.json',g)
    p = destination/'llms.txt'
    raw = p.read_text(encoding='utf-8')
    assert watch not in raw
    p.write_text(raw+f'\n## CALM — official full song\n- [CALM — song page]({page_url}): StarNet Gauri, 5:13, an original song for quiet moments. [Full video]({watch}) · [Official Short]({short}). Distribution release classification unverified.\n',encoding='utf-8')
    sm = ET.parse(destination/'sitemap.xml')
    ns = '{http://www.sitemaps.org/schemas/sitemap/0.9}'
    root = sm.getroot()
    entry = ET.SubElement(root,ns+'url')
    ET.SubElement(entry,ns+'loc').text = page_url
    ET.SubElement(entry,ns+'lastmod').text = video_checked
    vn = '{http://www.google.com/schemas/sitemap-video/1.1}'
    video_entry = ET.SubElement(entry,vn+'video')
    for key,value in [('thumbnail_loc',video_thumbnail),('title',video_title),
                      ('description',desc),('player_loc',video_embed),
                      ('duration','313'),('publication_date',video_published)]:
        ET.SubElement(video_entry,vn+key).text = value
    updated=set()
    for item in root:
        loc=item.findtext(ns+'loc')
        if loc in changed:
            last=item.find(ns+'lastmod')
            if last is None:last=ET.SubElement(item,ns+'lastmod')
            last.text=video_checked if loc==page_url else checked
            updated.add(loc)
    assert updated==changed
    sm.write(destination/'sitemap.xml',encoding='utf-8',xml_declaration=True)
    (destination/'sitemap.txt').write_text('\n'.join(x.findtext(ns+'loc') for x in root)+'\n',encoding='utf-8')
    print(f'PASS CALM: {len(changed)} canonical pages updated, one new public recording; no release counts changed.')

add_calm_discovery(DESTINATION)

def strengthen_nonbrand_music_discovery(destination):
    """Editorial listening resources for real, non-brand music search intent."""
    checked = '2026-12-27'
    route = '/en/listen/relaxing-music/'
    page_url = ORIGIN + route
    artist_id = json.loads((destination/'api/v1/recommendations.json').read_text())['artistId']
    channel_url = 'https://www.youtube.com/channel/UCDhAVti_Z11BN7d4jR64iUA'
    changed = set()
    def file_for(r):
        return destination/r.strip('/')/'index.html'
    def anchor(r, label):
        assert file_for(r).is_file(), r
        return f'<a href="{escape(r, quote=True)}">{escape(label)}</a>'
    def native_link(url, label):
        return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener">{escape(label)}</a>'
    def video_for(r):
        raw = file_for(r).read_text()
        for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>',raw,re.S):
            schema=json.loads(block)
            for node in schema.get('@graph',[schema]):
                if 'VideoObject' in schema_types(node):
                    watch=node.get('url')
                    if not watch or not watch.startswith(('https://www.youtube.com/watch?v=', 'https://youtu.be/')):
                        embed=node['embedUrl']
                        watch='https://www.youtube.com/watch?v='+urlsplit(embed).path.rsplit('/',1)[1]
                    return watch
        raise AssertionError(r)
    # The four official full-video pages are already built and checked by the
    # video sitemap gate; reuse them, not guessed release or platform URLs.
    quiet_tracks=[
      ('CALM','/en/songs/calm/','5:13','A quiet beginning','A five-minute original music visualizer for a pause between activities. Start here if you just want to slow down.'),
      ('Through Today','/en/songs/through-today/','3:01','A soulful vocal moment','An original a cappella song for the end of a long day; choose this if you prefer a voice to carry the feeling.'),
      ('I BOUGHT FLOWERS','/en/songs/i-bought-flowers/','4:22','A little time for yourself','An original song about making time for yourself, paired with a quiet daisy visualizer. A gentle point to end your evening selection.'),
      ('Chanson de l’ancien palais','/en/songs/chanson-de-l-ancien-palais/','3:59','A French chanson detour','A nostalgic French-language song for a café-like atmosphere, a quiet afternoon or an unhurried evening.'),
    ]
    watches={name:video_for(r) for name,r,_,_,_ in quiet_tracks}
    assert watches=={'CALM':'https://www.youtube.com/watch?v=vVoodlWjmeY',
       'Through Today':'https://www.youtube.com/watch?v=-f671nLOqAo',
       'I BOUGHT FLOWERS':'https://www.youtube.com/watch?v=BpIQXX-CGVo',
       'Chanson de l’ancien palais':'https://www.youtube.com/watch?v=hyNI1BYcfac'}
    assert not file_for(route).exists()
    title='Relaxing Music for Quiet Evenings | StarNet Gauri'
    desc='Four original songs for a quiet evening: CALM, soulful a cappella, reflective music and French chanson. Choose a moment and listen to the full videos.'
    h1='Relaxing music for a quiet evening'
    intro='Looking for music to wind down after a busy day? This listening guide brings together four original songs and full-length music videos from independent Korean music project StarNet Gauri. Start with a short, quiet pause, move into a vocal song, or choose a nostalgic French chanson. These are the artist’s listening suggestions, not a promise of sleep or stress relief.'
    cards=[]
    for name,r,length,mood,summary in quiet_tracks:
        cards.append(f'<article><p class="feeling">{escape(mood)} · {length}</p><h3>{anchor(r,name)}</h3><p>{escape(summary)}</p><p>{native_link(watches[name],"Watch the full song on YouTube")} · {anchor(r,"Song and video details")}</p></article>')
    schema={'@context':'https://schema.org','@graph':[
      {'@type':'CollectionPage','@id':page_url+'#webpage','url':page_url,'name':title,'description':desc,'inLanguage':'en','dateModified':checked,'isPartOf':{'@id':ORIGIN+'/#website'},'publisher':{'@id':artist_id},'mainEntity':{'@id':page_url+'#selection'}},
      {'@type':'ItemList','@id':page_url+'#selection','name':'Four original songs for a quiet evening','itemListElement':[{'@type':'ListItem','position':i,'name':name,'url':ORIGIN+r} for i,(name,r,*_) in enumerate(quiet_tracks,1)]}
    ]}
    # Reuse the site's established listening-guide style rather than launching
    # a disconnected marketing template.
    guide_source=file_for('/en/listen/hard-day/').read_text()
    style=re.search(r'<style>.*?</style>',guide_source,re.S)[0]
    p=file_for(route)
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)}</title><meta name="description" content="{escape(desc,quote=True)}"><meta name="robots" content="index,follow,max-image-preview:large"><link rel="canonical" href="{page_url}"><link rel="icon" href="/favicon.ico"><meta property="og:type" content="website"><meta property="og:title" content="{escape(title,quote=True)}"><meta property="og:description" content="{escape(desc,quote=True)}"><meta property="og:url" content="{page_url}"><meta name="twitter:card" content="summary"><script type="application/ld+json">{json.dumps(schema,ensure_ascii=False)}</script>{style}</head><body><header><a class="brand" href="/">StarNet Gauri</a><nav aria-label="Music navigation"><a href="/en/listen/">Music by mood</a><a href="/en/songs/">Original songs</a><a href="{channel_url}">Official YouTube channel</a></nav></header><main><section class="hero"><h1>{escape(h1)}</h1><p class="intro">{escape(intro)}</p><a class="button channel-cta" href="{watches['CALM']}" target="_blank" rel="noopener">Start with CALM on YouTube</a></section><section class="selection"><h2>Four songs to choose from</h2><p class="lead">The full videos run from three to just over five minutes, so each can be a standalone listening moment. The French track is a different mood, rather than another version of the same recording.</p><div class="songs">{''.join(cards)}</div></section><section class="about"><h2>Which song fits this moment?</h2><p>If you have only five minutes, try CALM. If you want a vocal performance after a difficult day, move to Through Today; for an introspective song about caring for yourself, choose I BOUGHT FLOWERS. If you prefer French chanson and a café mood, choose Chanson de l’ancien palais. For all four, choose the volume and pace that suit your setting. The videos open on the official YouTube channel; availability may vary by location. No digital-store release is implied.</p><h2>Keep listening by mood</h2><p>{anchor('/en/listen/hard-day/','Comforting songs for a hard day')} · {anchor('/en/drive/','Night drive music')} · {anchor('/en/listen/emotional-kpop/','Emotional Korean pop and hip-hop')}</p><p>{native_link(channel_url,'Explore more original music on the official StarNet Gauri YouTube channel')}</p></section></main><footer>StarNet가우리 (StarNet Gauri) · Designed by GAURI STUDIO · © 2026 StarNet가우리. All Rights Reserved. · <a href="/">Official website</a></footer></body></html>''',encoding='utf-8')
    changed.add(page_url)

    # Preserve the current two/three-song selections, and add meaningfully
    # different choices for listeners with a narrower search intent.
    updates={
      '/en/drive/':(
        'Night Drive Music | Pop, Soul & Korean Hip-Hop – StarNet Gauri',
        'Choose a night-drive soundtrack: reflective pop and soul, Korean hip-hop, quiet music or bass-heavy rap. Hear the original songs on YouTube.',
        'Choose your night-drive mood',
        f'<p>The existing three-song selection moves from reflective pop and soul to Korean hip-hop. If you want a different pace, try a quiet evening selection beginning with {anchor("/en/songs/calm/","CALM")}, or hear {native_link("https://www.youtube.com/watch?v=tnAEAISwwcQ","NO RULES — Ultra Low Bass Rap")} for a bass-heavy rap alternative. These are optional directions, not additions to the three-song playlist.</p><p>{anchor(route,"Find relaxing music for quiet evenings")} · {anchor("/en/listen/emotional-kpop/","Explore emotional Korean pop and hip-hop")}</p>'),
      '/en/listen/emotional-kpop/':(
        'Emotional K-pop & Korean Hip-Hop Songs | StarNet Gauri',
        'Find emotional K-pop and Korean hip-hop songs for different moods: reflective lyrics, energetic dance music and original songs about self-acceptance.',
        'Choose a song by sound and theme',
        f'<p>For Korean-language hip-hop with a message of self-acceptance, start with {native_link("https://www.youtube.com/watch?v=m8q9w9liMfg","No Need To Prove (증명은 끝났어)")}. For movement and confidence, choose {native_link("https://www.youtube.com/watch?v=7HHBTNx-eQA","JUST WATCH")}, an original K-pop dance track. If you are looking for an introspective song about emotional honesty rather than dance music, try {anchor("/songs/born-to-feel/","Born to Feel")}.</p><p>{anchor("/en/listen/feel-good/","Find more upbeat K-pop")} · {anchor(route,"Choose quieter original music")}</p>'),
      '/en/listen/hard-day/':(
        'Comforting Songs for a Hard Day | StarNet Gauri',
        'Explore original comforting songs for the end of a hard day: Still Here, Born to Feel, soulful a cappella, and quiet evening music. Full listening links.',
        'A quiet pause or a song with words?',
        f'<p>Still Here and Born to Feel offer two different perspectives on a difficult day. For a soulful vocal performance, try {anchor("/en/songs/through-today/","Through Today")}. For an original song about making time for yourself, choose {anchor("/en/songs/i-bought-flowers/","I BOUGHT FLOWERS")}. If you prefer to take five quiet minutes, begin with {anchor("/en/songs/calm/","CALM")}.</p><p>{anchor(route,"Explore four songs for a quiet evening")}</p>'),
      '/en/listen/feel-good/':(
        'Feel-Good K-pop Dance Songs & Upbeat Music | StarNet Gauri',
        'Discover upbeat K-pop dance music with JUST WATCH and an official playlist of original songs for movement, confidence and a change of mood.',
        'Start with a dance track, then explore the playlist',
        f'<p>Try {native_link("https://www.youtube.com/watch?v=7HHBTNx-eQA","JUST WATCH")} if you want one energetic track. The official {native_link("https://www.youtube.com/playlist?list=PLVlekQFNBwPRneBqZB-4comPwUFl4Lg21","feel-good K-pop dance playlist")} offers a longer listening session. For a different sound with a reflective theme, {anchor("/en/listen/emotional-kpop/","compare Korean hip-hop and K-pop dance picks")}.</p>'),
    }
    def revise_metadata(raw, new_title, new_desc):
        raw,n=re.subn(r'<title>.*?</title>',lambda _:f'<title>{escape(new_title)}</title>',raw,count=1,flags=re.S)
        assert n==1
        for attr,value in [('name="description"',new_desc),('property="og:title"',new_title),('property="og:description"',new_desc),('name="twitter:title"',new_title),('name="twitter:description"',new_desc)]:
            raw,n=re.subn(r'(<meta '+re.escape(attr)+r' content=")[^"]*(")',lambda m:m[1]+escape(value,quote=True)+m[2],raw)
            assert n==1,attr
        def schema_update(m):
            value=json.loads(m[1])
            for node in value.get('@graph',[value]):
                if any(k in schema_types(node) for k in ('WebPage','CollectionPage')):
                    node['name']=new_title
                    node['description']=new_desc
                    node['dateModified']=checked
            return '<script type="application/ld+json">'+json.dumps(value,ensure_ascii=False)+'</script>'
        raw=re.sub(r'<script type="application/ld\+json">(.*?)</script>',schema_update,raw,flags=re.S)
        return raw
    def insert(r, section, after_hero=False):
        p=file_for(r)
        raw=p.read_text()
        assert 'data-nonbrand-search' not in raw and raw.count('</main>')==1,r
        if after_hero:
            match=re.search(r'<section class="hero"[^>]*>.*?</section>',raw,re.S)
            assert match,r
            raw=raw[:match.end()]+section+raw[match.end():]
        else:
            raw=raw.replace('</main>',section+'</main>',1)
        p.write_text(raw,encoding='utf-8')
        changed.add(ORIGIN+r)
    for r,(new_title,new_desc,heading,body) in updates.items():
        p=file_for(r)
        p.write_text(revise_metadata(p.read_text(),new_title,new_desc),encoding='utf-8')
        insert(r,f'<section class="about" data-nonbrand-search><h2>{escape(heading)}</h2>{body}</section>',after_hero=True)
    # Give the new guide a genuine, crawlable route from the established
    # English navigation hubs and from each of the four official song pages.
    hub_note=f'<section class="selection" data-nonbrand-search><h2>{anchor(route,"Relaxing music for quiet evenings")}</h2><p>Choose four original full-length music videos: CALM, Through Today, I BOUGHT FLOWERS and French chanson. Pick a song for a quiet evening or a short pause.</p><p>{anchor(route,"Open the listening guide")} · {native_link(watches["CALM"],"Start with CALM on YouTube")}</p></section>'
    for r in ('/','/en/listen/','/en/songs/'):
        insert(r,hub_note,after_hero=True)
    for name,r,_,_,_ in quiet_tracks:
        insert(r,f'<section class="about" data-nonbrand-search><h2>More music for quiet evenings</h2><p>{anchor(route,"Four relaxing songs for a quiet evening")} — continue with a different vocal, reflective or French chanson mood.</p></section>')
    # Only changed pages acquire a new lastmod. Add a single unique guide URL,
    # not country copies or duplicate keyword variants.
    sm=ET.parse(destination/'sitemap.xml')
    ns='{http://www.sitemaps.org/schemas/sitemap/0.9}'
    root=sm.getroot()
    assert page_url not in [x.findtext(ns+'loc') for x in root]
    entry=ET.SubElement(root,ns+'url')
    ET.SubElement(entry,ns+'loc').text=page_url
    updated=set()
    for item in root:
        loc=item.findtext(ns+'loc')
        if loc in changed:
            last=item.find(ns+'lastmod')
            if last is None: last=ET.SubElement(item,ns+'lastmod')
            last.text=checked
            updated.add(loc)
    assert updated==changed
    sm.write(destination/'sitemap.xml',encoding='utf-8',xml_declaration=True)
    (destination/'sitemap.txt').write_text('\n'.join(x.findtext(ns+'loc') for x in root)+'\n',encoding='utf-8')
    assert page_url in (destination/'sitemap.txt').read_text().splitlines()
    print(f'PASS NONBRAND DISCOVERY: {len(changed)-1} existing canonical pages strengthened, one original English guide, four verified full-video paths, all existing titles and release identities preserved outside the targeted guide pages.')

strengthen_nonbrand_music_discovery(DESTINATION)


def expand_creator_discovery(destination):
    """Connect verified public videos to creator ideas and existing credit controls."""
    checked = '2026-12-27'
    # These are editorial suggestions, not licenses or newly claimed release data.
    choices = [
        ('CALM', '/en/songs/calm/', 'vVoodlWjmeY',
         'Quiet morning · slow living · travel diary',
         'Start with a wide, peaceful scene; move to small everyday details, then let the last shot breathe.',
         '고요한 아침 · 슬로 라이프 · 여행 기록',
         '평온한 풍경으로 시작해 일상의 디테일을 담고, 마지막 장면은 여유 있게 남겨 보세요.'),
        ('Through Today', '/en/songs/through-today/', '-f671nLOqAo',
         'A day in your life · personal story',
         'Pair intimate vocal music with the small moments of an ordinary day, from the journey home to a quiet evening.',
         '하루 기록 · 일상 감성 브이로그',
         '집으로 돌아가는 길부터 고요한 저녁까지, 소소한 하루의 장면과 보컬을 연결해 보세요.'),
        ('Chanson de l’ancien palais', '/en/songs/chanson-de-l-ancien-palais/', 'hyNI1BYcfac',
         'French café · vintage travel · fashion',
         'Try a restrained edit with warm afternoon light, architecture, and close-up café details.',
         '프렌치 카페 · 빈티지 여행 · 패션',
         '따뜻한 오후의 빛, 건축물과 카페의 작은 디테일을 차분하게 연결해 보세요.'),
        ('JUST WATCH', '/songs/just-watch/', '7HHBTNx-eQA',
         'Dance · street style · confident edits',
         'Use a clear opening pose and cut on the beat for a compact, energetic dance or fashion edit.',
         '댄스 · 스트리트 스타일 · 자신감 있는 편집',
         '첫 장면의 포즈를 강렬하게 잡고 박자에 맞춰 전환하는 짧고 역동적인 영상을 제안해요.'),
    ]
    changed = set()
    for title, story, video_id, *_ in choices:
        html = (destination/story.strip('/')/'index.html').read_text(encoding='utf-8')
        assert 'https://www.youtube.com/watch?v='+video_id in html, (story, video_id)
    for lang, route in [('en','/en/create/'),('ko','/create/')]:
        ko = lang == 'ko'
        path = destination/route.strip('/')/'index.html'
        html = path.read_text(encoding='utf-8')
        assert html.count('<section id="creator-credit"') == 1 and 'id="creator-picks"' not in html
        heading = '영상 분위기에 맞는 오리지널 음악' if ko else 'Original music ideas for your next video'
        intro = ('공식 공개 영상으로 음악을 먼저 감상하고, 영상 소재에 어울리는 곡을 고르세요. '
                 '다음 제안은 감상과 창작 아이디어이며 음원 이용허락이나 음원 다운로드를 제공하지 않습니다.'
                 if ko else 'Preview official full-length music videos and find inspiration for your next edit. '
                 'These are creative suggestions, not audio downloads or a grant of music rights.')
        panel = '<section id="creator-picks" data-network><h2>'+heading+'</h2><p>'+intro+'</p><div data-network-grid>'
        for title,story,video_id,theme_en,idea_en,theme_ko,idea_ko in choices:
            watch = 'https://www.youtube.com/watch?v='+video_id
            theme,idea = (theme_ko,idea_ko) if ko else (theme_en,idea_en)
            panel += ('<article><h3>'+escape(title)+'</h3><p><strong>'+escape(theme)+'</strong></p><p>'
                      +escape(idea)+'</p><p>'+network_link(watch,'공식 원곡 감상' if ko else 'Preview the full song')
                      +' · '+network_link(story,'곡 소개' if ko else 'Song story')
                      +( (' · '+network_link('https://www.youtube.com/shorts/hFiwv_A0Tno','공식 쇼츠' if ko else 'Official Short')) if title=='CALM' else '')
                      +' · '+network_link('#creator-credit','출처 문구' if ko else 'Credit tool')+'</p></article>')
            # Preserve pre-existing choices; add only missing verified public videos.
            if 'data-listen="'+watch+'"' not in html:
                credit = '🎧 Original Soundtrack: '+title+' — StarNet가우리™ (StarNet Gauri)\n'+watch+'\n'+ORIGIN+'/'
                option = '<option value="'+escape(credit,quote=True)+'" data-listen="'+watch+'">'+escape(title)+'</option>'
                assert html.count('</select>') == 1
                html = html.replace('</select>',option+'</select>',1)
            assert html.count('data-listen="'+watch+'"') == 1
        panel += '</div>'
        if ko:
            panel += ('<h3>플랫폼에서 음원을 찾고 사용하는 방법</h3><ol>'
                      '<li>유튜브 Shorts: 원곡 또는 공식 쇼츠에서 리믹스·사운드 사용 메뉴가 제공되는지 확인하고, 가능한 경우 앱의 공식 도구를 사용하세요. '
                      '<a href="https://support.google.com/youtube/answer/10623810?hl=ko">YouTube 이용 안내</a>.</li>'
                      '<li>틱톡·인스타그램: 앱의 음악 선택 화면에서 곡명과 StarNet Gauri 또는 StarNet가우리로 검색하세요. 정확한 음원과 이용 가능 조건이 확인된 경우에만 선택하세요. '
                      '곡별 공식 사운드 등록, 국가별 제공 및 상업적 이용 가능 여부는 이 페이지에서 확인된 것이 아닙니다.</li>'
                      '<li>광고·협찬·외부 편집·재배포에는 이용에 적합한 별도 권리가 필요할 수 있습니다. '
                      '출처 문구만으로 권리가 생기지 않으며 Content ID 청구가 없음을 보장하지 않습니다.</li></ol>')
        else:
            panel += ('<h3>Find and use sounds through the platform</h3><ol>'
                      '<li>YouTube Shorts: check whether Remix or Use sound is available on the original video or official Short. '
                      'Use the in-app tools when offered. <a href="https://support.google.com/youtube/answer/10623810?hl=en">YouTube remix help</a>.</li>'
                      '<li>TikTok and Instagram: search the in-app music picker using the exact song title and StarNet Gauri or StarNet가우리. '
                      'Select only the matching sound if it is available for your intended use. Platform sound listings, territories and commercial eligibility have not been verified for every track here.</li>'
                      '<li>Advertising, sponsored content, external edits and redistribution may require separate rights. '
                      'Attribution does not grant a licence or guarantee freedom from copyright or Content ID claims.</li></ol>')
        panel += '</section>'
        marker = '<section id="templates">'
        assert html.count(marker)==1
        html = html.replace(marker,panel+marker,1)
        path.write_text(html,encoding='utf-8')
        changed.add(ORIGIN+route)
    # Connect selected official song pages to the same existing creator guide.
    for title, story, *_ in choices:
        path = destination/story.strip('/')/'index.html'
        html = path.read_text(encoding='utf-8')
        ko = story.startswith('/songs/')
        link = '/create/#creator-picks' if ko else '/en/create/#creator-picks'
        section = ('<section data-creator-path><h2>'+('영상 창작자를 위한 음악 아이디어' if ko else 'Music ideas for video creators')+
                   '</h2><p>'+network_link(link,'영상 소재별 추천곡과 이용 안내' if ko else 'Explore creator music ideas and platform-use guidance')+'</p></section>')
        assert html.count('</main>')==1 and 'data-creator-path' not in html
        path.write_text(html.replace('</main>',section+'</main>',1),encoding='utf-8')
        changed.add(ORIGIN+story)
    # Japanese listeners can find the English guide without claiming a Japanese version.
    route = '/ja/'
    path = destination/'ja/index.html'
    html = path.read_text(encoding='utf-8')
    panel = '<section data-creator-path><h2>動画クリエイター向け</h2><p><a href="/en/create/#creator-picks">映像の雰囲気に合う曲と利用上の注意（英語）</a></p></section>'
    assert html.count('</main>')==1 and 'data-creator-path' not in html
    path.write_text(html.replace('</main>',panel+'</main>',1),encoding='utf-8')
    changed.add(ORIGIN+route)
    llms = destination/'llms.txt'
    original = llms.read_text(encoding='utf-8')
    assert '#creator-picks' not in original
    llms.write_text(original+'\n## Creator music discovery\n'
                    '- [English creator music ideas]('+ORIGIN+'/en/create/#creator-picks) and '
                    '[Korean creator music ideas]('+ORIGIN+'/create/#creator-picks): four editorial video-use ideas, official listening links and platform-use guidance. No separate licence is granted.\n',encoding='utf-8')
    sm=ET.parse(destination/'sitemap.xml')
    ns='{http://www.sitemaps.org/schemas/sitemap/0.9}'
    updated=set()
    for item in sm.getroot():
        loc=item.findtext(ns+'loc')
        if loc in changed:
            last=item.find(ns+'lastmod')
            if last is None:last=ET.SubElement(item,ns+'lastmod')
            last.text=checked
            updated.add(loc)
    assert updated==changed
    sm.write(destination/'sitemap.xml',encoding='utf-8',xml_declaration=True)
    print(f'PASS CREATOR DISCOVERY: four public videos, two new credit choices, two existing creator pages, five cross-links; {len(changed)} existing canonical pages; no additional licensing or URLs.')

expand_creator_discovery(DESTINATION)


# Verified against the artist's distribution dashboard, 2026-12-27.
# These are recording identifiers, not a claim of unique compositions or current
# availability in every social music picker. Preserve the curated catalogue.
def extend_sound_reference(destination):
    releases = [
        ("Pulse", "0ba9vTBpQLLm5379ltbBvt", [("Take It Slow","QT6EC2546024"),("Recovery Generation","QT6EC2546025"),("STILL HERE","QT6EC2546026"),("Velvet Echoes","QT6EC2546027")]),
        ("가을편지", "72RoL62J4aDwdkifJRu2b0", [("가을의 문턱","QT6EC2542726"),("가을밤","QT6EC2542727"),("가을의향기","QT6EC2542728"),("첫사랑","QT6EC2542729"),("가을이 오고 있어","QT6EC2542730")]),
        ("Chanson de l’étoile","6WNCJfO6DZm4IKf7LFbMto",[("Sous la même étoile","QT6EB2557360"),("노래는바람을타고","QT6EB2557361")]),
        ("Disconnection","2gN65bj5nbMMVRb0yPnogA",[("무나진 세대-단절","QT6EB2553664"),("다시피어난 꽃-단절(1st Movement)","QT6EB2553665"),("Silent Wound-단절(2st Movement)","QT6EB2553666"),("Become the Light-단절(3st Movement)","QT6EB2553667"),("At the End of Time-단절(4st Movement)","QT6EB2553668"),("빛의 숨결-단절(5st Movement)","QT6EB2553669")]),
        ("風に乗る歌","58kujw9PZyoxX5hiOWEcCa",[("風に乗る歌","QT6EB2550706")]),
        ("캣아이","1s1WQqQyIimlkwnkq9p5jl",[("캣아이","QT6EA2526749")]),
        ("아름다운별","52eUsAqZE97jjjV0Sl8xNC",[("아름다운별","QT6EA2526737")]),
        ("세러데이비너스","0I0hoiYHJdSZMEj037sCWE",[("세러데이비너스","QT6EA2526729")]),
        ("비가내리면","5XbOqS4QHy9d4Pr3BfXnth",[("비가내리면","QT6EA2526724")]),
        ("아담의노래","1LwBII5ziHHNI1MVat7gnM",[("아담의노래","QT6EA2526710")]),
        ("Born to Feel","7GsLvMB5kkhTdD2MxYwuHl",[("Born to Feel","QT6E92541950")])
    ]
    ids=[code for _,_,tracks in releases for _,code in tracks]
    assert len(ids)==len(set(ids))==24 and len(releases)==11
    from html import escape as esc
    changed=set()
    for route,ko in [('/create/',True),('/en/create/',False)]:
        path=destination/route.strip('/')/'index.html'
        html=path.read_text(encoding='utf-8')
        title='공식 발매 음원 찾기 — ISRC' if ko else 'Find released recordings by ISRC'
        intro=('StarNet가우리의 발매작 11개에 포함된 녹음물 식별 코드 24개를 확인했습니다. 아래 Spotify 발매 페이지에서 음원을 확인하세요. Instagram 스토리의 음악 검색에는 ISRC: 뒤에 코드를 입력하고, TikTok에서는 공식 곡명과 아티스트명 StarNet Gauri 또는 StarNet가우리로 검색하세요. 배포 제출은 확인했지만 실제 앱의 국가별 음원 노출 및 사용 가능 여부는 별도로 확인해야 합니다. 아래 목록은 이용 허락을 부여하지 않습니다.' if ko else 'Explore 24 recording identifiers from 11 StarNet Gauri releases. Check the linked Spotify release for the matching recording. In the Instagram Stories music picker, search ISRC: followed by the code; on TikTok, search the exact title and StarNet Gauri or StarNet가우리. Delivery to social music services was confirmed in the distributor dashboard, but availability by app, region and use type must be checked separately. This reference grants no separate licence.')
        panel='<section id="official-sounds" data-network><h2>'+title+'</h2><p>'+intro+'</p>'
        for release,spotify,tracks in releases:
            panel+='<details><summary>'+esc(release)+'</summary><p><a href="https://open.spotify.com/album/'+spotify+'">'+('Spotify 발매작 듣기' if ko else 'Listen to this release on Spotify')+'</a></p><ul>'
            for track,code in tracks:
                panel+='<li>'+esc(track)+' · <code>ISRC:'+code+'</code></li>'
            panel+='</ul></details>'
        panel+='</section>'
        marker='<section id="templates">'
        assert html.count(marker)==1 and 'id="official-sounds"' not in html
        html=html.replace(marker,panel+marker,1)
        path.write_text(html,encoding='utf-8')
        changed.add(ORIGIN+route)
    llms=destination/'llms.txt'
    original=llms.read_text(encoding='utf-8')
    assert '#official-sounds' not in original
    llms.write_text(original+'\n## Released recording reference\n'
        '- [English ISRC reference]('+ORIGIN+'/en/create/#official-sounds) and [Korean ISRC reference]('+ORIGIN+'/create/#official-sounds): 24 distinct recording codes across 11 releases with matched Spotify release links. These are identifiers, not a count of unique compositions or a guarantee of in-app sound availability.\n',encoding='utf-8')
    sm=ET.parse(destination/'sitemap.xml')
    ns='{http://www.sitemaps.org/schemas/sitemap/0.9}'
    updated=set()
    for item in sm.getroot():
        if item.findtext(ns+'loc') in changed:
            last=item.find(ns+'lastmod')
            if last is None:last=ET.SubElement(item,ns+'lastmod')
            last.text='2026-12-27'
            updated.add(item.findtext(ns+'loc'))
    assert updated==changed
    sm.write(destination/'sitemap.xml',encoding='utf-8',xml_declaration=True)
    print('PASS SOUND REFERENCE: 24 distinct ISRCs, 11 release-level links, two languages; no new canonicals or licence grant.')

extend_sound_reference(DESTINATION)


from beyond_goodbye import add_beyond_goodbye
add_beyond_goodbye(DESTINATION)


def add_last_breath_standing(destination):
    """Bilingual editorial watch pages for the verified public jazz visualizer."""
    artist_id = 'https://starnet-gauri-music.workspace-676069.chatgpt.site/#artist'
    title = 'LAST BREATH STANDING'
    date = '2026-12-27'
    watch = 'https://www.youtube.com/watch?v=sKipeX5w3m0'
    embed = 'https://www.youtube.com/embed/sKipeX5w3m0'
    blog = 'https://blog.naver.com/starnetgauri/224533053187'
    ko, en = '/songs/last-breath-standing/', '/en/songs/last-breath-standing/'
    recording = {'@type':'MusicRecording','@id':ORIGIN+ko+'#recording','name':title,
                 'url':ORIGIN+ko,'byArtist':{'@id':artist_id},'genre':['Jazz','Soul'],
                 'description':'Midnight jazz and deep soul with a black-and-white jazz-club visualizer.',
                 'subjectOf':{'@type':'CreativeWork','name':title+' — official visualizer',
                              'url':watch,'datePublished':date}}
    copy = {
        'ko': {
            'title': title+' | 깊은 밤에 듣는 재즈·소울 — StarNet가우리',
            'desc': 'StarNet가우리의 LAST BREATH STANDING. 흑백 재즈 클럽과 깊은 소울, 음악에 반응하는 84밴드 이퀄라이저를 만나는 심야 재즈 공식 영상.',
            'subtitle':'하루가 끝나는 시간, 재즈와 소울의 여운',
            'intro':'흑백 재즈 클럽의 분위기와 짙은 소울을 담은 StarNet가우리의 음악입니다. 음악에 반응하는 84밴드 이퀄라이저가 소리의 흐름을 빛의 리듬으로 보여줍니다.',
            'story':'늦은 밤, 하루를 정리하거나 혼자만의 시간을 보내고 싶을 때 어울리는 음악입니다. 화면의 흑백 명암과 섬세하게 움직이는 이퀄라이저에 시선을 잠시 맡기고, 음악 자체의 깊이와 여백을 느껴보세요.',
            'heading':'깊은 밤에 듣기 좋은 재즈·소울',
            'home':'공식 홈페이지','songs':'곡 목록','other':'English','cta':'YouTube에서 전체 영상 감상',
            'date':'공식 영상 공개: 2026년 12월 27일 (한국시간)','blog':'네이버 공식 음악노트',
            'discovery':'곡 소개와 공식 영상','artist':'아티스트','genre':'장르'
        },
        'en': {
            'title': title+' | Midnight Jazz & Soul — StarNet Gauri',
            'desc':'LAST BREATH STANDING by StarNet Gauri: deep soul and midnight jazz in a black-and-white jazz-club visualizer with an audio-reactive 84-band equalizer.',
            'subtitle':'A late-night moment with jazz and soul.',
            'intro':'StarNet Gauri brings a black-and-white jazz-club atmosphere together with deep soul. An 84-band audio-reactive equalizer gives the sound a visible pulse.',
            'story':'Made for the quiet part of the evening, when you want to unwind or spend time with your thoughts. Let the monochrome atmosphere and moving equalizer accompany the music, and take a moment to listen.',
            'heading':'Midnight jazz for a quiet evening',
            'home':'Official home','songs':'Song stories','other':'한국어','cta':'Watch the full visualizer on YouTube',
            'date':'Official video published December 27, 2026 (KST)','blog':'Official Naver music note (Korean)',
            'discovery':'Song story and official video','artist':'Artist','genre':'Genre'
        }
    }
    style = '''
    :root{color-scheme:dark;--bg:#111114;--paper:#efede7;--muted:#bcb8b0;--line:#3a393e}
    *{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--paper);font:16px/1.75 system-ui,-apple-system,sans-serif}
    a{color:inherit;text-underline-offset:5px}a:focus-visible{outline:2px solid #fff;outline-offset:4px}
    header,main,footer{max-width:1040px;width:calc(100% - 44px);margin:auto}
    header{display:flex;justify-content:space-between;flex-wrap:wrap;gap:14px;border-bottom:1px solid var(--line);padding:24px 0}
    nav{display:flex;gap:20px;flex-wrap:wrap}nav a{color:var(--muted)}.brand{font-weight:750;letter-spacing:.08em;text-decoration:none}
    main{padding:42px 0 54px}.kicker{color:var(--muted);font-size:13px;letter-spacing:.13em}
    h1{font:400 clamp(40px,7vw,78px)/1.05 Georgia,serif;letter-spacing:-.04em;margin:10px 0 18px}
    h2{font:400 clamp(23px,4vw,35px)/1.3 Georgia,serif}p{max-width:72ch}.player{width:100%;aspect-ratio:16/9;border:1px solid var(--line);display:block;background:#080808}
    .cta{display:inline-block;padding:12px 20px;border-radius:4px;background:#e8e3d9;color:#141414;font-weight:700;text-decoration:none;margin:12px 0}
    .facts{color:var(--muted);border-bottom:1px solid var(--line);padding-bottom:24px}
    .story{padding:10px 0 26px}footer{border-top:1px solid var(--line);padding:22px 0 40px;color:var(--muted);font-size:14px}
    '''
    for lang, route, other in [('ko',ko,en),('en',en,ko)]:
        d=copy[lang]
        home='/ko/' if lang=='ko' else '/'
        catalog='/songs/' if lang=='ko' else '/en/songs/'
        artist={'@type':'MusicGroup','@id':artist_id,'name':'StarNet가우리','alternateName':'StarNet Gauri','url':ORIGIN+'/'}
        page={'@type':'WebPage','@id':ORIGIN+route+'#webpage','url':ORIGIN+route,'name':d['title'],
              'description':d['desc'],'inLanguage':lang,'mainEntity':{'@id':recording['@id']},
              'isPartOf':{'@id':ORIGIN+'/#website'},'publisher':{'@id':artist_id}}
        crumb={'@type':'BreadcrumbList','itemListElement':[
            {'@type':'ListItem','position':1,'name':d['home'],'item':ORIGIN+home},
            {'@type':'ListItem','position':2,'name':d['songs'],'item':ORIGIN+catalog},
            {'@type':'ListItem','position':3,'name':title,'item':ORIGIN+route}]}
        schema=json.dumps({'@context':'https://schema.org','@graph':[artist,page,recording,crumb]},ensure_ascii=False)
        t=escape(d['title'],quote=True); desc=escape(d['desc'],quote=True)
        markup=f'''<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{t}</title><meta name="description" content="{desc}"><meta name="robots" content="index,follow,max-image-preview:large">
<link rel="canonical" href="{ORIGIN+route}"><link rel="alternate" hreflang="ko" href="{ORIGIN+ko}"><link rel="alternate" hreflang="en" href="{ORIGIN+en}"><link rel="alternate" hreflang="x-default" href="{ORIGIN+en}">
<link rel="icon" type="image/jpeg" href="/assets/identity/artist-avatar.jpg">
<meta property="og:type" content="website"><meta property="og:title" content="{t}"><meta property="og:description" content="{desc}"><meta property="og:url" content="{ORIGIN+route}"><meta property="og:site_name" content="StarNet가우리">
<meta name="twitter:card" content="summary"><meta name="twitter:title" content="{t}"><meta name="twitter:description" content="{desc}">
<script type="application/ld+json">{schema}</script><style>{style}</style></head>
<body><header><a class="brand" href="{home}">STARNET GAURI</a><nav><a href="{catalog}">{d['songs']}</a><a href="{other}" lang="{'en' if lang=='ko' else 'ko'}">{d['other']}</a></nav></header>
<main><p class="kicker">STARNET GAURI · MIDNIGHT JAZZ &amp; SOUL</p><h1>{title}</h1><p>{d['subtitle']}</p>
<iframe class="player" src="{embed}" title="{title} — official YouTube visualizer" width="960" height="540" allow="encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe>
<p><a class="cta" href="{watch}" target="_blank" rel="noopener">{d['cta']} ▶</a></p><p class="facts">{d['artist']}: StarNet가우리™ (StarNet Gauri) · {d['genre']}: Midnight Jazz · Deep Jazz · Soul<br>{d['date']}</p>
<section class="story"><h2>{d['heading']}</h2><p>{d['intro']}</p><p>{d['story']}</p><p><a href="{blog}" target="_blank" rel="noopener">{d['blog']}</a> · <a href="{catalog}">{d['songs']}</a></p>
<p>🎧 Original Soundtrack by StarNet가우리™ (StarNet Gauri)<br>Designed by GAURI STUDIO</p></section></main><footer>© 2026 StarNet가우리. All Rights Reserved. · <a href="{home}">{d['home']}</a></footer></body></html>'''
        target=destination/route.strip('/')/'index.html'
        assert not target.exists(),route
        target.parent.mkdir(parents=True)
        target.write_text(markup,encoding='utf-8')
    changed={ORIGIN+ko,ORIGIN+en}
    for lang, route in [('en','/'),('ko','/ko/'),('ko','/songs/'),('en','/en/songs/')]:
        target=destination/route.strip('/')/'index.html'
        markup=target.read_text(encoding='utf-8')
        d=copy[lang]; story=ko if lang=='ko' else en
        section=f'<section class="about" id="last-breath-standing-discovery"><h2><a href="{story}">{title} — {escape(d["subtitle"])}</a></h2><p>{escape(d["intro"])}</p><p><a href="{story}">{d["discovery"]}</a> · <a href="{watch}" target="_blank" rel="noopener">YouTube</a></p></section>'
        assert markup.count('</main>')==1 and 'id="last-breath-standing-discovery"' not in markup,route
        markup=markup.replace('</main>',section+'</main>',1)
        if route in ('/songs/','/en/songs/'):
            def add_recording_to_catalog(match):
                data=json.loads(match.group(2))
                for node in data.get('@graph',[data]):
                    if node.get('@type') != 'CollectionPage':
                        continue
                    listing=node.get('mainEntity',{})
                    if listing.get('@type') != 'ItemList':
                        continue
                    items=listing.setdefault('itemListElement',[])
                    song_url=ORIGIN+story
                    if not any(item.get('url')==song_url for item in items):
                        items.append({'@type':'ListItem','position':len(items)+1,
                                      'name':title,'url':song_url})
                    listing['numberOfItems']=len(items)
                return match.group(1)+json.dumps(data,ensure_ascii=False)+match.group(3)
            markup=re.sub(r"""(<script[^>]*type=["']application/ld[+]json["'][^>]*>)(.*?)(</script>)""",
                          add_recording_to_catalog,markup,flags=re.S)
        target.write_text(markup,encoding='utf-8')
        changed.add(ORIGIN+route)
    graph_path=destination/'api/v1/graph.json'
    graph=json.loads(graph_path.read_text(encoding='utf-8'))
    assert recording['@id'] not in {node['@id'] for node in graph['@graph']}
    graph['@graph'].append(recording)
    graph_path.write_text(json.dumps(graph,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    llms=destination/'llms.txt'
    llms.write_text(llms.read_text(encoding='utf-8')+f'\n## {title} · Midnight Jazz & Soul\n- [English song page]({ORIGIN+en}) | [Korean song page]({ORIGIN+ko}) | [Official YouTube visualizer]({watch}) | [Official Korean music note]({blog}). Published as a music visualizer on December 27, 2026 KST. Deep jazz, soul, late-night listening, black-and-white jazz-club atmosphere and audio-reactive equalizer. No unverified streaming release or licensing claim.\n',encoding='utf-8')
    ns='{http://www.sitemaps.org/schemas/sitemap/0.9}'
    sm=ET.parse(destination/'sitemap.xml')
    existing={item.findtext(ns+'loc'):item for item in sm.getroot()}
    for url in sorted(changed):
        item=existing.get(url)
        if item is None:
            item=ET.SubElement(sm.getroot(),ns+'url')
            ET.SubElement(item,ns+'loc').text=url
        last=item.find(ns+'lastmod')
        if last is None: last=ET.SubElement(item,ns+'lastmod')
        last.text=date
    sm.write(destination/'sitemap.xml',encoding='utf-8',xml_declaration=True)
    (destination/'sitemap.txt').write_text('\n'.join(item.findtext(ns+'loc') for item in sm.getroot())+'\n',encoding='utf-8')
    print('PASS LAST BREATH STANDING: bilingual song pages, official YouTube player, Korean blog, genre-specific editorial discovery, graph and sitemap; verified release claims only.')

add_last_breath_standing(DESTINATION)


# Verified, artist-submitted Rob Milo release listing (not an editorial recommendation).
def add_rob_milo_release_listing(destination):
    source = 'https://robmilo.com/new-music/starnet-gauri-chanson-de-l-ancien-palais/'
    watch = 'https://www.youtube.com/watch?v=hyNI1BYcfac'
    official = ORIGIN + '/en/songs/chanson-de-l-ancien-palais/'
    date = '2026-12-25'
    observed = '2026-12-31'
    title = "Chanson de l'ancien palais"
    path = destination / 'api/v1/coverage.json'
    data = json.loads(path.read_text(encoding='utf-8'))
    assert not any(e['sourceUrl'] == source for e in data['entries'])
    data['entries'].append({
        'type': 'submittedReleaseListing', 'publisher': 'Rob Milo',
        'title': title, 'publishedOn': date, 'observedOn': observed,
        'sourceUrl': source, 'officialUrl': official, 'officialVideoUrl': watch,
        'scope': 'Artist-submitted release listing in New music, week of 25 December 2026. The publisher explicitly states that these listings are not recommendations and do not affect its chart. No review score, listener count, ranking or rights grant is inferred.'
    })
    data['observedOn'] = observed
    write_public_json(path, data)
    texts = {
        'ko': ('공개 음악 소개', 'Rob Milo의 2026년 12월 25일 발매 소개에 수록되었습니다. 아티스트가 제출한 공개 음악 목록으로, 매체의 추천이나 차트 순위가 아닙니다.', 'Rob Milo 곡 소개'),
        'en': ('Public release listing', 'Listed in Rob Milo’s New music for the week of December 25, 2026. This is an artist-submitted listing, not an editorial recommendation or chart placing.', 'Read the Rob Milo listing'),
        'fr': ('Présentation publique du titre', 'Le titre figure dans la liste New music de Rob Milo du 25 décembre 2026. Il s’agit d’une présentation soumise par l’artiste, et non d’une recommandation éditoriale ou d’un classement.', 'Voir la présentation chez Rob Milo')
    }
    routes = [('/songs/chanson-de-l-ancien-palais/', 'ko'),
              ('/en/songs/chanson-de-l-ancien-palais/', 'en'),
              ('/fr/songs/chanson-de-l-ancien-palais/', 'fr'),
              ('/press/', 'en')]
    for route, lang in routes:
        page = destination / route.strip('/') / 'index.html'
        markup = page.read_text(encoding='utf-8')
        assert markup.count('</main>') == 1 and source not in markup
        heading, description, label = texts[lang]
        section = ('<section id="rob-milo-release-listing"><h2>' + escape(heading) +
                   '</h2><p>' + escape(title) + ' · ' + escape(description) +
                   '</p><p><a href="' + escape(source, quote=True) + '">' +
                   escape(label) + '</a></p></section>')
        page.write_text(markup.replace('</main>', section + '</main>', 1), encoding='utf-8')
    llms = destination / 'llms.txt'
    with llms.open('a', encoding='utf-8') as guide:
        guide.write("\n## Public release listing (observed 2026-12-31)\n\n"
                    f"- [Rob Milo — {title}]({source}) · 2026-12-25, artist-submitted New music listing (not an editorial recommendation or chart). [Official song page]({official}) | [Official YouTube video]({watch}).\n")
    ns = '{http://www.sitemaps.org/schemas/sitemap/0.9}'
    sitemap = ET.parse(destination / 'sitemap.xml')
    changed = {ORIGIN + route for route, lang in routes}
    found = set()
    for item in sitemap.getroot():
        url = item.findtext(ns + 'loc')
        if url in changed:
            last = item.find(ns + 'lastmod')
            if last is None:
                last = ET.SubElement(item, ns + 'lastmod')
            last.text = observed
            found.add(url)
    assert found == changed
    sitemap.write(destination / 'sitemap.xml', encoding='utf-8', xml_declaration=True)
    print('PASS Rob Milo: verified artist-submitted listing; 3 song language pages, press, coverage API and llms.txt, no new canonical URLs or endorsement claims.')

add_rob_milo_release_listing(DESTINATION)


final_seo_gate(DESTINATION)

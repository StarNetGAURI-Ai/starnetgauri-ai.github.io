#!/usr/bin/env python3
"""Validate the public music snapshot before publishing GitHub Pages."""
import hashlib
import json
import re
import shutil
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urljoin, urlsplit
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ORIGIN = 'https://starnetgauri-ai.github.io'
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

pages = sorted(DESTINATION.rglob('index.html'))
assert len(pages) == manifest['pageCount'] == 36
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
            if node.get('@type') == 'MusicGroup':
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
assert len(locations) == 36 and all(x.text.startswith(ORIGIN+'/') for x in locations)
assert len(json.loads((DESTINATION/'catalog.json').read_text())['featuredVideos']) == 8
assert len(json.loads((DESTINATION/'playlists.json').read_text())['playlists']) == 6
assert ORIGIN+'/sitemap.xml' in (DESTINATION/'robots.txt').read_text()
assert 'noindex' in (DESTINATION/'404.html').read_text()
print(f'PASS: {len(pages)} canonical music pages, {links} internal links, eight featured videos, six playlists, structured data and sitemap.')

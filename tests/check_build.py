"""Check production assets as if Pages hosted them below a repository path."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit
import re

ROOT = Path('dist')
SITE = 'https://example.github.io/orbit-demo/'

def require_file(parent, link):
    if link.startswith('data:'):
        return
    dest = urljoin(parent, link)
    if not dest.startswith(SITE):
        raise ValueError(f'Asset is outside the GitHub Pages project: {dest}')
    path = ROOT / urlsplit(dest[len(SITE):]).path
    if not path.is_file():
        raise FileNotFoundError(path)
    return path

class Assets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.scripts = []
        self.styles = []

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        if tag == 'script' and 'src' in attr:
            self.scripts.append(require_file(SITE, attr['src']))
        if tag == 'link' and 'href' in attr:
            path = require_file(SITE, attr['href'])
            if attr.get('rel') == 'stylesheet':
                self.styles.append((urljoin(SITE, attr['href']), path))
        if tag == 'img':
            require_file(SITE, attr['src'])

if __name__ == '__main__':
    assets = Assets()
    assets.feed((ROOT / 'index.html').read_text(encoding='utf-8'))
    if not assets.scripts or not assets.styles:
        raise ValueError('Missing JavaScript or CSS')
    for parent, path in assets.styles:
        for link in re.findall(r'url\(["\']?([^"\')]+)', path.read_text(encoding='utf-8')):
            require_file(parent, link)
    script = '\n'.join(p.read_text(encoding='utf-8') for p in assets.scripts)
    if 'feed.json' not in script or '/api/feed' in script or '/logos/' in script:
        raise ValueError('The app needs to use the static feed and packaged logos')
    if require_file(SITE, 'feed.json').read_bytes() != Path('public/feed.json').read_bytes():
        raise ValueError('The output feed does not match the validated snapshot')
    print('Verified the production site at a nested repository URL.')

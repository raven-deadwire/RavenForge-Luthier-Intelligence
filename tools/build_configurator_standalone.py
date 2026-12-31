#!/usr/bin/env python3
"""Build one review HTML with exact original image bytes and local code embedded.

Scripts are embedded as data URLs to preserve bytes and parser order.
No network or adjacent files are needed after export.
"""
import argparse
from html import escape
import base64
import json
import mimetypes
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
MEDIA = [
    *[str(p.relative_to(ROOT)) for p in sorted((ROOT/'assets/configurator-materials/native-v15').glob('*.webp'))],
    *[f'assets/configurator-front/{model}-front-reference.svg' for model in ['askr','embla']],
    'assets/configurator-materials/wood-neck-atlas-v11.webp',
    *[f'assets/configurator-materials/wood-{group}-atlas-v8.webp' for group in ['body','fretboard','top']],
    'Edda Prototype Design.png', 'EMBLA Prototype Design.png', 'ASKR Prototype Design.png',
    'assets/configurator-gramr-reference.svg', 'assets/configurator-gramr-rear-reference.svg',
    'assets/configurator-materials/ash-illustrative.webp',
    *[f'assets/configurator-bindrune/c{i}.svg' for i in range(1, 5)],
    'assets/configurator-bindrune/layouts-v5.png',
    'assets/configurator-rear/edda-rear-bolton-v6.webp',
    *[f'assets/configurator-rear/{model}-rear-reference.svg' for model in ['embla', 'askr']],
]


def data_url(name):
    mime = mimetypes.guess_type(name)[0] or 'application/octet-stream'
    return f'data:{mime};base64,' + base64.b64encode((ROOT / name).read_bytes()).decode()


NOTICES = ('react-LICENSE', 'babel-LICENSE', 'html2pdf-LICENSE',
           'html2pdf.bundle.min.js.LICENSE.txt')


def build():
    html = (ROOT / 'configurator-preview.html').read_text(encoding='utf-8')
    materials = (ROOT / 'assets/configurator-materials.js').read_text(encoding='utf-8')
    required = set(re.findall(r'assets/configurator-materials/native-v15/[\w-]+\.webp', materials))
    if not required or required.difference(MEDIA):
        raise ValueError(f'Incomplete native textures: {sorted(required.difference(MEDIA))}')

    def script(match):
        name = match[1]
        source = base64.b64encode((ROOT / name).read_bytes()).decode('ascii')
        return f'<script src="data:text/javascript;charset=utf-8;base64,{source}"></script>'

    html = re.sub(r'<script src="(?:\./)?(assets/(?:vendor/)?[\w.-]+\.js)(?:\?[^"]*)?"></script>',
                  script, html)
    html = re.sub(r'<link rel="stylesheet" href="(?:\./)?(assets/[\w.-]+\.css)(?:\?[^"]*)?">',
                  lambda m: '<style>' + (ROOT / m[1]).read_text(encoding='utf-8') + '</style>', html)
    for name in ('assets/favicon.png', 'assets/apple-touch-icon.png'):
        html = html.replace(f'href="{name}"', f'href="{data_url(name)}"')
    html = html.replace('src="./ravenforge.png"', 'src="' + data_url('ravenforge.png') + '"')
    if (re.search(r'<script\b[^>]*\bsrc\s*=(?!["]data:)|<link\b[^>]*\brel=["\x27]stylesheet', html, re.I)
            or html.count('<body>') != 1 or html.count('</body>') != 1):
        raise ValueError('Unbundled resource or unexpected preview markup')

    payload = json.dumps({name: data_url(name) for name in MEDIA}, separators=(',', ':'))
    html = html.replace('<body>', '<body>\n<script>globalThis.RavenForgePreviewMedia='
                        + payload.replace('<', r'\u003c') + ';</script>', 1)
    notices = []
    for name in NOTICES:
        content = (ROOT / 'assets/vendor' / name).read_text(encoding='utf-8')
        if not content.strip():
            raise ValueError(f'Empty notice: {name}')
        notices.append(name + '\n' + content)
    credits = ('<details><summary>Third-party licenses · React / ReactDOM / Babel / html2pdf.js</summary>'
               '<pre style="white-space:pre-wrap;overflow-wrap:anywhere">'
               + escape('\n\n'.join(notices)) + '</pre></details>')
    return html.replace('</body>', credits + '\n</body>', 1)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(build(), encoding='utf-8')
    print(args.output)

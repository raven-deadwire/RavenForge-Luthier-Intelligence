"""Run with Python 3.10+, Playwright, Chromium and PyMuPDF. No web server."""
import base64
from html import unescape
import json
from pathlib import Path
import re
import shutil
import tempfile

import fitz
from playwright.sync_api import sync_playwright, expect

import build_configurator_standalone as app

ROOT = app.ROOT
LANG = {'en': 'RavenForge Instrument Configurator', 'ko': 'RavenForge 악기 컨피규레이터',
        'de': 'RavenForge Instrumentenkonfigurator'}


def check_pdf(path):
    with fitz.open(path) as doc:
        assert doc.is_pdf and 1 <= len(doc) <= 2
        for page in doc:
            assert abs(page.rect.width - 595) < 2 and abs(page.rect.height - 842) < 2
            pixels = page.get_pixmap(colorspace=fitz.csGRAY).samples
            assert sum(x < 210 for x in pixels) > 1000, 'blank page'
        return len(doc)


def browser_test(path, out, standalone):
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which('chromium'))
        context = browser.new_context(offline=True, service_workers='block', accept_downloads=True,
                                      viewport={'width': 1440, 'height': 1000})
        origin = 'http://127.0.0.1:8799/'
        probe = 'https://offline-check.invalid/blocked'
        blocked = []

        def guard(route):
            url = route.request.url
            if url == probe:
                blocked.append(url)
                return route.abort()
            if not standalone and url.startswith(origin):
                from urllib.parse import unquote
                local = (ROOT / unquote(url[len(origin):].split('?')[0])).resolve()
                if local.is_relative_to(ROOT) and local.is_file():
                    return route.fulfill(path=local)
            if url.startswith(('data:', 'blob:')) or url == path.as_uri():
                return route.continue_()
            errors.append(url[:150])
            route.abort()

        context.route('**/*', guard)
        context.route_web_socket('**/*', lambda ws: (errors.append(ws.url), ws.close()))
        control = context.new_page()
        assert control.evaluate("url => fetch(url).then(()=>false,()=>true)", probe)
        assert blocked == [probe]
        control.close()
        page = context.new_page()
        page.on('pageerror', lambda err: errors.append(str(err)[:200]))
        page.on('requestfailed', lambda req: errors.append(req.url[:140]))
        page.on('request', lambda req: errors.append(req.url[:140])
                if req.url.startswith(('http:', 'https:')) and not (
                    not standalone and req.url.startswith(origin)) else None)
        try:
            page.goto(path.as_uri() if standalone else origin + path.name, timeout=60000)
            expect(page.locator('h1')).to_be_visible(timeout=20000)
            print(page.evaluate("[React.version,ReactDOM.version,Babel.version,typeof html2pdf]"))
            assert page.evaluate('React.version==="18.3.1" && ReactDOM.version.startsWith("18.3.1") && Babel.version==="7.29.2" && typeof html2pdf==="function"')
            for lang, title in LANG.items():
                button = page.locator(f'[data-language="{lang}"]')
                button.click()
                expect(page.locator('h1')).to_have_text(title)
                for model in ('EDDA', 'EMBLA', 'ASKR', 'GRAMR'):
                    page.locator(f'[data-model="{model}"]').click()
                    preview = page.locator('#instrument-preview')
                    expect(preview).to_have_attribute('data-preview-model', model)
                    for side in ('back', 'front'):
                        preview.locator(f'button[data-preview-side="{side}"]').click()
                        expect(preview.locator(f'.rf-preview-stage[data-view="{side}"] svg').first).to_be_visible()
                    assert page.evaluate('Array.from(document.images).every(i=>i.complete && i.naturalWidth>0)')
                    with page.expect_download(timeout=60000) as result:
                        page.locator('[data-save-pdf]').click()
                    download = result.value
                    assert download.suggested_filename == f'RavenForge_{model}_Specification.pdf'
                    target = out / f'{lang}-{model}.pdf'
                    download.save_as(target)
                    pages = check_pdf(target)
                    expect(button).to_have_attribute('aria-pressed', 'true')
                    expect(page.locator('h1')).to_have_text(title)
                    expect(page.locator('[data-save-pdf]')).to_be_enabled()
                    print('PASS', path.name, lang, model, pages, 'pages', flush=True)
            if standalone:
                page.locator('[data-step="5"]').click()
                page.locator('#special-instructions').fill(('Finish detail 0123456789\n' * 40)[:1000])
                with page.expect_download(timeout=60000) as result:
                    page.locator('[data-save-pdf]').click()
                target = out / 'long.pdf'
                result.value.save_as(target)
                assert check_pdf(target) == 2
                print('PASS long PDF 2 pages')
            assert not errors, errors[:6]
            print('PASS Chromium', browser.version, 'offline, no network or page errors')
        finally:
            if errors:
                print('Errors:', errors[:6])
            browser.close()


def check_build():
    source = (ROOT / 'configurator-preview.html').read_text(encoding='utf-8')
    scripts = re.findall(r'<script[^>]+src="([^"]+)"', source)
    assert [s.removeprefix("./") for s in scripts if 'vendor/' in s] == [
        'assets/vendor/react.production.min.js?v=18.3.1',
        'assets/vendor/react-dom.production.min.js?v=18.3.1',
        'assets/vendor/babel.min.js?v=7.29.2',
        'assets/vendor/html2pdf.bundle.min.js?v=0.10.1']
    html = app.build()
    embedded = re.findall(r'<script[^>]+src="([^"]+)"', html)
    assert len(embedded) == len(scripts)
    for url, original in zip(embedded, scripts):
        assert url.startswith('data:text/javascript;')
        assert base64.b64decode(url.split(',', 1)[1], validate=True) == (
            ROOT / original.split('?')[0]).read_bytes()
    assert not re.search(r'<link[^>]*rel="stylesheet"|@import\s', html)
    for css in ('configurator-tailwind.css', 'configurator-preview.css'):
        assert (ROOT / 'assets' / css).read_text(encoding='utf-8') in html
    notice = unescape(html.split('<summary>Third-party licenses')[1])
    for name in ('react-LICENSE', 'babel-LICENSE', 'html2pdf-LICENSE',
                 'html2pdf.bundle.min.js.LICENSE.txt'):
        assert (ROOT / 'assets/vendor' / name).read_text(encoding='utf-8') in notice
    data = json.JSONDecoder().raw_decode(html.split('globalThis.RavenForgePreviewMedia=', 1)[1])[0]
    assert set(data) == set(app.MEDIA) and len(data) >= 28
    for name, value in data.items():
        assert base64.b64decode(value.split(',', 1)[1], validate=True) == (ROOT / name).read_bytes()
    for name in ('assets/favicon.png', 'assets/apple-touch-icon.png', 'ravenforge.png'):
        assert app.data_url(name) in html
    print('PASS: original bytes', len(data) + 3, 'images,', len(scripts), 'scripts, 2 CSS, 4 notices')
    return html


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run without -O')
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        built = out / 'original.html'
        built.write_text(check_build(), encoding='utf-8')
        moved = out / '이동 # offline' / 'renamed.html'
        moved.parent.mkdir()
        built.rename(moved)
        assert list(moved.parent.iterdir()) == [moved]
        browser_test(moved, out, True)
        browser_test(ROOT / 'configurator-preview.html', out, False)

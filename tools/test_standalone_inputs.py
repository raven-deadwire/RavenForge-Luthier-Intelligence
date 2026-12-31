"""Offline packaging failure cases. Run with Python's standard library."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import re
from unittest.mock import patch

import build_configurator_standalone as app
import package_configurator_preview as package


class InputChecks(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        override = patch.object(app, 'ROOT', root)
        original = app.ROOT
        self.template = root / 'configurator-preview.html'
        self.template.write_bytes((original / self.template.name).read_bytes())
        (root / 'assets').mkdir()
        for src in (original / 'assets').glob('configurator-*'):
            if src.suffix in ('.js', '.css'):
                (root / 'assets' / src.name).write_bytes(src.read_bytes())
        for name in [*app.MEDIA, 'ravenforge.png', 'assets/favicon.png', 'assets/apple-touch-icon.png',
                     *('assets/vendor/' + n for n in (*app.NOTICES,
                       'react.production.min.js', 'react-dom.production.min.js',
                       'babel.min.js', 'html2pdf.bundle.min.js'))]:
            target = root / name
            target.parent.mkdir(exist_ok=True, parents=True)
            target.write_bytes(b'fixture')
        override.start()
        self.addCleanup(override.stop)

    def test_source_package(self):
        template = self.template.read_text(encoding='utf-8')
        scripts = re.findall(r'<script src="(?:\./)?(assets/[^"?]+)', template)
        required = {*scripts, *app.MEDIA, 'ravenforge.png', 'assets/apple-touch-icon.png',
                    'assets/favicon.png', 'tools/build_configurator_standalone.py',
                    *('assets/vendor/' + name for name in app.NOTICES)}
        self.assertFalse(required.difference(package.FILES))

    def test_cdn_reintroduced(self):
        for url in ['https://example.invalid/test.js', '//example.invalid/test.js']:
            with self.subTest(url=url):
                self.template.write_text(f"<body><script defer src='{url}'></script></body>")
                with self.assertRaisesRegex(ValueError, 'Unbundled'):
                    app.build()

    def test_no_fallback(self):
        for name in ['assets/vendor/babel.min.js', 'assets/vendor/react-LICENSE',
                     'assets/vendor/html2pdf.bundle.min.js.LICENSE.txt',
                     'assets/configurator-materials/native-v15/ash.webp']:
            with self.subTest(name=name):
                path = app.ROOT / name
                path.unlink()
                with self.assertRaises(FileNotFoundError):
                    app.build()
                path.write_bytes(b'fixture')

    def test_empty_license(self):
        (app.ROOT / 'assets/vendor/html2pdf-LICENSE').write_bytes(b'')
        with self.assertRaisesRegex(ValueError, 'Empty notice'):
            app.build()

    def test_missing_at_discovery(self):
        with patch.object(app, 'MEDIA', [p for p in app.MEDIA if not p.endswith('/ash.webp')]):
            with self.assertRaisesRegex(ValueError, 'Incomplete native'):
                app.build()


if __name__ == '__main__':
    unittest.main(verbosity=2)

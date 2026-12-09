/* Render only the product copy and manual in a DOM; never load external resources.
 * This is a content/link contract, not a visual browser test. */
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const { JSDOM } = require('jsdom');
const root = path.resolve(__dirname, '..');
const read = file => fs.readFileSync(path.join(root, file), 'utf8');

function validateProductContent(product, lang) {
  if (!product) throw new Error(`${lang}: Missing Chimera product section`);
  const require = (condition, message) => {
    if (!condition) throw new Error(`${lang}: ${message}`);
  };
  const one = (scope, selector) => {
    const nodes = scope.querySelectorAll(selector);
    require(nodes.length === 1, `Expected one required product element: ${selector}`);
    return nodes[0];
  };
  const copy = (scope, key) => one(scope, `[data-chimera-key="${key}"]`);
  for (const node of product.querySelectorAll('[data-chimera-key], [data-chimera-alt]')) {
    const value = (node.hasAttribute('data-chimera-alt') ? node.alt : node.textContent).trim();
    require(value && value !== 'undefined', `missing translation: ${node.outerHTML}`);
  }

  // Required sections are asserted explicitly: scanning surviving nodes alone
  // would let a whole block disappear unnoticed.
  const fresh = one(product, '#chimera-new170');
  for (const key of ['newTitle', 'newAmpsTitle', 'newAmps', 'newRecTitle', 'newRec',
                     'newArtTitle', 'newArt']) copy(fresh, key);
  require(fresh.querySelectorAll('.rf-chimera-nastrond-features > article').length === 3,
          'The 1.7 block requires three feature cards');
  const workflow = one(product, '#chimera-workflow');
  for (const key of ['workflowTitle', 'easyFeature', 'autoFeature', 'workflowGuide']) copy(workflow, key);
  const rigs = one(product, '#chimera-rigs');
  copy(rigs, 'rigsTitle'); copy(rigs, 'features');
  const modes = one(rigs, '.rf-chimera-nastrond-features');
  require(modes.querySelectorAll(':scope > article').length === 3, 'The rigs block requires three mode cards');
  for (const mode of ['Classic', 'Dual', 'Matrix']) {
    require(copy(modes, mode.toLowerCase()).closest('article').querySelector('h4').textContent === mode,
            'Missing named mode: ' + mode);
  }
  const fx = one(product, '#chimera-fx');
  for (const key of ['fxTitle', 'preCount', 'preTitle', 'preBody', 'postCount', 'postTitle', 'postBody']) copy(fx, key);
  require(fx.querySelectorAll('.rf-chimera-fx-row').length === 2, 'The effects block requires the PRE and POST rows');
  const soundTools = one(product, '#chimera-sound-tools');
  copy(soundTools, 'toolsTitle');
  require(soundTools.querySelectorAll('.rf-chimera-modes > article').length === 4,
          'The tools block requires four cards');
  for (const tool of ['dyn', 'synth', 'creative', 'tuner']) {
    copy(soundTools, tool + 'Title'); copy(soundTools, tool + 'Body');
  }
  const hero = one(product, '.rf-chimera-preview');
  require(hero.querySelector('figcaption')?.textContent.includes('Crom Cruach'),
          'Matrix hero requires the Crom Cruach signature preset label');
  const shots = [
    [hero, 'screenAlt', 'screen', 'matrix-hero-beta170-linux.png'],
    [fresh, 'atelierAlt', 'atelierCaption', 'head-atelier-beta170-linux.png'],
    [workflow, 'easyShotAlt', 'easyCaption', 'easy-beta170-linux.png'],
    [rigs, 'rigsAlt', 'rigsCaption', 'head-matrix-beta170-linux.png'],
    [fx, 'preAlt', 'preCaption', 'pre-board-beta170-linux.png'],
    [fx, 'postAlt', 'postCaption', 'post-rack-beta170-linux.png'],
    [soundTools, 'dynShotAlt', 'dynCaption', 'dynamics-beta170-linux.png'],
    [soundTools, 'synthShotAlt', 'synthCaption', 'synth-beta170-linux.png'],
    [soundTools, 'creativeAlt', 'creativeCaption', 'creative-beta170-linux.png'],
    [soundTools, 'tunerAlt', 'tunerCaption', 'tuner-beta170-linux.png']
  ];
  require(product.querySelectorAll('img').length === shots.length, 'Product requires exactly ten released screenshots');
  for (const [scope, alt, caption, file] of shots) {
    const image = one(scope, `img[data-chimera-alt="${alt}"]`);
    const source = `assets/chimera/${file}`;
    require(image.getAttribute('src') === source, `${file} screenshot is missing or replaced`);
    const figure = image.closest('figure');
    require(figure && scope.contains(figure), `${file} screenshot requires a figure`);
    copy(figure, caption);
    require(image.closest('a')?.getAttribute('href') === source,
            `${file} screenshot must link to its full-size image`);
  }
  for (const key of ['download', 'downloadNote', 'previewUpdate', 'presetUpdate', 'signing',
                     'aaxWin', 'aaxMac', 'aaxNote', 'aaxRelease',
                     'beta', 'update']) copy(product, key);
}

function collectInventory() {
  const inventory = [];
  for (const lang of ['en', 'ko', 'de']) {
    const homepageFile = {en: 'index.html', ko: 'ko.html', de: 'de.html'}[lang];
    const home = new JSDOM(read(homepageFile), {url: 'https://example.test/', runScripts: 'outside-only'});
    home.window.document.documentElement.lang = lang;
    const productFeatures = ['.rf-chimera-preview', '#chimera-new170', '#chimera-workflow',
      '#chimera-rigs', '#chimera-fx', '#chimera-sound-tools'].join(',');
    const featureCopy = () => [...home.window.document.querySelectorAll(productFeatures)]
      .flatMap(section => [...section.querySelectorAll('[data-chimera-key], [data-chimera-alt]')])
      .map(node => [
        node.getAttribute('data-chimera-key') || node.getAttribute('data-chimera-alt'),
        node.getAttribute('data-chimera-key') ? node.textContent : node.getAttribute('alt')
      ]);
    const staticFeatures = featureCopy();
    home.window.eval(read('assets/chimera.js'));
    if (JSON.stringify(staticFeatures) !== JSON.stringify(featureCopy())) {
      throw new Error(`${lang}: feature highlights must be translated in static markup`);
    }
    const product = home.window.document.querySelector('#chimera');
    validateProductContent(product, lang);
    const manual = new JSDOM(read('manual/chimera.html'), {url: 'https://example.test/manual/chimera.html', runScripts: 'outside-only'});
    manual.window.localStorage.setItem('chimeraManualLang', lang);
    for (const script of manual.window.document.querySelectorAll('script:not([src])')) manual.window.eval(script.textContent);
    for (const id of ['headControlBody', 'signalNavigationBody', 'graphicalEQBody']) {
      if (!manual.window.document.getElementById(id)?.textContent.trim()) {
        throw new Error(`${lang}: Missing direct editing manual content: ${id}`);
      }
    }
    const downloadLink = manual.window.document.getElementById('productDownloadLink');
    if (downloadLink?.getAttribute('href') !== '../index.html#chimera' || !downloadLink.textContent.trim()) {
      throw new Error(`${lang}: Manual update guidance needs the product download link`);
    }
    const ampImages = [...manual.window.document.querySelectorAll('#ampModels img')];
    if (ampImages.length !== 36 || ampImages.some(image =>
        !/^https:\/\/raw\.githubusercontent\.com\/raven-deadwire\/SpectralForge-Chimera-Amp-Matrix\/[a-f0-9]{40}\/Assets\/Artwork\/HeadShells\/head-shell-\d{2}\.png$/.test(image.getAttribute('src')))) {
      throw new Error(`${lang}: All 36 active manual amps require the complete production enclosure artwork`);
    }
    for (const image of manual.window.document.querySelectorAll('.workflow-asset img')) {
      if (/\/Assets\/Artwork\/a[^/]+\.(png|jpg)$/.test(image.getAttribute('src'))) {
        throw new Error(`${lang}: A workflow still displays superseded amp artwork`);
      }
    }
    for (const [file, scope] of [[homepageFile, product], ['manual/chimera.html', manual.window.document]]) {
      const links = [...scope.querySelectorAll('[href], img[src]')].map(node => ({
        url: node.getAttribute(node.tagName === 'IMG' ? 'src' : 'href'),
        image: node.tagName === 'IMG', alt: node.tagName === 'IMG' ? node.alt : undefined,
        text: node.tagName === 'A' ? node.textContent : undefined
      }));
      inventory.push({file, lang, links, text: scope.textContent,
        downloadNote: scope.querySelector('[data-chimera-key=downloadNote]')?.textContent,
        releaseVersion: scope.querySelector('.rf-chimera-version')?.textContent,
        presets: file.startsWith('manual') ? scope.querySelectorAll('#presetTable tbody tr').length : undefined,
        stats: file === homepageFile ? [...scope.querySelectorAll('.rf-chimera-stats dd')].map(n => Number(n.textContent)) : undefined,
        models: file.startsWith('manual') ? Object.fromEntries(['preModels', 'ampModels', 'postModels'].map(id => [id, scope.querySelectorAll(`#${id} .model-card`).length])) : undefined});
    }
    home.window.close(); manual.window.close();
  }
  return inventory;
}

module.exports = { validateProductContent };
if (require.main === module) process.stdout.write(JSON.stringify(collectInventory()));

#!/usr/bin/env node
'use strict';
// Chromium layout/interaction evidence; no mocked images, APIs or styles.
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const http = require('node:http');
const {createHash} = require('node:crypto');
const {chromium} = require('playwright');
const root = path.resolve(__dirname, '..');
const output = path.resolve(process.env.CHIMERA_QA_DIR || 'validation/chimera-browser');
const publicURL = 'https://raven-deadwire.github.io/RavenForge-Luthier-Intelligence/';
const live = process.argv.includes('--public');
const widths = [1440, 1024, 820, 768, 761, 760, 640, 390, 360, 320];
const languages = {en:'EN',ko:'KR',de:'DE'};
const markers = {en:'Select image to enlarge',ko:'이미지를 눌러 확대',de:'Bild zum Vergrößern auswählen'};
const report = {schema:1,target:live?'public':'candidate',started:new Date().toISOString(),cases:[],links:[],errors:[]};
let browser, server;
async function main() {
  await fs.mkdir(output,{recursive:true});
  let base = publicURL;
  if (!live) {
    server = http.createServer(async(req,res)=>{
      try {
        let relative = decodeURIComponent(new URL(req.url,'http://localhost').pathname);
        if (relative.endsWith('/')) relative += 'index.html';
        const file = path.resolve(root,'.'+relative);
        assert(file.startsWith(root+path.sep));
        const type = {'.html':'text/html; charset=utf-8','.js':'text/javascript','.css':'text/css','.png':'image/png','.webp':'image/webp','.json':'application/json'}[path.extname(file)] || 'application/octet-stream';
        res.writeHead(200,{'Content-Type':type}).end(await fs.readFile(file));
      } catch {res.writeHead(404).end('Not found');}
    });
    await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
    base = `http://127.0.0.1:${server.address().port}/`;
  }
  browser = await chromium.launch({headless:true});
  report.browser = browser.version();
  const context = await browser.newContext({reducedMotion:'reduce'});
  const page = await context.newPage();
  const assetURLs={};
  page.on('pageerror',error=>report.errors.push(error.message));
  // Pages' generated deployment workflow does not emit workflow_run here.
  // Main-branch QA waits for public product bytes instead of a workflow name.
  if(live) {
    const digest=bytes=>createHash('sha256').update(bytes).digest('hex');
    const product=html=>html.match(/<section\b[^>]*\bid="chimera"[^>]*>[\s\S]*?<\/section>/)?.[0];
    const localHTML=await fs.readFile(path.join(root,'index.html'),'utf8');
    const expected={};
    for(const file of ['assets/chimera.css','assets/chimera.js']) expected[file]=digest(await fs.readFile(path.join(root,file)));
    const deadline=Date.now()+240000;
    let ready=false,lastError;
    while(Date.now()<deadline) {
      try {
        const htmlResponse=await context.request.get(base,{timeout:20000});
        assert.equal(htmlResponse.status(),200);
        const html=await htmlResponse.text();
        assert.equal(product(html),product(localHTML),'Public product markup has not updated');
        for(const file of Object.keys(expected)) {
          const suffix=file.split('/').pop().replace('.','\\.');
          const expression=new RegExp('(?:href|src)="([^"]*'+suffix+'[^"]*)"');
          const url=html.match(expression)?.[1];assert(url,'Missing deployed '+file);
          assetURLs[file]=new URL(url,base).href;
          const response=await context.request.get(assetURLs[file],{timeout:20000});
          assert.equal(response.status(),200);assert.equal(digest(await response.body()),expected[file],'Public asset has not updated: '+file);
        }
        ready=true;break;
      } catch(e) {lastError=e.message;console.log('Waiting for Pages: '+lastError);await new Promise(resolve=>setTimeout(resolve,15000));}
    }
    assert(ready,'Pages readiness timeout: '+lastError);
    report.deploymentReady=new Date().toISOString();
  }
  // Verify which CSS/JS bytes the deployed browser actually receives.
  report.sourceHashes = {};
  for (const file of ['assets/chimera.css','assets/chimera.js']) {
    const response = await context.request.get(assetURLs[file] || new URL(file,base).href);
    assert.equal(response.status(),200,file);
    const bytes = await response.body();
    report.sourceHashes[file] = createHash('sha256').update(bytes).digest('hex');
    if(live) assert.equal(report.sourceHashes[file],createHash('sha256').update(await fs.readFile(path.join(root,file))).digest('hex'),'Deployed asset differs: '+file);
  }
  await page.goto(base+'#chimera',{waitUntil:'domcontentloaded',timeout:60000});
  await page.locator('#chimera').waitFor({state:'visible'});
  for (const width of widths) for (const [lang,label] of Object.entries(languages)) {
    const item = {width,lang,checks:[],errors:[]}; report.cases.push(item);
    const check = async(name,fn)=>{
      try {item.checks.push({name,status:'PASS',detail:await fn()});}
      catch(e) {item.errors.push(name+': '+e.message);item.checks.push({name,status:'FAIL',error:e.message});}
    };
    await page.setViewportSize({width,height:960});
    await page.getByRole('button',{name:label,exact:true}).click();
    await page.waitForFunction(lang=>document.documentElement.lang===lang,lang);
    await page.evaluate(()=>document.fonts.ready);
    await check('localized captions, descriptions and links',async()=>{
      await page.waitForFunction(marker=>document.querySelector('[data-chimera-key="rigsCaption"]').textContent.includes(marker),markers[lang]);
      const alts = await page.locator('#chimera img').evaluateAll(nodes=>nodes.map(e=>e.alt));
      assert.equal(alts.length,14);
      assert(alts.every(x=>x.length>30 && x.includes('1.7.0-beta.1') && x.includes('Linux')),JSON.stringify(alts));
      const captions = await page.locator('#chimera figcaption').allTextContents();
      assert.equal(captions.length,14);
      assert(captions.every(x=>x.includes('1.7.0-beta.1') && x.includes('Linux') && x.includes(markers[lang])),JSON.stringify(captions));
      assert((await page.locator('.rf-chimera-preview figcaption').innerText()).includes('Crom Cruach'));
      assert((await page.locator('[data-chimera-story]').getAttribute('href')).endsWith('/'+lang+'.html'));
      assert(!(await page.locator('#chimera').innerText()).includes('undefined'));
      return captions;
    });
    await check('1.7 highlights and feature cards remain within viewport', async () => {
      const heading = {en: 'New in 1.7', ko: '1.7의 새 기능', de: 'Neu in 1.7'};
      assert.equal((await page.locator('#chimera-new170 h3').innerText()).trim(), heading[lang]);
      for (const [section, count] of [['chimera-new170', 3], ['chimera-workflow', 2], ['chimera-rigs', 3], ['chimera-cab', 2],
                                      ['chimera-fx', 2], ['chimera-sound-tools', 4]]) {
        const cards=page.locator('#'+section+' article');
        assert.equal(await cards.count(),count,section);
        for (const card of await cards.all()) {
          const body=(await card.locator('p').last().innerText()).trim();
          assert(body.length>20 && body!=='undefined',section+': '+body);
          const box=await card.boundingBox();
          assert(box && box.x>=0 && box.x+box.width<=width+1, 'Feature card exceeds viewport: '+section);
        }
      }
    });
    await check('uncropped images, proportions and full-size links',async()=>{
      for(const locator of await page.locator('#chimera img').all()) {
        await locator.scrollIntoViewIfNeeded();
        await locator.evaluate(img=>img.decode());
      }
      const geometry = await page.locator('#chimera img').evaluateAll(nodes=>nodes.map(e=>{
        const r=e.getBoundingClientRect(),p=e.parentElement.getBoundingClientRect();
        return {src:e.getAttribute('src'),href:e.closest('a')?.getAttribute('href'),x:r.x,y:r.y,width:r.width,height:r.height,right:r.right,bottom:r.bottom,natural:[e.naturalWidth,e.naturalHeight],parent:{x:p.x,y:p.y,right:p.right,bottom:p.bottom}};
      }));
      assert.equal(geometry.length,14);
      const natural=src=>src.includes('cabinet-editor-')?[1042,820]:[1188,814];
      for(const g of geometry) {
        assert(g.src.endsWith('-beta170-linux.png'),g.src);
        assert.equal(g.href,g.src);
        assert.deepEqual(g.natural,natural(g.src));
        assert(Math.abs(g.width/g.height-g.natural[0]/g.natural[1])<0.002,'Aspect ratio: '+g.src);
        assert(g.width>0 && g.x>=0 && g.right<=width+1,'Horizontal clipping: '+JSON.stringify(g));
        assert(g.x>=g.parent.x-1 && g.right<=g.parent.right+1 && g.y>=g.parent.y-1 && g.bottom<=g.parent.bottom+1,'Parent clips '+g.src);
      }
      return geometry;
    });
    await check('no page or product horizontal overflow',async()=>{
      const result = await page.evaluate(()=>{
        const w=document.documentElement.clientWidth;
        return {viewport:w,scroll:document.documentElement.scrollWidth,overflow:[...document.querySelectorAll('#chimera *')].filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&(r.left<-.5||r.right>w+1);}).map(e=>({tag:e.tagName,cls:e.className,right:e.getBoundingClientRect().right}))};
      });
      assert(result.scroll<=result.viewport+1,JSON.stringify(result));assert.equal(result.overflow.length,0,JSON.stringify(result.overflow));return result;
    });
    await check('aligned product statistics',async()=>{
      const values=await page.locator('.rf-chimera-stats dd').allTextContents();
      assert.deepEqual(values.map(Number),[36,99,3]);
      const tops=await page.locator('.rf-chimera-stats dd').evaluateAll(nodes=>nodes.map(e=>e.getBoundingClientRect().top));
      assert(Math.max(...tops)-Math.min(...tops)<1,'Statistic values drift with wrapped labels: '+tops);return tops;
    });
    if(width===1440) await check('original-image popup links',async()=>{
      const opened=[];
      const box=page.locator('#image-popup'),shown=page.locator('#popup-img');
      for(const link of await page.locator('.rf-chimera-preview a,#chimera-new170 figure a,#chimera-cab figure a,#chimera-fx figure a').all()){
        const href=await link.getAttribute('href');
        const size=href.includes('cabinet-editor-')?[1042,820]:[1188,814];
        // A plain click enlarges the screenshot in the page.
        const pages=context.pages().length;
        await link.click();
        await page.waitForFunction(()=>!document.getElementById('image-popup').classList.contains('hidden'));
        assert.equal(context.pages().length,pages,'A plain click opened a new tab');
        await shown.evaluate(img=>img.decode());
        assert.equal(await shown.evaluate(img=>img.src),new URL(href,base).href);
        assert.equal(await shown.getAttribute('alt'),await link.locator('img').getAttribute('alt'));
        assert.deepEqual(await shown.evaluate(img=>[img.naturalWidth,img.naturalHeight]),size);
        const fit=await shown.evaluate(img=>{const r=img.getBoundingClientRect();return r.left>=0&&r.top>=0&&r.right<=innerWidth&&r.bottom<=innerHeight;});
        assert(fit,'Enlarged screenshot leaves the viewport: '+href);
        assert((await shown.boundingBox()).width>(await link.locator('img').boundingBox()).width,'Screenshot did not get larger: '+href);
        assert.equal(await page.evaluate(()=>document.activeElement.id),'popup-close');
        await page.keyboard.press('Escape');
        await page.waitForFunction(()=>document.getElementById('image-popup').classList.contains('hidden'));
        assert(await link.evaluate(node=>document.activeElement===node),'Focus did not return to the screenshot');
        assert.equal(await box.locator('.modal-content').evaluate(node=>node.style.maxWidth),'');
        // A modified click still opens the file itself.
        const tabPromise=context.waitForEvent('page');
        await link.click({modifiers:['ControlOrMeta']});const tab=await tabPromise;
        await tab.waitForLoadState('load');
        assert.equal(tab.url(),new URL(href,base).href);
        assert(await box.evaluate(node=>node.classList.contains('hidden')),'A modified click opened the popup');
        opened.push(tab.url());await tab.close();
      }
      assert.equal(opened.length,6);return opened;
    });
    if([1440,820,760,390,320].includes(width)) {
      // Capture from the top so the sticky header is not painted over section crops.
      await page.evaluate(()=>window.scrollTo(0,0));
      item.screenshotRegions={};
      for(const [name,selector] of [['hero','.rf-chimera-hero'],['new','#chimera-new170'],['rigs','#chimera-rigs'],['cab','#chimera-cab'],['obs','#chimera-obs'],['tools','#chimera-sound-tools'],['downloads','.rf-chimera-downloads']]) item.screenshotRegions[name]=await page.locator(selector).boundingBox();
      await page.screenshot({path:path.join(output,`${width}-${lang}-page.png`),fullPage:true,animations:'disabled'});
    }
    console.log(JSON.stringify({width,lang,errors:item.errors}));
  }
  const downloads = await page.locator('#chimera a[href*="/releases/download/"]').evaluateAll(nodes=>[...new Set(nodes.map(e=>e.href))]);
  for(const url of downloads){
    try {const r=await context.request.head(url,{timeout:60000});assert.equal(r.status(),200);report.links.push({url,status:r.status()});}
    catch(e){report.errors.push(url+': '+e.message);}
  }
  assert(report.cases.every(x=>!x.errors.length) && !report.errors.length,'Browser verification failed; see report.json');
}
main().catch(e=>{report.errors.push(e.message);console.error(e);process.exitCode=1;}).finally(async()=>{
  report.finished=new Date().toISOString();
  await fs.mkdir(output,{recursive:true});await fs.writeFile(path.join(output,'report.json'),JSON.stringify(report,null,2));
  if(browser) await browser.close();if(server) await new Promise(resolve=>server.close(resolve));
});

const assert=require('node:assert/strict');
const fs=require('node:fs/promises'),path=require('node:path');
const {pathToFileURL}=require('node:url');
const manualPath=process.argv[2]||'manual/chimera.html';
const {chromium}=require('playwright');
(async()=>{
 const output=path.resolve(process.env.CHIMERA_QA_DIR||'validation/chimera-browser');
 await fs.mkdir(output,{recursive:true});
 const browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_PATH||undefined,args:['--allow-file-access-from-files']});
 try {
  for(const width of [1200,390]){
   const page=await browser.newPage({viewport:{width,height:820}});
   const errs=[];page.on('pageerror',e=>errs.push(String(e)));
   await page.route(/^https?:/,route=>route.abort());
   await page.goto(pathToFileURL(path.resolve(manualPath)).href,{waitUntil:'domcontentloaded'});
   for(const [lang,title] of [['ko','화면으로 따라 하는 빠른 시작'],['en','Quick start in pictures'],['de','Schnellstart mit Bildern']]){
    await page.locator('button[data-lang='+lang+']').click();
    assert.equal(await page.locator('#visual-title').textContent(),title);
    assert.equal(await page.locator('.vg-card').count(),6);
    assert.equal(await page.locator('#visual-cards .vg-actions li').count(),18);
    assert.equal(await page.locator('#visual-cards .vg-pin').count(),18);
    const images=await page.locator('#visual-cards img').evaluateAll(async imgs=>Promise.all(imgs.map(async img=>{img.loading='eager';await img.decode();return [img.naturalWidth,img.alt]})));
    assert(images.every(([w,alt])=>w===1150&&alt.length>6));
    assert(await page.locator('.vg-reference').evaluateAll(nodes=>nodes.every(n=>document.querySelector(n.getAttribute('href')))));
    const chapters={easy:['easy'],amps:['amps'],pre:['pre'],post:['post'],creative:['creative','synth'],ir:['cabinet-library','cabinet-room'],signal:['dual','matrix'],global:['dynamics']};
    for(const [chapter,ids] of Object.entries(chapters)){
      for(const id of ids){
        const card=page.locator('#'+chapter+' #example-'+id);
        assert.equal(await card.count(),1,chapter+': '+id);
        const data=await card.locator('img').evaluate(async im=>{im.loading='eager';await im.decode();return [im.naturalWidth,im.alt];});
        assert([1150,1188].includes(data[0])&&data[1].length);
        assert(await card.evaluate(n=>n.scrollWidth<=n.clientWidth+1),id+' spills');
      }
    }
    assert.equal(await page.locator('.manual-example').count(),11);
    assert.equal(await page.locator('.manual-path li').count(),20);
    assert.equal(await page.locator('#example-post + .manual-path + .manual-deep-dive').count(),1);
    assert.equal(await page.locator('#synthPageIntro + #example-synth + #synth-basic-waveforms').count(),1);
    assert.equal(await page.locator('#preset-walkthrough-jump').getAttribute('href'),'#preset-walkthrough');
    const preset=page.locator('#preset > #preset-walkthrough');
    assert.equal(await preset.locator('.preset-step').count(),8);
    assert.equal(await preset.locator('.preset-check').count(),8);
    assert((await preset.locator('img').evaluateAll(async imgs=>Promise.all(imgs.map(async im=>{
      im.loading='eager';await im.decode();return im.naturalWidth>300&&im.alt.includes(' · ');
    })))).every(Boolean));
    assert(await preset.evaluate(n=>n.scrollWidth<=n.clientWidth+1));
    for(const step of [6,7]){
     const shot=preset.locator('button[data-preset-view="'+step+'"]');
     await shot.click();
     assert(await page.locator('#visual-zoom-dialog').evaluate(dialog=>dialog.open));
     assert(await page.locator('.vg-dialog-image img').evaluate(async im=>{await im.decode();return im.naturalWidth>300;}));
     await page.keyboard.press('Escape');
     assert(await shot.evaluate(button=>button===document.activeElement));
    }
    const advanced=page.locator('#post .manual-deep-dive');
    assert.equal(await advanced.evaluate(n=>n.open),false);
    await advanced.locator('summary').click();
    assert.equal(await advanced.locator('[data-manual16]:visible').count(),1);
    assert.equal(await advanced.locator('[data-manual16]:visible').getAttribute('lang'),lang);
    await advanced.locator('summary').click();
    const zoom=page.locator('#example-cabinet-library .vg-zoom');
    await zoom.click();
    assert(await page.locator('#visual-zoom-dialog').evaluate(n=>n.open));
    assert.equal(await page.locator('.vg-dialog-image img').evaluate(async im=>{await im.decode();return im.naturalWidth;}),1188);
    await page.locator('.vg-close').click();
    assert(await zoom.evaluate(button=>button===document.activeElement));
    assert(await page.locator('#visual-guide').evaluate(n=>n.scrollWidth<=n.clientWidth+1),'guide spills horizontally');
    await page.locator('#visual-step-4 .vg-zoom').click();
    assert(await page.locator('#visual-zoom-dialog').evaluate(n=>n.open));
    await page.locator('.vg-dialog-image img').evaluate(im=>im.decode());
    await page.keyboard.press('Escape');
    assert.equal(await page.locator('#visual-zoom-dialog').evaluate(n=>n.open),false);
   }
   const more=page.locator('#quick details.vg-reading');
   assert.equal(await more.evaluate(n=>n.open),false);await more.locator('summary').click();assert(await more.evaluate(n=>n.open));
   assert.deepEqual(errs,[]);
   await page.locator('button[data-lang=ko]').click();await page.locator('#visual-guide').evaluate(n=>n.scrollIntoView());
   await page.screenshot({path:path.join(output,'visual-manual-'+width+'.png')});
   await page.locator('#example-post').screenshot({path:path.join(output,'inline-post-'+width+'.png')});
   await page.locator('#manual-mode-screens').screenshot({path:path.join(output,'inline-rigs-'+width+'.png')});
   await page.locator('.preset-step').last().screenshot({path:path.join(output,'preset-save-'+width+'.png')});
   await page.close();
   console.log('Visual manual PASS:',width,'px, Korean · English · German');
  }
 } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});

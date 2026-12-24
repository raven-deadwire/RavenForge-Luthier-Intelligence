"""Render L12 from its local multilingual manuscripts, diagrams and reference list."""
import csv
import json
import re
from html import escape as esc
from pathlib import Path
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
URL = 'https://raven-deadwire.github.io/RavenForge-Luthier-Intelligence/research/L12'
TITLE = 'L12 — Against the Fetish of Specification'
DATE = '2026-12-24'
LANGS = ('ko','en','de')
PHOTOS = ['gramr/timber-and-spec-sheet', 'gramr/slotted-fingerboard', 'work-01']
CODES = ['B07', 'B02', 'L13', 'A04']
FOLDERS = ['B07','legacy-2026-09-08-sound','L13','legacy-2026-09-10-sound']
SOURCES = json.loads((HERE/'sources.json').read_text(encoding='utf-8'))
DATA = json.loads((HERE/'content.json').read_text(encoding='utf-8'))


def citations(s):
    return re.sub(r'\[(\d+)\]', lambda m: f'<a href="#ref-{m[1]}">[{m[1]}]</a>', esc(s))


def table(rows, cls, caption):
    output = [f'<div class="table-wrap"><table class="{cls}" aria-label="{esc(caption)}">']
    if cls == 'decisions':
        output.append('<thead><tr>'+''.join(f'<th scope="col">{esc(x)}</th>' for x in rows[0])+'</tr></thead>')
        rows = rows[1:]
    output.append('<tbody>')
    for row in rows:
        output.append(f'<tr><th scope="row">{esc(row[0])}</th>'+''.join(f'<td>{esc(x)}</td>' for x in row[1:])+'</tr>')
    return ''.join(output)+'</tbody></table></div>'


def photo(d, number):
    labels = d['labels']
    links = []
    for idx in ([0] if number == 1 else [1,2]):
        src = f'../../assets/works/{PHOTOS[idx]}.webp'
        w,h = ((1600,739),(739,1600),(850,1512))[idx]
        alt = esc(d['photos'][idx])
        links.append(f'<a href="{src}" title="{esc(labels[7])}"><img src="{src}" alt="{alt}" width="{w}" height="{h}" loading="lazy" decoding="async"></a>')
    css = 'wide' if number == 1 else 'pair'
    caption = esc(d['caps'][number-1])
    return f'<figure><div class="{css}">{"".join(links)}</div><figcaption><b>{labels[12]} {number}.</b> {caption}</figcaption></figure>'


def diagram(d,lang,n):
    label = d['labels']
    path = 'fig/'+('claim','tension','test')[n-1]+'-'+lang+'.svg'
    root = ET.parse(HERE/path).getroot()
    alt = esc(root.findtext('{http://www.w3.org/2000/svg}desc'))
    w,h = root.get('width'),root.get('height')
    return (f'<figure><a href="{path}" class="diagram"><img src="{path}" alt="{alt}" width="{w}" height="{h}" loading="lazy"></a>'
            f'<figcaption><b>{label[11]} {n} · {label[10]}.</b> {esc(d["diagrams"][n-1])} '
            f'<a class="zoom" href="{path}">{label[7]}</a></figcaption></figure>')


def render(lang,d):
    lab = d['labels']
    title = TITLE+' — '+d['subtitle']
    lines = ['<!doctype html>',f'<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
             f'<title>{esc(title)} · RavenForge</title><meta name="description" content="{esc(d["excerpt"])}">',
             f'<link rel="canonical" href="{URL}/{lang}.html">']
    lines.extend(f'<link rel="alternate" hreflang="{l}" href="{URL}/{l}.html">' for l in LANGS)
    lines.extend([f'<link rel="alternate" hreflang="x-default" href="{URL}/en.html">',
                  '<link rel="stylesheet" href="l12.css"></head><body><main id="top">',
                  f'<div class="top"><div><div class="brand">RAVENFORGE</div><p class="kicker">{esc(d["journal"])} — L12</p></div>',
                  f'<nav class="langs" aria-label="{lab[6]}">'])
    for l in LANGS:
        current = ' aria-current="page"' if l==lang else ''
        lines.append(f'<a lang="{l}" hreflang="{l}" href="{l}.html"{current}>{l.upper()}</a>')
    lines += ['</nav></div>', f'<h1 lang="en">{TITLE}</h1><p class="sub">{esc(d["subtitle"])}</p>',
              f'<p class="date"><time datetime="{DATE}">{DATE}</time> · v1.0 · {esc(d["status"])}</p>',
              f'<div class="purpose"><strong>{lab[0]}</strong>{esc(d["purpose"])}</div>']
    vals = [TITLE,d['focus'],d['evidence'],d['application'],'B07 · B02 · L13 · A04','B01 — Neck Joint Load Paths and Mechanical Coupling',d['status'],DATE+' / v1.0']
    lines += [table(list(zip(d['head'],vals)),'meta',d['journal']),
              f'<aside class="box"><strong>{lab[1]}</strong>{esc(d["thesis"])}</aside>',
              f'<details><summary>{lab[13]}</summary><ol>']
    for i,section in enumerate(d['sections'],1):
        lines.append(f'<li><a href="#s{i}">{esc(section[0])}</a></li>')
    lines.append('</ol></details>')
    name = 'L12-record-'+lang+'.csv'
    with (HERE/name).open('w',newline='',encoding='utf-8-sig') as file:
        csv.writer(file).writerow(d['fields'].split('|'))
    for i,(heading,*paragraphs) in enumerate(d['sections'],1):
        lines.append(f'<section id="s{i}"><h2>{i}. {esc(heading)}</h2>')
        lines.extend('<p>'+citations(text)+'</p>' for text in paragraphs)
        if i in (1,6):
            lines.append(photo(d,1 if i == 1 else 2))
        if i in (3,4,12):
            lines.append(diagram(d,lang,{3:1,4:2,12:3}[i]))
        if i==5:
            lines.append(table(d['pitch'],'decisions',heading))
        if i==7:
            lines.append(table(d['pickup'],'decisions',heading))
        if i==14:
            lines.append(table(d['choices'],'decisions',heading))
        if i==11:
            lines.append(table(d['rule'],'decisions',heading))
        if i==13:
            lines.append(f'<a class="download" href="{name}" download>{lab[8]}</a><p class="tip">{esc(d["tip"])}</p>')
        lines.append('</section>')
    lines.append(f'<h2>{lab[2]}</h2><p>{esc(d["scope"])}</p><div class="refs"><ol>')
    for j,(text,url) in enumerate(SOURCES,1):
        lines.append(f'<li id="ref-{j}"><a href="{esc(url)}" lang="en">{esc(text)}</a></li>')
    lines += ['</ol></div>',f'<h2>{lab[3]}</h2><ul>']
    for folder,code,topic in zip(FOLDERS,CODES,d['related']):
        lines.append(f'<li><a href="../{folder}/{lang}.html">{code} · {esc(topic)}</a></li>')
    home = 'index' if lang=='en' else lang
    lines += [f'</ul><aside class="box"><strong>{lab[4]}</strong>{esc(d["complete"])}</aside>',
              f'<footer class="foot">RAVENFORGE / L12 · {DATE} · v1.0 · <a href="../../{home}.html#research">{lab[5]}</a> · <a href="#top">{lab[14]}</a></footer>',
              '</main></body></html>']
    (HERE/(lang+'.html')).write_text('\n'.join(lines)+'\n',encoding='utf-8')
    return {'title':title.split(' — ',1)[1],'excerpt':d['excerpt'],'link':f'research/L12/{lang}.html'}


if __name__ == '__main__':
    meta = {'id':'L12','date':DATE,'category':'liberal'}
    for lang in LANGS:
        meta[lang] = render(lang,DATA[lang])
    (HERE/'meta.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

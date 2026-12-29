"""PT site pages -> EN pages in /en/, from a segment table (gen/i18n/en.json).

Every visible text segment (text between tags) and the alt / aria-label / title /
placeholder / meta content attributes is looked up by its exact stripped text.
Missing segments stop the build and are listed, so new canvas text never ships untranslated.
"""
import re, json, html, pathlib

EN_PAGES = ['index.html', 'case-espaco-do-estudante.html', 'case-smart-lab.html', 'case-reino.html', 'case-emserh.html', 'projetos.html']
ATTRS = ('alt', 'aria-label', 'title', 'placeholder')
SKIP_BLOCKS = re.compile(r'(?s)(<(style|script)\b[^>]*>.*?</\2>|<!--.*?-->)')
TEXT = re.compile(r'>([^<]+)<')
ATTR = re.compile(r'\b(%s)="([^"]*)"' % '|'.join(ATTRS))
META = re.compile(r'(<meta (?:name|property)="(?:description|og:title|og:description|twitter:title|twitter:description)" content=")([^"]*)(")')
TITLE = re.compile(r'(<title>)([^<]*)(</title>)')
# text that is the same in both languages
KEEP = re.compile(r'^[\s\d.,:;+\-–—%/·•|()\[\]→←↗↓★✦#&@!?*"“”\'’]*$')

def is_keep(s):
    return bool(KEEP.match(s))

def segments(page):
    """yield every translatable segment (unescaped, stripped) of a page."""
    out = []
    for part in split_code(page):
        if part[0]:
            continue
        for m in TEXT.finditer(part[1]):
            t = html.unescape(m.group(1)).strip()
            if t and not is_keep(t):
                out.append(t)
        for m in ATTR.finditer(part[1]):
            t = html.unescape(m.group(2)).strip()
            if t and not is_keep(t):
                out.append(t)
    for rx in (META, TITLE):
        for m in rx.finditer(page):
            out.append(html.unescape(m.group(2)).strip())
    return out

def split_code(page):
    """[(is_code, chunk)] so style/script/comments are never translated."""
    res, last = [], 0
    for m in SKIP_BLOCKS.finditer(page):
        res.append((False, page[last:m.start()]))
        res.append((True, m.group(0)))
        last = m.end()
    res.append((False, page[last:]))
    return res

def tr(table, t, missing, page):
    s = html.unescape(t).strip()
    if not s:
        return t
    if is_keep(s):
        # numbers: PT 7.814 / 81,6% -> EN 7,814 / 81.6%
        return re.sub(r'(?<=\d)([.,])(?=\d)', lambda m: ',' if m.group(1) == '.' else '.', t)
    if s not in table or table[s] in (None, ''):
        missing.add(s)
        return t
    lead = t[:len(t) - len(t.lstrip())]
    trail = t[len(t.rstrip()):]
    return lead + html.escape(table[s], quote=False) + trail

def translate_page(page, table, missing, name):
    parts = []
    for code, chunk in split_code(page):
        if code:
            parts.append(chunk)
            continue
        chunk = TEXT.sub(lambda m: '>' + tr(table, m.group(1), missing, name) + '<', chunk)
        chunk = ATTR.sub(lambda m: '%s="%s"' % (m.group(1), html.escape(html.unescape(tr(table, m.group(2), missing, name)), quote=True)), chunk)
        parts.append(chunk)
    page = ''.join(parts)
    for rx in (META, TITLE):
        page = rx.sub(lambda m: m.group(1) + html.escape(table.get(html.unescape(m.group(2)).strip()) or m.group(2), quote=True) + m.group(3), page)
    return page

def relink(page):
    """pages live one level down in /en/: shared assets go up a level."""
    page = re.sub(r'((?:src|href|content)=")assets/', r'\1../assets/', page)
    page = re.sub(r'url\(assets/', 'url(../assets/', page)
    page = page.replace('href="../assets/curriculo-stefanne-carla.pdf" download="Curriculo-Stefanne-Carla.pdf"',
                        'href="../assets/curriculo-stefanne-carla-en.pdf" download="Resume-Stefanne-Carla.pdf"')
    page = page.replace('<html lang="pt-BR">', '<html lang="en">')
    return page

LANG_BTN = re.compile(r'<button type="button" class="lang"[^>]*>(<svg.*?</svg>)PT</button>', re.S)
LANG_CSS = ('.lang-sw{display:inline-flex;align-items:center;gap:2px;color:#D4CFF5;font-size:14px;font-weight:500;min-height:44px}'
            '.lang-sw svg{margin-right:4px}.lang-sw a,.lang-sw span{padding:10px 6px;text-decoration:none;color:#D4CFF5;border-radius:999px}'
            '.lang-sw [aria-current]{color:#E6FFFA;font-weight:600}.lang-sw a:hover{color:#90FFC3}'
            '@media (max-width: 760px){.lang-sw svg{display:none}.lang-sw a,.lang-sw span{padding:10px 4px}.lang-sw{font-size:13px}}')

def lang_switch(page, name, lang):
    """the canvas has a placeholder PT button; on the site it becomes real PT | EN links."""
    pt_href = name if lang == 'pt' else '../' + name
    en_href = 'en/' + name if lang == 'pt' else name
    def sw(m):
        cur_pt = '<span aria-current="true" lang="pt-BR">PT</span>' if lang == 'pt' else f'<a href="{pt_href}" lang="pt-BR" hreflang="pt-BR" aria-label="Ver em português">PT</a>'
        cur_en = '<span aria-current="true" lang="en">EN</span>' if lang == 'en' else f'<a href="{en_href}" lang="en" hreflang="en" aria-label="View in English">EN</a>'
        label = 'Idioma' if lang == 'pt' else 'Language'
        return f'<div class="lang-sw" role="group" aria-label="{label}">{m.group(1)}{cur_pt}<span aria-hidden="true">/</span>{cur_en}</div>'
    if name in EN_PAGES:
        page = LANG_BTN.sub(sw, page)
        alt_pt = name if lang == 'pt' else '../' + name
        alt_en = 'en/' + name if lang == 'pt' else name
        links = (f'  <link rel="alternate" hreflang="pt-BR" href="{alt_pt}">\n'
                 f'  <link rel="alternate" hreflang="en" href="{alt_en}">\n')
        page = page.replace('  <link rel="preconnect"', links + '  <link rel="preconnect"', 1)
        page = page.replace('</style>\n</head>', '  ' + LANG_CSS + '\n  </style>\n</head>', 1)
    return page

def build_en(built, table, outdir):
    outdir.mkdir(exist_ok=True)
    missing = set()
    result = {}
    for name in EN_PAGES:
        result[name] = relink(translate_page(built[name], table, missing, name))
    if missing:
        (outdir.parent / 'gen' / 'i18n' / 'missing.json').write_text(
            json.dumps({k: '' for k in sorted(missing)}, ensure_ascii=False, indent=1))
        raise SystemExit(f'{len(missing)} PT segments have no EN translation: see gen/i18n/missing.json')
    for name, page in result.items():
        (outdir / name).write_text(lang_switch(page, name, 'en'))
    for name in EN_PAGES:
        (outdir.parent / name).write_text(lang_switch(built[name], name, 'pt'))

if __name__ == '__main__':
    import sys
    root = pathlib.Path(__file__).resolve().parent.parent
    seen, order = set(), []
    for name in EN_PAGES:
        for s in segments((root / name).read_text()):
            if s not in seen:
                seen.add(s); order.append(s)
    old = {}
    p = root / 'gen/i18n/en.json'
    if p.exists():
        old = json.loads(p.read_text())
    (root / 'gen/i18n/todo.json').write_text(json.dumps({k: old.get(k, '') for k in order}, ensure_ascii=False, indent=1))
    print(len(order), 'segments;', sum(1 for k in order if not old.get(k)), 'untranslated')

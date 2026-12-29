"""SEO pass over the built pages (PT at the root, EN in /en/).

Adds canonical URLs, absolute hreflang alternates (with x-default), absolute Open Graph /
Twitter tags, schema.org JSON-LD, and writes sitemap.xml + robots.txt.
Change SITE when the portfolio moves to its own domain: everything follows from it.
"""
import json, re, html, datetime, pathlib

SITE = 'https://portfoliosc-six.vercel.app'
NAME = 'Stefanne Carla'
SAME_AS = ['https://www.linkedin.com/in/stefanne-carla', 'https://www.behance.net/stefannecarla']
OG_IMAGE = SITE + '/assets/img/og-image.jpg'

PAGES = ['index.html', 'projetos.html', 'case-espaco-do-estudante.html', 'case-smart-lab.html',
         'case-reino.html', 'case-emserh.html']
CASES = {'case-espaco-do-estudante.html', 'case-smart-lab.html', 'case-reino.html', 'case-emserh.html'}


def url(name, lang):
    """clean URL (vercel.json has cleanUrls on and no trailing slash)."""
    prefix = '' if lang == 'pt' else '/en'
    if name == 'index.html':
        return SITE + (prefix or '/')
    return SITE + prefix + '/' + name[:-len('.html')]


def person(lang):
    return {
        '@type': 'Person', '@id': SITE + '/#stefanne', 'name': NAME,
        'jobTitle': 'Product Designer', 'url': url('index.html', lang),
        'image': OG_IMAGE, 'sameAs': SAME_AS,
        'address': {'@type': 'PostalAddress', 'addressLocality': 'São Luís', 'addressRegion': 'MA', 'addressCountry': 'BR'},
        'knowsAbout': ['Product Design', 'UX Design', 'UI Design', 'UX Research', 'Design System', 'Figma'],
        'alumniOf': [{'@type': 'CollegeOrUniversity', 'name': 'Universidade Federal do Maranhão (UFMA)'},
                     {'@type': 'CollegeOrUniversity', 'name': 'PUCRS'}],
    }


def meta_content(page, key):
    m = re.search(r'<meta name="%s" content="([^"]*)"' % re.escape(key), page)
    return html.unescape(m.group(1)) if m else ''


def jsonld(name, lang, title, desc):
    inlang = 'pt-BR' if lang == 'pt' else 'en'
    me = {'@id': SITE + '/#stefanne'}
    graph = [person(lang)]
    if name == 'index.html':
        graph.append({'@type': 'WebSite', '@id': SITE + '/#site', 'url': url(name, lang),
                      'name': NAME + ' — Product Designer', 'inLanguage': inlang, 'author': me})
        graph.append({'@type': 'ProfilePage', 'url': url(name, lang), 'name': title, 'description': desc,
                      'inLanguage': inlang, 'mainEntity': me})
    elif name == 'projetos.html':
        graph.append({'@type': 'CollectionPage', 'url': url(name, lang), 'name': title, 'description': desc,
                      'inLanguage': inlang, 'author': me,
                      'hasPart': [{'@type': 'CreativeWork', 'url': url(c, lang)} for c in PAGES if c in CASES]})
    else:
        graph.append({'@type': 'CreativeWork', 'url': url(name, lang), 'name': title, 'headline': title,
                      'description': desc, 'inLanguage': inlang, 'image': OG_IMAGE,
                      'author': me, 'creator': me, 'genre': 'UX/UI case study'})
    data = {'@context': 'https://schema.org', '@graph': graph}
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace('</', '<\\/') + '</script>'


def apply(page, name, lang):
    title = html.unescape(re.search(r'<title>([^<]*)</title>', page).group(1))
    desc = meta_content(page, 'description')
    esc = lambda s: html.escape(s, quote=True)
    # drop the relative alternates from the language switch; absolute ones go in below
    page = re.sub(r'  <link rel="alternate" hreflang="[^"]+" href="[^"]*">\n', '', page)
    page = re.sub(r'(<meta property="og:image" content=")(?:\.\./)?assets/', r'\g<1>' + SITE + '/assets/', page)
    page = page.replace('<meta property="og:type" content="website">',
                        '<meta property="og:type" content="%s">' % ('article' if name in CASES else 'website'))
    loc, alt = ('pt_BR', 'en_US') if lang == 'pt' else ('en_US', 'pt_BR')
    tags = [
        '<link rel="canonical" href="%s">' % url(name, lang),
        '<link rel="alternate" hreflang="pt-BR" href="%s">' % url(name, 'pt'),
        '<link rel="alternate" hreflang="en" href="%s">' % url(name, 'en'),
        '<link rel="alternate" hreflang="x-default" href="%s">' % url(name, 'pt'),
        '<meta name="author" content="%s">' % NAME,
        '<meta name="robots" content="index, follow, max-image-preview:large">',
        '<meta property="og:url" content="%s">' % url(name, lang),
        '<meta property="og:site_name" content="%s">' % NAME,
        '<meta property="og:locale" content="%s">' % loc,
        '<meta property="og:locale:alternate" content="%s">' % alt,
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        '<meta property="og:image:alt" content="%s">' % esc(NAME + ' — Product Designer'),
        '<meta name="twitter:title" content="%s">' % esc(title),
        '<meta name="twitter:description" content="%s">' % esc(desc),
        '<meta name="twitter:image" content="%s">' % OG_IMAGE,
        jsonld(name, lang, title, desc),
    ]
    block = ''.join('  ' + t + '\n' for t in tags)
    return page.replace('  <link rel="preconnect"', block + '  <link rel="preconnect"', 1)


def run(root):
    root = pathlib.Path(root)
    for lang, base in (('pt', root), ('en', root / 'en')):
        for name in PAGES:
            p = base / name
            if p.exists():
                p.write_text(apply(p.read_text(), name, lang))
    today = datetime.date.today().isoformat()
    rows = []
    for name in PAGES:
        for lang in ('pt', 'en'):
            alts = ''.join('<xhtml:link rel="alternate" hreflang="%s" href="%s"/>' % (h, url(name, l))
                           for h, l in (('pt-BR', 'pt'), ('en', 'en'), ('x-default', 'pt')))
            rows.append('  <url><loc>%s</loc><lastmod>%s</lastmod>%s</url>' % (url(name, lang), today, alts))
    (root / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
        + '\n'.join(rows) + '\n</urlset>\n')
    (root / 'robots.txt').write_text('User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n' % SITE)

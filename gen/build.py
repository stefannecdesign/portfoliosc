"""Canvas (.dc.html boards) -> static site.

usage: python3 gen/build.py <canvas_dir>
Writes the PT pages to the repo root and, if gen/i18n/en.json exists, the EN pages to /en/.
"""
import re, json, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
GEN = ROOT / 'gen'
sys.path.insert(0, str(GEN))
from pages import PAGES

BLOBS = json.loads((GEN / 'blobs.json').read_text())
ACCENT = '#90FFC3'

def convert(board_html, out_name):
    helmet = board_html[board_html.index('<helmet>') + len('<helmet>'):board_html.index('</helmet>')]
    body = board_html[board_html.index('</helmet>') + len('</helmet>'):board_html.index('</x-dc>')]
    head_prefix = (GEN / 'parts' / (out_name + '.head')).read_text()
    tail = (GEN / 'parts' / (out_name + '.tail')).read_text()
    # helmet lines are unindented in the canvas, indented 2 spaces in the site
    helmet = '\n'.join('  ' + l for l in helmet.strip('\n').split('\n'))
    def blob(m):
        key = m.group(0)
        if key not in BLOBS:
            raise SystemExit(f'unknown blob {key} in {out_name}: add it to gen/blobs.json and assets/')
        return BLOBS[key]
    body = re.sub(r"/_blob/[0-9a-f]+", blob, body)
    helmet = re.sub(r"/_blob/[0-9a-f]+", blob, helmet)
    for b, o in PAGES.items():
        body = body.replace(f'href="{b}', f'href="{o}')
    body = body.replace('{{accent}}', ACCENT)
    body = body.replace(' onMouseMove="{{ onSky }}" onMouseLeave="{{ offSky }}"', ' data-sky')
    body = body.replace(' onMouseMove="{{ onCur }}" onMouseLeave="{{ offCur }}"', ' data-cursor')
    body = body.replace('href="https://www.behance.net/stefannecarla" style', 'href="https://www.behance.net/stefannecarla" target="_blank" rel="noopener" style')
    left = re.findall(r'\{\{[^}]*\}\}|on[A-Z][a-zA-Z]+="', body)
    if left:
        raise SystemExit(f'{out_name}: canvas bindings left unconverted: {set(left)}')
    return head_prefix + helmet.lstrip() + '\n</head>\n<body>' + body + tail

def main(canvas_dir):
    canvas_dir = pathlib.Path(canvas_dir)
    built = {}
    for board, out in PAGES.items():
        built[out] = convert((canvas_dir / board).read_text(), out)
        (ROOT / out).write_text(built[out])
    en = GEN / 'i18n' / 'en.json'
    if en.exists():
        import translate
        translate.build_en(built, json.loads(en.read_text()), ROOT / 'en')
    import seo
    seo.run(ROOT)
    print('ok:', ', '.join(built))

if __name__ == '__main__':
    main(sys.argv[1])

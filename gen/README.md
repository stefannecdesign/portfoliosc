# Gerador do site

O canvas de design é a fonte. Este gerador transforma as pranchas (`.dc.html`) no site estático.

```
python3 gen/build.py <pasta com os .dc.html do canvas>
```

- **PT:** `Main` → `index.html`, `Case-SENAI` → `case-espaco-do-estudante.html`, `Case-SmartLab` → `case-smart-lab.html`, `Case-Reino` → `case-reino.html`, `Case-EMSERH` → `case-emserh.html`, `Projetos` → `projetos.html` (`gen/pages.py`).
- **EN:** todas as páginas também saem em `/en/`, traduzidas por `gen/i18n/en.json` (texto PT exato → texto EN).
- **Texto novo no canvas:** o build para e lista o que falta em `gen/i18n/missing.json`. É só traduzir e juntar ao `en.json`. `python3 gen/translate.py` gera `gen/i18n/todo.json` com todos os textos das páginas e as traduções que já existem.
- **Imagem nova no canvas** (`/_blob/<id>`): salvar o arquivo em `assets/img/` e adicionar o par em `gen/blobs.json`; o build avisa qual falta.
- `gen/parts/*.head` e `*.tail`: as metatags e os scripts finais de cada página, que não existem no canvas.
- O botão PT do canvas vira o seletor PT / EN no site; o currículo em EN é `assets/curriculo-stefanne-carla-en.pdf`.
- **SEO** (`gen/seo.py`, roda no fim do build): URL canônica, links PT/EN absolutos com `x-default`, Open Graph e Twitter com endereços absolutos, dados estruturados (schema.org: Person, WebSite, ProfilePage, CollectionPage e CreativeWork nos cases), `sitemap.xml` e `robots.txt`. Os títulos e as descrições ficam em `gen/parts/*.head` (com a tradução em `gen/i18n/en.json`). Se o site mudar de domínio, trocar só `SITE` em `gen/seo.py`.

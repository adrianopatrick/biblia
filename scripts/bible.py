#!/usr/bin/env python3
"""Gerador conservador do vault; somente biblioteca padrão, Python >= 3.10."""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import tempfile
import os

ROOT = Path(__file__).resolve().parents[1]
SOURCE = 'biblia-matos-soares-completa.json'
PIN = 'f0c849ce9340ccd4686859451203c679f8cb9052'
CANON = 'GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH TOB JDT EST 1MA 2MA JOB PSA PRO ECC SNG WIS SIR ISA JER LAM BAR EZE DAN HOS JOE AMO OBA JON MIC NAH HAB ZEP HAG ZEC MAL MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT PHM HEB JAS 1PE 2PE 1JN 2JN 3JN JUD REV'.split()
CHAPTER_COUNTS = list(map(int, '50 40 27 36 34 24 21 4 31 24 22 25 29 36 10 13 14 16 16 16 15 42 150 31 12 8 19 51 66 52 5 6 48 14 14 3 9 1 4 7 3 3 3 2 14 4 28 16 24 21 28 16 16 13 6 6 4 4 5 3 6 4 3 1 13 5 5 3 5 1 1 1 22'.split()))
# Ordem pedagógica por grandes etapas; não afirma datas para livros de datação discutida.
READING_ORDER = 'GEN JOB EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1CH PSA 1KI PRO ECC SNG 2CH 2KI HOS AMO JON MIC ISA NAH ZEP HAB JER LAM BAR EZE DAN TOB JDT OBA EZR HAG ZEC NEH EST JOE MAL SIR WIS 1MA 2MA MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT PHM HEB JAS 1PE 2PE 1JN 2JN 3JN JUD REV'.split()
FOLDERS = ['03 - Personagens Bíblicos', '04 - Lugares Bíblicos', '05 - Doutrina e Sacramentos', '06 - Profecias e Tipologias', '07 - Patrística', '08 - História da Salvação', '09 - Mapas Mentais', '10 - Minhas Anotações', '11 - Plano de Leitura', '12 - Catecismo', '99 - Templates']
BEGIN = '<!-- BIBLIA:INICIO -->'
END = '<!-- BIBLIA:FIM -->'
PB = '<!-- PROGRESSO:INICIO -->'
PE = '<!-- PROGRESSO:FIM -->'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    with path.open(encoding='utf-8', newline='') as f:
        return f.read()


def load_source(source_dir):
    manifest = json.loads((source_dir / 'manifest.json').read_text())
    require(manifest['commit'] == PIN, 'Revisão da fonte não aprovada; audite antes de atualizar o pin.')
    for name, expected in manifest['files'].items():
        require(Path(name).name == name, 'Nome inseguro no manifesto')
        require(hashlib.sha256((source_dir / name).read_bytes()).hexdigest() == expected, f'Hash divergente: {name}')
    data = json.loads((source_dir / SOURCE).read_text(encoding='utf-8'))
    books = data['books']
    require([b['id'] for b in books] == CANON, 'Cânon: livros ausentes, extras ou fora de ordem')
    require(Counter(b['testament'] for b in books) == {'AT': 46, 'NT': 27}, 'Testamentos divergentes')
    chapters = verses = 0
    for b, count in zip(books, CHAPTER_COUNTS):
        require(b['testament'] == ('AT' if CANON.index(b['id']) < 46 else 'NT'), f'Testamento: {b["id"]}')
        require(list(b['chapters']) == [str(c) for c in range(1, count + 1)], f'Capítulos: {b["id"]}')
        require(b['chaptersCount'] == count, f'Metadados: {b["id"]}')
        book_verses = 0
        for c, vs in b['chapters'].items():
            require(bool(vs), f'Capítulo vazio: {b["id"]} {c}')
            require([v['v'] for v in vs] == list(range(1, len(vs)+1)), f'Numeração: {b["id"]} {c}')
            require(all(isinstance(v['t'], str) and v['t'].strip() for v in vs), f'Texto vazio: {b["id"]} {c}')
            book_verses += len(vs)
        require(book_verses == b['versesCount'], f'Versículos: {b["id"]}')
        chapters += count
        verses += book_verses
    require((len(books), chapters, verses) == (73, 1334, 35816), 'Totais divergentes')
    require((data['totalBooks'], data['totalChapters'], data['totalVerses']) == (73, 1334, 35816), 'Totais declarados divergentes')
    for bid, c, n in [('EST', '16', 24), ('DAN', '3', 100), ('DAN', '13', 65), ('DAN', '14', 42), ('BAR', '6', 72)]:
        b = next(b for b in books if b['id'] == bid)
        require(len(b['chapters'][c]) == n, f'Acréscimos canônicos: {bid} {c}')
    return data


def book_dir(book):
    testament = '01 - Antigo Testamento' if book['testament'] == 'AT' else '02 - Novo Testamento'
    return Path(testament) / f'{CANON.index(book["id"])+1:02d} - {book["name"]}'


def chapter_path(book, chapter):
    return book_dir(book) / f'{book["name"]} {chapter}.md'


def index_path(book):
    return book_dir(book) / f'Índice - {book["name"]}.md'


def link(path, label=None):
    target = str(path).removesuffix('.md')
    return '[[' + target + ('|' + label if label else '') + ']]'


def entries(data):
    return [(b, c, chapter_path(b, c)) for b in data['books'] for c in b['chapters']]


def reading_months(data):
    require(Counter(READING_ORDER) == Counter(CANON), 'Ordem de leitura inválida')
    by_id = {b['id']: b for b in data['books']}
    ordered = [(by_id[bid], c, chapter_path(by_id[bid], c)) for bid in READING_ORDER for c in by_id[bid]['chapters']]
    return [ordered[i*len(ordered)//18:(i+1)*len(ordered)//18] for i in range(18)]


def region(text, begin=BEGIN, end=END):
    require(text.count(begin) == text.count(end) == 1, 'Marcadores ausentes ou duplicados; arquivo preservado')
    a, z = text.index(begin), text.index(end) + len(end)
    require(a < z-len(end), 'Marcadores invertidos; arquivo preservado')
    return a, z


def atomic_write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    # Cada arquivo é substituído atomicamente; nunca truncar uma nota em caso de interrupção.
    fd, name = tempfile.mkstemp(prefix='.biblia-', dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='') as f:
            f.write(text)
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def managed_chapter(data, i, es=None):
    es = entries(data) if es is None else es
    b, c, _ = es[i]
    nav = [link('00 - Índice Geral.md', 'Bíblia'), link(index_path(b), b['name'])]
    if i:
        p = es[i-1]
        nav.append(link(p[2], f'← {p[0]["name"]} {p[1]}'))
    if i+1 < len(es):
        p = es[i+1]
        nav.append(link(p[2], f'{p[0]["name"]} {p[1]} →'))
    lines = [BEGIN, f'# {b["name"]} {c}', '', ' | '.join(nav), '', '> Texto da edição digital Matos Soares; reprodução literal do JSON fixado. Numeração da fonte.', '', '## Texto bíblico', '']
    for verse in b['chapters'][c]:
        lines += [f'**{verse["v"]}.** {verse["t"]} ^{verse["v"]}', '']
    return '\n'.join(lines) + END


def new_chapter(book, c, managed):
    yaml = '\n'.join(['---', f'livro: {json.dumps(book["name"], ensure_ascii=False)}', f'testamento: {book["testament"]}', f'capitulo: {c}', 'categoria: biblia', 'status_leitura: nao_iniciado', f'fonte_revisao: {PIN}', '---', ''])
    personal = '\n\n<!-- Área pessoal: nunca gerenciada pelo gerador. -->\n\n'
    personal += '\n\n'.join('## ' + title + '\n' for title in ['Anotações pessoais', 'Referências cruzadas', 'Comentários patrísticos', 'Contexto histórico e exegético', 'Dúvidas para aprofundamento'])
    return yaml + managed + personal + '\n'


def static_files(data):
    files = {}
    intro = '# Bíblia Católica para Obsidian\n\nEdição digital atribuída ao Pe. Manuel de Matos Soares.\n\n'
    intro += link('Sobre a fonte.md', 'Fonte, licença e limites da edição') + ' · ' + link('Como usar.md') + '\n\n'
    intro += link('11 - Plano de Leitura/Plano de 18 meses.md', 'Plano integral de 18 meses') + ' · ' + link('11 - Plano de Leitura/Progresso.md', 'Progresso da leitura') + '\n\n'
    for testament, title in [('AT', 'Antigo Testamento — 46 livros'), ('NT', 'Novo Testamento — 27 livros')]:
        intro += '## ' + title + '\n\n'
        intro += '\n'.join('- ' + link(index_path(b), b['name']) for b in data['books'] if b['testament'] == testament) + '\n\n'
    intro += '## Estudos e anotações\n\n' + '\n'.join('- ' + link(Path(f)/'Índice.md', f[5:]) for f in FOLDERS) + '\n'
    files[Path('00 - Índice Geral.md')] = intro
    for b in data['books']:
        files[index_path(b)] = f'# {b["name"]}\n\n' + link('00 - Índice Geral.md', 'Índice geral') + '\n\n' + '\n'.join('- ' + link(chapter_path(b, c), f'Capítulo {c}') for c in b['chapters']) + '\n\n## Anotações sobre o livro\n\n'
    for folder in FOLDERS:
        files[Path(folder)/'Índice.md'] = '# ' + folder[5:] + '\n\n' + link('00 - Índice Geral.md', 'Bíblia') + '\n\nÁrea para suas notas. Crie notas e conecte-as aos capítulos ou aos blocos dos versículos.\n\n'
    plan_path = Path('11 - Plano de Leitura/Plano de 18 meses.md')
    plan = '# Plano integral de 18 meses\n\n' + link('00 - Índice Geral.md', 'Bíblia') + '\n\n18 meses relativos, cada um com 30 sessões; adapte as sessões aos dias do calendário. São 540 sessões de 2 ou 3 capítulos. Dias extras podem servir à revisão.\n\nA sequência acompanha as grandes etapas narrativas: origens, êxodo, terra, monarquia, crise e exílio, retorno, período dos Macabeus, Cristo e Igreja apostólica. Livros sapienciais e proféticos ficam próximos dessas etapas por conveniência pedagógica. Jó, Joel, Tobias e Judite, entre outros, não recebem aqui datação histórica definitiva. Reis e Crônicas, assim como os Evangelhos, são leituras complementares. Não se trata de harmonia cronológica versículo a versículo.\n\nMarque cada capítulo concluído. As caixas são preservadas na regeneração. O relatório de progresso também reconhece `status_leitura: lido` nas propriedades dos capítulos.\n\n'
    for i, month in enumerate(reading_months(data), 1):
        path = Path(f'11 - Plano de Leitura/Mês {i:02d}.md')
        plan += '- ' + link(path, f'Mês {i:02d} — {month[0][0]["name"]} {month[0][1]} a {month[-1][0]["name"]} {month[-1][1]}') + '\n'
        text = f'# Mês {i:02d}\n\n' + link(plan_path, 'Plano de 18 meses') + '\n\n'
        for day in range(30):
            text += f'## Sessão {day+1:02d}\n\n'
            for b, c, p in month[day*len(month)//30:(day+1)*len(month)//30]:
                text += '- [ ] ' + link(p, f'{b["name"]} {c}') + '\n'
            text += '\n'
        files[path] = text
    files[plan_path] = plan
    files[Path('11 - Plano de Leitura/Índice.md')] += link(plan_path, 'Abrir plano') + '\n'
    files[Path('Sobre a fonte.md')] = '# Fonte e limites da edição\n\nFonte: https://github.com/bibliacatolica/biblia\n\nRevisão fixada: `' + PIN + '`. O JSON contém 73 livros, 1.334 capítulos e 35.816 versículos. A licença do repositório é CC0 1.0; sua declaração incide sobre os direitos que o depositante possa liberar. O autor atribui o texto a Matos Soares (1878–1955). No Brasil, o prazo geral do art. 41 da Lei 9.610/1998, aplicado a esse ano de falecimento, termina em 31/12/2025. Essa verificação não autentica a edição digital nem resolve direitos de eventuais contribuições de terceiros.\n\nO repositório informa revisão independente de OCR com auxílio de IA. Não fornece fac-símile e colação completa com uma edição impressa. As alegações de tradução da Vulgata e aprovação de 1927/1932 são informações da fonte, não certificação desta revisão digital. A integridade validada aqui é a reprodução do JSON fixado, sem modernização, correção ou renumeração. Salmos e acréscimos seguem a numeração da fonte; não converter automaticamente para outra edição.\n\nTexto bíblico, comentários e anotações são áreas distintas. Nenhuma citação patrística ou explicação exegética foi inventada. Ao adicionar estudos, registre autor, obra, seção, edição e link verificável.\n'
    files[Path('Como usar.md')] = '# Como usar\n\nAbra a pasta `vault` como cofre no Obsidian e comece pelo ' + link('00 - Índice Geral.md') + '.\n\nMarque as caixas no plano de leitura. Opcionalmente, altere a propriedade `status_leitura` para `em_leitura` ou `lido`. Execute `python3 scripts/bible.py progress` na raiz do projeto para atualizar o relatório; a conclusão é a união das caixas marcadas e das propriedades `lido`. Desmarcar exige remover as duas indicações, quando ambas estiverem presentes. Nenhuma sincronização automática altera suas propriedades.\n\nUma referência direta é `[[João 19#^17|João 19,17]]`; uma transclusão é `![[João 19#^17]]`. Os nomes dos capítulos são únicos. Use o Graph View e backlinks nativos para explorar relações. Os links de navegação já formam conexões; relações de estudo são acrescentadas por você.\n\nEdite suas anotações nas seções abaixo do marcador `BIBLIA:FIM`, nas propriedades YAML ou em notas novas. A área entre os marcadores `BIBLIA:INICIO` e `BIBLIA:FIM` contém somente material gerado. Não insira anotações ali. Alterações manuais nessa região são detectadas e impedem a regeneração até serem transferidas para a área pessoal.\n\nAtive o recurso nativo Templates e selecione a pasta `99 - Templates` (configuração inicial já incluída). Use “Templates: inserir template” em uma nota nova. Nenhum plugin comunitário é necessário. Os modelos de Catecismo e Patrística são espaços para referências verificadas; não contêm texto integral dessas obras.\n'
    templates = {
        'Anotação pessoal': 'categoria: anotacao\nstatus: rascunho\n',
        'Personagem bíblico': 'categoria: personagem\n',
        'Lugar bíblico': 'categoria: lugar\n',
        'Doutrina e sacramentos': 'categoria: doutrina\n',
        'Tipologia e alianças': 'categoria: tipologia\n',
        'Estudo patrístico': 'categoria: patristica\n',
        'Catecismo': 'categoria: catecismo\n',
        'Contexto histórico': 'categoria: historia\n',
        'Mapa mental': 'categoria: mapa\n',
    }
    for name, props in templates.items():
        content = '---\n' + props + 'data: "{{date}}"\n---\n\n# {{title}}\n\n## Passagens bíblicas\n\nInsira wikilinks para capítulos ou blocos de versículos.\n\n## Anotações pessoais\n\n## Interpretação e questões\n\n## Fontes verificadas\n\nAutor, obra, seção ou parágrafo, edição, página e URL. Distinga citação literal de paráfrase.\n'
        if name == 'Catecismo':
            content += '\n## Catecismo da Igreja Católica\n\nParágrafo e link oficial: preencher após conferência em https://www.vatican.va/archive/cathechism_po/index_new/prima-pagina-cic_po.html\n'
        if name == 'Estudo patrístico':
            content += '\n## Padre ou Doutor da Igreja\n\nNome, obra, livro e seção: preencher após conferência da edição.\n'
        files[Path('99 - Templates')/(name+'.md')] = content
    files[Path('99 - Templates/Índice.md')] += '\n'.join('- ' + link(Path('99 - Templates')/(name+'.md'), name) for name in templates) + '\n'
    files[Path('.obsidian/app.json')] = json.dumps({'useMarkdownLinks': False, 'newLinkFormat': 'shortest'}, indent=2)+'\n'
    files[Path('.obsidian/templates.json')] = json.dumps({'folder': '99 - Templates', 'dateFormat': 'YYYY-MM-DD'}, indent=2)+'\n'
    files[Path('.obsidian/core-plugins.json')] = json.dumps(['file-explorer', 'global-search', 'switcher', 'graph', 'backlink', 'outgoing-link', 'tag-pane', 'properties', 'page-preview', 'templates', 'outline'], indent=2)+'\n'
    return files


def load_lock(vault):
    path = vault / '.biblia-generated.json'
    return json.loads(path.read_text()) if path.exists() else {}


def generate(data, vault):
    writes = {}
    report = vault / '11 - Plano de Leitura/Progresso.md'
    if report.exists():
        region(read(report), PB, PE)
    old_lock = load_lock(vault)
    new_lock = dict(old_lock)
    # Planejar e verificar TODOS os conflitos antes de gravar qualquer arquivo.
    es = entries(data)
    for i, (book, c, p) in enumerate(es):
        managed = managed_chapter(data, i, es)
        dest = vault / p
        digest = hashlib.sha256(managed.encode()).hexdigest()
        if dest.exists():
            text = read(dest)
            a, z = region(text)
            current = text[a:z]
            current_hash = hashlib.sha256(current.encode()).hexdigest()
            expected = old_lock.get(p.as_posix())
            require(current == managed or (expected and current_hash == expected), f'Texto gerenciado editado: {p}; nota preservada. Mova anotações para fora dos marcadores.')
            updated = text[:a] + managed + text[z:]
        else:
            updated = new_chapter(book, c, managed)
        if not dest.exists() or read(dest) != updated:
            writes[dest] = updated
        new_lock[p.as_posix()] = digest
    for p, text in static_files(data).items():
        if not (vault / p).exists():
            writes[vault / p] = text
    lock_text = json.dumps(new_lock, ensure_ascii=False, indent=2) + '\n'
    for path, text in writes.items():
        atomic_write(path, text)
    if not (vault/'.biblia-generated.json').exists() or (vault/'.biblia-generated.json').read_text() != lock_text:
        atomic_write(vault/'.biblia-generated.json', lock_text)
    # O relatório tem seu próprio bloco gerenciado; a área pessoal também é preservada.
    progress(data, vault)
    return len(writes)


def completed(data, vault):
    done = set()
    expected = {p.as_posix().removesuffix('.md') for _, _, p in entries(data)}
    for month in range(1, 19):
        path = vault / f'11 - Plano de Leitura/Mês {month:02d}.md'
        if path.exists():
            for target in re.findall(r'^- \[[xX]\] \[\[([^]|]+)(?:\|[^]]*)?\]\]', path.read_text(), re.M):
                if target in expected:
                    done.add(target)
    for _, _, p in entries(data):
        path = vault / p
        if path.exists():
            text = path.read_text()
            front = re.match(r'\A---\n(.*?)\n---(?:\n|$)', text, re.S)
            if front and re.search(r'^status_leitura:\s*[\'\"]?lido[\'\"]?\s*$', front[1], re.M):
                done.add(p.as_posix().removesuffix('.md'))
    return done


def progress(data, vault):
    done = completed(data, vault)
    text = PB + '\n# Progresso da leitura\n\n'
    text += f'**{len(done)} / 1.334 capítulos concluídos ({100*len(done)/1334:.2f}%).**\n\n'
    text += 'Conclusão = caixa marcada no plano OU propriedade `status_leitura: lido`. Atualize com `python3 scripts/bible.py progress`.\n\n| Livro | Concluídos | Capítulos |\n| --- | ---: | ---: |\n'
    for b in data['books']:
        n = sum(chapter_path(b,c).as_posix().removesuffix('.md') in done for c in b['chapters'])
        text += f'| {link(index_path(b), b["name"])} | {n} | {len(b["chapters"])} |\n'
    text += '\n' + PE
    path = vault / '11 - Plano de Leitura/Progresso.md'
    if path.exists():
        original = read(path)
        a, z = region(original, PB, PE)
        result = original[:a] + text + original[z:]
    else:
        result = text + '\n\n## Minhas observações\n\n'
    if not path.exists() or read(path) != result:
        atomic_write(path, result)
    return len(done)


def validate(data, vault):
    es = entries(data)
    for i, (b, c, p) in enumerate(es):
        path = vault/p
        require(path.exists(), f'Capítulo ausente: {p}')
        text = path.read_text()
        a, z = region(text)
        require(text[a:z] == managed_chapter(data, i, es), f'Texto ou navegação divergente: {p}')
        ids = re.findall(r'\^([A-Za-z0-9-]+)\s*$', text, re.M)
        require(len(ids) == len(set(ids)), f'IDs duplicados: {p}')
        front = re.match(r'\A---\n(.*?)\n---(?:\n|$)', text, re.S)
        require(front is not None, f'YAML ausente: {p}')
        for key in ['livro', 'testamento', 'capitulo', 'categoria', 'status_leitura']:
            require(re.search(r'^'+key+r':\s*\S', front[1], re.M), f'Propriedade ausente: {p}: {key}')
    expected = Counter(p.as_posix().removesuffix('.md') for _, _, p in es)
    actual = Counter()
    for i in range(1,19):
        path = vault/f'11 - Plano de Leitura/Mês {i:02d}.md'
        require(path.exists(), f'Mês ausente: {i}')
        text = path.read_text()
        require(len(re.findall(r'^## Sessão \d{2}$', text, re.M)) == 30, f'Sessões divergentes: mês {i}')
        actual.update(re.findall(r'^- \[[ xX]\] \[\[([^]|]+)(?:\|[^]]*)?\]\]', text, re.M))
    require(actual == expected, 'Plano omite, duplica ou inclui capítulos inesperados')
    paths = {p.relative_to(vault).as_posix().removesuffix('.md'):p for p in vault.rglob('*.md')}
    stems = {}
    for p in paths.values():
        stems.setdefault(p.stem, []).append(p)
    allow_path = vault / '.links-futuros.json'
    # Exceções explícitas e exatas, nunca prefixos ou curingas.
    allowed = set(json.loads(allow_path.read_text())) if allow_path.exists() else set()
    broken = []
    for name, path in paths.items():
        text = path.read_text()
        # Exemplos em código não são links ativos.
        text = re.sub(r'```.*?```', '', text, flags=re.S)
        text = re.sub(r'`[^`\n]*`', '', text)
        for raw in re.findall(r'\[\[([^]\n]+)\]\]', text):
            ref = raw.split('|',1)[0]
            target, _, anchor = ref.partition('#')
            if ref in allowed:
                continue
            key = target.removesuffix('.md')
            relative = (path.parent / key).resolve()
            candidates = ([paths[key]] if key in paths else ([path] if not target else stems.get(key, [])))
            if not candidates and relative.with_suffix('.md').is_file():
                candidates = [relative.with_suffix('.md')]
            if len(candidates) != 1:
                broken.append(f'{name}: {ref}')
                continue
            if anchor:
                dest = candidates[0].read_text()
                if anchor.startswith('^'):
                    found = bool(re.search(r'\^'+re.escape(anchor[1:])+r'\s*$', dest, re.M))
                else:
                    found = any(h.strip() == anchor for h in re.findall(r'^#{1,6}\s+(.+)$', dest, re.M))
                if not found:
                    broken.append(f'{name}: {ref}')
    require(not broken, 'Links quebrados/ambíguos:\n' + '\n'.join(broken[:25]))
    return {'livros':73, 'antigo_testamento':46, 'novo_testamento':27, 'capitulos':1334, 'versiculos':35816, 'meses':18, 'sessoes':540, 'links_quebrados':0, 'concluidos':len(completed(data,vault))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['source', 'generate', 'validate', 'progress'])
    parser.add_argument('--vault', type=Path, default=ROOT/'vault')
    parser.add_argument('--sources', type=Path, default=ROOT/'sources')
    args = parser.parse_args()
    try:
        data = load_source(args.sources)
        if args.command == 'source':
            result = {'livros':73, 'capitulos':1334, 'versiculos':35816, 'commit':PIN}
        elif args.command == 'generate':
            written = generate(data,args.vault)
            result = validate(data,args.vault) | {'arquivos_gravados':written}
        elif args.command == 'validate':
            result = validate(data,args.vault)
        else:
            result = {'concluidos':progress(data,args.vault)}
        print(json.dumps(result,ensure_ascii=False,indent=2))
    except (ValueError, KeyError, OSError) as e:
        parser.exit(1, f'Erro: {e}\n')


if __name__ == '__main__':
    main()

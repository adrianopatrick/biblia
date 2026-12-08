#!/usr/bin/env python3
"""Acrescenta subsídios de estudo sem gerenciar ou substituir notas pessoais.

A inserção é única: alterações posteriores no material inserido também pertencem
à nota do leitor e são preservadas. Nenhuma regeneração automática desse texto.
"""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import bible

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(__file__).parent/'data'
MARK = '<!-- ESTUDO-INICIAL:v1 -->'
CATALOG_MARK = '<!-- CATALOGO-ESTUDOS:v1 -->'
SECTIONS = ['Anotações pessoais', 'Referências cruzadas', 'Comentários patrísticos', 'Contexto histórico e exegético', 'Dúvidas para aprofundamento']
FOLDERS = {f[:2]:f for f in bible.FOLDERS}
CIC_BASE = 'https://www.vatican.va/archive/cathechism_po/index_new/'
CIC = {
 'criacao': ('Criação', '279–301', 'p1s2c1_198-421_po.html'),
 'trindade': ('Santíssima Trindade', '232–267; 290–292', 'p1s2c1_198-421_po.html'),
 'queda': ('Pecado original', '385–421', 'p1s2c1_198-421_po.html'),
 'dignidade': ('Dignidade humana', '1700–1709', 'p3s1cap1_1699-1876_po.html'),
 'batismo': ('Batismo', '1213–1284', 'p2s2cap1_1210-1419_po.html'),
 'eucaristia': ('Eucaristia', '1322–1419', 'p2s2cap1_1210-1419_po.html'),
 'matrimonio': ('Matrimônio', '1601–1666', 'p2s2cap3_1533-1666_po.html'),
 'idolatria': ('Primeiro mandamento', '2112–2114', 'p3s2cap1_2083-2195_po.html'),
 'escritura': ('Leitura das Escrituras', '109–119', 'p1s1c2_50-141_po.html'),
}
JOHN_TRACTS = [1,8,12,15,17,24,28,34,44,45,49,51,55,67,80,93,104,112,116,121,123]
# Leitura temática explicitamente selecionada; palavras como água ou pão não
# bastam para classificar um texto como Batismo ou Eucaristia.
CURATED = {
 'Batismo': ['GEN:1:2','GEN:7:17','EXO:14:22','JOS:3:17','JHN:3:5','ROM:6:3','1PE:3:21'],
 'Eucaristia': ['MAT:26:26','MRK:14:22','LUK:22:19','JHN:6:51','1CO:10:16','1CO:11:23'],
 'Santíssima Trindade': ['GEN:1:26','MAT:3:16','MAT:28:19','2CO:13:13','JHN:14:26'],
 'Pecado original': ['GEN:3:6','ROM:5:12','1CO:15:22'],
 'Queda do homem': ['GEN:3:6'],
 'Nova criação em Cristo': ['GEN:1:1','2CO:5:17','GAL:6:15','REV:21:1','REV:22:1'],
 'Dignidade da pessoa humana': ['GEN:1:27','GEN:9:6','JAS:3:9'],
 'Matrimônio': ['GEN:2:24','MAT:19:6','EPH:5:25'],
}


def catalog():
    books = {}
    for line in (DATA/'books.tsv').read_text().splitlines():
        bid, genre, stage, context, method = line.split('|')
        books[bid] = dict(genre=genre, stage=stage, context=context, method=method)
    topics = []
    for line in (DATA/'topics.tsv').read_text().splitlines():
        fields = line.split('|')
        name, folder = fields[:2]
        pattern = '|'.join(fields[2:-4])
        description, refs, related, cic = fields[-4:]
        topics.append(dict(name=name, folder=folder, pattern=pattern, description=description, refs=refs.split(';'), related=related.split(';') if related else [], cic=cic))
    entities = []
    for line in (DATA/'entities.tsv').read_text().splitlines():
        fields = line.split('|')
        entities.append(dict(name=fields[0], folder=fields[1], patterns=[p for p in fields[2:-2] if p], refs=fields[-2].split(';'), description=fields[-1]))
    chapters = {}
    for line in (DATA/'chapters.tsv').read_text().splitlines():
        key, title, comment, refs = line.split('|')
        chapters[key] = dict(title=title,comment=comment,refs=refs.split(';'))
    bible.require(set(books) == set(bible.CANON), 'Catálogo deve conter exatamente os 73 livros')
    return books, topics, entities, chapters


def note_path(name, folder):
    return Path(FOLDERS[folder])/(name+'.md')


def ref_parts(ref, by_id):
    bid, c, v = ref.split(':')
    book = by_id[bid]
    verses = book['chapters'][c]
    verse = next((x for x in verses if x['v'] == int(v)), None)
    bible.require(verse is not None, f'Referência inexistente: {ref}')
    return book, c, verse


def verse_link(ref, by_id):
    book,c,v = ref_parts(ref,by_id)
    return f'[[{book["name"]} {c}#^{v["v"]}|{book["abbrev"]} {c},{v["v"]}]]'


def study_link(name, paths):
    return bible.link(paths[name],name)


def snippet(text, n=190):
    text = ' '.join(text.split())
    return text if len(text)<=n else text[:n].rsplit(' ',1)[0]+'…'


def entity_matches(entity, b, c, vs):
    name = entity['name']
    # Homônimos: limitar a ocorrência literal; as referências curadas continuam disponíveis.
    if name == 'José do Egito' and b['id'] != 'GEN':
        return []
    if name == 'Jesus Cristo' and b['testament'] != 'NT':
        return []
    results = []
    for v in vs:
        if name == 'Jesus Cristo' and ((b['id'],c,v['v']) == ('HEB','4',8) or (b['id'],c,v['v']) == ('COL','4',11)):
            continue
        if any(re.search(r'(?<!\w)'+re.escape(p)+r'(?!\w)',v['t'],re.I) for p in entity['patterns']):
            results.append(v['v'])
    return results


def append_once(original, addition, marker):
    if marker in original:
        return original
    return original + ('\n\n' if original else '') + marker + '\n' + addition.rstrip() + '\n'


def add_sections(original, content):
    if MARK in original:
        return original
    # Só inserir em notas com todas as seções presentes; não reformatar o documento.
    for heading in SECTIONS:
        bible.require(original.count('## '+heading+'\n') == 1, f'Seção ausente/duplicada: {heading}')
    result = original
    for heading in reversed(SECTIONS):
        token = '## '+heading+'\n'
        pos = result.index(token) + len(token)
        result = result[:pos] + '\n### Subsídios de estudo\n\n' + content[heading].rstrip() + '\n\n' + result[pos:]
    return result + '\n'+MARK+'\n'


def psalm_catalog_number(c):
    n=int(c)
    if n<=8 or n>=148:return str(n)
    if n==9:return '9 e 10'
    if 10<=n<=112:return str(n+1)
    if n==113:return '114 e 115'
    if n in (114,115):return '116 (primeira parte)' if n==114 else '116 (segunda parte)'
    if 116<=n<=145:return str(n+1)
    return '147 (primeira parte)' if n==146 else '147 (segunda parte)'


def supplementary_notes(by_id, paths):
    notes = {}
    def put(name, folder, category, body):
        p = note_path(name,folder)
        paths[name] = p
        notes[p] = f'---\ncategoria: {category}\norigem: estudo_editorial\n---\n\n# {name}\n\n'+body+'\n'
    put('Como estudar com este material','08','metodo',
        'Os subsídios são uma **primeira camada de estudo**, separada da Escritura e das reflexões do leitor. A seleção automática de trechos e a concordância de nomes ou palavras não equivalem a uma exegese integral. Os comentários de destaque são identificados como redação editorial.\n\n'
        'Cada ligação temática indica uma possibilidade de comparação, não necessariamente uma citação, predição ou cumprimento. Nomes ambíguos exigem identificação pelo contexto. O catálogo de personagens não pretende reunir todas as pessoas mencionadas na Bíblia.\n\n'
        '## Critérios de leitura\n\n'
        '1. Ler o capítulo inteiro e suas unidades anteriores e posteriores.\n2. Identificar gênero, interlocutores e situação do texto.\n3. Conferir a passagem vinculada, incluindo sua numeração nesta edição.\n4. Distinguir observação literal, interpretação cristã, hipótese histórica e aplicação pessoal.\n5. Consultar a fonte patrística antes de atribuir uma interpretação a um autor.\n\n'
        'Fonte magisterial: [Dei Verbum, §12](https://www.vatican.va/archive/hist_councils/ii_vatican_council/documents/vat-ii_const_19651118_dei-verbum_po.html). O documento orienta a considerar intenção, formas literárias e unidade da Escritura. Ver também '+bible.link(note_path('CIC - Leitura das Escrituras','12'))+'.\n\n'
        'Os blocos de estudo são inseridos uma única vez. Depois da inserção, suas alterações pertencem à nota e não são sobrescritas pelo script. Gênesis 1 foi preservado como modelo do leitor; correções sugeridas ficam numa nota separada.')
    put('Santo Agostinho','07','padre_e_doutor',
        'Bispo de Hipona e autor patrístico. Este catálogo distingue suas obras de interpretação bíblica de referências gerais sobre o autor.\n\n'
        '## Obras disponíveis para consulta\n\n- '+bible.link(note_path('Agostinho - Critérios de interpretação','07'))+' — *A doutrina cristã*, livros I e III.\n- '+bible.link(note_path('Agostinho - Tratados sobre João','07'))+' — comentário ao Evangelho de João.\n- '+bible.link(note_path('Agostinho - Exposições dos Salmos','07'))+' — catálogo das exposições.\n\n'
        'O apontamento do leitor a *De Genesi ad litteram*, livro IV, continua em Gênesis 1. Não foi convertido em citação literal nem em referência de seção não conferida.')
    put('Agostinho - Critérios de interpretação','07','metodo_patristico',
        '## Contexto e linguagem\n\nEm *A doutrina cristã*, III, 2, Agostinho recomenda examinar o contexto e a regra da fé diante de ambiguidades. Em III, 10, distingue linguagem própria e figurada e relaciona a interpretação à caridade.\n\n'
        'Isso é um **princípio geral de leitura**, não um comentário particular a todos os capítulos que apontam para esta nota. A aplicação ao capítulo é proposta editorial, sem atribuir a Agostinho uma explicação que ele não escreveu nesse local.\n\n'
        'Fontes: [Livro III, capítulos 2 e 10](https://www.newadvent.org/fathers/12023.htm); [Livro I, capítulo 36](https://www.newadvent.org/fathers/12021.htm). Textos consultados em tradução inglesa; a síntese acima é paráfrase, não citação literal.\n\n'
        'Relacionar com '+bible.link(note_path('Santo Agostinho','07'))+' e '+bible.link(note_path('Como estudar com este material','08'))+'.')
    put('Agostinho - Tratados sobre João','07','obra_patristica',
        'Obra de '+bible.link(note_path('Santo Agostinho','07'))+' dedicada ao Evangelho de João. O [índice da edição inglesa](https://www.newadvent.org/fathers/1701.htm) identifica os trechos tratados em cada discurso.\n\n'
        'As notas dos capítulos apontam para **um tratado de entrada**, sem afirmar cobertura de todos os seus versículos. São referências bibliográficas; não foram inventadas citações ou resumos de tratados não lidos. A tradução inglesa consultada é a de John Gibb, na coleção *Nicene and Post-Nicene Fathers*, série I, volume VII (1888).\n\n'+
        '\n'.join(f'- [[João {c}]] — tratado {n} (ponto de entrada; conferir extensão no índice).' for c,n in enumerate(JOHN_TRACTS,1)))
    put('Agostinho - Exposições dos Salmos','07','obra_patristica',
        'O [catálogo de Exposições dos Salmos](https://www.newadvent.org/fathers/1801.htm), de '+bible.link(note_path('Santo Agostinho','07'))+', usa títulos com numeração inglesa. A numeração dos capítulos bíblicos deste Vault é a da fonte Matos Soares.\n\n'
        'Exemplo conferido: a página inglesa [Psalm 104](https://www.newadvent.org/fathers/1801104.htm) remete internamente a Psalm 103,1 e corresponde ao [[Salmos 103]] deste Vault. O texto da página [Psalm 103](https://www.newadvent.org/fathers/1801103.htm) corresponde a [[Salmos 102]].\n\n'
        'As indicações nos capítulos são localizadores de catálogo segundo a correspondência tradicional das numerações. Não são uma colação integral de todas as exposições com esta tradução. Nos salmos divididos ou reunidos, conferir o início e a extensão do texto antes de citar uma seção.')
    put('Santo Irineu de Lyon','07','padre_da_igreja',
        'Autor de *Contra as Heresias*. A forma “Ireneu de Lião” também ocorre em português.\n\n'
        '## Criação pelo Verbo e pelo Espírito\n\nEm IV, 20, §1, Irineu afirma que o homem não foi feito por anjos e relaciona a ação criadora ao Verbo e à Sabedoria, identificados como Filho e Espírito. A passagem cita Gn 2,7 e Gn 1,26.\n\n'
        'Fonte: [Contra as Heresias IV, 20, §1](https://www.newadvent.org/fathers/0103420.htm). Paráfrase da edição inglesa, sem citação literal.\n\n'
        'Passagens: [[Gênesis 1#^26|Gn 1,26]]; [[Gênesis 2#^7|Gn 2,7]]. Tema: '+bible.link(note_path('Santíssima Trindade','05'))+'.')
    put('São Basílio Magno','07','padre_e_doutor',
        'Autor das homilias do *Hexaemeron*, dedicadas ao relato da criação.\n\n'
        '## Leituras conferidas\n\n- [Homilia I](https://www.newadvent.org/fathers/32011.htm): reflexão sobre a criação e o princípio do relato.\n- [Homilia II, §6](https://www.newadvent.org/fathers/32012.htm): a ação vivificadora do Espírito é explicada por uma imagem de incubação sobre as águas.\n- [Homilia VI, §2](https://www.newadvent.org/fathers/32016.htm): a precedência da luz em relação ao Sol impede que o astro seja tratado como origem absoluta da luz.\n\n'
        'As formulações acima são paráfrases em português, não citações literais. Conexões: [[Gênesis 1#^2|Gn 1,2]], '+bible.link(note_path('Espírito Santo','03'))+' e '+bible.link(note_path('Idolatria','05'))+'.')
    put('Pentateuco','08','conjunto_biblico',
        'Conjunto formado por Gênesis, Êxodo, Levítico, Números e Deuteronômio. Reúne origens, patriarcas, libertação, deserto e aliança, em narrativas e leis. A relação tradicional com Moisés deve ser distinguida das perguntas históricas sobre composição e redação.\n\n'
        '## Percurso\n\n'+ '\n'.join('- '+bible.link(bible.index_path(by_id[bid]),by_id[bid]['name']) for bid in ['GEN','EXO','LEV','NUM','DEU'])+'\n\n'
        'Não foi adotada uma hipótese documental ou datação como doutrina definida. Ver '+bible.link(note_path('Moisés','03'))+' e '+bible.link(note_path('Como estudar com este material','08'))+'.')
    put('Conferência das referências de Gênesis 1','08','revisao_de_referencias',
        'As anotações do leitor em [[Gênesis 1]] foram preservadas. Esta nota registra diferenças verificadas diretamente no JSON fixado.\n\n'
        '| Tema | Referência na anotação | Referência correspondente nesta fonte |\n| --- | --- | --- |\n'
        '| Espírito que renova a terra | Sl 104,30 | [[Salmos 103#^30|Sl 103,30]]; Sl 104,30 nesta fonte fala das rãs no Egito. |\n'
        '| Deus ama tudo o que existe | Sb 11,24 | [[Sabedoria 11#^25|Sb 11,25]]; Sb 11,24 fala da compaixão e da penitência. |\n\n'
        'A existência de um bloco não garante correspondência de sentido entre traduções. A referência de Agostinho a *De Genesi ad litteram*, livro IV, permanece uma indicação a conferir em edição identificada, sem acréscimo de seção fictícia.\n\n'
        'Com autorização do leitor, somente “movia-se” em Gn 1,2 foi restaurado para “movia-Se”, conforme o JSON. Nenhuma observação, caixa ou propriedade pessoal foi removida.')
    for key,(name,numbers,url) in CIC.items():
        title='CIC - '+name
        put(title,'12','referencia_catecismo',
            f'## Localização\n\n**Catecismo da Igreja Católica, §§{numbers}.**\n\n'
            f'[Consultar o texto oficial em português]({CIC_BASE+url}).\n\n'
            'Esta ficha é um localizador de estudo; o intervalo indicado não significa que cada parágrafo comente cada passagem ligada a esta nota. O Catecismo não foi transcrito integralmente. Ao registrar uma citação, confira o parágrafo exato e distinga transcrição de paráfrase.\n\n'
            '## Conexões\n\n'+bible.link(note_path('Como estudar com este material','08'))+'.')
    return notes


def analyze(data, topics, entities):
    by_id = {b['id']:b for b in data['books']}
    occurrence = defaultdict(list)
    chapter_topics = defaultdict(list)
    chapter_entities = defaultdict(list)
    for b,c,p in bible.entries(data):
        key=b['id']+':'+c
        vs=b['chapters'][c]
        for t in topics:
            found=[]
            if t['pattern']:
                rx=re.compile(t['pattern'], re.I)
                found=[v['v'] for v in vs if rx.search(v['t'])]
            curated=[int(ref.split(':')[2]) for ref in CURATED.get(t['name'],[]) if ref.rsplit(':',1)[0]==key]
            found=sorted(set(found+curated))
            if found:
                chapter_topics[key].append((t,found,bool(curated)))
                occurrence[t['name']].extend(f'{key}:{v}' for v in found)
        for e in entities:
            found=entity_matches(e,b,c,vs)
            curated=[int(ref.split(':')[2]) for ref in e['refs'] if ref.rsplit(':',1)[0]==key]
            found=sorted(set(found+curated))
            if found:
                chapter_entities[key].append((e,found))
                occurrence[e['name']].extend(f'{key}:{v}' for v in found)
    return chapter_topics, chapter_entities, occurrence


def chapter_content(b,c,book_info,ts,ens,curated,paths,by_id):
    key=b['id']+':'+c
    vs=b['chapters'][c]
    selected=[]
    # Amostra explicitamente identificada: abertura, centro e fecho, não divisão exegética artificial.
    for idx,label in [(0,'Abertura'),(len(vs)//2,'Centro'),(len(vs)-1,'Fecho')]:
        if not any(v['v']==vs[idx]['v'] for _,v in selected):selected.append((label,vs[idx]))
    note='> Material editorial de estudo inicial. As reflexões do leitor permanecem abaixo e podem ser acrescentadas livremente.\n\n'
    if curated:
        note+=f'**{curated["title"]}.** {curated["comment"]}\n\n'
    note+='**Percurso de leitura — amostra textual, não divisão literária definitiva:**\n\n'
    for label,v in selected:
        ref=f'{key}:{v["v"]}'
        note+=f'- **{label} — {verse_link(ref,by_id)}:** “{snippet(v["t"])}”\n'
    if ts:
        note+='\n**Temas a examinar no contexto:**\n\n'
        # As primeiras ocorrências identificam os limites do método, sem presumir equivalência doutrinária.
        for t,ns,is_curated in ts[:5]:
            v=next(v for v in vs if v['v']==ns[0])
            relation='Relação selecionada para estudo' if is_curated else 'Concordância de vocabulário; conferir o sentido no contexto'
            note+=f'- {study_link(t["name"],paths)} — {verse_link(key+":"+str(ns[0]),by_id)}: “{snippet(v["t"],125)}”. {relation}.\n'
    if ens:
        note+='\n**Pessoas e lugares identificados:** '+ '; '.join(study_link(e['name'],paths)+' ('+verse_link(key+':'+str(ns[0]),by_id)+')' for e,ns in ens[:10])+'.\n'
    if b['testament']=='AT' and any(re.search(r'\b(?:matar|matou|espada|guerra|destruir)\b',v['t'],re.I) for v in vs):
        note+='\n**Cuidado de interpretação:** distinguir relato, fala de personagem e juízo do narrador. A descrição de violência não autoriza sua repetição nem dispensa o exame moral do episódio.\n'
    cross=[]
    if curated:
        cross += [(r,'Comparação selecionada para o tema central; ler também o contexto de destino.') for r in curated['refs']]
    for t,ns,cur in ts[:3]:
        for ref in t['refs'][:2]:
            if ref.rsplit(':',1)[0]!=key:
                cross.append((ref,'Aproximação temática: '+t['name']+'. Não implica citação direta ou cumprimento profético.'))
    unique=[]
    for ref,desc in cross:
        if ref not in [r for r,_ in unique]:unique.append((ref,desc))
    refs='\n'.join('- '+verse_link(ref,by_id)+' — '+desc for ref,desc in unique[:7])
    if not refs:
        refs='A leitura do contexto imediato é a primeira comparação disponível:\n\n'
        if int(c)>1:refs+='- '+bible.link(bible.chapter_path(b,str(int(c)-1)),b['name']+' '+str(int(c)-1))+' — unidade anterior.\n'
        if int(c)<len(b['chapters']):refs+='- '+bible.link(bible.chapter_path(b,str(int(c)+1)),b['name']+' '+str(int(c)+1))+' — unidade posterior.\n'
        if len(b['chapters'])==1:refs+='- '+bible.link(bible.index_path(b),'Ler a obra inteira')+' — o único capítulo constitui a unidade de leitura.\n'
    if b['id']=='JHN':
        tract=JOHN_TRACTS[int(c)-1]
        pat=f'**Referência patrística específica:** {study_link("Santo Agostinho",paths)}, *Tratados sobre o Evangelho de João*, tratado {tract}, como ponto de entrada para este capítulo. O [índice da obra](https://www.newadvent.org/fathers/1701.htm) informa a extensão de cada tratado.\n\n'
        pat+='Trata-se de uma referência bibliográfica conferida no índice, não de uma citação ou síntese atribuída ao autor sem leitura. Ver '+study_link('Agostinho - Tratados sobre João',paths)+'.'
    elif b['id']=='PSA':
        pat=f'**Obra para consulta:** {study_link("Santo Agostinho",paths)}, *Exposições dos Salmos*. Procurar no [catálogo inglês](https://www.newadvent.org/fathers/1801.htm) o título **Psalm {psalm_catalog_number(c)}** para o Salmo {c} desta fonte.\n\n'
        pat+='A correspondência de numeração é explicitada em '+study_link('Agostinho - Exposições dos Salmos',paths)+'. Esta indicação não atribui ao autor um resumo ainda não conferido.'
    elif b['id']=='GEN' and c=='2':
        pat=study_link('Santo Irineu de Lyon',paths)+' comenta Gn 2,7 em *Contra as Heresias* IV, 20, §1, relacionando a criação do homem à ação de Deus pelo Verbo e pelo Espírito. A paráfrase e a fonte conferida estão na nota do autor.'
    else:
        pat='**Critério patrístico de leitura:** '+study_link('Agostinho - Critérios de interpretação',paths)+'.\n\nNão foi verificado neste catálogo um comentário patrístico específico para este capítulo. A referência indicada é metodológica; não representa uma explicação atribuída a Agostinho sobre esta passagem.'
    context=f'**Livro e forma literária:** {b["name"]} — {book_info["genre"]}.\n\n'
    context+=book_info['context']+'\n\n**Chave de leitura:** '+book_info['method']+'\n\n'
    context+='**Lugar no percurso:** '+study_link(book_info['stage'],paths)+'. Visão do livro: '+study_link('Estudo de '+b['name'],paths)+'.\n\n'
    if b['id']=='PSA':context+='A numeração bíblica desta página é a do JSON fixado; não substituir pelo título inglês da exposição patrística.\n\n'
    cs=[]
    for t,_,_ in ts:
        if t['cic'] and t['cic'] not in cs:cs.append(t['cic'])
    context+='**Catecismo para estudo:** '+ '; '.join(study_link('CIC - '+CIC[x][0],paths) for x in cs[:3] or ['escritura'])+'. Os vínculos são temáticos, não comentários oficiais a cada versículo.\n'
    qs=f'- [ ] Como {verse_link(key+":"+str(vs[0]["v"]),by_id)} e {verse_link(key+":"+str(vs[-1]["v"]),by_id)} se relacionam no desenvolvimento do capítulo?\n'
    if curated:qs+=f'- [ ] Que elementos do texto sustentam o eixo “{curated["title"]}”, e quais exigem maior aprofundamento?\n'
    if ts:qs+='- [ ] Em '+verse_link(key+':'+str(ts[0][1][0]),by_id)+', o vocabulário ligado a '+study_link(ts[0][0]['name'],paths)+' tem sentido literal, figurado ou técnico? Justificar pela passagem.\n'
    if ens:qs+='- [ ] Qual é a função de '+study_link(ens[0][0]['name'],paths)+' neste capítulo e como ela se compara com outra ocorrência da nota?\n'
    qs+='- [ ] '+book_info['method']+' Registrar uma conclusão apoiada em versículos.\n'
    qs+='- [ ] Conferir uma fonte primária e registrar autor, obra, seção e edição antes de acrescentar interpretação patrística.\n'
    qs+='- [ ] Distinguir observação do texto, doutrina, hipótese de contexto e aplicação pessoal na anotação final.\n'
    return dict(zip(SECTIONS,[note,refs,pat,context,qs]))


def prepare(data,vault):
    books,topics,entities,chapters=catalog()
    by_id={b['id']:b for b in data['books']}
    paths={x['name']:note_path(x['name'],x['folder']) for x in topics+entities}
    for bid,info in books.items():
        paths['Estudo de '+by_id[bid]['name']]=note_path('Estudo de '+by_id[bid]['name'],'08')
        paths[info['stage']]=note_path(info['stage'],'08')
    notes=supplementary_notes(by_id,paths)
    # Validar todas as referências curadas antes de preparar qualquer gravação.
    for item in topics+entities+list(chapters.values()):
        for ref in item['refs']:ref_parts(ref,by_id)
    for values in CURATED.values():
        for ref in values:ref_parts(ref,by_id)
    for t in topics:
        bible.require(all(n in paths for n in t['related']),f'Ligação temática não catalogada: {t["name"]}')
    ts,ens,occurrences=analyze(data,topics,entities)
    for item in topics+entities:
        category='tema' if item in topics else ('pessoa' if item['folder']=='03' else 'lugar')
        if item['name'] in ('Jesus Cristo','Espírito Santo'):category='pessoa_divina'
        text=f'---\ncategoria: {category}\norigem: estudo_editorial\n---\n\n# {item["name"]}\n\n'+item['description']+'\n\n## Passagens de referência\n\n'
        for ref in item['refs']:
            b,c,v=ref_parts(ref,by_id)
            text+='- '+verse_link(ref,by_id)+' — “'+snippet(v['t'],210)+'”\n'
        if item.get('related'):text+='\n## Conexões\n\n'+' · '.join(study_link(n,paths) for n in item['related'])+'\n'
        if item.get('cic'):
            text+='\n## Catecismo\n\n'+study_link('CIC - '+CIC[item['cic']][0],paths)+' — conferir o parágrafo exato antes de citar.\n'
        if item['name']=='Maniqueísmo':text+='\n## Fonte histórica\n\n[Verbete Manichaeism, Catholic Encyclopedia](https://www.newadvent.org/cathen/09591a.htm). A classificação histórica não é um rótulo a aplicar automaticamente a pessoas ou opiniões atuais.\n'
        if item['name']=='Teoria da evolução':text+='\n## Fonte magisterial\n\n[Pio XII, Humani generis, §36](https://www.vatican.va/content/pius-xii/pt/encyclicals/documents/hf_p-xii_enc_12081950_humani-generis.html). Ler o texto no contexto de sua publicação; não o tratar como manual de biologia.\n'
        if item['name']=='Enuma Elish':text+='\n## Consulta histórica\n\n[The Seven Tablets of Creation, edição de L. W. King, no repositório acadêmico ETANA](https://www.etana.org/sites/default/files/coretexts/14907.pdf). Edição histórica para consulta; não foi importada nem equiparada à Escritura.\n'
        unique=list(dict.fromkeys(occurrences[item['name']]))
        text+='\n## Concordância no texto desta fonte\n\n'
        text+='Ocorrências por nome ou vocabulário e ligações selecionadas. **Não é uma identificação exaustiva nem uma lista de provas doutrinárias.** Nomes homônimos e palavras usadas figuradamente exigem contexto.\n\n'
        # Um vínculo por capítulo, com primeiro versículo, para manter notas legíveis.
        seen=set()
        for ref in unique:
            key=ref.rsplit(':',1)[0]
            if key not in seen:
                text+='- '+verse_link(ref,by_id)+'\n';seen.add(key)
        if not seen:text+='As passagens selecionadas estão relacionadas acima.\n'
        text+='\n## Questões de estudo\n\n- [ ] Comparar o uso do tema ou nome em duas passagens, registrando semelhanças e diferenças.\n- [ ] Conferir o contexto e a fonte de qualquer interpretação adicional.\n\n## Minhas anotações\n\n'
        notes[paths[item['name']]]=text
    for bid,info in books.items():
        b=by_id[bid];text=f'# Estudo de {b["name"]}\n\n**Forma literária predominante:** {info["genre"]}.\n\n'+info['context']+'\n\n## Como ler\n\n'+info['method']+'\n\n'
        text+='## Percurso e conexões\n\n'+study_link(info['stage'],paths)+' · '+bible.link(bible.index_path(b),'Índice do livro')+' · '+study_link('Como estudar com este material',paths)+'\n\n'
        text+='## Capítulos\n\n'+'\n'.join('- '+bible.link(bible.chapter_path(b,c),b['name']+' '+c)+( ' — '+chapters[bid+':'+c]['title'] if bid+':'+c in chapters else '') for c in b['chapters'])+'\n\n'
        text+='## Observação de método\n\nEsta é uma orientação de leitura da obra, não datação ou atribuição de autoria definida para cada unidade. As amostras dos capítulos são trechos selecionados automaticamente, não divisões literárias demonstradas.\n'
        notes[paths['Estudo de '+b['name']]]=text
    stages=list(dict.fromkeys(info['stage'] for info in books.values()))
    for stage in stages:
        text='# '+stage+'\n\nEtapa pedagógica para relacionar os livros; não fixa datas de composição nem a cronologia exata de cada episódio.\n\n## Livros para estudo\n\n'
        text+='\n'.join('- '+study_link('Estudo de '+by_id[bid]['name'],paths)+' — '+info['context'] for bid,info in books.items() if info['stage']==stage)+'\n\n'
        text+='## Conexões\n\n'+study_link('Aliança',paths)+' · '+study_link('Jesus Cristo',paths)+' · '+study_link('Como estudar com este material',paths)+'\n'
        notes[paths[stage]]=text
    # Mapa nativo por wikilinks; Mermaid opcional, sem dependência comunitária.
    map_path=note_path('Mapa da história da salvação','09');paths['Mapa da história da salvação']=map_path
    sequence=['Origens e patriarcas','Êxodo e aliança','Terra e juízes','Monarquia','Profetas e esperança','Exílio e esperança','Retorno e perseverança','Cristo e o Reino','Igreja e consumação']
    notes[map_path]='# Mapa da história da salvação\n\nPercurso pedagógico. Livros sapienciais e proféticos atravessam várias etapas; os vínculos não estabelecem datas exatas.\n\n'+'\n\n↓\n\n'.join(study_link(s,paths) for s in sequence)+'\n\n## Eixos transversais\n\n'+study_link('Sabedoria e oração',paths)+' · '+study_link('Aliança',paths)+' · '+study_link('Nova criação em Cristo',paths)+'\n'
    writes={};originals={};moves=[]; skipped=[]
    def queue(path,text):
        absolute=vault/path
        original=bible.read(absolute) if absolute.exists() else None
        originals[absolute]=absolute.read_bytes() if absolute.exists() else None
        if original != text:writes[absolute]=text
    # Classificação expressamente solicitada pelo leitor; somente mover se o destino não existir.
    for name in ['Dignidade da pessoa humana','Responsabilidade pela criação']:
        old=vault/'10 - Minhas Anotações'/(name+'.md');new=vault/paths[name]
        if old.exists():
            bible.require(not new.exists(),f'Destino de classificação já existe: {new}; preservar ambos e resolver manualmente')
            moves.append((old,new,old.read_bytes()))
    for p,new in notes.items():
        dest=vault/p
        old=next((raw.decode('utf-8') for src,target,raw in moves if target==dest),None)
        current=bible.read(dest) if dest.exists() else old
        # Notas existentes não vazias são ampliadas apenas por adição, sem tocar no prefixo.
        if current and current.strip():
            if MARK not in current:queue(p,append_once(current,'## Subsídios editoriais adicionais\n\n'+new,MARK))
        else:queue(p,new+'\n'+MARK+'\n')
    es=bible.entries(data)
    chapter_count=0
    for i,(b,c,p) in enumerate(es):
        dest=vault/p
        bible.require(dest.exists(),f'Capítulo ausente: {p}')
        original=bible.read(dest);a,z=bible.region(original)
        bible.require(original[a:z]==bible.managed_chapter(data,i,es),f'Bloco bíblico alterado: {p}. Operação interrompida; nenhuma nota gravada.')
        if b['id']=='GEN' and c=='1':skipped.append(p.as_posix());continue
        body=chapter_content(b,c,books[b['id']],ts[b['id']+':'+c],ens[b['id']+':'+c],chapters.get(b['id']+':'+c),paths,by_id)
        updated=add_sections(original,body)
        queue(p,updated)
        chapter_count+=1
    # Os índices são ampliados, nunca reconstruídos.
    for folder in ['03','04','05','06','07','08','09','12']:
        idx=Path(FOLDERS[folder])/'Índice.md';dest=vault/idx
        current=bible.read(dest) if dest.exists() else '# '+FOLDERS[folder][5:]+'\n'
        listing='## Catálogo de estudos\n\n'+'\n'.join('- '+bible.link(p,p.stem) for p in sorted(notes,key=lambda p:p.stem) if p.parts[0]==FOLDERS[folder])
        queue(idx,append_once(current,listing,CATALOG_MARK))
    for b in data['books']:
        idx=bible.index_path(b);current=bible.read(vault/idx)
        queue(idx,append_once(current,'## Apoio ao estudo\n\n'+study_link('Estudo de '+b['name'],paths),CATALOG_MARK))
    report={'versao':1,'capitulos_com_estudo_inicial':chapter_count,'modelo_pessoal_preservado':skipped,'comentarios_editoriais_selecionados':len(chapters),'notas_de_apoio':len(notes),'temas':len(topics),'pessoas_e_lugares':len(entities),'limites':['Concordância lexical e amostra de abertura/centro/fecho não substituem exegese integral.','Referências patrísticas de método são distinguidas de comentários específicos.','Gênesis 1 preservado; diferenças de numeração registradas em nota separada.']}
    return writes,originals,moves,report


def generate(data,vault):
    writes,originals,moves,report=prepare(data,vault)
    # Detectar alterações concorrentes e colisões antes de qualquer gravação.
    for p,raw in originals.items():
        bible.require((p.read_bytes() if p.exists() else None)==raw,f'Nota alterada durante planejamento: {p}')
    for old,new,raw in moves:
        bible.require(old.read_bytes()==raw and not new.exists(),f'Conflito na classificação: {old}')
    for old,new,raw in moves:
        new.parent.mkdir(parents=True,exist_ok=True)
        old.rename(new)
    for p,text in writes.items():bible.atomic_write(p,text)
    return report|{'arquivos_gravados':len(writes),'notas_classificadas':len(moves)}


def validate(data,vault):
    books,topics,entities,chapters=catalog()
    # Preservação literal de todos os blocos bíblicos é validada pelo validador principal.
    result=bible.validate(data,vault)
    count=0
    for b,c,p in bible.entries(data):
        if b['id']=='GEN' and c=='1':continue
        text=bible.read(vault/p)
        bible.require(text.count(MARK)==1,f'Estudo ausente ou duplicado: {p}')
        for section in SECTIONS:
            match=re.search(r'^## '+re.escape(section)+r'\n(.*?)(?=^## |\Z)',text,re.M|re.S)
            bible.require(match and '### Subsídios de estudo' in match[1],f'Seção sem estudo: {p}: {section}')
        count+=1
    bible.require(count==1333,'Cobertura dos estudos divergente')
    return result|{'capitulos_com_estudo_inicial':count,'comentarios_editoriais_selecionados':len(chapters),'temas':len(topics),'pessoas_e_lugares':len(entities)}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['plan','generate','validate'])
    parser.add_argument('--vault',type=Path,default=ROOT/'vault')
    args=parser.parse_args()
    try:
        data=bible.load_source(ROOT/'sources')
        if args.command=='plan':
            writes,_,moves,report=prepare(data,args.vault);result=report|{'gravações_planejadas':len(writes),'classificações_planejadas':len(moves)}
        elif args.command=='generate':result=generate(data,args.vault)
        else:result=validate(data,args.vault)
        print(json.dumps(result,ensure_ascii=False,indent=2))
    except (ValueError,KeyError,OSError) as exc:parser.exit(1,f'Erro: {exc}\n')


if __name__=='__main__':main()

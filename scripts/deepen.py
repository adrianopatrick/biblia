#!/usr/bin/env python3
"""Inserção única de estudos autorais por livro, preservando todo texto existente."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
import bible

ROOT=Path(__file__).resolve().parents[1]
DATA=Path(__file__).parent/'data'/'genesis-deep'
MARK='<!-- APROFUNDAMENTO:GENESIS:v1 -->'
SECTIONS=['Anotações pessoais','Referências cruzadas','Comentários patrísticos','Contexto histórico e exegético','Dúvidas para aprofundamento']
SUPPORT={
 '07 - Patrística/Agostinho - Gênesis em A cidade de Deus.md': '''# Agostinho — Gênesis em A cidade de Deus

## Mapa bibliográfico

- Livro XIV, 13 e 17: desobediência e vergonha, no contexto de Gn 3.
- Livro XV, 5–7: Caim e Abel; 10–15 e 20: gerações e longevidade; 23: filhos de Deus; 26–27: arca e figura.
- Livro XVI, 1–6: Noé, povos e Babel; 15–32: percurso de Abraão; 33–38: Isaac e Jacó; 39: nome Israel; 40: ida ao Egito; 41: Judá; 42: filhos de José.

## Como usar

O mapa é um localizador de leitura, não uma transcrição integral ou alegação de que cada capítulo bíblico recebeu comentário pormenorizado. As referências nos capítulos distinguem comentário específico e contexto de conjunto. Cronologias, etimologias e interpretações figurativas antigas exigem avaliação própria; não são automaticamente filologia moderna ou definições doutrinais. Formulações polêmicas antigas não autorizam desprezo ao povo judeu.

Fontes primárias: [livro XIV](https://www.newadvent.org/fathers/120114.htm), [livro XV](https://www.newadvent.org/fathers/120115.htm), [livro XVI](https://www.newadvent.org/fathers/120116.htm). Alternativas conferidas na edição CCEL: [XV, 20](https://www.ccel.org/ccel/schaff/npnf102.iv.XV.20.html), [XV, 23](https://www.ccel.org/ccel/schaff/npnf102.iv.XV.23.html) e [XV, 26](https://www.ccel.org/ccel/schaff/npnf102.iv.XV.26.html).

Conexões: [[Santo Agostinho]] · [[Agostinho - Critérios de interpretação]] · [[Estudo de Gênesis]].
''',
 '07 - Patrística/Crisóstomo - José na Homilia XVI sobre Atos.md': '''# Crisóstomo — José na Homilia XVI sobre Atos

## Obra e passagem

João Crisóstomo, *Homilias sobre os Atos dos Apóstolos*, homilia XVI, comentário a At 7,6–29, especialmente o desenvolvimento de At 7,9–18.

## Síntese conferida

Ao acompanhar Estêvão, Crisóstomo aproxima o José rejeitado pelos irmãos da rejeição de Cristo. Observa o favor recebido no estrangeiro e o benefício posteriormente oferecido à família. O argumento atravessa promessa, aflição e preservação; não descreve todos os episódios de Gn 37–50 em sequência.

## Limites

Esta é paráfrase, não citação literal. A tipologia não identifica cada decisão de José com uma ação de Jesus nem aprova automaticamente todos os meios administrativos ou testes empregados pelo personagem. Quando a nota de um capítulo remete somente ao conjunto, essa limitação está expressa.

Fonte primária: [Homilia XVI sobre Atos, edição inglesa](https://www.newadvent.org/fathers/210116.htm). Passagens de conferência: [[Atos dos Apóstolos 7#^9|At 7,9]]; [[Atos dos Apóstolos 7#^13|At 7,13]].

Conexões: [[José do Egito]] · [[Jesus Cristo]] · [[Estudo de Gênesis]].
''',
}


def load_material():
    result={}
    for p in sorted(DATA.glob('*.md')):
        c=int(p.stem)
        text=p.read_text(encoding='utf-8')
        pieces=re.split(r'^## (.+)\n',text,flags=re.M)
        sections=dict(zip(pieces[1::2],pieces[2::2]))
        bible.require(list(sections)==SECTIONS,f'Seções editoriais divergentes: {p}')
        bible.require(len(text.split())>=500,f'Estudo insuficiente: {p}')
        bible.require(text.count('### Gn ')>=4,f'Unidades de análise ausentes: {p}')
        bible.require(len(re.findall(r'^- \[ \]',sections[SECTIONS[-1]],re.M))>=5,f'Questões ausentes: {p}')
        result[c]=sections
    bible.require(set(result)==set(range(3,51)),'Material deve cobrir Gênesis 3–50 exatamente')
    return result


def insert(original,sections):
    if MARK in original:
        return original
    # Adições em fim de seção; o conteúdo anterior não é apagado nem reformatado.
    pattern=re.compile(r'^## ('+'|'.join(re.escape(x) for x in SECTIONS)+r')\n',re.M)
    matches=list(pattern.finditer(original))
    bible.require([m[1] for m in matches]==SECTIONS,'Nota com seções ausentes, reordenadas ou duplicadas; preservada')
    edits=[]
    for i,m in enumerate(matches):
        end=matches[i+1].start() if i+1<len(matches) else len(original)
        heading=m[1]
        body=sections[heading].strip()
        addition='\n\n### Aprofundamento de Gênesis — redação editorial\n\n'+body+'\n\n'
        edits.append((end,addition))
    result=original
    for pos,addition in reversed(edits):result=result[:pos]+addition+result[pos:]
    return result+'\n'+MARK+'\n'


def support_text(current,addition):
    if MARK in current:return current
    return current+('\n\n' if current else '')+addition.rstrip()+'\n\n'+MARK+'\n'


def plan(data,vault):
    material=load_material();book=data['books'][0];writes={};snapshots={}
    # Conferir todos os capítulos do livro antes de preparar qualquer gravação.
    es=bible.entries(data)
    for i,(b,c,p) in enumerate(es[:50]):
        text=bible.read(vault/p);a,z=bible.region(text)
        bible.require(text[a:z]==bible.managed_chapter(data,i,es),f'Bloco bíblico alterado: {p}; operação interrompida')
    def queue(p,new):
        dest=vault/p
        current=bible.read(dest) if dest.exists() else ''
        if current!=new:
            snapshots[dest]=dest.read_bytes() if dest.exists() else None
            writes[dest]=new
    for c,sections in material.items():
        p=bible.chapter_path(book,str(c));original=bible.read(vault/p)
        queue(p,insert(original,sections))
    for name,content in SUPPORT.items():
        p=Path(name);current=bible.read(vault/p) if (vault/p).exists() else ''
        queue(p,support_text(current,content))
    for p,addition in [
        (Path('07 - Patrística/Índice.md'),'\n## Gênesis — fontes de aprofundamento\n\n- [[Agostinho - Gênesis em A cidade de Deus]]\n- [[Crisóstomo - José na Homilia XVI sobre Atos]]\n'),
        (Path('08 - História da Salvação/Estudo de Gênesis.md'),'\n## Aprofundamento por capítulo\n\nGênesis 1 e 2 foram mantidos conforme a orientação do leitor. Os capítulos 3–50 receberam redação editorial própria nas cinco seções, com referências bíblicas e distinção entre comentário patrístico específico, contexto de conjunto e leitura editorial.\n\n[[Agostinho - Gênesis em A cidade de Deus]] · [[Crisóstomo - José na Homilia XVI sobre Atos]].\n'),
    ]:
        current=bible.read(vault/p) if (vault/p).exists() else ''
        queue(p,support_text(current,addition))
    return writes,snapshots


def apply(data,vault):
    writes,snapshots=plan(data,vault)
    for p,raw in snapshots.items():
        bible.require((p.read_bytes() if p.exists() else None)==raw,f'Nota modificada durante o planejamento: {p}; operação interrompida')
    for p,text in writes.items():bible.atomic_write(p,text)
    return {'livro':'Gênesis','capitulos_aprofundados':48,'capitulos_preservados':[1,2],'arquivos_gravados':len(writes)}


def validate(data,vault):
    material=load_material();book=data['books'][0]
    result=bible.validate(data,vault)
    for c in material:
        p=vault/bible.chapter_path(book,str(c));text=bible.read(p)
        bible.require(text.count(MARK)==1,f'Aprofundamento ausente/duplicado: {p}')
        bible.require(text.count('### Aprofundamento de Gênesis — redação editorial')==5,f'Seções de aprofundamento incompletas: {p}')
    return result|{'capitulos_aprofundados':48,'capitulos_preservados':[1,2]}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['plan','apply','validate'])
    parser.add_argument('--vault',type=Path,default=ROOT/'vault')
    args=parser.parse_args()
    try:
        data=bible.load_source(ROOT/'sources')
        if args.command=='plan':
            writes,_=plan(data,args.vault);result={'livro':'Gênesis','capitulos_aprofundados':48,'capitulos_preservados':[1,2],'gravações_planejadas':len(writes)}
        elif args.command=='apply':result=apply(data,args.vault)
        else:result=validate(data,args.vault)
        print(json.dumps(result,ensure_ascii=False,indent=2))
    except (ValueError,KeyError,OSError) as exc:parser.exit(1,f'Erro: {exc}\n')


if __name__=='__main__':main()

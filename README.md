# Bíblia Católica para Obsidian

Vault em português com **73 livros (46 AT + 27 NT), 1.334 capítulos e 35.816 versículos**, reproduzidos literalmente do JSON fixado da edição digital atribuída ao Pe. Manuel de Matos Soares. Inclui plano integral de 18 meses, navegação, índices, blocos de versículos e espaços para estudo pessoal. Não requer plugins comunitários.

## Abrir e utilizar

1. Instale o [Obsidian](https://obsidian.md/).
2. Escolha **Abrir pasta como cofre** e selecione a pasta [`vault`](vault), dentro deste projeto.
3. Abra [`00 - Índice Geral.md`](vault/00%20-%20Índice%20Geral.md).
4. Siga o plano em `11 - Plano de Leitura/Plano de 18 meses.md` e marque as caixas de cada capítulo.
5. Acrescente notas nas seções pessoais dos capítulos ou nas pastas temáticas.

Referência: `[[João 19#^17|João 19,17]]`. Transclusão: `![[João 19#^17]]`. Os IDs de bloco correspondem à numeração original. Graph View e backlinks mostram as conexões. Cada capítulo tem navegação anterior/posterior, inclusive entre livros; os extremos da Bíblia têm apenas a direção disponível.

Ative o recurso nativo **Templates**, se necessário, e selecione `99 - Templates`. A configuração inicial acompanha o Vault e não é sobrescrita. Use **Templates: inserir template** numa nota nova. As áreas temáticas possuem índices, modelos e subsídios editoriais de estudo. As anotações originais do leitor são preservadas. O material distingue concordância lexical, comentário editorial, referência de método e comentário patrístico específico; não há transcrição integral do Catecismo nem citações patrísticas inventadas.

## Fonte, licença e auditoria prévia

- Fonte bíblica: [bibliacatolica/biblia](https://github.com/bibliacatolica/biblia), commit `f0c849ce9340ccd4686859451203c679f8cb9052`.
- Licença verificada: [CC0 1.0 no repositório](https://github.com/bibliacatolica/biblia/blob/f0c849ce9340ccd4686859451203c679f8cb9052/LICENSE). Cópia integral em `sources/LICENSE`; ela se aplica às contribuições que o depositante possa licenciar. Não transfere automaticamente direitos de terceiros.
- Tradução identificada pelo repositório e pelos metadados: Pe. Manuel de Matos Soares (1878–1955), atribuída à Vulgata. As informações de aprovação de 1927/1932 são declarações da fonte, não autenticação desta revisão digital.
- No Brasil, o prazo geral do [art. 41 da Lei 9.610/1998](https://www.planalto.gov.br/ccivil_03/leis/l9610.htm), aplicado ao falecimento informado em 1955, encerra-se em 31/12/2025. Isso não certifica a proveniência de todas as intervenções editoriais.
- A fonte contém revisão independente de OCR com auxílio de IA. Não fornece fac-símile para colação integral. **Fidelidade ao JSON é verificada; fidelidade integral a uma edição impressa histórica não foi estabelecida.** Não se atribui aprovação eclesiástica à revisão digital.
- Referência exclusivamente técnica: [andrevieirads/Biblia-Sagrada-NTLH-PT-BR-To-Obsidian](https://github.com/andrevieirads/Biblia-Sagrada-NTLH-PT-BR-To-Obsidian). Foram observados organização por livro, arquivos por capítulo e navegação com Wikilinks. Nenhum texto bíblico NTLH foi incorporado, nem código daquele projeto foi reutilizado.

A inspeção prévia do JSON confirmou os totais acima, textos não vazios e sequências completas de capítulos e versículos. Estão presentes Tobias, Judite, Sabedoria, Eclesiástico, Baruc, 1 e 2 Macabeus; Ester tem 16 capítulos, Daniel 14 e Baruc 6. Foram verificados também Daniel 3 (100 versículos), 13 (65), 14 (42), Ester 16 (24) e Baruc 6 (72). Essa verificação comprova a presença estrutural dessas seções na fonte, não substitui colação textual com edição de referência. O schema real é `v`/`t`, diferente de `number`/`text` no exemplo do README de origem. Salmos e demais passagens mantêm a numeração da fonte.

## Arquitetura

```text
.
├── vault/                 # Abrir esta pasta no Obsidian
│   ├── 00 - Índice Geral.md
│   ├── 01 - Antigo Testamento/
│   ├── 02 - Novo Testamento/
│   ├── 03 - Personagens Bíblicos/
│   ├── 04 - Lugares Bíblicos/
│   ├── 05 - Doutrina e Sacramentos/
│   ├── 06 - Profecias e Tipologias/
│   ├── 07 - Patrística/
│   ├── 08 - História da Salvação/
│   ├── 09 - Mapas Mentais/
│   ├── 10 - Minhas Anotações/
│   ├── 11 - Plano de Leitura/
│   ├── 12 - Catecismo/
│   └── 99 - Templates/
├── scripts/
│   ├── bible.py            # Auditoria, geração, validação e progresso
│   └── fetch_source.py     # Recuperação da fonte fixada
├── sources/               # JSON original, licença e documentação upstream
│   └── manifest.json      # Commit e SHA-256 de cada arquivo original
├── tests/                 # Integridade e preservação em vault temporário
├── AGENTS.md
└── README.md
```

Cada livro tem pasta e índice próprios; os nomes dos capítulos são únicos no cofre. O YAML contém `livro`, `testamento`, `capitulo`, `categoria`, `status_leitura` e revisão da fonte. Texto bíblico fica em região gerenciada; as cinco seções pessoais ficam fora dela. Isso separa Escritura, comentários documentados e reflexão pessoal.

## Instalação e comandos

Para usar o Vault pronto, Python não é necessário. Para geração/manutenção, use **Python 3.10 ou posterior**, sem dependências externas. Execute na raiz do projeto:

```sh
python3 scripts/bible.py source
python3 scripts/bible.py generate
python3 scripts/bible.py validate
python3 -m unittest discover -s tests -v
```

A geração e a validação são locais e não acessam a rede. Para recuperar arquivos originais ausentes, mantendo commit e hashes:

```sh
python3 scripts/fetch_source.py
```

O download exige rede e recusa substituir arquivos locais divergentes. O manifesto acompanha o projeto; ele não é reconstruído automaticamente de um download novo.

Um Vault independente pode ser criado com:

```sh
python3 scripts/bible.py generate --vault /caminho/para/outro-vault
python3 scripts/bible.py validate --vault /caminho/para/outro-vault
```

## Plano e progresso

O plano distribui todos os capítulos **uma única vez** em 18 meses relativos de 30 sessões: **540 sessões, 2 ou 3 capítulos por sessão**, 74 ou 75 capítulos por mês. Não exige data inicial; dias excedentes do calendário servem à revisão ou recuperação. Pode começar em qualquer mês.

A ordem pedagógica percorre origens, êxodo, ocupação da terra, monarquia, crise/exílio, retorno, Macabeus, vida de Cristo e Igreja apostólica. Textos sapienciais e proféticos são agrupados nas proximidades dessas etapas. Não pretende estabelecer datações controversas nem intercalar cada salmo, profecia ou epístola num evento historicamente demonstrado. Há leituras complementares de Reis/Crônicas e dos quatro Evangelhos.

Marque cada capítulo no plano. Opcionalmente use `status_leitura: em_leitura` ou `status_leitura: lido` nas propriedades do capítulo. Atualize o relatório por livro e o percentual total com:

```sh
python3 scripts/bible.py progress
```

Uma conclusão é computada quando a caixa estiver marcada **ou** a propriedade for `lido`, sem contagem dupla. As duas representações são independentes e não são modificadas pelo relatório. Para desfazer uma conclusão, remova ambas, se ambas estiverem presentes. Não há painel dinâmico ou sincronização por plugin; o relatório é uma fotografia produzida pelo comando. A regeneração também o atualiza.

## Regeneração segura

- Somente o conteúdo entre `<!-- BIBLIA:INICIO -->` e `<!-- BIBLIA:FIM -->` é gerenciado nos capítulos. Não coloque anotações ali.
- YAML e todo o conteúdo fora desse bloco são preservados. Novas notas, índices editados, templates, configuração do Obsidian e checklists existentes também são preservados.
- O arquivo `.biblia-generated.json` registra os hashes das regiões gerenciadas. Mantenha-o no backup e no controle de versão.
- Se houver alteração manual no bloco, marcadores removidos/duplicados ou colisão com uma nota existente, a geração interrompe antes de gravar capítulos. Transfira as anotações para a área pessoal e recupere o bloco somente após conferência; não remova a proteção.
- O relatório usa seu próprio bloco `PROGRESSO`; observações fora dele são preservadas.
- Arquivos são gravados por substituição atômica individual. Uma interrupção pode deixar um conjunto parcialmente atualizado; não há transação global. Corrija a causa, valide e regenere. Não execute duas gerações simultâneas nem sincronize alterações concorrentes durante a gravação.
- Nenhum arquivo é apagado pela regeneração. Arquivos auxiliares existentes não recebem alterações automáticas de layout: mudanças futuras exigem migração explícita e conservadora.

Faça backup externo ou commit de suas notas antes de manutenção. O `.gitignore` exclui apenas estado local, lixeira e caches; **não exclui anotações pessoais**. Verifique o que será publicado caso envie este repositório a um serviço remoto.

Para trocar a fonte: audite licença e proveniência, compare os textos, revise o commit fixado, hashes e expectativas de capítulos/versículos no código e testes. Não basta trocar o manifesto. Renomear livros, mover arquivos ou alterar o cânon exige planejamento de migração de notas e links; não é uma atualização automática suportada. Fontes divergentes falham antes da conversão.

## Validações

São verificadas a identidade dos 73 livros, os 46/27 por testamento, a distribuição de capítulos de cada livro, os deuterocanônicos e seções adicionais, totais por livro, numeração, textos não vazios, hashes, igualdade dos blocos contra a fonte, IDs duplicados, propriedades obrigatórias, navegação, links de notas/cabeçalhos/blocos e cobertura única do plano.

Os testes comparam independentemente os 35.816 textos e IDs e simulam regeneração após anotações, propriedades, índices, notas próprias e caixas alterados. Também verificam interrupção sem gravações diante de texto gerenciado editado e marcadores inválidos, além de falhas por omissão no plano e links de versículos inexistentes.

Links futuros devem ser intencionais e explícitos. Para autorizar um destino ainda inexistente, crie `vault/.links-futuros.json` com os destinos exatos, sem alias:

```json
["Minha futura nota sobre alianças"]
```

A lista começa ausente: todos os links entregues resolvem. Exemplos dentro de código não são links ativos. O validador cobre o Markdown e os Wikilinks nativos usados neste projeto; não interpreta sintaxes de plugins ou todas as construções possíveis de Markdown/YAML. A renderização visual no aplicativo Obsidian não é parte da validação automatizada.

## Licenciamento do projeto

Os arquivos originais preservam a licença upstream em `sources/LICENSE`. O código novo deste projeto é distribuído sob MIT, conforme `LICENSE`. Anotações pessoais criadas pelo leitor não recebem licença automaticamente por esses avisos.


## Estudos dos capítulos e catálogo temático

A ampliação solicitada a partir do modelo pessoal de Gênesis 1 acrescenta **estudo inicial aos outros 1.333 capítulos**, sem alterar o texto bíblico, as propriedades YAML ou o progresso. Há **192 notas de apoio**, incluindo **30 temas**, **60 notas de pessoas/lugares**, orientações para os **73 livros**, etapas da história da salvação, mapa de conexões, fichas do Catecismo e referências patrísticas. Dignidade da pessoa humana e Responsabilidade pela criação foram classificadas em Doutrina e Sacramentos; Jesus Cristo e Espírito Santo são identificados como pessoas divinas, não personagens humanos.

O modelo pessoal em Gênesis 1 foi mantido. Uma nota separada, `08 - História da Salvação/Conferência das referências de Gênesis 1.md`, registra duas correspondências nesta fonte: Sl 103,30 para a renovação da terra pelo Espírito e Sb 11,25 para o amor de Deus a tudo o que existe. A única restauração no texto bíblico de Gênesis 1 foi a grafia original “movia-Se”, autorizada pelo leitor.

### Alcance editorial

- Todos os demais capítulos recebem material nas cinco seções existentes. Os trechos de abertura, centro e fecho são **amostras textuais**, não uma divisão exegética demonstrada.
- **95 capítulos** possuem um eixo e comentário editorial específico selecionado. Nos demais, a orientação articula contexto do livro, ocorrências do capítulo, conexões temáticas e questões de leitura. Essa camada inicial **não equivale a uma análise aprofundada individual de todos os versículos**.
- A concordância indica o primeiro versículo por capítulo para cada nome ou vocabulário catalogado. Nomes ambíguos, como José e Maria, têm restrições para reduzir identificações indevidas. O catálogo não pretende identificar todas as pessoas da Bíblia.
- Relação temática não significa citação direta, profecia ou cumprimento. Água não implica automaticamente Batismo; pão não implica automaticamente Eucaristia. As ligações tipológicas pertinentes são selecionadas explicitamente.
- A seção patrística distingue referências específicas, como os tratados de Agostinho sobre João, de critérios gerais de leitura. Quando não há comentário específico conferido, isso é informado. O script não inventa uma homilia para preencher a seção.
- As fichas do Catecismo fornecem intervalos e links oficiais. Elas não afirmam que todo parágrafo do intervalo comenta todo versículo relacionado.
- Os localizadores das exposições dos Salmos explicitam a diferença de numeração entre o catálogo inglês e o JSON. Não renumeram o texto bíblico e não representam colação integral das obras patrísticas.

Os dados editoriais estão em `scripts/data/books.tsv`, `topics.tsv`, `entities.tsv` e `chapters.tsv`. São tabelas delimitadas por `|` (apesar da extensão histórica `.tsv`); o leitor de temas preserva as alternativas `|` dentro das expressões regulares. As passagens são identificadas por `ID_DO_LIVRO:capítulo:versículo` e conferidas contra o JSON antes da gravação. O registro auxiliar de consultas fica em `sources/study-references.json`; consultas bloqueadas não são apresentadas como fontes lidas. Não foram importados textos de outra Bíblia.

### Manter os estudos sem perder alterações

```sh
python3 scripts/studies.py plan
python3 scripts/studies.py generate
python3 scripts/studies.py validate
```

Faça backup externo antes de aplicar os estudos a um Vault real. `plan` é somente leitura. `generate` é uma **inserção única e aditiva**, executada separadamente da geração bíblica: insere subsídios antes do conteúdo existente das seções, preenche páginas vazias, acrescenta catálogos aos índices e classifica as duas páginas indicadas acima caso ainda estejam na pasta de anotações. Não remove conteúdo pessoal.

O marcador `ESTUDO-INICIAL:v1` indica que a inserção já ocorreu; ele não cria uma região atualizada automaticamente. Notas e estudos já preenchidos são preservados integralmente em execuções seguintes, inclusive se o leitor os editar. Não remover o marcador para forçar atualizações. Alterar os catálogos não reescreve estudos existentes: revisões editoriais posteriores exigem migração aditiva, revisão e backup.

O script verifica todos os blocos bíblicos antes de escrever e interrompe diante de divergências, marcadores inválidos ou conflitos de classificação. Não há opção de força. Cada escrita é atômica, mas o conjunto de arquivos não é uma transação global; feche edições concorrentes durante a aplicação.

Os testes dos estudos usam apenas cópias temporárias e verificam cobertura, links, classificação, preservação de texto bíblico, YAML, anotações, progresso, alterações posteriores do usuário e idempotência. A regeneração bíblica continua preservando os estudos acrescentados.


## Aprofundamento de Gênesis, capítulos 3–50

Gênesis 1 foi preservado como modelo pessoal; Gênesis 2 foi mantido sem alteração por orientação expressa do leitor. Os **48 capítulos seguintes** possuem agora redação própria de aprofundamento, além dos subsídios iniciais existentes. Cada um contém pelo menos quatro unidades de análise de passagens, referências cruzadas explicadas, contexto, distinção das leituras patrísticas e cinco questões específicas. O material novo possui de 530 a 775 palavras por capítulo, além do texto bíblico e dos estudos anteriores; a extensão não é usada como prova automática de equivalência de qualidade.

As referências patrísticas distinguem três situações: comentário específico verificado, referência ao conjunto de uma narrativa e ausência de exposição específica localizada. Nenhum comentário foi inventado para ocultar a terceira situação. Interpretação tipológica, hipótese histórica, leitura editorial e doutrina não são apresentados como se fossem a mesma coisa. As remissões bíblicas usam a numeração desta fonte; diferenças foram explicitadas, por exemplo, nos finais de Gn 5, 32, 37 e 50.

O conteúdo autoral está em `scripts/data/genesis-deep/03.md` a `50.md`. A auditoria bibliográfica e os hashes dessas redações estão em `sources/genesis-study-audit.json`; isso não altera o manifesto nem a fonte do texto bíblico. As fichas patrísticas de apoio ficam em `07 - Patrística`.

```sh
python3 scripts/deepen.py plan
python3 scripts/deepen.py apply
python3 scripts/deepen.py validate
```

O comando `plan` apenas planeja. `apply` acrescenta material **ao final de cada seção**, conservando literalmente o conteúdo anterior, os campos YAML e as caixas. Antes de aplicar a um Vault real, faça backup externo. O comando confere os blocos bíblicos do livro e interrompe se houver divergências. Os capítulos 1 e 2 não são escritos. O marcador `APROFUNDAMENTO:GENESIS:v1` identifica inserção única; ele não cria uma região sobrescrita em atualizações. Material já inserido, inclusive alterações posteriores do leitor, não é substituído automaticamente.

Este módulo cobre somente Gênesis, por orientação expressa do leitor. Os demais livros permanecem com o estudo inicial descrito acima, sem ampliação nesta etapa. O leitor avançará no aprofundamento deles conforme sua leitura; não há continuação automática para Êxodo ou outro livro. Eles não são considerados aprofundados apenas porque possuem as cinco seções preenchidas.

# Diretrizes permanentes

- Trabalhar em português. Manter código em `scripts/`, fonte em `sources/` e notas em `vault/`.
- Nunca excluir nem sobrescrever notas pessoais, propriedades YAML, checklists ou arquivos de usuário na regeneração. Não executar limpeza de diretórios do Vault.
- Gerenciar apenas o bloco bíblico delimitado e o bloco do relatório de progresso. Arquivos auxiliares existentes são preservados integralmente.
- Interromper diante de marcadores ausentes/duplicados ou alterações manuais no bloco bíblico. Não usar opções de força para contornar a proteção.
- Preservar literalmente textos e numeração do JSON. Não corrigir OCR, modernizar português nem renumerar Salmos silenciosamente.
- Nunca usar texto bíblico do repositório NTLH de referência.
- Uma fonte nova exige auditoria de cânon, capítulos, versículos, licença, proveniência e diferença textual antes de alterar o commit fixado, manifesto e contagens esperadas.
- Não atribuir aprovação eclesiástica à revisão digital. Distinguir integridade contra JSON de fidelidade histórica a uma edição impressa.
- Não inventar citações, referências patrísticas, exegese ou parágrafos do Catecismo.
- Usar recursos nativos do Obsidian; evitar dependências Python e plugins desnecessários.
- Antes de concluir mudanças: executar `python3 -m unittest discover -s tests -v` e `python3 scripts/bible.py validate`.
- Testar regeneração com conteúdo pessoal e progresso alterados em cópia temporária; nunca editar notas reais para testes.
- Não restaurar a fonte com `git reset`, nem substituir divergências locais automaticamente. Fazer backup externo antes de atualizações reais.

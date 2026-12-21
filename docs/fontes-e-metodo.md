# Fontes e método

## Fontes-alvo (bases abertas federais)

A ferramenta audita arquivos locais (CSV/JSON) — a coleta é etapa
separada, datada e declarada no config (`fonte`, `coletado_em`). Bases
para as quais o desenho foi feito, todas acessíveis a qualquer cidadão:

- **PNCP / Compras.gov.br Dados Abertos** — contratações, atas,
  contratos e itens (Lei nº 14.133/2021); API pública sem chave.
- **Portal da Transparência (CGU)** — despesas, contratos, sanções
  (CEIS, CNEP, CEPIM); downloads em massa sem chave. Contém dados
  pessoais em vários conjuntos: auditar só recortes de pessoa jurídica
  e agregados, sem republicar pessoa física.
- **TransfereGov Dados Abertos** — convênios, contratos de repasse e
  transferências especiais; APIs públicas e CSV.
- **ObrasGov.br Dados Abertos** — obras federais; API pública.
- **Receita Federal, dados abertos do CNPJ** — cadastro de empresas;
  downloads mensais (sem sócios pessoa física no uso aqui).
- **dados.gov.br** — catálogo nacional e metadados dos conjuntos
  (periodicidade declarada alimenta o check de atualidade).

Base legal: Lei de Acesso à Informação (Lei nº 12.527/2011) e Política
de Dados Abertos (Decreto nº 8.777/2016). O que o GovHub integra por
dentro dos órgãos (Siafi, Siape, SIOP em ambiente institucional) está
fora do escopo: aqui só entra o que qualquer cidadão baixa.

## Método

1. **Snapshot datado (bronze)** — baixar a base como publicada, sem
   corrigir nada, registrando fonte e data no config. Auditar o
   snapshot torna cada achado reproduzível por terceiros.
2. **Declaração (catálogo)** — o config declara chave, obrigatórios,
   formatos, referências e prazo de atualização: é o contrato de
   qualidade esperado, versionado e discutível em público.
3. **Checks versionados (prata → ouro)** — 7 checks em `checks.json`
   (id, dimensão, descrição, caminho de correção) rodam sobre as
   tabelas; chaves são conformadas antes de cruzar (CNPJ sem máscara).
4. **Relatório datado** — score por dimensão, contagens e exemplos
   limitados (5 por check) com linha e chave do registro. Rodar a cada
   coleta e guardar o histórico: a série no tempo vale mais que um
   score isolado.

## Score

`score da dimensão = 100 × (1 − problemas / verificações)`, onde
verificações é o total de oportunidades daquela dimensão (ex.:
completude = registros × campos obrigatórios). Score geral = média
simples das dimensões verificadas. Dimensão sem verificação aplicável
é reportada como "não verificado" e excluída da média. Pesos iguais
entre dimensões são uma escolha declarada e simples; ponderar por
criticidade é evolução possível, com justificativa pública.

## Falso positivo

Esperado e declarado: campo "obrigatório" que a base trata como
opcional, defasagem legítima entre tabelas publicadas em datas
diferentes (órfã temporária), data futura de vigência contratual.
Mitigação: config versionado e revisável, exemplos clicáveis no
registro, linguagem de qualidade de registro e caminho de correção —
nunca acusação ao órgão. Ainda não há medição de falso alerta em base
real conferida manualmente; é a próxima etapa declarada.

## O que não entra

Dados pessoais (CPF, servidor, beneficiário, sócio), bases
institucionais ou acesso de cargo, requisições de rede nesta versão
(inclusive checagem de link vivo), juízo sobre mérito de órgão ou
política pública. Só qualidade do registro publicado.

# dados-publicos-qualidade

Observatório de qualidade dos dados abertos federais: auditoria
reproduzível de conjuntos públicos (CSV/JSON) — completude,
duplicidades, validade de tipos e formatos, consistência entre
campos, chaves órfãs entre tabelas e atualidade — com **score por
dimensão, exemplos dos problemas e caminho de correção**. O relatório
descreve o dado como publicado; **não emite juízo sobre o órgão
publicador**.

> **English summary:** Data-quality auditor for Brazilian federal open
> data (CSV/JSON), standard library only. Declarative config per
> dataset (required fields, primary key, field formats, cross-table
> references, freshness deadline); versioned checks across six
> dimensions — completeness, uniqueness, validity (CNPJ check digits,
> dates, monetary values, state codes, URLs), consistency, referential
> integrity (orphan keys, mask-insensitive) and freshness — producing a
> dated report with a 0–100 score per dimension and reproducible
> examples. Record quality only, no verdicts about publishers. MIT.

## O contexto: dado público só serve se der para confiar nele

O Brasil publica muito dado aberto — PNCP e Compras.gov.br
(contratações), Portal da Transparência (despesas, sanções),
TransfereGov (transferências), ObrasGov (obras), cadastro de CNPJ da
Receita, catálogo nacional no dados.gov.br — amparado pela Lei de
Acesso à Informação (Lei nº 12.527/2011) e pela Política de Dados
Abertos (Decreto nº 8.777/2016). Mas publicar não é o mesmo que
publicar bem: campo-chave vazio, CNPJ com dígito verificador errado,
contrato apontando para fornecedor que não existe na tabela de
fornecedores, base que parou de atualizar há meses. Quem cruza essas
bases — jornalista, auditor, gestor, cidadão — descobre o problema no
meio da análise, sem saber se é erro do dado ou da própria leitura.

É o problema que o **GovHub** (Ipea + UnB) ataca dentro do governo:
integrar e qualificar dados dos sistemas estruturantes, com chaves
conformadas e catálogo de cruzamento declarado. Este repositório faz a
parte de fora, em miniatura: checks versionados e declarativos sobre
snapshots datados das bases públicas, relatório com evidência
reproduzível e histórico comparável entre coletas. É a plataforma que
fiscaliza a matéria-prima de todas as outras análises de dados
públicos — inclusive as dos projetos irmãos deste portfólio.

## O que a ferramenta faz

Você descreve o conjunto num arquivo de configuração JSON — tabelas,
chave primária, campos obrigatórios, formato esperado de cada campo,
referências entre tabelas e prazo de atualização — e a auditoria roda
7 checks versionados (`checks.json`) em 6 dimensões:

| Dimensão | O que verifica |
|---|---|
| completude | campos obrigatórios vazios ou ausentes |
| unicidade | chave primária duplicada; linhas inteiramente idênticas |
| validade | CNPJ com dígito verificador, datas reais (ISO ou dd/mm/aaaa, sem futuro absurdo), valores monetários (formato brasileiro ou internacional, negativos/zero conforme declarado), inteiros, UF oficial, URL bem-formada |
| consistência | coerência entre campos (ex.: data de fim anterior à de início) |
| integridade | chave estrangeira sem correspondente na tabela de destino (órfã), comparando chaves conformadas — CNPJ com ou sem máscara é a mesma chave |
| atualidade | registro mais recente além do prazo esperado de atualização da base |

Cada dimensão recebe score de 0 a 100 —
`100 × (1 − problemas/verificações)` — e o score geral é a média das
dimensões verificadas. Dimensão sem verificação aplicável aparece como
"não verificado" e fica fora da média: o relatório declara o que não
foi olhado, em vez de fingir nota cheia. Cada achado traz contagem,
exemplos (linha e chave do registro) e o caminho de correção.

## Glossário curto

- **Completude** — quanto do que devia estar preenchido está.
- **Chave conformada** — a mesma chave em formato único para cruzar
  sistemas (CNPJ só com dígitos, código de órgão padronizado); conceito
  central do método GovHub.
- **Chave órfã** — referência a um registro que não existe na tabela
  de destino (contrato de fornecedor ausente do cadastro publicado).
- **Dígito verificador** — os dois últimos dígitos do CNPJ, calculados
  dos 12 primeiros; conferem erro de digitação, não existência da
  empresa.
- **Snapshot** — cópia datada da base como coletada; auditar snapshot,
  e não a base viva, torna o relatório reproduzível.
- **Score por dimensão** — nota separada por tipo de problema, porque
  "a base está ruim" não diz onde corrigir.

## Exemplo (sintético)

Dados fictícios versionados em `examples/` — duas tabelas
(fornecedores e contratos) com um problema plantado de cada tipo:

```
PYTHONPATH=src python -m dados_publicos_qualidade auditar \
  examples/config-exemplo.json --data-referencia 2026-12-21
```

Resultado: **score geral 70,4/100** — completude 94,7, unicidade 86,4,
validade 86,1, integridade 80,0, consistência 75,0 e atualidade 0,0
(registro mais recente 189 dias antes da auditoria, prazo de 90).
Relatório completo em
[`examples/relatorio-exemplo.md`](examples/relatorio-exemplo.md).
Nenhum dado real nos exemplos: empresas e contratos são inventados,
com CNPJs sintéticos de dígito verificador válido.

## Como rodar

Requer Python 3.10+, sem dependências (só biblioteca padrão).

```
PYTHONPATH=src python -m dados_publicos_qualidade auditar config.json
PYTHONPATH=src python -m dados_publicos_qualidade auditar config.json --formato json
PYTHONPATH=src python -m dados_publicos_qualidade auditar config.json --saida relatorio.md
```

O formato do config está exemplificado e comentado pelo uso em
`examples/config-exemplo.json`; método, fontes-alvo e desenho dos
checks em [`docs/fontes-e-metodo.md`](docs/fontes-e-metodo.md). CSV com
delimitador `;`, `,` ou tab e codificação UTF-8 ou latin-1; JSON como
lista de objetos ou objeto com chave-lista (`registros`, `dados`...).

## Testes

```
python -m unittest discover -s tests -v
```

12 testes sem rede: validadores (CNPJ, datas, valores, UF, URL),
leitores CSV/JSON, conjunto limpo com score 100, os 7 problemas
plantados do exemplo sintético, órfã com máscara divergente e o
relatório datado.

## Limites declarados

- **Qualidade de registro, não juízo.** Erro de dado tem causas
  banais — defasagem entre bases, migração de sistema, campo opcional
  mal documentado. O relatório mostra evidência e correção; quem
  conclui sobre o órgão é o leitor, com a resposta do órgão.
- **Formato não é verdade.** CNPJ com dígito verificador válido pode
  não existir ou estar baixado; valor bem-formado pode estar errado.
  A ferramenta não consulta a Receita nem nenhuma base externa.
- **URL só no formato.** Link morto de verdade só se confirma
  acessando; esta versão não faz requisições de rede (coleta educada
  e reprodutibilidade primeiro). Checagem de links vivos é passo
  futuro declarado, não promessa silenciosa.
- **O config é uma declaração.** Obrigatório, chave e prazo são o que
  o auditor declara esperar da base; declaração errada gera achado
  falso. Por isso o config é versionado junto do relatório.
- **Score é triagem, não ranking.** Comparar scores entre bases
  diferentes (ou virar "ranking de órgãos") ignora tamanho, idade e
  natureza de cada conjunto. O uso honesto é acompanhar a mesma base
  entre coletas.
- Só pessoas jurídicas, órgãos e agregados nos exemplos e no desenho;
  nenhum dado pessoal é necessário para auditar qualidade.

## Licença

MIT. Bases auditadas são dados abertos federais (LAI e Política de
Dados Abertos), com crédito às fontes em cada configuração/relatório.

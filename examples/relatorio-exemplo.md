# Qualidade de dados — Exemplo sintético — contratos e fornecedores (dados fictícios)

Auditoria em **2026-12-21** · checks v0.1.0 · fonte: arquivos sintéticos versionados em examples/ (nenhum dado real) · coleta: 2026-12-21

**Score geral: 70.4/100** (média das dimensões verificadas; dimensão sem verificação aplicável fica fora da média e aparece como 'não verificado').

## Tabelas auditadas

| Tabela | Arquivo | Registros | Campos |
|---|---|---|---|
| fornecedores | `fornecedores-sinteticos.csv` | 6 | cnpj, razao_social, uf, situacao |
| contratos | `contratos-sinteticos.csv` | 5 | id_contrato, cnpj_fornecedor, valor, data_inicio, data_fim, link_edital, atualizado_em |

## Score por dimensão

| Dimensão | Score | Problemas | Verificações |
|---|---|---|---|
| atualidade — Registro mais recente dentro do prazo esperado da base | 0.0/100 | 1 | 1 |
| completude — Campos obrigatórios preenchidos | 94.7/100 | 2 | 38 |
| consistencia — Coerência entre campos do mesmo registro | 75.0/100 | 1 | 4 |
| integridade — Chaves de referência existem na tabela de destino (sem órfãs) | 80.0/100 | 1 | 5 |
| unicidade — Sem duplicidades de chave nem linhas idênticas | 86.4/100 | 3 | 22 |
| validade — Tipos e formatos conformes (CNPJ, datas, valores, UF, URL) | 86.1/100 | 5 | 36 |

## Achados e exemplos

### `base-desatualizada` (atualidade) — 1 ocorrência(s)

O registro mais recente é mais antigo que o prazo esperado de atualização.

**Caminho de correção:** Retomar a publicação periódica ou declarar a periodicidade real nos metadados.

Exemplos:
- contratos: registro mais recente em 2026-06-15 (189 dias antes da auditoria; prazo esperado: 90)

### `campo-obrigatorio-vazio` (completude) — 2 ocorrência(s)

Campo declarado obrigatório está vazio ou ausente.

**Caminho de correção:** Preencher na origem ou declarar o campo opcional no dicionário de dados.

Exemplos:
- fornecedores.linha 4 (cnpj=10.111.213/0001-44): campo 'razao_social' vazio
- contratos.linha 2 (id_contrato=CT-002): campo 'valor' vazio

### `datas-invertidas` (consistencia) — 1 ocorrência(s)

Data de fim anterior à data de início no mesmo registro.

**Caminho de correção:** Conferir qual das duas datas está errada e corrigir na origem.

Exemplos:
- contratos.linha 4 (id_contrato=CT-004): data_fim (2026-04-10) anterior a data_inicio (2026-05-10)

### `chave-orfa` (integridade) — 1 ocorrência(s)

Valor de chave estrangeira não existe na tabela de destino.

**Caminho de correção:** Publicar o registro de destino ou corrigir a referência; declarar defasagem entre bases se for o caso.

Exemplos:
- contratos.linha 4: cnpj_fornecedor = '20212223000120' não existe em fornecedores.cnpj

### `chave-duplicada` (unicidade) — 2 ocorrência(s)

A chave primária declarada se repete em mais de um registro.

**Caminho de correção:** Deduplicar na origem ou declarar a chave composta correta.

Exemplos:
- fornecedores: chave 11.222.333/0001-81 aparece 2 vezes
- contratos: chave CT-004 aparece 2 vezes

### `linha-identica-duplicada` (unicidade) — 1 ocorrência(s)

Linha inteiramente idêntica a outra, campo a campo.

**Caminho de correção:** Remover a cópia na publicação ou explicar a repetição legítima.

Exemplos:
- fornecedores: linha idêntica repetida 2 vezes

### `formato-invalido` (validade) — 5 ocorrência(s)

Valor fora do formato declarado (CNPJ com dígito verificador, data, valor, inteiro, UF ou URL).

**Caminho de correção:** Corrigir o valor na origem; para CNPJ, conferir se é erro de digitação ou de máscara.

Exemplos:
- fornecedores.linha 6 (cnpj=11.222.333/0001-82): 'cnpj' = '11.222.333/0001-82' (dígito verificador do CNPJ não confere)
- fornecedores.linha 3 (cnpj=77.888.999/0001-81): 'uf' = 'XX' (UF fora da lista oficial ('XX'))
- contratos.linha 5 (id_contrato=CT-004): 'data_inicio' = '32/13/2026' (data fora dos formatos ISO ou dd/mm/aaaa, ou inexistente)
- contratos.linha 3 (id_contrato=CT-003): 'link_edital' = 'edital-sem-url' (URL malformada ou sem esquema http(s))
- contratos.linha 3 (id_contrato=CT-003): 'valor' = '-5000,00' (valor negativo (-5000.0))

---

Relatório de qualidade de registro: descreve o dado como publicado na data da coleta, com exemplos reproduzíveis a partir dos arquivos auditados. Erro de dado não é juízo sobre o órgão publicador — bases grandes têm defasagens e correções em curso; o caminho é reportar com evidência e acompanhar a próxima coleta.


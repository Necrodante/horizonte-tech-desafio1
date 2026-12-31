# Evidências

## Parte 0: setup

Comecei preparando o ambiente com um bucket com as três zonas, o papel da Lambda e uma política só com o necessário.

- Bucket: horizonte-tech-fellow-franklin
- Prefixos: raw/, trusted/, refined/
- Papel: horizonte-tech-lambda-role
- Política: horizonte-tech-lambda-ingestao
- Função: horizonte-tech-ingestao-franklin

### Política IAM

Esta é a política que eu criei para a função de ingestão. (ocultei o ID da minha conta por segurança)

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "LerArquivosDaZonaRaw",
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::horizonte-tech-fellow-franklin/raw/*"
    },
    {
      "Sid": "GravarControleDeIngestao",
      "Effect": "Allow",
      "Action": "s3:PutObject",
      "Resource": "arn:aws:s3:::horizonte-tech-fellow-franklin/refined/controle_ingestao/*"
    },
    {
      "Sid": "EscreverLogsDestaFuncao",
      "Effect": "Allow",
      "Action": ["logs:CreateLogStream", "logs:PutLogEvents"],
      "Resource": "arn:aws:logs:us-east-1:ID_DA_CONTA:log-group:/aws/lambda/horizonte-tech-ingestao-franklin:*"
    }
  ]
}
```

### Justificativa de cada permissão

Para cada permissão, anotei o motivo dela existir.
- s3:GetObject em raw/*: é pra ler o arquivo que chegou e seus metadados.
- s3:PutObject em refined/controle_ingestao/*: vai gravar um registro de controle por arquivo.
- logs:CreateLogStream: cria o fluxo de log dentro do grupo da função.
- logs:PutLogEvents: vai escrever as mensagens nesse fluxo.

O grupo de logs foi criado manualmente, por isso a função não recebe logs:CreateLogGroup.

### Teste de acesso negado

Para conferir se a restrição funcionava, tentei apagar um arquivo usando o papel da função. A AWS recusou, que era o que eu estava esperando.

Ação tentada: s3:DeleteObject, fora da política, com o mesmo papel da função.

```text
Status da execução: Succeeded (o código captura o erro e o devolve como texto)
An error occurred (AccessDenied) when calling the DeleteObject operation: User: arn:aws:sts::<ID_DA_CONTA>:assumed-role/horizonte-tech-lambda-role/horizonte-tech-ingestao-franklin is not authorized to perform: s3:DeleteObject on resource: "arn:aws:s3:::horizonte-tech-fellow-franklin/raw/nao_existe.txt" because no identity-based policy allows the s3:DeleteObject action
```

## Parte 1: ingestão por evento

Nessa etapa, a carga passou a ser registrada automaticamente sempre que um arquivo chega em raw/.

### Configuração do evento S3

Configurei o gatilho com o prefixo raw/, para que a função não dispare com os arquivos que ela mesma grava.

```text
Função: horizonte-tech-ingestao-franklin
ARN do bucket: arn:aws:s3:::horizonte-tech-fellow-franklin
Conta de origem: <ID_DA_CONTA>
Entidade principal do serviço: s3.amazonaws.com
ID da declaração: lambda-7695381e-1b7c-4182-976c-5300b1f59f08
Nome da notificação: cf29567b-9ae9-4d52-a848-79b4be49720b
Prefixo: raw/
Tipos de evento: s3:ObjectCreated:*
```

### Log da execução no CloudWatch (primeiro envio)

Enviei o metadados.csv e os 12 documentos e conferi no log que cada um foi registrado.

- Grupo: /aws/lambda/horizonte-tech-ingestao-franklin
- Arquivos enviados: 13. Linhas de registro: 13.
- Registros em refined/controle_ingestao/: 13 (conferidos no console do S3).

```text
{"arquivo": "raw/corpus/FAQ-001_perguntas_frequentes.md", "tamanho_bytes": 893, "data_hora_utc": "2026-12-29T19:23:24+00:00", "etag": "45a557936bf519406207b946cc5de729"}
{"arquivo": "raw/corpus/POL-001_onboarding.md", "tamanho_bytes": 986, "data_hora_utc": "2026-12-29T19:23:24+00:00", "etag": "81d12cf8e5d5bcf69108e7c6d8ee4262"}
{"arquivo": "raw/corpus/POL-002_ferias.md", "tamanho_bytes": 806, "data_hora_utc": "2026-12-29T19:23:25+00:00", "etag": "935e494ab8a0e0d9dd754a420f549b01"}
{"arquivo": "raw/corpus/POL-003_beneficios.md", "tamanho_bytes": 809, "data_hora_utc": "2026-12-29T19:23:25+00:00", "etag": "408d27c47ead02650082a089ade3f847"}
{"arquivo": "raw/corpus/POL-004_home_office_v1_REVOGADA.md", "tamanho_bytes": 607, "data_hora_utc": "2026-12-29T19:23:26+00:00", "etag": "35ecbb0b2206e8cdf921760f944daa20"}
{"arquivo": "raw/corpus/POL-005_trabalho_hibrido_v2.md", "tamanho_bytes": 742, "data_hora_utc": "2026-12-29T19:23:26+00:00", "etag": "f547bd5eecc00772f471d58244009f0c"}
{"arquivo": "raw/corpus/POL-006_reembolso.md", "tamanho_bytes": 763, "data_hora_utc": "2026-12-29T19:23:26+00:00", "etag": "c311b8bd53f124a4b1eeae9a0f1da0ff"}
{"arquivo": "raw/corpus/POL-007_avaliacao_desempenho.md", "tamanho_bytes": 727, "data_hora_utc": "2026-12-29T19:23:27+00:00", "etag": "d85eec9c4b3952cbc3c73af35c7c1b59"}
{"arquivo": "raw/corpus/POL-008_desligamento.md", "tamanho_bytes": 726, "data_hora_utc": "2026-12-29T19:23:27+00:00", "etag": "525ad874cdf77381ac2e657c2c201568"}
{"arquivo": "raw/corpus/POL-009_seguranca_informacao.md", "tamanho_bytes": 969, "data_hora_utc": "2026-12-29T19:23:28+00:00", "etag": "a458e6d9dddfc5057777a8c52c4f3fcc"}
{"arquivo": "raw/corpus/POL-010_treinamento.md", "tamanho_bytes": 617, "data_hora_utc": "2026-12-29T19:23:28+00:00", "etag": "45831ef1a1c300a4aba734faa5f13abc"}
{"arquivo": "raw/corpus/POL-011_codigo_conduta.md", "tamanho_bytes": 714, "data_hora_utc": "2026-12-29T19:23:28+00:00", "etag": "e563626cd6332b8133e079c3fe9f5b27"}
{"arquivo": "raw/metadados.csv", "tamanho_bytes": 1402, "data_hora_utc": "2026-12-29T19:23:29+00:00", "etag": "781eb59c9ab2d8d974ed6f71365f1b84"}
```

### Reprocessamento (idempotência)

Reenviei um dos arquivos sem alterar nada, pra conferir se o resultado duplicava.

O arquivo raw/corpus/POL-002_ferias.md foi enviado uma segunda vez, sem alteração.

```text
{"arquivo": "raw/corpus/POL-002_ferias.md", "tamanho_bytes": 806, "data_hora_utc": "2026-12-29T19:23:25+00:00", "etag": "935e494ab8a0e0d9dd754a420f549b01"}
{"arquivo": "raw/corpus/POL-002_ferias.md", "tamanho_bytes": 806, "data_hora_utc": "2026-12-29T19:31:10+00:00", "etag": "935e494ab8a0e0d9dd754a420f549b01"}
```

O resultado foi que o log mostra 2 execuções para o arquivo. Mas o refined/controle_ingestao/corpus/ continuou com 12 registros (13 no total com metadados.csv), conferido no console do S3. A chave do registro é derivada do nome do arquivo, então o reenvio sobrescreve o registro.

## Parte 2: catálogo e consultas

Com os arquivos em raw/, criei uma segunda função para gerar as tabelas em Parquet e usei o crawler para registrar no Glue.

- Transformação: função horizonte-tech-transformacao-franklin (acionada manualmente).
- Banco no Glue: horizonte_tech_franklin. Crawler: horizonte-tech-crawler-franklin (Succeeded).

```text
Retorno da transformação: 12 documentos, 46 chunks (43 vigente, 3 revogada)

Tabela documentos: doc_id string, titulo string, area_responsavel string,
vigencia_inicio date, versao string, status string, arquivo string

Tabela chunks: doc_id string, secao string, texto string,
status string (partição)
```

### Consulta 1

Primeiro quis ver quantas seções cada documento tem, juntando as duas tabelas.

```sql
-- Consulta 1: quantidade de seções por documento (junção)
SELECT d.doc_id, d.titulo, d.status, COUNT(c.secao) AS total_secoes
FROM documentos d
JOIN chunks c ON c.doc_id = d.doc_id
GROUP BY d.doc_id, d.titulo, d.status
ORDER BY d.doc_id;
```

Resultado:

```text
"doc_id","titulo","status","total_secoes"
"FAQ-001","Perguntas Frequentes de Novos Colaboradores","vigente","6"
"POL-001","Política de Onboarding","vigente","3"
"POL-002","Política de Férias","vigente","4"
"POL-003","Política de Benefícios","vigente","4"
"POL-004","Política de Home Office (versão 1)","revogada","3"
"POL-005","Política de Trabalho Híbrido (versão 2)","vigente","3"
"POL-006","Política de Reembolso de Despesas","vigente","4"
"POL-007","Política de Avaliação de Desempenho","vigente","4"
"POL-008","Política de Desligamento","vigente","4"
"POL-009","Política de Segurança da Informação","vigente","4"
"POL-010","Política de Treinamento e Desenvolvimento","vigente","3"
"POL-011","Código de Conduta e Canal de Denúncias","vigente","4"
```

Dados verificados: 1.87 KB

### Consulta 2

Então, vi como os documentos se distribuem por área e status.

```sql
-- Consulta 2: documentos por área responsável e status
SELECT area_responsavel, status, COUNT(*) AS total_documentos
FROM documentos
GROUP BY area_responsavel, status
ORDER BY area_responsavel, status;
```

Resultado:

```text
"area_responsavel","status","total_documentos"
"Compliance","vigente","1"
"Financeiro","vigente","1"
"Pessoas e Cultura","revogada","1"
"Pessoas e Cultura","vigente","8"
"Segurança da Informação","vigente","1"
```

Dados verificados: 0.26 KB

### Consulta 3

Por fim, comparei a regra de trabalho remoto revogada com a vigente.

```sql
-- Consulta 3: regra de trabalho remoto, versão revogada e vigente (junção)
SELECT d.doc_id, d.versao, c.status, c.texto
FROM chunks c
JOIN documentos d ON d.doc_id = c.doc_id
WHERE c.secao = 'Regra de trabalho remoto'
ORDER BY d.doc_id;
```

Resultado:

```text
"doc_id","versao","status","texto"
"POL-004","1.0","revogada","O colaborador pode trabalhar de forma remota em até 2 dias por semana. Os dias remotos são combinados com o gestor direto."
"POL-005","2.0","vigente","O colaborador pode trabalhar de forma remota em até 3 dias por semana. Os dias presenciais obrigatórios são terça-feira e quinta-feira."
```

Dados verificados: 6.85 KB

### Comparação com e sem filtro de partição

Rodei a mesma consulta com e sem o filtro de status para medir a diferença nos dados verificados.

```sql
SELECT doc_id, secao, texto FROM chunks;
SELECT doc_id, secao, texto FROM chunks WHERE status = 'vigente';
```

```text
Sem filtro: 46 linhas, 5.72 KB verificados
Com filtro: 43 linhas, 4.92 KB verificados
Diferença: 0.80 KB (cerca de 14% a menos)
```

A justificativa da partição por status é que o assistente responde apenas com documentos vigentes, então o filtro por status faz parte do padrão de consulta. O ganho é pequeno porque o corpus é pequeno e a partição revogada tem só 3 seções.

## Parte 3: qualidade e reconciliação

Antes de usar os dados, conferi se a zona trusted era confiável.

### Verificação 1: contagem de registros

Comecei pela quantidade de registros em cada tabela.

```sql
SELECT 'documentos' AS tabela, COUNT(*) AS total_registros,
       COUNT(DISTINCT doc_id) AS documentos_distintos
FROM documentos
UNION ALL
SELECT 'chunks', COUNT(*), COUNT(DISTINCT doc_id)
FROM chunks;
```

```text
"tabela","total_registros","documentos_distintos"
"chunks","46","12"
"documentos","12","12"
```

### Verificação 2: valores nulos ou vazios

Depois procurei campos nulos ou em branco.

```sql
SELECT 'documentos' AS tabela,
       COUNT_IF(
         COALESCE(TRIM(doc_id), '') = '' OR
         COALESCE(TRIM(titulo), '') = '' OR
         COALESCE(TRIM(area_responsavel), '') = '' OR
         vigencia_inicio IS NULL OR
         COALESCE(TRIM(versao), '') = '' OR
         COALESCE(TRIM(status), '') = '' OR
         COALESCE(TRIM(arquivo), '') = ''
       ) AS linhas_com_nulo
FROM documentos
UNION ALL
SELECT 'chunks',
       COUNT_IF(
         COALESCE(TRIM(doc_id), '') = '' OR
         COALESCE(TRIM(secao), '') = '' OR
         COALESCE(TRIM(texto), '') = '' OR
         COALESCE(TRIM(status), '') = ''
       )
FROM chunks;
```

```text
"tabela","linhas_com_nulo"
"documentos","0"
"chunks","0"
```

### Verificação 3: duplicidade

Também verifiquei se tinham chaves repetidas.

```sql
SELECT 'documentos' AS tabela, COUNT(*) AS chaves_duplicadas
FROM (SELECT doc_id FROM documentos GROUP BY doc_id HAVING COUNT(*) > 1) x
UNION ALL
SELECT 'chunks', COUNT(*)
FROM (SELECT doc_id, secao FROM chunks GROUP BY doc_id, secao HAVING COUNT(*) > 1) y;
```

```text
"tabela","chaves_duplicadas"
"documentos","0"
"chunks","0"
```

### Verificação 4: schema (colunas e tipos)

A última verificação foi se as colunas e os tipos estavam como o esperado.

```sql
SELECT table_name, ordinal_position, column_name, data_type
FROM information_schema.columns
WHERE table_schema = 'horizonte_tech_franklin'
  AND table_name IN ('documentos', 'chunks')
ORDER BY table_name, ordinal_position;
```

```text
"table_name","ordinal_position","column_name","data_type"
"chunks","1","doc_id","varchar"
"chunks","2","secao","varchar"
"chunks","3","texto","varchar"
"chunks","4","status","varchar"
"documentos","1","doc_id","varchar"
"documentos","2","titulo","varchar"
"documentos","3","area_responsavel","varchar"
"documentos","4","vigencia_inicio","date"
"documentos","5","versao","varchar"
"documentos","6","status","varchar"
"documentos","7","arquivo","varchar"
```

### Reconciliação raw x trusted

Para comparar origem e destino, contei as seções direto dos arquivos de raw/, sem usar o código da transformação.

A origem foi contada no CloudShell, direto de uma cópia de raw/, sem usar o código da transformação. E o destino foi a Consulta 1 no Athena.

```text
doc_id | seções em raw | seções em trusted | diferença
FAQ-001 | 6 | 6 | 0
POL-001 | 3 | 3 | 0
POL-002 | 4 | 4 | 0
POL-003 | 4 | 4 | 0
POL-004 | 3 | 3 | 0
POL-005 | 3 | 3 | 0
POL-006 | 4 | 4 | 0
POL-007 | 4 | 4 | 0
POL-008 | 4 | 4 | 0
POL-009 | 4 | 4 | 0
POL-010 | 3 | 3 | 0
POL-011 | 4 | 4 | 0
Total de seções | 46 | 46 | 0
Total de documentos | 12 | 12 | 0
Linhas do metadados.csv x tabela documentos | 12 | 12 | 0
```

Diferenças de formato, sem perda de registros:
- raw/ tem 13 arquivos: 12 documentos e o metadados.csv. O CSV vira a tabela documentos e não gera seções.
- Título (#) e linha de cabeçalho (Empresa:) de cada documento não viram chunk.
- As 46 seções ficam em duas partições: 43 vigentes e 3 revogadas (POL-004).

### Falha de qualidade: detecção e tratamento (teste simulado)

Como os dados reais passaram em tudo, simulei um erro para testar se a função ia barrar ele.

A função de transformação valida campos vazios, duplicidade e documentos sem seção antes de gravar. Se houver problema, não vai grava em trusted/. Nos dados reais nenhuma verificação falhou. Para o teste, o evento {"simular_falha": true} duplica uma linha do metadados somente em memória, sem alterar raw/.

```json
{"status": "bloqueado",
 "problemas": ["documentos: 1 doc_id duplicado(s)",
               "chunks: 3 par(es) doc_id e secao duplicado(s)"]}
```

Execução ficou normal após a mudança, com 12 documentos, 46 chunks (43 vigente, 3 revogada).

## Parte 4: assistente no Bedrock

Aqui adaptei o assistente do Bootcamp para ler do bucket e gerar as respostas com o Nova Micro. Abaixo estão as duas versões.

- Execução no AWS CloudShell, região us-east-1, corpus e metadados lidos do bucket.
- Modelo: amazon.nova-micro-v1:0.

```text
VERSÃO EXTRATIVA

P01
PERGUNTA: Com quantos dias de antecedência devo solicitar minhas férias?
RESPOSTA: A solicitação é feita no portal de Pessoas e Cultura com antecedência mínima de 30 dias em relação ao início das férias. O gestor direto aprova ou recusa em até 5 dias úteis.
FONTE: POL-002 | Política de Férias | Seção: Como solicitar
SCORE: 0.41
STATUS: encontrado

P02
PERGUNTA: Quantos dias por semana posso trabalhar de forma remota?
RESPOSTA: O colaborador pode trabalhar de forma remota em até 3 dias por semana. Os dias presenciais obrigatórios são terça-feira e quinta-feira.
FONTE: POL-005 | Política de Trabalho Híbrido (versão 2) | Seção: Regra de trabalho remoto
SCORE: 0.53
STATUS: encontrado

P03
PERGUNTA: Qual é o valor do vale-refeição por dia?
RESPOSTA: O valor do vale-refeição é de 40 reais por dia útil trabalhado. O crédito é feito no primeiro dia útil de cada mês.
FONTE: POL-003 | Política de Benefícios | Seção: Vale-refeição
SCORE: 0.56
STATUS: encontrado

P04
PERGUNTA: Qual é o prazo para enviar uma nota fiscal de reembolso?
RESPOSTA: A nota fiscal deve ser enviada no portal Financeiro em até 15 dias corridos após a data da despesa. Notas enviadas fora do prazo não são reembolsadas.
FONTE: POL-006 | Política de Reembolso de Despesas | Seção: Prazo para envio
SCORE: 0.31
STATUS: encontrado

P05
PERGUNTA: Qual é o tamanho mínimo da senha corporativa?
RESPOSTA: As senhas devem ter no mínimo 12 caracteres, com letras, números e símbolos. A troca de senha é obrigatória a cada 180 dias.
FONTE: POL-009 | Política de Segurança da Informação | Seção: Senhas
SCORE: 0.33
STATUS: encontrado

P06
PERGUNTA: Em quais meses acontece a avaliação de desempenho?
RESPOSTA: A avaliação de desempenho ocorre duas vezes por ano, nos meses de junho e dezembro.
FONTE: POL-007 | Política de Avaliação de Desempenho | Seção: Ciclo
SCORE: 0.5
STATUS: encontrado

P07
PERGUNTA: Em quantos dias devo devolver o notebook após o desligamento?
RESPOSTA: O colaborador deve devolver notebook, monitor, cadeira e crachá em até 5 dias úteis após o último dia de trabalho. A devolução é agendada com o time de TI.
FONTE: POL-008 | Política de Desligamento | Seção: Devolução de equipamentos
SCORE: 0.39
STATUS: encontrado

P08
PERGUNTA: Posso colocar dados de clientes em uma ferramenta de inteligência artificial externa?
RESPOSTA: É proibido inserir dados de clientes, dados pessoais ou código-fonte proprietário em ferramentas de inteligência artificial externas sem aprovação prévia da área de Segurança da Informação. O pedido de aprovação é feito por chamado no portal de TI.
FONTE: POL-009 | Política de Segurança da Informação | Seção: Uso de ferramentas de inteligência artificial externas
SCORE: 0.47
STATUS: encontrado

P09
PERGUNTA: Qual é o orçamento anual de treinamento por colaborador?
RESPOSTA: Cada colaborador tem um orçamento anual de 2000 reais para treinamentos. O saldo não utilizado não é transferido para o ano seguinte.
FONTE: POL-010 | Política de Treinamento e Desenvolvimento | Seção: Orçamento
SCORE: 0.32
STATUS: encontrado

P10
PERGUNTA: Qual é a política de estacionamento da empresa?
RESPOSTA: Não encontrei essa informação nas políticas vigentes. Procure a área de Pessoas e Cultura.
FONTE: nenhuma
SCORE: 0.27
STATUS: nao_encontrado
```
```text
VERSÃO GERADA (amazon.nova-micro-v1:0)

P01
PERGUNTA: Com quantos dias de antecedência devo solicitar minhas férias?
RESPOSTA: Devo solicitar minhas férias com antecedência mínima de 30 dias. O gestor direto aprova ou recusa em até 5 dias úteis.
FONTE: POL-002 | Política de Férias | Seção: Como solicitar
SCORE: 0.41
STATUS: encontrado

P02
PERGUNTA: Quantos dias por semana posso trabalhar de forma remota?
RESPOSTA: O colaborador pode trabalhar de forma remota em até 3 dias por semana. Os dias presenciais obrigatórios são terça-feira e quinta-feira.
FONTE: POL-005 | Política de Trabalho Híbrido (versão 2) | Seção: Regra de trabalho remoto
SCORE: 0.53
STATUS: encontrado

P03
PERGUNTA: Qual é o valor do vale-refeição por dia?
RESPOSTA: O vale-refeição tem um valor de 40 reais por dia útil trabalhado. O crédito é feito no primeiro dia útil de cada mês.
FONTE: POL-003 | Política de Benefícios | Seção: Vale-refeição
SCORE: 0.56
STATUS: encontrado

P04
PERGUNTA: Qual é o prazo para enviar uma nota fiscal de reembolso?
RESPOSTA: O prazo para enviar uma nota fiscal de reembolso é de até 15 dias corridos após a data da despesa.
FONTE: POL-006 | Política de Reembolso de Despesas | Seção: Prazo para envio
SCORE: 0.31
STATUS: encontrado

P05
PERGUNTA: Qual é o tamanho mínimo da senha corporativa?
RESPOSTA: As senhas devem ter no mínimo 12 caracteres.
FONTE: POL-009 | Política de Segurança da Informação | Seção: Senhas
SCORE: 0.33
STATUS: encontrado

P06
PERGUNTA: Em quais meses acontece a avaliação de desempenho?
RESPOSTA: A avaliação de desempenho ocorre nos meses de junho e dezembro.
FONTE: POL-007 | Política de Avaliação de Desempenho | Seção: Ciclo
SCORE: 0.5
STATUS: encontrado

P07
PERGUNTA: Em quantos dias devo devolver o notebook após o desligamento?
RESPOSTA: Devo devolver o notebook em até 5 dias úteis após o último dia de trabalho. A devolução é agendada com o time de TI.
FONTE: POL-008 | Política de Desligamento | Seção: Devolução de equipamentos
SCORE: 0.39
STATUS: encontrado

P08
PERGUNTA: Posso colocar dados de clientes em uma ferramenta de inteligência artificial externa?
RESPOSTA: Não é permitido inserir dados de clientes em ferramentas de inteligência artificial externas sem aprovação prévia da área de Segurança da Informação.
FONTE: POL-009 | Política de Segurança da Informação | Seção: Uso de ferramentas de inteligência artificial externas
SCORE: 0.47
STATUS: encontrado

P09
PERGUNTA: Qual é o orçamento anual de treinamento por colaborador?
RESPOSTA: Cada colaborador tem um orçamento anual de 2000 reais para treinamentos. O saldo não utilizado não é transferido para o ano seguinte.
FONTE: POL-010 | Política de Treinamento e Desenvolvimento | Seção: Orçamento
SCORE: 0.32
STATUS: encontrado

P10
PERGUNTA: Qual é a política de estacionamento da empresa?
RESPOSTA: Não encontrei essa informação nas políticas vigentes. Procure a área de Pessoas e Cultura.
FONTE: nenhuma
SCORE: 0.27
STATUS: nao_encontrado
```

### Comparação por pergunta

Comparei cada resposta com o trecho de origem e anotei também o tempo, os tokens e o custo utilizados.

```text
id | status | latência extrativa (ms) | latência gerada (ms) | tokens entrada | tokens saída | custo (US$) | fidelidade ao documento
P01 | encontrado | 6 | 373 | 114 | 33 | 0.00000861 | Fiel; não repete 'em relação ao início das férias'; fala em primeira pessoa
P02 | encontrado | 4 | 357 | 96 | 32 | 0.00000784 | Fiel; igual ao trecho
P03 | encontrado | 4 | 337 | 97 | 32 | 0.00000788 | Fiel; apenas reescrita
P04 | encontrado | 4 | 325 | 107 | 29 | 0.00000781 | Fiel; omite que nota fora do prazo não é reembolsada
P05 | encontrado | 4 | 306 | 101 | 14 | 0.00000549 | Fiel; omite composição e troca a cada 180 dias
P06 | encontrado | 4 | 302 | 81 | 13 | 0.00000466 | Fiel; resposta mais curta
P07 | encontrado | 4 | 349 | 107 | 30 | 0.00000795 | Fiel; cita só o notebook, como na pergunta; primeira pessoa
P08 | encontrado | 4 | 338 | 124 | 32 | 0.00000882 | Fiel; omite como pedir a aprovação (chamado no portal de TI)
P09 | encontrado | 4 | 326 | 96 | 32 | 0.00000784 | Fiel; igual ao trecho
P10 | nao_encontrado | 3 | 3 | 0 | 0 | 0.00000000 | Correto; modelo não foi chamado
```

- As 9 respostas geradas foram fiéis ao trecho, sem informação inventada; P10 nao_encontrado.
- Latência média (9 perguntas com resposta) foi cerca de 4 ms; gerada cerca de 335 ms (medida com o índice já carregado).
- Tokens nas 9 chamadas: 923 de entrada e 247 de saída. Custo estimado: US$ 0.0000669 (preços de US$ 0.035 e 0.14 por milhão). A versão extrativa não tem custo de modelo.
- Fidelidade avaliada por comparação manual com o trecho da fonte, com apoio de IA.

## Parte 5: custo e operação

Para fechar, estimei o custo, registrei onde ficam os logs e limpei o que não precisava continuar ativo na AWS.

### Estimativa mensal (AWS Pricing Calculator, us-east-1)

Fiz a estimativa com as premissas de uso abaixo.

```text
Serviço | premissas por mês | US$
S3 | 1 GB, 1.000 PUT, 5.000 GET | 0.03
Lambda | 1.000 execuções de 2 s, 512 MB, sem nível gratuito | 0.02
Glue crawler | 1 execução de 10 minutos | 0.07
Athena | 100 consultas de 10 MB | 0.00
Bedrock Nova Micro | 1 solicitação/min, 1 h/dia (1.800 perguntas), 100 tokens de entrada e 30 de saída | 0.01
CloudWatch Logs | 0,1 GB | 0.05
Total (soma dos valores arredondados) | | 0.18
```

### Localização dos logs

Cada componente deixa seus registros nesses lugares.

```text
Ingestão: CloudWatch, /aws/lambda/horizonte-tech-ingestao-franklin
Transformação: CloudWatch, /aws/lambda/horizonte-tech-transformacao-franklin
Crawler do Glue: CloudWatch, /aws-glue/crawlers
Consultas: Athena, Consultas recentes
Assistente: saída gerada no CloudShell (saida_parte4.txt)
```

### Recursos removidos

Depois de reunir as evidências, removi esses recursos.

```text
Gatilho S3 da função de ingestão
Funções Lambda: horizonte-tech-ingestao-franklin, horizonte-tech-transformacao-franklin
Crawler: horizonte-tech-crawler-franklin
Perfis IAM: horizonte-tech-lambda-role, horizonte-tech-transformacao-role, AWSGlueServiceRole-horizonte-tech-franklin
Políticas IAM: horizonte-tech-lambda-ingestao, horizonte-tech-lambda-transformacao, horizonte-tech-crawler
S3: refined/athena-resultados/
CloudShell: conferencia/, assistente.py, perguntas_gabarito.csv, saida_parte4.txt
```

### Recursos mantidos

Mantive estes, para que os dados e as consultas continuem disponíveis.

```text
Bucket com raw/, trusted/ e refined/controle_ingestao/
Banco horizonte_tech_franklin e tabelas documentos e chunks
Grupos de logs do CloudWatch
```

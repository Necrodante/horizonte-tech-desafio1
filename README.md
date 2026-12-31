# Desafio 1: do dado ao assistente na nuvem

Pipeline de dados sem servidor e assistente de perguntas sobre as políticas da Horizonte Tech (empresa fictícia, dados sintéticos).

## Arquitetura

```text
raw/ (S3) -> evento -> Lambda de ingestão -> CloudWatch e refined/controle_ingestao/
raw/ (S3) -> Lambda de transformação -> trusted/ (Parquet) -> crawler do Glue -> Athena
raw/ (S3) -> assistente.py (CloudShell) -> Amazon Bedrock (Nova Micro)
```

Região: us-east-1.

## Estrutura

- `saidas.md`: evidências de cada Parte
- `reflexao.md`: reflexão sobre o desafio
- `src/`: funções Lambda e assistente
- `sql/`: consultas do Athena
- `infra/`: políticas IAM

## Como executar

1. Criar o bucket, os perfis e as funções com as políticas de `infra/`, ajustando nome do bucket e ID da conta.
2. Configurar o gatilho do S3 com prefixo `raw/` na função de ingestão (`src/lambda_function.py`) e enviar os arquivos para `raw/` e `raw/corpus/`.
3. Executar a função de transformação (`src/lambda_transformacao.py`, Python 3.14, camada AWSSDKPandas, 512 MB, 1 min).
4. Executar o crawler sobre `trusted/documentos/` e `trusted/chunks/`.
5. No CloudShell, instalar `pandas` e `scikit-learn`, colocar `perguntas_gabarito.csv` na mesma pasta e rodar `python3 assistente.py`.

Os recursos de processamento foram removidos ao final (ver `saidas.md`).

## Decisões e trade-offs

| Decisão | Ganho | Perda |
|---|---|---|
| Transformação em uma segunda Lambda | Sem servidor e com permissões próprias | Mais um perfil e uma camada; disparo manual |
| Grupos de logs das Lambdas criados manualmente | As funções não precisam de `logs:CreateLogGroup` | Um passo manual a mais |
| Registro de ingestão com nome derivado do arquivo | O reenvio não vai duplicar | Guarda só o último registro de cada arquivo |
| Partição de `chunks` por `status` | Menos dados lidos (5,72 KB para 4,92 KB) | Ganho pequeno neste volume |
| Nova Micro | Menor custo | Respostas podem omitir detalhes |
| `buscar()` e threshold 0,29 mantidos | Mesmo comportamento do Bootcamp | Margem estreita entre a P10 (0,27) e a P04 (0,31) |

## Custo

Estimativa no AWS Pricing Calculator foi de **US$ 0,18 por mês** (premissas em `saidas.md`). O PDF indica limite de US$ 5 por mês, mas o limite para a conta foi de US$ 10, o que passa com folga, economizando bastante.

## Como usei IA

Ferramenta: Claude Code (Anthropic).

| Parte | O que pedi | Como validei |
|---|---|---|
| 0 | Política IAM | Conferi se a política e o perfil não violavam nenhuma regra ou quebravam algum protocolo AWS antes de implementar |
| 1 | Código de ingestão | Antes de enviar os 13 arquivos e conferir no CloudWatch e no S3, revisei e reforcei alguns pontos importantes sobre ingestão |
| 2 | Transformação e consultas | Conferi os arquivos em trusted/, os esquemas no Glue, os resultados das consultas no Athena e os dados verificados com e sem partição |
| 3 | Verificações e validação de qualidade | Executei as quatro consultas de qualidade, contei as seções direto em raw/ pelo CloudShell e testei a falha simulada |
| 4 | Adaptar o notebook para o S3 e o Bedrock | Conferi o script no CloudShell com o Bedrock real. A comparação com as fontes teve apoio da IA, mas eu reli cada resposta gerada junto ao trecho de origem |
| 5 | Premissas e passos da estimativa | Preenchi o AWS Pricing Calculator, ajustei a capacidade provisionada do Athena, que não foi usado, e conferi os grupos de logs no CloudWatch |
| Documentação | Formatação do markdown de `saidas.md` e `README.md` | Permiti alterar apenas a formatação para manter um formato legível e agradável |

**Sugestão aceita:** usar o Amazon Nova Micro, por atender a tarefa de texto com baixo custo. Escolher entre as muitas opções de modelos de IA, levando em conta preço e tempo de resposta pode ser demorado, então aceitei a sugestão em utilizar o Amazon Nova Micro, que acabou sendo a melhor opção.

**Sugestão rejeitada:** gerar as tabelas com um script rodado manualmente no CloudShell. Questionei essa decisão, já que no PDF do desafio pede um pipeline sem servidor, então troquei por uma função Lambda.

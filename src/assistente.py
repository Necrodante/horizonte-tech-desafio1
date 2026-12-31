"""Assistente Horizonte Tech: lê o corpus do S3 e gera respostas com o Amazon Bedrock.

Uso: python3 assistente.py   (perguntas_gabarito.csv na mesma pasta)
"""
import io
import time

import boto3
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

BUCKET = "horizonte-tech-fellow-franklin"
MODELO = "amazon.nova-micro-v1:0"
PRECO_ENTRADA, PRECO_SAIDA = 0.035, 0.14  # US$ por 1 milhão de tokens
THRESHOLD = 0.29

s3 = boto3.client("s3", region_name="us-east-1")
bedrock = boto3.client("bedrock-runtime", region_name="us-east-1")


def ler_s3(chave):
    corpo = s3.get_object(Bucket=BUCKET, Key=chave)["Body"].read()
    return corpo.decode("utf-8-sig").replace("\r\n", "\n")


def chunk_documento(doc_id, titulo, status, texto):
    chunks, secao, buffer = [], None, []

    def fechar():
        if secao is not None:
            chunks.append({"doc_id": doc_id, "titulo": titulo, "secao": secao,
                           "status": status, "texto": "\n".join(buffer).strip()})

    for linha in texto.split("\n"):
        if linha.startswith("## "):
            fechar()
            secao, buffer = linha.replace("## ", "").strip(), []
        elif linha.startswith("# ") or linha.startswith("Empresa:"):
            continue
        elif secao is not None:
            buffer.append(linha)
    fechar()
    return chunks


meta = pd.read_csv(io.StringIO(ler_s3("raw/metadados.csv")))
todos_chunks = []
for _, row in meta.iterrows():
    texto = ler_s3(f"raw/corpus/{row['arquivo']}")
    todos_chunks.extend(chunk_documento(row["doc_id"], row["titulo"], row["status"], texto))
df_chunks = pd.DataFrame(todos_chunks)

vetorizador = TfidfVectorizer(lowercase=True)
matriz_chunks = vetorizador.fit_transform(df_chunks["texto"])


def buscar(pergunta, k=3, apenas_vigente=True):
    vetor_pergunta = vetorizador.transform([pergunta])
    scores = cosine_similarity(vetor_pergunta, matriz_chunks)[0]
    df_temp = df_chunks.copy()
    df_temp["score"] = scores
    if apenas_vigente:
        df_temp = df_temp[df_temp["status"] == "vigente"]
    df_temp = df_temp.sort_values("score", ascending=False).head(k)
    return df_temp[["doc_id", "secao", "status", "score"]]


def responder_extrativo(pergunta, k=3):
    resultados = buscar(pergunta, k=k)
    if resultados.empty or resultados.iloc[0]["score"] < THRESHOLD:
        return {
            "PERGUNTA": pergunta,
            "RESPOSTA": "Não encontrei essa informação nas políticas vigentes. Procure a área de Pessoas e Cultura.",
            "FONTE": "nenhuma",
            "SCORE": round(float(resultados.iloc[0]["score"]) if not resultados.empty else 0.0, 2),
            "STATUS": "nao_encontrado",
        }
    melhor = resultados.iloc[0]
    chunk_texto = df_chunks[
        (df_chunks["doc_id"] == melhor["doc_id"]) & (df_chunks["secao"] == melhor["secao"])
    ]["texto"].values[0]
    titulo = meta.loc[meta["doc_id"] == melhor["doc_id"], "titulo"].values[0]
    return {
        "PERGUNTA": pergunta,
        "RESPOSTA": chunk_texto,
        "FONTE": f"{melhor['doc_id']} | {titulo} | Seção: {melhor['secao']}",
        "SCORE": round(float(melhor["score"]), 2),
        "STATUS": "encontrado",
    }


def responder(pergunta, k=3):
    """Versão gerada: só o campo RESPOSTA muda. Devolve também o uso de tokens."""
    r = responder_extrativo(pergunta, k)
    uso = {"inputTokens": 0, "outputTokens": 0}
    if r["STATUS"] == "nao_encontrado":
        return r, uso  # abaixo do threshold o modelo não é chamado
    resposta = bedrock.converse(
        modelId=MODELO,
        system=[{"text": "Responda em português, em no máximo duas frases, usando somente o trecho "
                         "fornecido. Não acrescente informações. Preserve condições e prazos. "
                         "Use texto puro, sem markdown, emojis ou símbolos."}],
        messages=[{"role": "user", "content": [
            {"text": f"Trecho:\n{r['RESPOSTA']}\n\nPergunta: {pergunta}"}]}],
        inferenceConfig={"maxTokens": 200, "temperature": 0},
    )
    r["RESPOSTA"] = " ".join(resposta["output"]["message"]["content"][0]["text"].split())
    return r, resposta["usage"]


def formatar(r):
    return "\n".join(f"{c}: {r[c]}" for c in ("PERGUNTA", "RESPOSTA", "FONTE", "SCORE", "STATUS"))


def main():
    gabarito = pd.read_csv("perguntas_gabarito.csv")
    extrativas, geradas = [], []
    tabela = ["id | status | latência extrativa (ms) | latência gerada (ms) | "
              "tokens entrada | tokens saída | custo (US$)"]
    total = 0.0
    for _, row in gabarito.iterrows():
        inicio = time.perf_counter()
        e = responder_extrativo(row["pergunta"])
        ms_e = (time.perf_counter() - inicio) * 1000
        inicio = time.perf_counter()
        g, uso = responder(row["pergunta"])
        ms_g = (time.perf_counter() - inicio) * 1000
        custo = (uso["inputTokens"] * PRECO_ENTRADA + uso["outputTokens"] * PRECO_SAIDA) / 1e6
        total += custo
        extrativas.append(f"{row['pergunta_id']}\n{formatar(e)}")
        geradas.append(f"{row['pergunta_id']}\n{formatar(g)}")
        tabela.append(f"{row['pergunta_id']} | {g['STATUS']} | {ms_e:.0f} | {ms_g:.0f} | "
                      f"{uso['inputTokens']} | {uso['outputTokens']} | {custo:.8f}")

    saida = "\n\n".join(["VERSÃO EXTRATIVA", *extrativas, "VERSÃO GERADA (" + MODELO + ")",
                         *geradas, "COMPARAÇÃO", "\n".join(tabela),
                         f"Custo total estimado: US$ {total:.8f}"])
    print(saida)
    with open("saida_parte4.txt", "w", encoding="utf-8") as f:
        f.write(saida + "\n")


if __name__ == "__main__":
    main()

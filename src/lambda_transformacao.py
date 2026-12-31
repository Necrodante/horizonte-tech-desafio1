import io

import boto3
import pandas as pd

BUCKET = "horizonte-tech-fellow-franklin"
s3 = boto3.client("s3")


def ler_texto(chave):
    corpo = s3.get_object(Bucket=BUCKET, Key=chave)["Body"].read()
    return corpo.decode("utf-8-sig")


def gravar_parquet(df, chave):
    buffer = io.BytesIO()
    df.to_parquet(buffer, index=False)
    # Chave fixa: executar de novo sobrescreve o arquivo, sem duplicar
    s3.put_object(Bucket=BUCKET, Key=chave, Body=buffer.getvalue())
    print(f"Gravado {chave}: {len(df)} linhas")


def separar_secoes(texto):
    secoes = []
    for linha in texto.splitlines():
        if linha.startswith("## "):
            secoes.append((linha[3:].strip(), []))
        elif linha.startswith("# ") or linha.startswith("Empresa:"):
            continue
        elif secoes:
            secoes[-1][1].append(linha)
    return [(nome, "\n".join(linhas).strip()) for nome, linhas in secoes]


def validar(documentos, chunks):
    problemas = []
    for nome, df in (("documentos", documentos), ("chunks", chunks)):
        vazios = (df.fillna("").astype(str).apply(lambda c: c.str.strip()) == "").any(axis=1).sum()
        if vazios:
            problemas.append(f"{nome}: {vazios} linha(s) com campo vazio")
    repetidos = documentos["doc_id"].duplicated().sum()
    if repetidos:
        problemas.append(f"documentos: {repetidos} doc_id duplicado(s)")
    repetidos = chunks.duplicated(["doc_id", "secao"]).sum()
    if repetidos:
        problemas.append(f"chunks: {repetidos} par(es) doc_id e secao duplicado(s)")
    sem_secao = set(documentos["doc_id"]) - set(chunks["doc_id"])
    if sem_secao:
        problemas.append(f"documentos sem seção: {sorted(sem_secao)}")
    return problemas


def lambda_handler(event, context):
    meta = pd.read_csv(io.StringIO(ler_texto("raw/metadados.csv")), dtype=str)

    if event.get("simular_falha"):
        # Teste controlado: duplica uma linha apenas na memória
        meta = pd.concat([meta, meta.head(1)], ignore_index=True)
        print("TESTE: falha simulada, linha duplicada em memória")

    chunks = []
    for doc in meta.itertuples():
        texto = ler_texto(f"raw/corpus/{doc.arquivo}")
        for secao, conteudo in separar_secoes(texto):
            chunks.append({"doc_id": doc.doc_id, "secao": secao,
                           "texto": conteudo, "status": doc.status})
    chunks = pd.DataFrame(chunks)

    problemas = validar(meta, chunks)
    if problemas:
        print(f"FALHA DE QUALIDADE, gravação bloqueada: {problemas}")
        return {"status": "bloqueado", "problemas": problemas}

    documentos = meta.copy()
    documentos["vigencia_inicio"] = pd.to_datetime(documentos["vigencia_inicio"]).dt.date
    gravar_parquet(documentos, "trusted/documentos/documentos.parquet")

    # A coluna status vai no caminho (partição), não dentro do arquivo
    for status, grupo in chunks.groupby("status"):
        gravar_parquet(grupo.drop(columns="status"),
                       f"trusted/chunks/status={status}/chunks.parquet")

    return {
        "documentos": len(documentos),
        "chunks": len(chunks),
        "chunks_por_status": chunks["status"].value_counts().to_dict(),
    }

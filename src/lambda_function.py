import json
import urllib.parse

import boto3

s3 = boto3.client("s3")


def lambda_handler(event, context):
    for item in event["Records"]:
        bucket = item["s3"]["bucket"]["name"]
        chave = urllib.parse.unquote_plus(item["s3"]["object"]["key"])

        info = s3.head_object(Bucket=bucket, Key=chave)
        registro = {
            "arquivo": chave,
            "tamanho_bytes": info["ContentLength"],
            "data_hora_utc": info["LastModified"].isoformat(),
            "etag": info["ETag"].strip('"'),
        }
        print(json.dumps(registro, ensure_ascii=False))

        # Mesmo arquivo gera a mesma chave: o reenvio sobrescreve, sem duplicar
        destino = "refined/controle_ingestao/" + chave.removeprefix("raw/") + ".json"
        s3.put_object(
            Bucket=bucket,
            Key=destino,
            Body=json.dumps(registro, ensure_ascii=False).encode("utf-8"),
            ContentType="application/json",
        )

    return {"processados": len(event["Records"])}

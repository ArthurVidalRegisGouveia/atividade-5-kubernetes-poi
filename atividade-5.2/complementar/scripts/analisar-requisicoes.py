#!/usr/bin/env python3

import argparse
import csv
import json
import math
import statistics

from collections import Counter
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("diretorio")
args = parser.parse_args()

diretorio = Path(args.diretorio)
arquivo = diretorio / "requisicoes.log"

inicio = None
fim = None
registros = []
invalidas = 0

for linha in arquivo.read_text().splitlines():

    linha = linha.strip()

    if linha.startswith("INICIO,"):
        inicio = int(linha.split(",")[1])
        continue

    if linha.startswith("FIM,"):
        fim = int(linha.split(",")[1])
        continue

    if linha.startswith("cliente,") or not linha:
        continue

    campos = linha.split(",")

    if len(campos) != 6:
        invalidas += 1
        continue

    try:
        registro = {
            "cliente": int(campos[0]),
            "inicio_epoch": int(campos[1]),
            "fim_epoch": int(campos[2]),
            "http_code": campos[3],
            "tempo_total_s": float(campos[4]),
            "curl_exit": int(campos[5])
        }

        registros.append(registro)

    except ValueError:
        invalidas += 1

if inicio is None or fim is None or fim <= inicio:
    raise SystemExit("Inicio ou fim do teste invalido")

if not registros:
    raise SystemExit("Nenhuma requisicao valida encontrada")

duracao = fim - inicio

sucessos = [
    r for r in registros
    if r["http_code"] == "200"
    and r["curl_exit"] == 0
]

erros503 = [
    r for r in registros
    if r["http_code"] == "503"
    and r["curl_exit"] == 0
]

falhas_curl = [
    r for r in registros
    if r["curl_exit"] != 0
]

outras_falhas = (
    len(registros) - len(sucessos) - len(erros503)
)

latencias = sorted(
    r["tempo_total_s"] * 1000
    for r in sucessos
)

def percentil(valores, p):

    if not valores:
        return None

    posicao = (len(valores) - 1) * p / 100

    inferior = math.floor(posicao)
    superior = math.ceil(posicao)

    if inferior == superior:
        return valores[inferior]

    return (
        valores[inferior]
        + (valores[superior] - valores[inferior])
        * (posicao - inferior)
    )

def arredondar(valor):
    return round(valor, 4) if valor is not None else None

resumo = {
    "cenario": diretorio.name,
    "duracao_real_s": duracao,
    "clientes_observados": len({
        r["cliente"] for r in registros
    }),
    "requisicoes_total": len(registros),
    "sucessos": len(sucessos),
    "http_503": len(erros503),
    "outras_falhas": outras_falhas,
    "falhas_curl": len(falhas_curl),
    "linhas_invalidas": invalidas,
    "taxa_sucesso_pct": round(
        len(sucessos) / len(registros) * 100, 4
    ),
    "vazao_total_req_s": round(
        len(registros) / duracao, 4
    ),
    "vazao_sucesso_req_s": round(
        len(sucessos) / duracao, 4
    ),
    "latencia_media_ms": arredondar(
        statistics.mean(latencias)
        if latencias else None
    ),
    "latencia_min_ms": arredondar(
        min(latencias) if latencias else None
    ),
    "latencia_p50_ms": arredondar(
        percentil(latencias, 50)
    ),
    "latencia_p95_ms": arredondar(
        percentil(latencias, 95)
    ),
    "latencia_p99_ms": arredondar(
        percentil(latencias, 99)
    ),
    "latencia_max_ms": arredondar(
        max(latencias) if latencias else None
    )
}

with open(diretorio / "requisicoes.csv", "w",
          newline="") as f:

    writer = csv.DictWriter(
        f, fieldnames=list(registros[0])
    )

    writer.writeheader()
    writer.writerows(registros)

with open(diretorio / "resumo.json", "w") as f:
    json.dump(resumo, f, indent=2)

with open(diretorio / "resumo.csv", "w",
          newline="") as f:

    writer = csv.DictWriter(
        f, fieldnames=list(resumo)
    )

    writer.writeheader()
    writer.writerow(resumo)

print(json.dumps(resumo, indent=2))

print("\nCodigos HTTP:")
print(Counter(r["http_code"] for r in registros))

if invalidas:
    raise SystemExit(
        "Atencao: foram encontradas linhas invalidas"
    )


#!/usr/bin/env python3

import csv
import json
import itertools
import statistics
import re

from collections import defaultdict
from pathlib import Path

BASE = Path.home() / "atividade-5.2/complementar"
RESULTADOS = BASE / "resultados"
DESTINO = BASE / "consolidacao"

DESTINO.mkdir(exist_ok=True)

def cpu_m(valor):
    if not valor:
        return None

    fatores = {
        "n": 0.000001,
        "u": 0.001,
        "m": 1
    }

    if valor[-1] in fatores:
        return float(valor[:-1]) * fatores[valor[-1]]

    return float(valor) * 1000

def memoria_mib(valor):
    if not valor:
        return None

    fatores = {
        "Ki": 1024,
        "Mi": 1024**2,
        "Gi": 1024**3,
        "Ti": 1024**4,
        "K": 1000,
        "M": 1000**2,
        "G": 1000**3,
        "k": 1000
    }

    for unidade, fator in fatores.items():
        if valor.endswith(unidade):
            return float(valor[:-len(unidade)]) * fator / 1024**2

    return float(valor) / 1024**2

def arredondar(valor):
    return round(valor, 4) if valor is not None else ""

def media(valores):
    return statistics.mean(valores) if valores else None

def maximo(valores):
    return max(valores) if valores else None

resumos = []
series = []
pendentes = []

for app, politica, demanda in itertools.product(
    ["cpu", "memory", "io"],
    ["hpa50", "hpa75", "vpa-off", "vpa-auto"],
    ["baixa", "alta"]
):

    prefixo = f"{app}-{politica}-{demanda}"

    clientes_esperados = 1 if demanda == "baixa" else {
        "cpu": 4,
        "memory": 3,
        "io": 4
    }[app]

    selecionado = None

    for pasta in sorted(
        RESULTADOS.glob(prefixo + "-*"),
        reverse=True
    ):

        try:
            if (pasta / "codigo-final.txt").read_text().strip() != "0":
                continue

            for arquivo in [
                "resumo.json",
                "metricas.csv",
                "requisicoes.csv",
                "autoscaling.jsonl",
                "autoscaler-final.yaml",
                "requisicoes.log"
            ]:
                if (pasta / arquivo).stat().st_size == 0:
                    raise ValueError("Arquivo vazio")

            r = json.loads(
                (pasta / "resumo.json").read_text()
            )

            if (
                r["clientes_observados"] != clientes_esperados
                or r["linhas_invalidas"] != 0
                or r["requisicoes_total"] <= 0
                or r["duracao_real_s"] < 120
            ):
                continue

            with open(pasta / "metricas.csv") as f:
                metricas = list(csv.DictReader(f))

            if not metricas:
                continue

            linhas = (
                pasta / "requisicoes.log"
            ).read_text().splitlines()

            inicio = next(
                int(l.split(",")[1])
                for l in linhas
                if l.startswith("INICIO,")
            )

            fim = next(
                int(l.split(",")[1])
                for l in linhas
                if l.startswith("FIM,")
            )

            selecionado = (
                pasta, r, metricas, inicio, fim
            )

            break

        except (
            OSError, ValueError, KeyError, StopIteration
        ):
            continue

    if selecionado is None:
        pendentes.append(prefixo)
        continue

    pasta, r, metricas, inicio, fim = selecionado

    from datetime import datetime

    grupos = defaultdict(list)

    for linha in metricas:
        grupos[linha["data_utc"]].append(linha)

    cpu_carga = []
    memoria_carga = []
    replicas = []
    cpu_requests = []
    memoria_requests = []

    amostras_completas = 0
    amostras_incompletas = 0

    for data, pods in sorted(grupos.items()):

        timestamp = datetime.fromisoformat(data).timestamp()
        tempo = timestamp - inicio

        fase = (
            "repouso" if timestamp < inicio
            else "carga" if timestamp <= fim
            else "recuperacao"
        )

        cpus = [
            cpu_m(p["cpu_utilizada"]) for p in pods
        ]

        memorias = [
            memoria_mib(p["memoria_utilizada"])
            for p in pods
        ]

        cpu_req = [
            cpu_m(p["cpu_request"]) for p in pods
        ]

        mem_req = [
            memoria_mib(p["memoria_request"])
            for p in pods
        ]

        prontas = int(pods[0]["replicas_prontas"])
        desejadas = int(pods[0]["replicas_desejadas"])

        completa = (
            prontas > 0
            and len(pods) == prontas
            and all(v is not None for v in cpus)
            and all(v is not None for v in memorias)
        )

        cpu_total = sum(cpus) if completa else None
        mem_total = sum(memorias) if completa else None

        req_cpu_total = (
            sum(cpu_req)
            if all(v is not None for v in cpu_req)
            else None
        )

        req_mem_total = (
            sum(mem_req)
            if all(v is not None for v in mem_req)
            else None
        )

        replicas.append(prontas)

        if fase == "carga":

            if completa:
                amostras_completas += 1
                cpu_carga.append(cpu_total)
                memoria_carga.append(mem_total)
            else:
                amostras_incompletas += 1

        if req_cpu_total is not None:
            cpu_requests.append(req_cpu_total)

        if req_mem_total is not None:
            memoria_requests.append(req_mem_total)

        series.append({
            "aplicacao": app,
            "politica": politica,
            "demanda": demanda,
            "cenario": pasta.name,
            "data_utc": data,
            "tempo_relativo_carga_s": arredondar(tempo),
            "fase": fase,
            "replicas_prontas": prontas,
            "replicas_desejadas": desejadas,
            "pods_observados": len(pods),
            "amostra_completa": int(completa),
            "cpu_total_m": arredondar(cpu_total),
            "memoria_total_mib": arredondar(mem_total),
            "cpu_requests_total_m": arredondar(req_cpu_total),
            "memoria_requests_total_mib": arredondar(req_mem_total),
            "hpa_atual": pods[0]["hpa_atual"],
            "hpa_meta": pods[0]["hpa_meta"],
            "vpa_cpu_m": arredondar(
                cpu_m(pods[0]["vpa_cpu"])
            ),
            "vpa_memoria_mib": arredondar(
                memoria_mib(pods[0]["vpa_memoria"])
            )
        })

    resumo = {
        "aplicacao": app,
        "politica": politica,
        "demanda": demanda,
        **r,
        "cpu_media_carga_m": arredondar(
            media(cpu_carga)
        ),
        "cpu_pico_carga_m": arredondar(
            maximo(cpu_carga)
        ),
        "memoria_media_carga_mib": arredondar(
            media(memoria_carga)
        ),
        "memoria_pico_carga_mib": arredondar(
            maximo(memoria_carga)
        ),
        "replicas_maximas": maximo(replicas),
        "cpu_requests_inicial_m": (
            arredondar(cpu_requests[0])
            if cpu_requests else ""
        ),
        "cpu_requests_final_m": (
            arredondar(cpu_requests[-1])
            if cpu_requests else ""
        ),
        "memoria_requests_inicial_mib": (
            arredondar(memoria_requests[0])
            if memoria_requests else ""
        ),
        "memoria_requests_final_mib": (
            arredondar(memoria_requests[-1])
            if memoria_requests else ""
        ),
        "amostras_completas_carga": amostras_completas,
        "amostras_incompletas_carga": amostras_incompletas
    }

    resumos.append(resumo)

for nome, dados in [
    ("resumo-complementar.csv", resumos),
    ("series-complementares.csv", series)
]:

    if dados:
        with open(
            DESTINO / nome, "w", newline=""
        ) as f:

            writer = csv.DictWriter(
                f, fieldnames=list(dados[0])
            )

            writer.writeheader()
            writer.writerows(dados)

print(
    f"{'APP':<8} {'POLITICA':<10} {'CARGA':<7} "
    f"{'TOTAL':>7} {'SUCESSO%':>9} {'REQ/S':>8} "
    f"{'MEDIA MS':>10} {'P95 MS':>10} {'REPLICAS':>8}"
)

print("-" * 100)

def fmt(valor):
    return f"{valor:.2f}" if valor is not None else "N/D"

for r in resumos:
    print(
        f"{r['aplicacao']:<8} "
        f"{r['politica']:<10} "
        f"{r['demanda']:<7} "
        f"{r['requisicoes_total']:>7} "
        f"{fmt(r['taxa_sucesso_pct']):>9} "
        f"{fmt(r['vazao_sucesso_req_s']):>8} "
        f"{fmt(r['latencia_media_ms']):>10} "
        f"{fmt(r['latencia_p95_ms']):>10} "
        f"{r['replicas_maximas']:>8}"
    )

print("-" * 100)
print(f"Cenarios validados: {len(resumos)}/24")
print(f"Amostras temporais: {len(series)}")

print(
    "Total de requisicoes:",
    sum(r["requisicoes_total"] for r in resumos)
)

print(
    "Requisicoes bem-sucedidas:",
    sum(r["sucessos"] for r in resumos)
)

print(
    "Total de HTTP 503:",
    sum(r["http_503"] for r in resumos)
)

print(
    "Total de outras falhas:",
    sum(r["outras_falhas"] for r in resumos)
)

print("Arquivos gerados em:", DESTINO)

if pendentes:
    print("Cenarios pendentes:", pendentes)
    raise SystemExit(1)

print("CONSOLIDACAO CONCLUIDA")

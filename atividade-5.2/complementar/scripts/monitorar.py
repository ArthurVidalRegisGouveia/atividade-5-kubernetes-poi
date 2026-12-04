#!/usr/bin/env python3

import argparse
import csv
import json
import subprocess
import time

from datetime import datetime, timezone
from pathlib import Path

parser = argparse.ArgumentParser()

parser.add_argument("aplicacao", choices=["cpu", "memory", "io"])
parser.add_argument("diretorio")
parser.add_argument("duracao", type=int)
parser.add_argument("--intervalo", type=int, default=10)

args = parser.parse_args()

ns = "poi-atividade5"
app = "poi-" + args.aplicacao

destino = Path(args.diretorio)
destino.mkdir(parents=True, exist_ok=True)

def kubectl(*comando):
    resultado = subprocess.run(
        ["kubectl", *comando],
        capture_output=True,
        text=True,
        timeout=15
    )

    if resultado.returncode != 0:
        return None

    return json.loads(resultado.stdout)

def obter(*comando):
    try:
        return kubectl(*comando)
    except Exception as erro:
        print("Falha na coleta:", erro, flush=True)
        return None

campos = [
    "data_utc",
    "tempo_s",
    "pod",
    "cpu_utilizada",
    "memoria_utilizada",
    "cpu_request",
    "memoria_request",
    "cpu_limit",
    "memoria_limit",
    "replicas_prontas",
    "replicas_desejadas",
    "hpa_atual",
    "hpa_meta",
    "vpa_cpu",
    "vpa_memoria",
    "reinicios"
]

inicio = time.monotonic()

with open(destino / "metricas.csv", "w", newline="") as arquivo, \
     open(destino / "autoscaling.jsonl", "w") as historico:

    writer = csv.DictWriter(arquivo, fieldnames=campos)
    writer.writeheader()

    while time.monotonic() - inicio < args.duracao:

        ciclo = time.monotonic()

        data = datetime.now(timezone.utc).isoformat()
        tempo = round(ciclo - inicio, 2)

        deployment = obter(
            "get", "deployment", app,
            "-n", ns, "-o", "json"
        ) or {}

        pods = obter(
            "get", "pods",
            "-n", ns,
            "-l", f"app={app}",
            "-o", "json"
        ) or {}

        metricas = obter(
            "get", "--raw",
            f"/apis/metrics.k8s.io/v1beta1/namespaces/{ns}/pods"
        ) or {}

        hpa = obter(
            "get", "hpa", app + "-hpa",
            "-n", ns, "-o", "json"
        ) or {}

        vpa = obter(
            "get", "vpa", app + "-vpa",
            "-n", ns, "-o", "json"
        ) or {}

        status = deployment.get("status", {})

        prontas = status.get("readyReplicas", 0)
        desejadas = deployment.get("spec", {}).get("replicas", "")

        hpa_atual = ""
        hpa_meta = ""

        for metrica in hpa.get("status", {}).get("currentMetrics", []):
            hpa_atual = metrica.get("resource", {}).get(
                "current", {}
            ).get("averageUtilization", "")

        for metrica in hpa.get("spec", {}).get("metrics", []):
            hpa_meta = metrica.get("resource", {}).get(
                "target", {}
            ).get("averageUtilization", "")

        recomendacao = {}

        for rec in vpa.get("status", {}).get(
            "recommendation", {}
        ).get("containerRecommendations", []):

            if rec.get("containerName") == args.aplicacao:
                recomendacao = rec.get("target", {})

        uso = {}

        for item in metricas.get("items", []):
            nome = item["metadata"]["name"]

            for container in item.get("containers", []):
                if container["name"] == args.aplicacao:
                    uso[nome] = container.get("usage", {})

        for pod in pods.get("items", []):

            nome = pod["metadata"]["name"]

            if pod.get("status", {}).get("phase") != "Running":
                continue

            containers = pod["spec"]["containers"]

            container = next(
                (c for c in containers
                 if c["name"] == args.aplicacao),
                None
            )

            if container is None:
                continue

            recursos = container.get("resources", {})

            requests = recursos.get("requests", {})
            limits = recursos.get("limits", {})

            reinicios = sum(
                c.get("restartCount", 0)
                for c in pod.get("status", {}).get(
                    "containerStatuses", []
                )
            )

            writer.writerow({
                "data_utc": data,
                "tempo_s": tempo,
                "pod": nome,
                "cpu_utilizada": uso.get(nome, {}).get("cpu", ""),
                "memoria_utilizada": uso.get(nome, {}).get("memory", ""),
                "cpu_request": requests.get("cpu", ""),
                "memoria_request": requests.get("memory", ""),
                "cpu_limit": limits.get("cpu", ""),
                "memoria_limit": limits.get("memory", ""),
                "replicas_prontas": prontas,
                "replicas_desejadas": desejadas,
                "hpa_atual": hpa_atual,
                "hpa_meta": hpa_meta,
                "vpa_cpu": recomendacao.get("cpu", ""),
                "vpa_memoria": recomendacao.get("memory", ""),
                "reinicios": reinicios
            })

        historico.write(json.dumps({
            "data_utc": data,
            "tempo_s": tempo,
            "hpa": hpa,
            "vpa": vpa,
            "deployment_status": status
        }) + "\n")

        arquivo.flush()
        historico.flush()

        print(
            f"{data} | {app} | "
            f"replicas={prontas}/{desejadas} | "
            f"pods={len(pods.get('items', []))} | "
            f"hpa={hpa_atual} | "
            f"vpa_cpu={recomendacao.get('cpu', '')}",
            flush=True
        )

        time.sleep(max(
            0, args.intervalo - (time.monotonic() - ciclo)
        ))

print("Monitoramento concluido.")

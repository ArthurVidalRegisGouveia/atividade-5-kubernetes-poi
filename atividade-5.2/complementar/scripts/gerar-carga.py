#!/usr/bin/env python3

import argparse
import json

parser = argparse.ArgumentParser()

parser.add_argument("aplicacao", choices=["cpu", "memory", "io"])
parser.add_argument("clientes", type=int)
parser.add_argument("duracao", type=int)
parser.add_argument("nome")

args = parser.parse_args()

if args.clientes < 1 or args.duracao < 1:
    parser.error("Clientes e duracao devem ser positivos")

urls = {
    "cpu": "http://poi-cpu:8001/primos?limite=100000",
    "memory": "http://poi-memory:8002/memoria?tamanho_mb=64",
    "io": "http://poi-io:8003/arquivo?tamanho_mb=4&operacoes=3"
}

script = r'''
inicio=$(date +%s)
fim=$((inicio + DURACAO))

echo "INICIO,$inicio"
echo "cliente,inicio_epoch,fim_epoch,http_code,tempo_total_s,curl_exit"

cliente=1

while [ "$cliente" -le "$CLIENTES" ]; do
    (
        while [ "$(date +%s)" -lt "$fim" ]; do
            t0=$(date +%s)

            resposta=$(curl -sS \
                --connect-timeout 5 \
                --max-time 15 \
                -o /dev/null \
                -w '%{http_code},%{time_total}' \
                "$URL" 2>/dev/null)

            rc=$?
            t1=$(date +%s)

            printf '%s,%s,%s,%s,%s\n' \
                "$cliente" "$t0" "$t1" "$resposta" "$rc"
        done
    ) &

    cliente=$((cliente + 1))
done

wait

echo "FIM,$(date +%s)"
'''

job = {
    "apiVersion": "batch/v1",
    "kind": "Job",
    "metadata": {
        "name": args.nome,
        "namespace": "poi-atividade5"
    },
    "spec": {
        "backoffLimit": 0,
        "activeDeadlineSeconds": args.duracao + 90,
        "template": {
            "spec": {
                "restartPolicy": "Never",
                "containers": [{
                    "name": "gerador",
                    "image": "curlimages/curl:8.12.1",
                    "resources": {
                        "requests": {
                            "cpu": "50m",
                            "memory": "32Mi"
                        },
                        "limits": {
                            "cpu": "200m",
                            "memory": "128Mi"
                        }
                    },
                    "env": [
                        {
                            "name": "URL",
                            "value": urls[args.aplicacao]
                        },
                        {
                            "name": "CLIENTES",
                            "value": str(args.clientes)
                        },
                        {
                            "name": "DURACAO",
                            "value": str(args.duracao)
                        }
                    ],
                    "command": ["/bin/sh", "-c", script]
                }]
            }
        }
    }
}

print(json.dumps(job, indent=2))

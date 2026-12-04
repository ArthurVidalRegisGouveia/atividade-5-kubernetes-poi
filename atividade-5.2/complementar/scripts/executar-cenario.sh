#!/bin/bash

set -Eeuo pipefail

APP="${1:?Informe cpu, memory ou io}"
POLITICA="${2:?Informe hpa50, hpa75, vpa-off ou vpa-auto}"
DEMANDA="${3:?Informe baixa ou alta}"

NS="poi-atividade5"
DEPLOY="poi-$APP"
BASE="$HOME/atividade-5.2"
DIR="$BASE/complementar"

DURACAO=120
MONITOR_PID=""
POLITICA_APLICADA=0
JOB_CRIADO=0

case "$APP" in
    cpu)
        CPU_REQ="500m"
        MEM_REQ="256Mi"
        CLIENTES_ALTA=4
        ;;
    memory)
        CPU_REQ="100m"
        MEM_REQ="256Mi"
        CLIENTES_ALTA=3
        ;;
    io)
        CPU_REQ="100m"
        MEM_REQ="128Mi"
        CLIENTES_ALTA=4
        ;;
    *)
        echo "Aplicacao invalida"
        exit 1
        ;;
esac

case "$DEMANDA" in
    baixa) CLIENTES=1 ;;
    alta) CLIENTES="$CLIENTES_ALTA" ;;
    *)
        echo "Demanda invalida"
        exit 1
        ;;
esac

case "$POLITICA" in
    hpa50)
        MANIFESTO="$BASE/hpa/poi-$APP-hpa-50.yaml"
        TIPO="hpa"
        REPLICAS=1
        ;;
    hpa75)
        MANIFESTO="$BASE/hpa/poi-$APP-hpa-75.yaml"
        TIPO="hpa"
        REPLICAS=1
        ;;
    vpa-off)
        MANIFESTO="$BASE/vpa/poi-$APP-vpa-off.yaml"
        TIPO="vpa"
        REPLICAS=2
        ;;
    vpa-auto)
        MANIFESTO="$BASE/vpa/poi-$APP-vpa-auto.yaml"
        TIPO="vpa"
        REPLICAS=2
        ;;
    *)
        echo "Politica invalida"
        exit 1
        ;;
esac

ATIVOS=$(kubectl get hpa,vpa -n "$NS" -o name)

if [ -n "$ATIVOS" ]; then
    echo "Existem autoscalers ativos:"
    echo "$ATIVOS"
    echo "Execucao interrompida por seguranca."
    exit 1
fi

test -f "$MANIFESTO"

CENARIO="$APP-$POLITICA-$DEMANDA-$(date +%s)"
JOB="exp-$CENARIO"
SAIDA="$DIR/resultados/$CENARIO"
CARGA="$DIR/cargas/$CENARIO.json"

mkdir -p "$SAIDA"

exec > >(tee -a "$SAIDA/execucao.log") 2>&1

restaurar() {
    local rc=$?

    trap - EXIT INT TERM
    set +e

    echo "===== RESTAURACAO ====="

    if [ -n "$MONITOR_PID" ]; then
        kill "$MONITOR_PID" 2>/dev/null
        wait "$MONITOR_PID" 2>/dev/null
    fi

    if [ "$JOB_CRIADO" -eq 1 ]; then
        kubectl delete job "$JOB" -n "$NS" \
            --ignore-not-found --wait=true
    fi

    if [ "$POLITICA_APLICADA" -eq 1 ]; then
        kubectl delete -f "$MANIFESTO" \
            --ignore-not-found --wait=true

        if [ $? -ne 0 ]; then
            echo "ERRO: nao foi possivel remover a politica"
            exit 1
        fi
    fi

    kubectl set resources "deployment/$DEPLOY" \
        -n "$NS" -c "$APP" \
        --requests="cpu=$CPU_REQ,memory=$MEM_REQ" \
        --limits="cpu=1,memory=512Mi" || rc=1

    kubectl scale "deployment/$DEPLOY" \
        -n "$NS" --replicas=1 || rc=1

    kubectl rollout restart "deployment/$DEPLOY" \
        -n "$NS" || rc=1

    kubectl rollout status "deployment/$DEPLOY" \
        -n "$NS" --timeout=180s || rc=1

    kubectl get deployment "$DEPLOY" \
        -n "$NS" -o yaml \
        > "$SAIDA/deployment-restaurado.yaml"

    echo "$rc" > "$SAIDA/codigo-final.txt"

    echo "Codigo final: $rc"
    echo "Resultados: $SAIDA"

    exit "$rc"
}

trap restaurar EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

echo "===== CENARIO ====="
echo "Aplicacao: $APP"
echo "Politica: $POLITICA"
echo "Demanda: $DEMANDA"
echo "Clientes: $CLIENTES"
echo "Duracao: $DURACAO"
echo "Replicas iniciais: $REPLICAS"

cat > "$SAIDA/configuracao.txt" <<EOF
aplicacao=$APP
politica=$POLITICA
demanda=$DEMANDA
clientes=$CLIENTES
duracao_nominal=$DURACAO
replicas_iniciais=$REPLICAS
EOF

cp "$MANIFESTO" "$SAIDA/politica.yaml"

echo "===== PREPARACAO ====="

kubectl set resources "deployment/$DEPLOY" \
    -n "$NS" -c "$APP" \
    --requests="cpu=$CPU_REQ,memory=$MEM_REQ" \
    --limits="cpu=1,memory=512Mi"

kubectl scale "deployment/$DEPLOY" \
    -n "$NS" --replicas="$REPLICAS"

kubectl rollout restart "deployment/$DEPLOY" -n "$NS"

kubectl rollout status "deployment/$DEPLOY" \
    -n "$NS" --timeout=180s

kubectl get deployment "$DEPLOY" \
    -n "$NS" -o yaml \
    > "$SAIDA/deployment-inicial.yaml"

echo "===== ESTABILIZACAO INICIAL ====="

sleep 60

echo "===== APLICACAO DA POLITICA ====="

kubectl apply --dry-run=server -f "$MANIFESTO"

POLITICA_APLICADA=1
kubectl apply -f "$MANIFESTO"

kubectl get "$TIPO" "$DEPLOY-$TIPO" \
    -n "$NS" -o yaml \
    > "$SAIDA/autoscaler-inicial.yaml"

echo "===== GERACAO DA CARGA ====="

python3 "$DIR/scripts/gerar-carga.py" \
    "$APP" "$CLIENTES" "$DURACAO" "$JOB" \
    > "$CARGA"

kubectl apply --dry-run=server -f "$CARGA"

echo "===== MONITORAMENTO ====="

python3 "$DIR/scripts/monitorar.py" \
    "$APP" "$SAIDA" 240 \
    > "$SAIDA/monitoramento.log" 2>&1 &

MONITOR_PID=$!

sleep 20

echo "===== INICIO DA CARGA ====="

kubectl create -f "$CARGA"
JOB_CRIADO=1

kubectl wait \
    --for=condition=complete \
    "job/$JOB" -n "$NS" \
    --timeout=210s

kubectl logs "job/$JOB" \
    -n "$NS" \
    > "$SAIDA/requisicoes.log"

kubectl get job "$JOB" \
    -n "$NS" -o yaml \
    > "$SAIDA/job-final.yaml"

echo "===== ANALISE DAS REQUISICOES ====="

python3 "$DIR/scripts/analisar-requisicoes.py" "$SAIDA"

python3 - "$SAIDA/resumo.json" "$CLIENTES" <<'PY'
import json
import sys

with open(sys.argv[1]) as f:
    resumo = json.load(f)

assert resumo["clientes_observados"] == int(sys.argv[2]), \
    "Quantidade de clientes diferente da esperada"

assert resumo["linhas_invalidas"] == 0, \
    "Foram encontradas linhas invalidas"

assert resumo["requisicoes_total"] > 0, \
    "Nenhuma requisicao registrada"

print("Validacao das requisicoes: OK")
PY

echo "===== AGUARDANDO MONITORAMENTO ====="

wait "$MONITOR_PID"
MONITOR_PID=""

echo "===== EVIDENCIAS FINAIS ====="

kubectl describe "$TIPO" "$DEPLOY-$TIPO" \
    -n "$NS" \
    > "$SAIDA/autoscaler-describe.txt"

kubectl get "$TIPO" "$DEPLOY-$TIPO" \
    -n "$NS" -o yaml \
    > "$SAIDA/autoscaler-final.yaml"

kubectl get pods -n "$NS" \
    -l "app=$DEPLOY" -o yaml \
    > "$SAIDA/pods-finais.yaml"

kubectl get events -n "$NS" \
    --sort-by=.metadata.creationTimestamp \
    > "$SAIDA/eventos.txt"

echo "===== CENARIO CONCLUIDO ====="


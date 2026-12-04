#!/usr/bin/env python3

import csv
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = Path.home() / "atividade-5.2/complementar"
DESTINO = BASE / "graficos"

DESTINO.mkdir(exist_ok=True)

with open(BASE / "consolidacao/resumo-complementar.csv") as f:
    resumos = list(csv.DictReader(f))

with open(BASE / "consolidacao/series-complementares.csv") as f:
    series = list(csv.DictReader(f))

apps = {
    "cpu": "CPU-bound",
    "memory": "Memory-bound",
    "io": "I/O-bound"
}

politicas = {
    "hpa50": "HPA 50%",
    "hpa75": "HPA 75%",
    "vpa-off": "VPA Off",
    "vpa-auto": "VPA Auto"
}

cores = {
    "hpa50": "#2563eb",
    "hpa75": "#60a5fa",
    "vpa-off": "#d97706",
    "vpa-auto": "#059669"
}

plt.rcParams.update({
    "font.size": 10,
    "axes.titlesize": 11,
    "figure.titlesize": 14,
    "axes.spines.top": False,
    "axes.spines.right": False
})

def numero(valor):
    if valor in ("", None):
        return math.nan
    return float(valor)

def salvar(fig, nome):
    caminho = DESTINO / nome
    fig.savefig(caminho, dpi=180, bbox_inches="tight")
    plt.close(fig)
    print("Gerado:", caminho.name)

indicadores = [
    ("vazao_sucesso_req_s",
     "Vazao de sucesso", "req/s", "vazao"),

    ("latencia_media_ms",
     "Latencia media", "ms", "latencia-media"),

    ("latencia_p95_ms",
     "Latencia p95", "ms", "latencia-p95"),

    ("taxa_sucesso_pct",
     "Taxa de sucesso", "%", "taxa-sucesso"),

    ("http_503",
     "Respostas HTTP 503", "Requisicoes", "http-503"),

    ("cpu_media_carga_m",
     "CPU media agregada", "Millicores", "cpu-media"),

    ("cpu_pico_carga_m",
     "Pico de CPU agregado", "Millicores", "cpu-pico"),

    ("memoria_media_carga_mib",
     "Memoria media agregada", "MiB", "memoria-media"),

    ("memoria_pico_carga_mib",
     "Pico de memoria agregado", "MiB", "memoria-pico"),

    ("replicas_maximas",
     "Maximo de replicas prontas", "Replicas", "replicas")
]

# Graficos comparativos por indicador.

for campo, titulo, unidade, nome in indicadores:

    fig, eixos = plt.subplots(
        1, 3, figsize=(15, 4.8)
    )

    for ax, (app, rotulo) in zip(eixos, apps.items()):

        for i, politica in enumerate(politicas):

            for j, demanda in enumerate(["baixa", "alta"]):

                r = next(
                    x for x in resumos
                    if x["aplicacao"] == app
                    and x["politica"] == politica
                    and x["demanda"] == demanda
                )

                valor = numero(r[campo])
                pos = i + (-0.18 if j == 0 else 0.18)

                if math.isnan(valor):
                    ax.text(
                        pos, 0, "N/D",
                        rotation=90,
                        ha="center",
                        fontsize=8
                    )
                    continue

                ax.bar(
                    pos, valor,
                    width=0.34,
                    color=("#93c5fd" if j == 0 else "#1d4ed8"),
                    label=demanda.capitalize() if i == 0 else None
                )

                ax.annotate(
                    f"{valor:.2f}",
                    (pos, valor),
                    xytext=(0, 4),
                    textcoords="offset points",
                    ha="center",
                    fontsize=7
                )

        ax.set_title(rotulo)
        ax.set_ylabel(unidade)
        ax.set_xticks(range(4))
        ax.set_xticklabels(
            politicas.values(),
            rotation=20
        )

        ax.grid(axis="y", alpha=0.2)
        ax.set_axisbelow(True)
        ax.set_ylim(bottom=0)
        ax.margins(y=0.2)

        if campo == "replicas_maximas":
            ax.set_yticks([0, 1, 2])

        if campo == "taxa_sucesso_pct":
            ax.set_ylim(0, 115)

    handles, labels = eixos[0].get_legend_handles_labels()

    if handles:
        fig.legend(
            handles, labels,
            loc="upper center",
            bbox_to_anchor=(0.5, 0.94),
            ncol=2,
            frameon=False
        )

    fig.suptitle(titulo)
    fig.tight_layout(rect=[0, 0, 1, 0.87])

    salvar(fig, f"comparativo-{nome}.png")

# Series temporais por aplicacao e demanda.

campos_temporais = [
    ("cpu_total_m", "CPU utilizada (m)"),
    ("memoria_total_mib", "Memoria utilizada (MiB)"),
    ("replicas_prontas", "Replicas prontas"),
    ("cpu_requests_total_m", "CPU requests totais (m)"),
    ("memoria_requests_total_mib", "Memoria requests totais (MiB)")
]

for app, rotulo in apps.items():

    for demanda in ["baixa", "alta"]:

        fig, eixos = plt.subplots(
            5, 1,
            figsize=(12, 14),
            sharex=True
        )

        for ax, (campo, titulo) in zip(
            eixos, campos_temporais
        ):

            for politica, nome in politicas.items():

                dados = [
                    r for r in series
                    if r["aplicacao"] == app
                    and r["politica"] == politica
                    and r["demanda"] == demanda
                ]

                dados.sort(
                    key=lambda r: float(
                        r["tempo_relativo_carga_s"]
                    )
                )

                x = [
                    float(r["tempo_relativo_carga_s"])
                    for r in dados
                ]

                y = [numero(r[campo]) for r in dados]

                ax.plot(
                    x, y,
                    marker=".",
                    markersize=4,
                    linewidth=1.5,
                    color=cores[politica],
                    label=nome,
                    drawstyle=(
                        "steps-post"
                        if campo == "replicas_prontas"
                        else "default"
                    )
                )

            ax.axvspan(
                0, 120,
                color="#94a3b8",
                alpha=0.14
            )

            ax.axvline(
                0, color="gray",
                linestyle="--",
                linewidth=0.8
            )

            ax.axvline(
                120, color="gray",
                linestyle="--",
                linewidth=0.8
            )

            ax.set_ylabel(titulo)
            ax.grid(alpha=0.2)
            ax.set_ylim(bottom=0)

            if campo == "replicas_prontas":
                ax.set_yticks([0, 1, 2])

        eixos[0].legend(
            loc="upper right",
            ncol=2
        )

        eixos[-1].set_xlabel(
            "Tempo relativo ao inicio da carga (s)"
        )

        fig.suptitle(
            f"{rotulo} - Demanda {demanda}\n"
            "Faixa sombreada: periodo nominal de carga"
        )

        fig.tight_layout(rect=[0, 0, 1, 0.95])

        salvar(
            fig,
            f"serie-{app}-{demanda}.png"
        )

print("\nGERACAO DE GRAFICOS CONCLUIDA")

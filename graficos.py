#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gera os gráficos do artigo SBIE a partir do dataset_gold.csv.

Entrada esperada: dataset_gold.csv com colunas como:
Curso_de_Graduacao, Ano_de_Conclusao, Cargo_Atual, Categoria_Cargo,
Indicador_Lideranca, Indicador_Progressao, Indicador_Empreendedorismo,
Indicador_Mudanca_Area, Faixa_Etaria, Genero, Local_Nascimento.

Saída: PDFs prontos para uso em LaTeX.

Uso básico:
    python gerar_graficos_sbie_dataset_gold.py --csv dataset_gold.csv --out figuras

Para gerar o mapa, o script tenta baixar automaticamente as malhas estaduais do IBGE.
Se você já tiver um GeoJSON/SHP dos estados brasileiros, use:
    python gerar_graficos_sbie_dataset_gold.py --csv dataset_gold.csv --out figuras --br-geojson estados_brasil.geojson
"""

from __future__ import annotations

import argparse
import math
import re
import sys
import unicodedata
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from scipy.stats import chi2_contingency

try:
    import geopandas as gpd
except Exception:  # pragma: no cover
    gpd = None


# -----------------------------------------------------------------------------
# Configurações gerais
# -----------------------------------------------------------------------------

CURSO_MAP = {
    "Ciência da Computação": "CC",
    "Ciencia da Computacao": "CC",
    "Engenharia de Software": "ES",
}

INDICADORES = {
    "Indicador_Lideranca": "Liderança/\nGerência",
    "Indicador_Progressao": "Progressão\ninterna",
    "Indicador_Empreendedorismo": "Empreendedorismo",
    "Indicador_Mudanca_Area": "Mudança\nde área",
}

PERIODOS = ["2010-2014", "2015-2019", "2020-2025"]
FAIXAS_ETARIAS = ["20-24", "25-29", "30-34", "35-39", "40 ou mais"]
CURSOS = ["CC", "ES"]

# Cores simples e consistentes. Ajuste aqui se quiser outra paleta.
COR_CC = "#4C78A8"
COR_ES = "#F58518"
COR_BARRA = "#4C78A8"
COR_GRID = "#D9D9D9"

# Categorias usadas no artigo
CATEGORIAS_CODIGO = {
    "C1": "Desenvolvimento / Programação",
    "C2": "Engenharia de Software / Arquitetura / Análise",
    "C3": "Dados / IA / Analytics / BI",
    "C4": "Qualidade / Testes / QA",
    "C5": "Infraestrutura / DevOps / Segurança / BD",
    "C6": "Produto / UX / Experiência / Agilidade",
    "C7": "Ensino / Pesquisa / Pós-graduação",
    "C8": "Gestão / Liderança / Empreendedorismo",
    "C9": "TI geral / Suporte / Funções técnicas",
}
ORDEM_CATEGORIAS = list(CATEGORIAS_CODIGO.keys())

ESTADOS_BR = {
    "ACRE": "AC", "ALAGOAS": "AL", "AMAPA": "AP", "AMAZONAS": "AM",
    "BAHIA": "BA", "CEARA": "CE", "DISTRITO FEDERAL": "DF",
    "ESPIRITO SANTO": "ES", "GOIAS": "GO", "MARANHAO": "MA",
    "MATO GROSSO": "MT", "MATO GROSSO DO SUL": "MS", "MINAS GERAIS": "MG",
    "PARA": "PA", "PARAIBA": "PB", "PARANA": "PR", "PERNAMBUCO": "PE",
    "PIAUI": "PI", "RIO DE JANEIRO": "RJ", "RIO GRANDE DO NORTE": "RN",
    "RIO GRANDE DO SUL": "RS", "RONDONIA": "RO", "RORAIMA": "RR",
    "SANTA CATARINA": "SC", "SAO PAULO": "SP", "SERGIPE": "SE", "TOCANTINS": "TO",
}
UF_TO_ESTADO = {v: k.title() for k, v in ESTADOS_BR.items()}


# -----------------------------------------------------------------------------
# Utilitários
# -----------------------------------------------------------------------------

def sem_acento(s: object) -> str:
    if pd.isna(s):
        return ""
    s = str(s)
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    return s.lower().strip()


def normalizar_faixa(s: object) -> str:
    txt = str(s).strip().replace("–", "-").replace("—", "-")
    txt = re.sub(r"\s+", " ", txt)
    return txt


def periodo_conclusao(ano: object) -> Optional[str]:
    try:
        ano = int(ano)
    except Exception:
        return None
    if 2010 <= ano <= 2014:
        return "2010-2014"
    if 2015 <= ano <= 2019:
        return "2015-2019"
    if 2020 <= ano <= 2025:
        return "2020-2025"
    return None


def salvar(fig: plt.Figure, out: Path, nome: str) -> None:
    out.mkdir(parents=True, exist_ok=True)
    pdf = out / f"{nome}.pdf"
    fig.savefig(pdf, bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)
    print(f"[ok] {pdf}")


def formatar_pct(n: float) -> str:
    return f"{n:.1f}%".replace(".", ",")


def preparar_dataframe(csv_path: Path) -> pd.DataFrame:
    df = pd.read_csv(csv_path)

    if "Curso_de_Graduacao" not in df.columns:
        raise ValueError("Coluna 'Curso_de_Graduacao' não encontrada.")
    if "Ano_de_Conclusao" not in df.columns:
        raise ValueError("Coluna 'Ano_de_Conclusao' não encontrada.")

    df = df.copy()
    df["Curso_curto"] = df["Curso_de_Graduacao"].map(CURSO_MAP).fillna(df["Curso_de_Graduacao"])
    df["Periodo_Conclusao"] = df["Ano_de_Conclusao"].apply(periodo_conclusao)

    if "Faixa_Etaria" in df.columns:
        df["Faixa_Etaria_norm"] = df["Faixa_Etaria"].apply(normalizar_faixa)

    for col in INDICADORES:
        if col not in df.columns:
            raise ValueError(f"Coluna '{col}' não encontrada.")
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)

    return df


# -----------------------------------------------------------------------------
# Reclassificação dos cargos em C1-C9
# -----------------------------------------------------------------------------

def reclassificar_cargo(row: pd.Series) -> Optional[str]:
    """Classifica Cargo_Atual/Categoria_Cargo em C1-C9.

    A regra é conservadora e usa Cargo_Atual quando disponível. Ela remove registros
    de 'Sem Informação' e 'Área não relacionada à Computação'.
    """
    cargo = sem_acento(row.get("Cargo_Atual", ""))
    cat = sem_acento(row.get("Categoria_Cargo", ""))
    texto = f"{cargo} {cat}"

    if not texto.strip():
        return None
    if "sem informacao" in texto or "nao esta trabalhando" in texto:
        return None
    if "area nao relacionada" in texto:
        return None

    # Ensino e pesquisa antes de dados/desenvolvimento, para evitar confusão com "research".
    if any(k in texto for k in ["professor", "docente", "pesquisador", "pesquisa", "postdoc", "posdoc", "phd", "doutorado", "ia research"]):
        return "C7"

    # Gestão, liderança e empreendedorismo.
    if any(k in texto for k in ["ceo", "cto", "cpo", "cmo", "founder", "fundador", "co-founder", "cofundador", "socio", "socia", "proprietario", "gerente", "manager", "head", "diretor", "coordenador", "lider", "leader", "project manager", "tribe"]):
        return "C8"

    # Produto, UX e agilidade.
    if any(k in texto for k in ["product", "produto", "owner", "ux", "ui", "designer", "agil", "scrum", "requisitos", "sap commerce", "interface"]):
        return "C6"

    # Dados, IA, analytics e BI.
    if any(k in texto for k in ["dados", "data", "analytics", "analyst", "bi", "ia", "inteligencia artificial", "machine learning", "cientista", "blockchain", "compliance", "web analytics"]):
        return "C3"

    # Qualidade, testes e QA.
    if any(k in texto for k in ["qa", "quality", "qualidade", "teste", "testes", "testing", "automation"]):
        return "C4"

    # Infraestrutura, DevOps, segurança, redes, cloud e banco de dados.
    if any(k in texto for k in ["devops", "cloud", "seguranca", "security", "cibernetica", "dba", "banco de dados", "infra", "redes", "suporte", "helpdesk", "plataformas"]):
        return "C5"

    # Engenharia/arquitetura/análise sem assumir programação automaticamente.
    if any(k in texto for k in ["arquiteto", "architect", "engenheiro de software", "software engineer", "analista de sistemas", "analista ii", "analista jr", "analista junior", "analista pleno", "analista senior", "sistemas"]):
        # Se o cargo deixa programação explícita, fica em C1.
        if any(k in texto for k in ["desenvolv", "developer", "programador", "full stack", "backend", "back-end", "front-end", "frontend", "java", "flutter", "mobile", ".net", "python"]):
            return "C1"
        return "C2"

    # Desenvolvimento/programação.
    if any(k in texto for k in ["desenvolv", "developer", "programador", "full stack", "backend", "back-end", "front-end", "frontend", "mobile", "java", "flutter", ".net", "python", "android"]):
        return "C1"

    # Funções técnicas gerais em TI/computação.
    if any(k in texto for k in ["ti", "tecnologia", "informatica", "computacional", "implantacao", "inovacao", "tecnico", "r&d", "visao computacional"]):
        return "C9"

    return None


# -----------------------------------------------------------------------------
# Gráficos
# -----------------------------------------------------------------------------

def grafico_periodo_conclusao(df: pd.DataFrame, out: Path) -> None:
    counts = df["Periodo_Conclusao"].value_counts().reindex(PERIODOS).fillna(0).astype(int)

    fig, ax = plt.subplots(figsize=(6.2, 3.4))
    bars = ax.bar(counts.index, counts.values, color=COR_BARRA)
    ax.set_xlabel("Período de conclusão")
    ax.set_ylabel("Número de egressos")
    ax.grid(axis="y", linestyle="--", alpha=0.35, color=COR_GRID)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)

    for bar in bars:
        h = int(bar.get_height())
        ax.text(bar.get_x() + bar.get_width() / 2, h + 2, str(h), ha="center", va="bottom", fontsize=10)
    ax.set_ylim(0, max(counts.max() * 1.18, 10))
    fig.tight_layout()
    salvar(fig, out, "fig_distribuicao_periodo_conclusao")


def grafico_faixa_etaria_por_curso(df: pd.DataFrame, out: Path) -> None:
    if "Faixa_Etaria_norm" not in df.columns:
        return
    tab = pd.crosstab(df["Faixa_Etaria_norm"], df["Curso_curto"]).reindex(FAIXAS_ETARIAS).fillna(0).astype(int)
    for c in CURSOS:
        if c not in tab.columns:
            tab[c] = 0
    tab = tab[CURSOS]

    x = np.arange(len(tab.index))
    width = 0.36
    fig, ax = plt.subplots(figsize=(6.8, 3.6))
    b1 = ax.bar(x - width/2, tab["CC"], width, label="CC", color=COR_CC)
    b2 = ax.bar(x + width/2, tab["ES"], width, label="ES", color=COR_ES)
    ax.set_xticks(x)
    ax.set_xticklabels(tab.index)
    ax.set_xlabel("Faixa etária")
    ax.set_ylabel("Número de egressos")
    ax.legend(title="Curso")
    ax.grid(axis="y", linestyle="--", alpha=0.35, color=COR_GRID)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)

    for bars in [b1, b2]:
        for bar in bars:
            h = int(bar.get_height())
            if h > 0:
                ax.text(bar.get_x() + bar.get_width()/2, h + 1, str(h), ha="center", va="bottom", fontsize=8.5)
    ax.set_ylim(0, max(tab.to_numpy().max() * 1.22, 10))
    fig.tight_layout()
    salvar(fig, out, "fig_distribuicao_faixa_etaria_por_curso")


def grafico_genero_por_curso(df: pd.DataFrame, out: Path) -> None:
    if "Genero" not in df.columns:
        return
    generos = ["Feminino", "Masculino"]
    tab = pd.crosstab(df["Genero"], df["Curso_curto"]).reindex(generos).fillna(0).astype(int)
    for c in CURSOS:
        if c not in tab.columns:
            tab[c] = 0
    tab = tab[CURSOS]

    x = np.arange(len(tab.index))
    width = 0.36
    fig, ax = plt.subplots(figsize=(5.4, 3.4))
    b1 = ax.bar(x - width/2, tab["CC"], width, label="CC", color=COR_CC)
    b2 = ax.bar(x + width/2, tab["ES"], width, label="ES", color=COR_ES)
    ax.set_xticks(x)
    ax.set_xticklabels(tab.index)
    ax.set_xlabel("Gênero")
    ax.set_ylabel("Número de egressos")
    ax.legend(title="Curso")
    ax.grid(axis="y", linestyle="--", alpha=0.35, color=COR_GRID)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)

    for bars in [b1, b2]:
        for bar in bars:
            h = int(bar.get_height())
            if h > 0:
                ax.text(bar.get_x() + bar.get_width()/2, h + 2, str(h), ha="center", va="bottom", fontsize=9)
    ax.set_ylim(0, max(tab.to_numpy().max() * 1.18, 10))
    fig.tight_layout()
    salvar(fig, out, "fig_distribuicao_genero_por_curso")


def grafico_areas_atuacao(df: pd.DataFrame, out: Path, apenas_codigos: bool = True) -> None:
    dados = df.copy()
    dados["Codigo_Cargo"] = dados.apply(reclassificar_cargo, axis=1)
    dados = dados[dados["Codigo_Cargo"].isin(ORDEM_CATEGORIAS)].copy()

    tab = pd.crosstab(dados["Codigo_Cargo"], dados["Curso_curto"]).reindex(ORDEM_CATEGORIAS).fillna(0).astype(int)
    for c in CURSOS:
        if c not in tab.columns:
            tab[c] = 0
    tab = tab[CURSOS]
    totais_curso = dados.groupby("Curso_curto").size().reindex(CURSOS).fillna(0).astype(int)

    labels = ORDEM_CATEGORIAS if apenas_codigos else [f"{c} {CATEGORIAS_CODIGO[c]}" for c in ORDEM_CATEGORIAS]
    y = np.arange(len(labels))
    height = 0.36
    fig_h = 4.4 if apenas_codigos else 5.2
    fig, ax = plt.subplots(figsize=(7.0, fig_h))

    b1 = ax.barh(y - height/2, tab["CC"], height, label="CC", color=COR_CC)
    b2 = ax.barh(y + height/2, tab["ES"], height, label="ES", color=COR_ES)
    ax.set_yticks(y)
    ax.set_yticklabels(labels)
    ax.invert_yaxis()
    ax.set_xlabel("Número de egressos")
    ax.legend(title="Curso")
    ax.grid(axis="x", linestyle="--", alpha=0.35, color=COR_GRID)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)

    maxv = int(tab.to_numpy().max()) if len(tab) else 1
    ax.set_xlim(0, maxv * 1.35 + 2)

    for curso, bars in [("CC", b1), ("ES", b2)]:
        denom = max(int(totais_curso.get(curso, 0)), 1)
        for bar in bars:
            n = int(bar.get_width())
            if n > 0:
                pct = 100 * n / denom
                ax.text(n + 0.6, bar.get_y() + bar.get_height()/2,
                        f"{n} ({pct:.1f}%)".replace(".", ","),
                        va="center", ha="left", fontsize=8.5)
    fig.tight_layout()
    salvar(fig, out, "fig01_areas_atuacao_computacao_por_curso")


def grafico_indicadores_por_curso(df: pd.DataFrame, out: Path) -> None:
    labels = list(INDICADORES.values())
    cursos = CURSOS
    vals = []
    counts = []
    for curso in cursos:
        g = df[df["Curso_curto"] == curso]
        denom = len(g)
        vals.append([100 * g[col].sum() / denom if denom else 0 for col in INDICADORES])
        counts.append([int(g[col].sum()) for col in INDICADORES])

    x = np.arange(len(labels))
    width = 0.36
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    b1 = ax.bar(x - width/2, vals[0], width, label="CC", color=COR_CC)
    b2 = ax.bar(x + width/2, vals[1], width, label="ES", color=COR_ES)
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylabel("Percentual dentro de cada curso (%)")
    ax.legend(title="Curso")
    ax.grid(axis="y", linestyle="--", alpha=0.35, color=COR_GRID)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_ylim(0, max(max(vals[0]), max(vals[1])) * 1.28)

    for bars, ns, ps in [(b1, counts[0], vals[0]), (b2, counts[1], vals[1])]:
        for bar, n, p in zip(bars, ns, ps):
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 1.2,
                    f"{n}\n({p:.1f}%)".replace(".", ","),
                    ha="center", va="bottom", fontsize=8.5)
    fig.tight_layout()
    salvar(fig, out, "fig02_indicadores_trajetoria_por_curso")


def grafico_indicadores_por_periodo(df: pd.DataFrame, out: Path) -> None:
    base = df[df["Periodo_Conclusao"].isin(PERIODOS)].copy()
    x = np.arange(len(PERIODOS))
    width = 0.18
    fig, ax = plt.subplots(figsize=(7.4, 3.8))

    offsets = np.linspace(-1.5*width, 1.5*width, len(INDICADORES))
    for offset, (col, label) in zip(offsets, INDICADORES.items()):
        pct = []
        for p in PERIODOS:
            g = base[base["Periodo_Conclusao"] == p]
            pct.append(100 * g[col].sum() / len(g) if len(g) else 0)
        bars = ax.bar(x + offset, pct, width, label=label.replace("\n", " "))
        for bar, v in zip(bars, pct):
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 1.0,
                    f"{v:.1f}%".replace(".", ","), ha="center", va="bottom", fontsize=7.5)

    ax.set_xticks(x)
    ax.set_xticklabels(PERIODOS)
    ax.set_xlabel("Período de conclusão")
    ax.set_ylabel("Percentual no período (%)")
    ax.legend(title="Indicador", fontsize=8)
    ax.grid(axis="y", linestyle="--", alpha=0.35, color=COR_GRID)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_ylim(0, 55)
    fig.tight_layout()
    salvar(fig, out, "fig03_indicadores_por_periodo_conclusao")


def grafico_heatmap_phi(df: pd.DataFrame, out: Path) -> None:
    cols = list(INDICADORES.keys())
    labels = [INDICADORES[c].replace("\n", "\n") for c in cols]
    n = len(cols)
    mat = np.full((n, n), np.nan)
    pvals = np.full((n, n), np.nan)

    for i in range(n):
        for j in range(i):
            a = df[cols[i]].astype(int)
            b = df[cols[j]].astype(int)
            table = pd.crosstab(a, b)
            table = table.reindex(index=[0, 1], columns=[0, 1], fill_value=0)
            chi2, p, _, _ = chi2_contingency(table, correction=False)
            phi = math.sqrt(chi2 / len(df))
            # Sinal pelo coeficiente de correlação entre binárias
            corr = np.corrcoef(a, b)[0, 1]
            if not np.isnan(corr):
                phi = math.copysign(phi, corr)
            mat[i, j] = phi
            pvals[i, j] = p

    fig, ax = plt.subplots(figsize=(6.6, 4.4))
    cmap = plt.cm.viridis.copy()
    cmap.set_bad("white")
    im = ax.imshow(mat, cmap=cmap, vmin=-0.25, vmax=0.45)
    ax.set_xticks(np.arange(n))
    ax.set_yticks(np.arange(n))
    ax.set_xticklabels(labels)
    ax.set_yticklabels(labels)
    plt.setp(ax.get_xticklabels(), rotation=0, ha="center")

    for i in range(n):
        for j in range(n):
            if not np.isnan(mat[i, j]):
                txt = f"{mat[i, j]:.2f}".replace(".", ",")
                if pvals[i, j] < 0.05:
                    txt += "*"
                ax.text(j, i, txt, ha="center", va="center", color="black", fontsize=10)

    ax.spines[:].set_visible(True)
    cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    cbar.set_label("Phi")
    ax.text(0.5, -0.17, "* associação significativa ao nível de 5% (p < 0,05)",
            ha="center", va="center", transform=ax.transAxes, fontsize=9)
    fig.tight_layout()
    salvar(fig, out, "fig04_heatmap_phi_indicadores")


# -----------------------------------------------------------------------------
# Mapa do Brasil por UF
# -----------------------------------------------------------------------------

def extrair_uf(local: object) -> Optional[str]:
    txt = sem_acento(local).upper()
    if not txt:
        return None
    for estado_sem_acento, uf in ESTADOS_BR.items():
        if estado_sem_acento in txt:
            return uf
    # fallback: se houver UF isolada no texto
    for uf in ESTADOS_BR.values():
        if re.search(rf"\b{uf}\b", txt):
            return uf
    return None


def carregar_malha_brasil(br_geojson: Optional[Path] = None):
    if gpd is None:
        raise RuntimeError("geopandas não está instalado. Instale com: pip install geopandas")

    if br_geojson is not None:
        return gpd.read_file(br_geojson)

    # URL do serviço de malhas do IBGE com as UFs. Requer internet na primeira execução.
    url = "https://servicodados.ibge.gov.br/api/v3/malhas/paises/BR?formato=application/vnd.geo+json&qualidade=intermediaria&intrarregiao=UF"
    return gpd.read_file(url)


def padronizar_geodf_uf(gdf):
    cols = {c.lower(): c for c in gdf.columns}
    uf_col = None
    nome_col = None

    # Algumas fontes já possuem sigla/UF
    for candidate in ["sigla", "uf", "abbrev_state", "postal"]:
        if candidate in cols:
            uf_col = cols[candidate]
            break

    # IBGE costuma trazer nome/codarea dependendo do endpoint.
    for candidate in ["nome", "name", "name_state", "estado"]:
        if candidate in cols:
            nome_col = cols[candidate]
            break

    gdf = gdf.copy()
    if uf_col is not None:
        gdf["UF"] = gdf[uf_col].astype(str).str.upper()
    elif nome_col is not None:
        gdf["UF"] = gdf[nome_col].map(lambda x: ESTADOS_BR.get(sem_acento(x).upper()))
    else:
        # IBGE malhas pode trazer codarea; mapeamento dos códigos oficiais.
        cod_col = None
        for candidate in ["codarea", "cd_uf", "code", "id"]:
            if candidate in cols:
                cod_col = cols[candidate]
                break
        cod_to_uf = {
            "11":"RO","12":"AC","13":"AM","14":"RR","15":"PA","16":"AP","17":"TO",
            "21":"MA","22":"PI","23":"CE","24":"RN","25":"PB","26":"PE","27":"AL","28":"SE","29":"BA",
            "31":"MG","32":"ES","33":"RJ","35":"SP","41":"PR","42":"SC","43":"RS",
            "50":"MS","51":"MT","52":"GO","53":"DF",
        }
        if cod_col is None:
            raise ValueError(f"Não consegui identificar a coluna de UF no GeoDataFrame. Colunas: {list(gdf.columns)}")
        gdf["UF"] = gdf[cod_col].astype(str).str.extract(r"(\d+)")[0].map(cod_to_uf)
    return gdf


def classe_mapa(n: int) -> str:
    if n == 0:
        return "0"
    if 1 <= n <= 4:
        return "1-4"
    if 5 <= n <= 9:
        return "5-9"
    if 10 <= n <= 19:
        return "10-19"
    if 20 <= n <= 49:
        return "20-49"
    return ">= 50"


def grafico_mapa_origem(df: pd.DataFrame, out: Path, br_geojson: Optional[Path] = None) -> None:
    if "Local_Nascimento" not in df.columns:
        print("[aviso] Coluna Local_Nascimento não encontrada. Mapa não gerado.")
        return

    try:
        gdf = carregar_malha_brasil(br_geojson)
        gdf = padronizar_geodf_uf(gdf)
    except Exception as e:
        print("[aviso] Não foi possível carregar a malha do Brasil. Mapa não gerado.")
        print(f"        Motivo: {e}")
        print("        Solução: informe um GeoJSON/SHP com --br-geojson ou rode com internet para baixar do IBGE.")
        return

    contagem = df["Local_Nascimento"].apply(extrair_uf).value_counts().rename_axis("UF").reset_index(name="n")
    gdf = gdf.merge(contagem, on="UF", how="left")
    gdf["n"] = gdf["n"].fillna(0).astype(int)
    gdf["classe"] = gdf["n"].apply(classe_mapa)

    cores = {
        "0": "#D9D9D9",
        "1-4": "#CFE1F2",
        "5-9": "#79B6D7",
        "10-19": "#2D7DB9",
        "20-49": "#0F5D9A",
        ">= 50": "#06194F",
    }
    ordem = ["0", "1-4", "5-9", "10-19", "20-49", ">= 50"]
    gdf["cor"] = gdf["classe"].map(cores)

    # Projeção métrica para melhor aspecto e centroids.
    try:
        plot_gdf = gdf.to_crs(epsg=5880)
    except Exception:
        plot_gdf = gdf

    fig, ax = plt.subplots(figsize=(8.2, 8.2))
    plot_gdf.plot(ax=ax, color=plot_gdf["cor"], edgecolor="#555555", linewidth=0.45)
    ax.set_axis_off()

    # Rótulos: todos os estados. Estados com egressos recebem quantidade.
    cent = plot_gdf.copy()
    cent["geometry"] = cent.geometry.representative_point()
    for _, row in cent.iterrows():
        uf = row["UF"]
        if not isinstance(uf, str) or uf == "nan":
            continue
        n = int(row["n"])
        label = f"{uf}\n({n})" if n > 0 else uf
        color = "white" if n >= 20 else "#1F2933"
        fontsize = 7.6 if n > 0 else 6.3
        ax.text(row.geometry.x, row.geometry.y, label, ha="center", va="center",
                fontsize=fontsize, fontweight="bold" if n > 0 else "normal", color=color)

    handles = [Patch(facecolor=cores[k], edgecolor="#555555", label=k) for k in ordem]
    leg = ax.legend(handles=handles, title="Nº de Egressos", loc="lower left",
                    frameon=True, framealpha=0.95, fontsize=9, title_fontsize=10)
    leg.get_title().set_fontweight("bold")

    fig.tight_layout()
    salvar(fig, out, "mapa_origem_egressos_estados")


# -----------------------------------------------------------------------------
# Main
# -----------------------------------------------------------------------------

def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Gera gráficos do artigo SBIE a partir do dataset_gold.csv.")
    parser.add_argument("--csv", type=Path, default=Path("dataset_gold.csv"), help="Caminho para dataset_gold.csv")
    parser.add_argument("--out", type=Path, default=Path("figuras"), help="Pasta de saída dos PDFs")
    parser.add_argument("--br-geojson", type=Path, default=None, help="GeoJSON/SHP/GPKG opcional com estados do Brasil")
    parser.add_argument("--sem-mapa", action="store_true", help="Não gerar mapa de origem geográfica")
    parser.add_argument("--areas-com-nomes", action="store_true", help="Na figura de áreas, mostrar nomes completos das categorias C1-C9")
    args = parser.parse_args(argv)

    df = preparar_dataframe(args.csv)
    args.out.mkdir(parents=True, exist_ok=True)

    print(f"Base: {len(df)} registros")
    print(df["Curso_curto"].value_counts().to_string())
    print("\nGerando PDFs...")

    grafico_periodo_conclusao(df, args.out)
    grafico_faixa_etaria_por_curso(df, args.out)
    grafico_genero_por_curso(df, args.out)
    grafico_areas_atuacao(df, args.out, apenas_codigos=not args.areas_com_nomes)
    grafico_indicadores_por_curso(df, args.out)
    grafico_indicadores_por_periodo(df, args.out)
    grafico_heatmap_phi(df, args.out)
    if not args.sem_mapa:
        grafico_mapa_origem(df, args.out, args.br_geojson)

    print("\nConcluído.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

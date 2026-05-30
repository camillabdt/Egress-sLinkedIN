# Egressos-LinkedIn

Repositório de apoio ao estudo **"Além do Diploma: uma abordagem baseada em dados para o acompanhamento de egressos em Computação"**.

Este projeto reúne notebooks, scripts e figuras utilizados para organizar, limpar, transformar e analisar dados de trajetórias profissionais de egressos, combinando registros institucionais e dados profissionais públicos. O foco é apoiar o acompanhamento de egressos, a reflexão curricular e a análise de inserção profissional em cursos de Computação.

## Estrutura do repositório

```text
.
├── 01_limpeza_dataset.ipynb
├── 02_transformacao_dataset.ipynb
├── graficos.py
├── dataset_exemplo.csv
├── figuras/
├── .env.example
├── .gitignore
└── README.md
```

## Descrição dos arquivos

- `01_limpeza_dataset.ipynb`: notebook utilizado para diagnóstico, limpeza inicial, conferência de inconsistências, padronização de campos e preparação da base intermediária.
- `02_transformacao_dataset.ipynb`: notebook utilizado para transformar a base limpa, criar variáveis derivadas e estruturar a base analítica final.
- `graficos.py`: script utilizado para gerar os gráficos do artigo em PDF a partir da base final anonimizada.
- `dataset_exemplo.csv`: arquivo fictício com a estrutura esperada da base de entrada. Não contém dados reais.
- `figuras/`: diretório com as figuras geradas para o artigo.
- `.env.example`: arquivo de exemplo com variáveis de configuração local.
- `.gitignore`: lista de arquivos e pastas que não devem ser enviados ao repositório, especialmente bases reais e arquivos sensíveis.

## Dados

Os datasets reais não são disponibilizados neste repositório porque podem conter informações pessoais, trajetórias profissionais individualizáveis, nomes, empresas, cidades pequenas, links de perfis ou outros elementos com risco de reidentificação.

Arquivos como estes devem permanecer fora do Git:

```text
dataset_bronze.csv
dataset_silver.csv
dataset_gold.csv
.env
```

Para fins de reprodutibilidade, recomenda-se disponibilizar apenas uma versão anonimizada ou agregada da base, sem nomes, links, empresas, identificadores diretos ou informações que permitam reidentificar egressos.

## Exemplo de dataset

O arquivo `dataset_exemplo.csv` mostra a estrutura esperada para uso nos scripts. Os registros são fictícios e servem apenas para teste.

Campos esperados:

| Campo | Descrição |
|---|---|
| `id_anonimo` | Identificador anônimo do registro |
| `curso` | Curso do egresso, por exemplo `CC` ou `ES` |
| `ano_conclusao` | Ano de conclusão da graduação |
| `tempo_desde_conclusao` | Diferença entre o ano de análise e o ano de conclusão |
| `faixa_etaria` | Faixa etária agregada |
| `genero` | Gênero em categoria agregada |
| `estado_nascimento` | Unidade federativa de nascimento |
| `categoria_cargo` | Código da categoria profissional, por exemplo `C1` a `C9` |
| `tipo_instituicao` | Tipo de instituição de atuação |
| `lideranca_gerencia` | Indicador binário: `Sim` ou `Não` |
| `progressao_interna` | Indicador binário: `Sim` ou `Não` |
| `empreendedorismo` | Indicador binário: `Sim` ou `Não` |
| `mudanca_area` | Indicador binário: `Sim` ou `Não` |

## Categorias de cargo

As categorias utilizadas no estudo são:

| Código | Categoria |
|---|---|
| C1 | Desenvolvimento / Programação |
| C2 | Engenharia de Software / Arquitetura / Análise |
| C3 | Dados / IA / Analytics / BI |
| C4 | Qualidade / Testes / QA |
| C5 | Infraestrutura / DevOps / Segurança / BD |
| C6 | Produto / UX / Experiência / Agilidade |
| C7 | Ensino / Pesquisa / Pós-graduação |
| C8 | Gestão / Liderança / Empreendedorismo em Tecnologia |
| C9 | TI geral / Suporte / Funções técnicas |

## Como gerar os gráficos

Com a base anonimizada no formato esperado, execute:

```bash
python graficos.py --csv dataset_gold_anonimizado.csv --out figuras
```

Caso esteja apenas testando o script com dados fictícios:

```bash
python graficos.py --csv dataset_exemplo.csv --out figuras
```

Os gráficos são exportados em PDF no diretório `figuras/`.

## Figuras geradas

O script pode gerar figuras como:

- distribuição dos egressos por período de conclusão;
- distribuição por faixa etária e curso;
- distribuição por gênero e curso;
- áreas de atuação em Computação por curso;
- indicadores de trajetória profissional por curso;
- indicadores de trajetória por período de conclusão;
- associação entre indicadores de trajetória;
- mapa de origem geográfica por estado de nascimento.

## Cuidados éticos

As análises devem ser apresentadas de forma agregada. Não devem ser publicados nomes, links de perfis, empresas, cargos extremamente específicos associados a indivíduos, identificadores pessoais ou qualquer informação que permita individualizar participantes.

Antes de tornar o repositório público, revise cuidadosamente todos os arquivos versionados.

## Requisitos

Bibliotecas principais:

```text
pandas
numpy
matplotlib
scipy
statsmodels
geopandas
```

Instalação sugerida:

```bash
pip install pandas numpy matplotlib scipy statsmodels geopandas
```

## Fluxo sugerido

1. Manter o repositório privado durante a etapa de escrita e anonimização.
2. Versionar apenas scripts, notebooks, figuras e arquivos de exemplo.
3. Não versionar datasets reais.
4. Criar uma base anonimizada, quando necessário.
5. Conferir se não há nomes, links, empresas ou identificadores nos notebooks.
6. Tornar o repositório público apenas após revisão final.

## Licença

A licença será definida após a etapa de anonimização e revisão dos artefatos disponibilizados.

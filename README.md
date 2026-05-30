# Egressos-LinkedIn

Este repositório reúne os artefatos utilizados em um estudo sobre trajetórias profissionais de egressos de cursos de Computação, com foco no acompanhamento de egressos como apoio à reflexão curricular e ao acompanhamento de cursos.

O estudo combina registros institucionais e dados profissionais públicos disponíveis no LinkedIn para analisar padrões de inserção profissional, categorias de atuação, indicadores de trajetória, maturidade profissional e origem geográfica dos egressos.

## Objetivo do projeto

O objetivo deste projeto é organizar, limpar, transformar e analisar dados de trajetórias profissionais de egressos, permitindo observar:

- em quais áreas profissionais os egressos estão inseridos;
- como os perfis de atuação se distribuem entre cursos de Computação;
- quais sinais de trajetória aparecem nos perfis, como liderança, progressão interna, empreendedorismo e mudança de área;
- como idade e tempo desde a conclusão se relacionam com esses indicadores;
- como a origem geográfica contribui para compreender o alcance territorial dos cursos analisados.

A proposta não é avaliar indivíduos, mas produzir análises agregadas que possam apoiar discussões sobre formação, acompanhamento de cursos e reflexão curricular.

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

- `01_limpeza_dataset.ipynb`: notebook utilizado para diagnóstico e limpeza inicial da base, incluindo verificação de inconsistências, padronização de campos e tratamento de valores ausentes.
- `02_transformacao_dataset.ipynb`: notebook utilizado para transformar a base limpa, criar variáveis derivadas e organizar a base analítica final.
- `graficos.py`: script responsável por gerar os gráficos utilizados no artigo a partir da base final.
- `dataset_exemplo.csv`: base fictícia e anonimizada, criada apenas para demonstrar a estrutura esperada dos dados.
- `figuras/`: pasta com os gráficos exportados em PDF.
- `.env.example`: exemplo de arquivo de configuração local.
- `.gitignore`: arquivo que impede o versionamento de dados reais, arquivos sensíveis e ambientes locais.

## Sobre os dados

Os datasets reais utilizados no estudo não são disponibilizados neste repositório, pois podem conter informações pessoais ou trajetórias profissionais individualizáveis.

Por esse motivo, arquivos como os listados abaixo devem permanecer apenas localmente e não devem ser enviados ao GitHub:

```text
original/
originais/
dataset_bronze.csv
dataset_silver.csv
dataset_gold.csv
.env
```

O arquivo `dataset_exemplo.csv` contém apenas registros fictícios e serve para demonstrar o formato esperado da base. Ele pode ser usado para testar os scripts sem expor dados reais.

## Fluxo de processamento dos dados

O processo adotado no projeto segue três etapas principais:

1. **Base bronze**  
   Base inicial, contendo os dados brutos ou pouco tratados.

2. **Base silver**  
   Base intermediária, após limpeza, padronização de nomes de campos, tratamento de ausências e revisão de inconsistências.

3. **Base gold**  
   Base analítica final, com variáveis derivadas e categorias consolidadas para geração dos resultados e gráficos.

Esse fluxo foi adotado para separar claramente as etapas de preparação dos dados e reduzir erros durante a análise.

## Estrutura esperada do dataset

O arquivo `dataset_exemplo.csv` mostra a estrutura esperada da base. Os principais campos são:

| Campo | Descrição |
|---|---|
| `id_anonimo` | Identificador anônimo do registro |
| `curso` | Curso do egresso, por exemplo `CC` ou `ES` |
| `ano_conclusao` | Ano de conclusão da graduação |
| `tempo_desde_conclusao` | Tempo decorrido desde a conclusão |
| `faixa_etaria` | Faixa etária agregada |
| `genero` | Gênero em categoria agregada |
| `estado_nascimento` | Estado de nascimento |
| `categoria_cargo` | Categoria profissional atribuída ao cargo |
| `tipo_instituicao` | Tipo de instituição de atuação |
| `lideranca_gerencia` | Indica evidência de liderança ou gerência |
| `progressao_interna` | Indica evidência de progressão dentro da mesma organização |
| `empreendedorismo` | Indica evidência de atuação empreendedora |
| `mudanca_area` | Indica evidência de mudança de área |

## Categorias de cargo

Os cargos foram agrupados em categorias amplas para permitir análise comparativa.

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

## Indicadores de trajetória

Além da categoria do cargo, o estudo utiliza quatro indicadores de trajetória profissional:

- **Liderança/Gerência**: marcada quando há evidência explícita de coordenação, gestão, supervisão, liderança técnica, direção ou função equivalente.
- **Progressão interna**: marcada quando há evidência de mudança para cargo superior ou ampliação de responsabilidade dentro da mesma organização.
- **Empreendedorismo**: marcado quando há registro de atuação como fundador, cofundador, sócio, proprietário ou criação de empresa própria.
- **Mudança de área**: marcada quando a trajetória indica transição explícita entre áreas de atuação distintas.

Esses indicadores são codificados de forma conservadora. A ausência de informação no perfil é tratada como ausência de evidência observável, e não como prova de que o fenômeno não ocorreu.

## Como gerar os gráficos

Para gerar os gráficos a partir de uma base local no formato esperado:

```bash
python graficos.py --csv original/dataset_gold.csv --out figuras
```

Para testar com a base fictícia:

```bash
python graficos.py --csv dataset_exemplo.csv --out figuras_teste
```

Os gráficos são exportados em PDF.

## Gráficos gerados

O script `graficos.py` pode gerar:

- distribuição dos egressos por período de conclusão;
- distribuição por faixa etária e curso;
- distribuição por gênero e curso;
- distribuição das áreas de atuação em Computação por curso;
- indicadores de trajetória profissional por curso;
- indicadores de trajetória por período de conclusão;
- associação entre indicadores de trajetória profissional;
- mapa de origem geográfica por estado de nascimento, quando a malha geográfica estiver disponível.

## Requisitos

As principais bibliotecas utilizadas são:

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

Caso esteja usando ambiente virtual:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install pandas numpy matplotlib scipy statsmodels geopandas
```

## Cuidados éticos

Este projeto lida com dados de trajetória profissional. Mesmo quando os dados são obtidos de fontes públicas, eles podem envolver informações pessoais ou permitir reidentificação.

Por isso, este repositório não deve conter:

- nomes de egressos;
- links de perfis;
- nomes de empresas associados a indivíduos;
- identificadores pessoais;
- datasets reais não anonimizados;
- saídas de notebooks contendo registros individuais;
- qualquer informação que permita identificar participantes.

As análises devem ser apresentadas de forma agregada.

## Como contribuir ou reutilizar

Este repositório pode servir como referência para estudos semelhantes de acompanhamento de egressos em outros cursos ou instituições. Para reutilizar o fluxo, recomenda-se:

1. criar uma base local com a mesma estrutura do `dataset_exemplo.csv`;
2. adaptar os notebooks de limpeza e transformação;
3. gerar uma base analítica final;
4. executar o script de gráficos;
5. revisar todos os resultados para garantir anonimização e agregação.

## Observação sobre anonimização

Antes de tornar este repositório público, é necessário revisar cuidadosamente:

- notebooks;
- outputs salvos;
- figuras;
- nomes de arquivos;
- metadados;
- datasets;
- textos do README;
- qualquer menção direta à instituição, participantes ou identificadores.

Apenas artefatos seguros e anonimizados devem permanecer disponíveis publicamente.

## Licença

A licença será definida após a etapa de anonimização e revisão final dos artefatos disponibilizados.
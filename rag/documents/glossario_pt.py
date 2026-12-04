"""Static Portuguese glossary entries for the RAG corpus."""

from __future__ import annotations

GLOSSARIO: tuple[tuple[str, str], ...] = (
    (
        "cagr",
        "CAGR no projeto é a inclinação de uma regressão log-OLS robusta da produção "
        "ao longo de 2000–2025 (ADR 001). Não é o CAGR geométrico (v_fim/v_ini)^(1/n)-1 "
        "que a ferramenta de variação calcula entre dois anos.",
    ),
    (
        "cv",
        "O coeficiente de variação (CV) é o desvio da produção dividido pela média. "
        "Abaixo de 0,30 o perfil é estável; entre 0,30 e 0,60, moderado; acima de 0,60, volátil.",
    ),
    (
        "kmeans",
        "O agrupamento usa K-Means sobre as features municipais. O k é escolhido no "
        "experimento de clustering e o nome do grupo descreve o perfil médio, não uma meta.",
    ),
    (
        "xgboost",
        "XGBoost é um dos modelos de previsão da produção (quantidade, em toneladas). "
        "Os baselines incluem persistência e regressão linear/ridge. O treino vai até 2019.",
    ),
    (
        "split-temporal",
        "O split é temporal: treino com anos até 2019 e teste em 2020–2025. "
        "A série não é embaralhada.",
    ),
    (
        "backtest-2025",
        "O número de 2025 no chat é um backtest one-step com lags observados, "
        "não uma projeção para o futuro (ADR 006). O modelo foi treinado até 2019.",
    ),
    (
        "multistep",
        "Projetar vários anos à frente, alimentando a previsão de um ano no seguinte, "
        "degrada o erro. O chat não oferece essa projeção.",
    ),
    (
        "sentinelas-ibge",
        "No PAM, '-' é zero, '..' e '...' são dado não disponível e 'X' é valor omitido. "
        "Zero e nulo não significam a mesma coisa: zero é ausência de produção; nulo é lacuna.",
    ),
    (
        "cafe-total",
        "Café sem variante é o slug cafe, o total. Ele já soma arábica e canephora. "
        "Somar os três de novo conta a produção duas vezes.",
    ),
    (
        "fonte-pam",
        "A única fonte é o IBGE PAM, tabela SIDRA 5457, culturas soja, milho, "
        "cana-de-açúcar e café (total, arábica e canephora), anos 2000 a 2025.",
    ),
    (
        "escopo-mg",
        "O banco guarda o Sudeste (MG, SP, RJ, ES). As perguntas do chat respondem "
        "só por Minas Gerais. Outro estado é recusado.",
    ),
    (
        "variaveis-unidades",
        "Área plantada e área colhida estão em hectares. Produção em toneladas. "
        "Rendimento médio em kg/ha. Valor da produção em mil reais, sem multiplicar por 1000.",
    ),
    (
        "limitacoes",
        "O chat não tem clima, preço de mercado nem projeção após 2025. "
        "O CAGR da feature difere do CAGR geométrico da ferramenta. "
        "O gabarito de avaliação SQL foi escrito pelo mesmo projeto.",
    ),
    (
        "silhueta",
        "A silhueta mede o quão coeso é um cluster em relação aos vizinhos. "
        "Ela orientou a escolha de k; não é uma variável do PAM.",
    ),
    (
        "dbscan",
        "DBSCAN foi comparado ao K-Means no clustering. O documento de cluster "
        "publicado no chat usa o algoritmo K-Means da execução mais recente.",
    ),
)

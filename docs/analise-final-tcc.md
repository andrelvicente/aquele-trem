# Auditoria do texto do TCC frente aos artefatos do repositório

Esta nota cruza o texto extraído do PDF em `/tmp/tcc.txt` com os relatórios versionados do repositório. Três camadas ficam separadas ao longo do texto: **resultado medido**, **interpretação** e **hipótese não testada**. Nenhum número abaixo foi arredondado para favorecer o projeto. Quando uma tabela usa três casas decimais, o valor completo do campo JSON aparece na seção correspondente.

As execuções de referência usadas aqui são:

- agrupamento v5, `docs/cp4-clustering/results-v5/report.json`, `run_id` `bb80da1c-965e-4fa3-a3d3-7d16d298a1c9`, `rows_persisted` 6868;
- predição v6, `docs/cp5-prediction/results-v6/report.json`, `run_id` `d40ad180-f683-4b61-b186-036987aa9bd2`, `generated_at` 2026-10-24, `rows_persisted` 84255;
- RAG v3, `docs/cp6-rag/results-v3/eval_report.json`.

O capítulo 5 do PDF declara outra âncora: `docs/cp4-clustering/results-v2/` e `docs/cp5-prediction/results-v4/` (`/tmp/tcc.txt`, linhas 668–669).

## Inconsistências encontradas

Estas divergências estão nos próprios artefatos, antes de qualquer confronto com o PDF.

1. `docs/cp4-clustering/analysis-v2.md` afirma, no resumo e na observação 1 da seção de DBSCAN, que o DBSCAN supera o K-Means em Silhouette e Davies-Bouldin em 5 de 6 culturas, com exceção só do café canephora. A tabela “Comparativo K-Means vs DBSCAN (v2)” do mesmo arquivo registra empate de Silhouette na soja (ambos 0,699 na tabela) e vitória do K-Means no canephora (0,590 contra 0,499). O `results-v2/report.json` confirma: soja, `kmeans.silhouette` = 0,6994051142403854 e `dbscan.silhouette` = 0,6993764101524312; canephora, 0,5895051790115362 e 0,49941639036852337. O empate da soja é de arredondamento a três casas. No campo bruto, o Silhouette do K-Means é maior por 0,000029.
2. `docs/cp5-prediction/analysis-v4.md` encabeça a coluna de R² within como métrica do Ridge e anota “+0,218 (ridge)” na soja. No `results-v4/report.json`, `best_model` de soja e de cana-de-açúcar é `persistence`. O `r2_within` dessa persistência é −0,2643299198950271 (soja) e −0,09557550919643965 (cana). O +0,218 e o +0,106 reproduzem o `r2_within` de `linear_regression` e de `ridge` (soja 0,21843471748191978; cana 0,10511019667703003). O MAE relativo da soja no mesmo `.md` (0,142) não reproduz o `mae_relative` da persistência (0,13926912699406904) nem o da regressão (0,2063).
3. O `README.md` da raiz, no critério de pronto do CP5, ainda aponta o arquivo canônico para `docs/cp5-prediction/results-v5/`. `docs/cp5-prediction/README.md` e a ADR 011 apontam a v6, em que `best_model` sai do RMSE de validação de 2018–2019. `docs/index.md` está alinhado à v6.
4. `docs/cp4-clustering/results-v4/report.json` e `results-v5/report.json` repetem os mesmos `municipios_used`, K, Silhouette, Davies-Bouldin e PCA. `docs/cp4-clustering/analysis-v5.md` afirma essa repetição. A v3 também coincide com a v4 nesses campos. A v2, citada no PDF, não coincide.
5. `docs/cp5-prediction/analysis-v6.md` reproduz o `best_model` e os RMSE de teste do `results-v6/report.json`. `docs/cp6-rag/analysis-v3.md` reproduz os campos de `eval_report.json`.
6. O `results-v1/report.json` da predição tem, em cada modelo, apenas `mae`, `rmse` e `r2`. O campo `r2_within` não existe nesse arquivo. A frase do PDF sobre R² within negativo na v1 (`/tmp/tcc.txt`, linhas 772–773) não é verificável na v1.

# 1. Resumo executivo

O texto está defasado em relação ao repositório vigente.

1. O capítulo 5 ancora o agrupamento na v2 e a predição na v4. A leitura atual é o clustering v5 e a predição v6, sob a ADR 011.
2. O período escrito oscila entre 2001–2024 e 2000–2024. O código usa 2000–2025 e 259.272 linhas de produção.
3. A tabela 5.3.2 junta, na mesma linha, o RMSE da persistência e o R² within da regressão. Na v4, a persistência de soja e de cana tem R² within negativo (−0,264 e −0,096).
4. A vitória do DBSCAN em Silhouette e Davies-Bouldin, em cinco de seis culturas, não se sustenta na tabela do PDF nem nos `report.json` da v2 e da v5.
5. A seção 5.4 lista critérios e omite o `eval_report.json` (291 perguntas; fidelidade 1,00 em 40). O resumo ainda anuncia “resultados esperados” e só dois modelos.

**Veredito da hipótese:** parcial como viabilidade de sistema; generoso como hipótese de que o aprendizado supera a persistência. No teste da v6, só café total (+17,86% de RMSE) e café arábica (+18,11%) melhoram a persistência. Soja e cana pioram (−7,43% e −1,44%). Milho e canephora têm a persistência como modelo reportado.

**Defasagem:** o núcleo numérico do capítulo 5 descreve um protocolo e um recorte que o repositório já arquivou e substituiu.

# 2. Tabela-síntese por cultura

Fontes: `municipios_used`, `kmeans.k_selected` e `kmeans.silhouette` em `docs/cp4-clustering/results-v5/report.json`; `best_model`, `mae_relative` e `rmse` em `docs/cp5-prediction/results-v6/report.json`. O ganho é (RMSE da persistência − RMSE do modelo reportado) / RMSE da persistência, no teste 2020–2025. Valor positivo indica RMSE menor que o da persistência. O Silhouette abaixo está arredondado a três casas; o campo completo está na seção A2.

| Cultura | Municípios usados | K | Silhouette K-Means | Modelo reportado | MAE relativo | Ganho de RMSE sobre a persistência |
|---|---:|---:|---:|---|---:|---:|
| Soja | 310 | 2 | 0,724 | ridge | 0,211 | −7,43% |
| Milho | 850 | 2 | 0,708 | persistence | 0,250 | 0 |
| Café (total) | 742 | 2 | 0,568 | ridge | 0,281 | +17,86% |
| Café arábica | 612 | 2 | 0,490 | xgboost | 0,276 | +18,11% |
| Café canephora | 88 | 2 | 0,811 | persistence | 0,271 | 0 |
| Cana-de-açúcar | 832 | 2 | 0,767 | linear_regression | 0,128 | −1,44% |

Os RMSE que produzem o ganho, no campo `rmse` da v6, são: soja, persistência 14024,093537392026 e Ridge 15066,393364257578 (razão −0,07432208178635566); café, 2794,6973354979737 e 2295,4931191060423 (0,1786255026800534); arábica, 2886,293043942933 e 2363,501471250032 (0,18112906927105404); cana, 73472,34376658786 e 74526,70376957917 (−0,014350433767852463). Milho e canephora têm o mesmo `rmse` no modelo reportado e na persistência, porque o modelo reportado é a persistência.

# 3. Frente A

## A1. Dados e ETL (CP1–CP3)

**O que foi feito.** O ETL lê a tabela SIDRA 5457 em `data/ibge_pam_raw_dataset.csv`, filtra o Sudeste e grava série longa. `etl/constants.py` fixa `YEAR_MIN = 2000` e `YEAR_MAX = 2025`. Sentinelas: `"-"` vira 0,0; `".."` e `"..."` viram ausente (`SENTINEL_MAP`). `db/constants.py` espera 6 culturas, 1.662 municípios, 259.272 linhas de produção (1.662 × 6 × 26) e 9.972 linhas de `features_ml` (1.662 × 6). As seis features de agrupamento estão em `ml/features/compute.py`: `produtividade_media`, `cagr`, `volatilidade`, `cv`, `area_media`, `valor_medio`. O CAGR é `exp(β) − 1`, com β da regressão log-linear nos anos de produção positiva (ADR 001).

**O que os números mostram.** O recorte de 249.300 linhas do PDF é a conta 1.662 × 6 × 25, isto é, 2000–2024, não 2001–2024. 1.662 × 6 × 24 = 239.328, valor que não aparece no PDF nem no código. Minas Gerais entra com 853 municípios: em todas as culturas da v5, `municipios_used + municipios_dropped = 853`. A soma dos pares usados na v5 é 310 + 850 + 742 + 612 + 88 + 832 = 3.434. O dobro, 6.868, é `rows_persisted` do clustering (K-Means e DBSCAN). Esse número não é a contagem de `features_ml`.

**Leitura crítica.** As fórmulas são defensáveis como descritores de nível, tendência e dispersão, e estão escritas no código e na ADR 001. A identidade municipal é o par nome e UF, porque o extrato SIDRA 5457 não traz código de município (`README.md`; `analysis-v5.md`). Município homônimo em outra grafia, ou correção de nome ao longo da série, não tem chave estável neste arquivo. **Interpretação:** o descarte no clustering mistura “não produz” com “série incompleta para a fórmula”. **Resultado medido:** soja descarta 543 de 853 e canephora descarta 765 de 853 (`coverage_warning` verdadeiro nos dois).

**Limitação.** O ano de 2025 pode ser preliminar (ADR 006). Não há, neste repositório, uma medição de quantos nomes municipais colidiriam se o código IBGE estivesse disponível. Essa colisão é hipótese não testada.

## A2. Clustering (CP4)

**O que foi feito.** Por cultura, em municípios de MG, K-Means com K de 2 a 10 pelo maior Silhouette, e DBSCAN em grade de `eps` e `min_samples`, com descarte de configurações com mais de 15% de ruído. Métricas: Silhouette, Davies-Bouldin e Calinski-Harabasz. A v5 reexecuta sobre `features_ml` já gravado, sem recalcular features (`analysis-v5.md`).

**O que os números mostram.** Campos da v5:

| Cultura | Usados | Descartados | Silhouette K-Means | Davies-Bouldin K-Means | Silhouette DBSCAN | Davies-Bouldin DBSCAN | PC1 | Ruído DBSCAN |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Soja | 310 | 543 | 0,7236209736835828 | 0,6195021801040932 | 0,6998700304518867 | 0,32433479884647826 | 0,5914693271254636 | 0,01935483870967742 |
| Milho | 850 | 3 | 0,7078271795385401 | 0,689464621908271 | 0,7468492031342887 | 0,3206473921012486 | 0,5865929937155501 | 0,009411764705882352 |
| Café | 742 | 111 | 0,5680682568126213 | 0,7504433981221963 | 0,7022239046218163 | 0,30299374328559603 | 0,5679422438686913 | 0,008086253369272238 |
| Arábica | 612 | 241 | 0,4898215442693622 | 0,8337189880600739 | 0,6552931192964238 | 0,3509024360077708 | 0,5670039964167555 | 0,008169934640522876 |
| Canephora | 88 | 765 | 0,8111588303760147 | 0,12333930321766194 | 0,46957904207086254 | 0,5377630332659021 | 0,5585142425318248 | 0,03409090909090909 |
| Cana | 832 | 21 | 0,7666991776551553 | 0,620462576899138 | 0,7774895187199444 | 0,2376043130765453 | 0,5586204980974966 | 0,009615384615384616 |

K = 2 e `silhouette_plateau` = [2] nas seis. `multicollinearity_warning` é falso nas seis. PC1 fica entre 0,5585 e 0,5915, abaixo do limiar de 0,60 registrado no relatório. Nomes em `kmeans.cluster_names`: “Baixa escala / Baixa produtividade” e “Alta escala / Alta produtividade”, com a ordem dos adjetivos invertida na cana (“Baixa produtividade / Baixa escala” e “Alta produtividade / Alta escala”).

DBSCAN vence Silhouette e Davies-Bouldin ao mesmo tempo em milho, café, arábica e cana. Na soja, vence só Davies-Bouldin (0,324 contra 0,620); o Silhouette do K-Means é maior (0,724 contra 0,700). No canephora, o K-Means vence as duas (Silhouette 0,811 contra 0,470; Davies-Bouldin 0,123 contra 0,538). Davies-Bouldin menor é melhor.

**Leitura crítica.** A estabilidade v3–v5 é real: os campos acima repetem a v4 e a v3. A v2, que o PDF cita, é outra partição (soja 307 municípios e Silhouette 0,699; canephora 86 e Silhouette 0,590). **Interpretação:** K = 2 com nomes de escala, e PC1 perto de 0,59 em `area_media` e `valor_medio`, descreve uma dicotomia de tamanho. Isso não demonstra zona agroecológica. O Silhouette é calculado na mesma matriz em que K é escolhido (`analysis-v5.md`). O número é otimista. Calinski-Harabasz favorece o K-Means em todas as culturas da v5 (cana 478,1 contra 116,8; milho 448,2 contra 151,9). A análise v2 já trata esse índice como enviesado para partições esféricas. Ruído do DBSCAN entre 0,8% e 3,4% indica `eps` alto no espaço padronizado.

**Limitação.** Não há holdout de K. Não há teste de estabilidade geográfica (Triângulo, Sul de Minas, Zona da Mata) nos relatórios. A coerência regional dos nomes é hipótese não testada. O Davies-Bouldin de 0,123 no canephora, com 88 municípios, não deve ser lido como partição mais confiável que a do milho (n = 850, Davies-Bouldin 0,689).

## A3. Predição (CP5)

**O que foi feito.** Cinco especificações por cultura: `linear_regression`, `ridge`, `xgboost`, `persistence` e `linear_within`. Treino com `ano <= 2019`, teste a partir de 2020 (`ml/prediction/constants.py`). A matriz tem 11 colunas: `lag_1`, `lag_2`, `lag_3`, `rolling_mean_3`, `rolling_mean_5`, `ano`, `delta_pct`, `area_plantada_lag_1`, `area_colhida_lag_1`, `rendimento_medio_lag_1`, `mun_baseline`. A persistência usa `lag_1`. `features_ml` do CP3 fica fora da matriz. A ADR 011, vigente na v6, escolhe `best_model` pelo menor `rmse_validacao` em 2018–2019, com ajuste em `ano <= 2017`. O RMSE de teste não vota. Na cadeia multi-step, área e rendimento da janela de teste ficam em 2019.

**O que os números mostram.** Modelo reportado, validação e teste na v6:

| Cultura | Reportado | RMSE validação 2018–2019 | RMSE teste | RMSE persistência no teste | R² | R² within | MAE relativo |
|---|---|---:|---:|---:|---:|---:|---:|
| Soja | ridge | 8975,91524693104 | 15066,393364257578 | 14024,093537392026 | 0,9573599625633553 | 0,33135322043612425 | 0,21100830824054997 |
| Milho | persistence | 7712,640905918786 | 10712,132855626412 | 10712,132855626412 | 0,8535948115416636 | −0,6830263314888767 | 0,25009978709306335 |
| Café | ridge | 1375,9925174247765 | 2295,4931191060423 | 2794,6973354979737 | 0,857633990927368 | −0,5212525984986831 | 0,2810310148488276 |
| Arábica | xgboost | 1798,4639040298773 | 2363,501471250032 | 2886,293043942933 | 0,8558915982397981 | −0,12302502438176255 | 0,27596015085010484 |
| Canephora | persistence | 214,1534541469666 | 354,09821172034117 | 354,09821172034117 | 0,9082689902615257 | −0,02963225809344916 | 0,27136100091547144 |
| Cana | linear_regression | 72770,01997433818 | 74526,70376957917 | 73472,34376658786 | 0,9816413740352505 | 0,12316848807902736 | 0,12758487134025895 |

No milho, o XGBoost tem `rmse` de teste 9313,346063859406, menor que o da persistência (10712,132855626412), e `rmse_validacao` 9510,665371351828, maior que o da persistência (7712,640905918786). O protocolo da v6 reporta a persistência. Na soja, o Ridge vence a validação (8975,91524693104 contra 10438,308031811748 da persistência) e perde o teste. Na cana, a regressão vence a validação (72770,01997433818 contra 77116,0967654646) e perde o teste por 1,44%. `linear_within` tem `rmse_validacao` nulo em soja, café, arábica, canephora e cana (`NaN` no JSON).

A cadeia da v6 grava `model` = `linear_regression` nas seis culturas, mesmo quando o reportado é outro. `rmse_degradation_ratio`: soja 1,7409871997688033; milho 1,1799737740198686; café 0,9461319950552136; arábica 0,8855766207380128; canephora 0,9508772941138263; cana 1,7445984918602229. Soja e cana aumentam o RMSE em cerca de 74% quando a produção prevista alimenta o lag seguinte. Café, arábica e canephora têm razão menor que 1 nessa cadeia da regressão linear.

Evolução das versões, medida nos `report.json`: a v1 não tem `r2_within`; o `r2` de todos os modelos vai de 0,7459905028817531 a 0,9817574235536082. A v2 tem `r2` de 0,7911904662106013 a 0,981757423707302 e `r2_within` de −1,6263935455679532 a −0,058402855381988195 (todos negativos). A v2 guarda 6 importâncias nos modelos ajustados; a v3 já guarda 11. A v3 e a v4 persistem 70.620 linhas e testam até 2024. A v5 e a v6 persistem 84.255 e testam até 2025. O `best_model` da v5 ainda sai do RMSE de teste (soja e cana em persistência; milho em XGBoost). A v6 troca esses três rótulos.

Importância do XGBoost de milho na v4, campo `feature_importances`: `rolling_mean_3` = 0,27779043225284056; `lag_1` = 0,17461212296498604; `rolling_mean_5` = 0,168275612668483; `lag_2` = 0,0015167719959999005. O mesmo ordenamento aparece na v6.

**Leitura crítica.** Há risco de seleção otimista se o texto escolher o modelo pelo teste e depois citar o teste. A v6 evita isso no rótulo: o teste não vota. O risco que permanece é narrativo. O R² pooled de soja (0,957) e de cana (0,982) continua alto no modelo que perde para a persistência no RMSE de teste. **Interpretação:** R² pooled alto, neste painel, descreve diferença de escala entre municípios. R² within positivo no Ridge da soja (0,331) e na regressão da cana (0,123) não significa que esses modelos sejam os melhores preditores de um passo: a persistência tem RMSE de teste menor e R² within negativo (−0,153 e −0,048). **Resultado medido:** em quatro das seis culturas o modelo reportado não reduz o RMSE de teste abaixo da persistência. Café total e arábica reduzem, e o R² within desses dois modelos reportados permanece negativo.

Não há, nos relatórios, um teste que atribua o erro de 2020–2025 a pandemia, geada ou seca. Esse mecanismo é hipótese não testada. O forward-fill da ADR 005 não mudou cobertura nem métricas da v3 para a v4 (`analysis-v4.md`). Vazamento do mesmo ano nas lags exógenas não está indicado no desenho: as colunas PAM são `*_lag_1`. A cadeia da v6 congela área e rendimento em 2019 justamente para não usar PAM observado dentro do teste.

**Limitação.** Arábica tem 1.366 linhas de treino e 2.844 de teste; canephora tem 154 e 333. O Ridge dessas séries usa menos folds do que os três pedidos (`analysis-v6.md`). `linear_regression`, `ridge` e `linear_within` produzem RMSE de teste quase idênticos em várias culturas da v4 (milho: 9806,67; 9806,67; 9806,67). Contá-los como três evidências independentes infla o experimento.

## A4. RAG (CP6)

**O que foi feito.** A ADR 007 tira o número do LLM: a pergunta numérica passa por parser e por ferramenta SQL parametrizada; a narrativa é descartada se introduzir número ou município ausente do resultado. A ADR 008 grava documentos em vários grãos. A ADR 012 mantém a resposta vetorial filtrada pelo município resolvido. `rag/config.py` define `DEFAULT_OPENAI_LLM = "gpt-4o-mini"`, `DEFAULT_GEMINI_LLM = "gemini-1.5-flash"` e `DEFAULT_EMBEDDING_MODEL = "text-embedding-3-small"`. `db/constants.py` fixa `EMBEDDING_DIM = 1536`.

**O que os números mostram.** `docs/cp6-rag/analysis-v3.md`: 6.002 documentos de MG, todos com embedding `text-embedding-3-small`, nenhum nulo. Tipos: `par` 3.498; `par_sem_producao` 1.620; `municipio` 851; `cultura_mg` 6; `cluster` 12; `glossario` 15. Pares possíveis: 853 × 6 = 5.118, soma de `par` e `par_sem_producao`.

`eval_report.json`:

| Campo | Valor |
|---|---|
| `n_golden` | 291 |
| `intent_accuracy` | 1,0 |
| `entity_f1` | 1,0 |
| `variable_accuracy` | 1,0 |
| `period_accuracy` | 1,0 |
| `tools_checked` / `tools_accuracy` | 129 / 1,0 |
| `csv_checked` / `csv_accuracy` | 26 / 1,0 |
| `retrieval_n` / `hit_at_5` | 10 / 1,0 |
| `e2e_n` / `e2e_fidelity` | 40 / 1,0 |
| `e2e_fallbacks` | 0 |
| `e2e_latency_p50_ms` | 958,8795029994799 |
| `e2e_latency_p95_ms` | 1214,139071000318 |
| `e2e_model` | gpt-4o-mini |
| `e2e_date` | 2026-10-23 |

**Leitura crítica.** No conjunto medido, a intenção, a ferramenta e a fidelidade numérica da amostra fecham. **Interpretação:** acurácia 1,00 em 291 perguntas desenhadas no próprio repositório é evidência de que o roteador cobre o gabarito, não de que cobre perguntas livres. A análise v3 declara essa circularidade e registra que 26 itens também foram conferidos no parquet do PAM. O hit@5 foi medido nas 10 perguntas de glossário, não nas 291. **Hipótese não testada:** o mesmo desempenho fora do golden set.

**Limitação.** A previsão citada pelo chat para 2025 é backtest de um passo com lags observados e treino até 2019 (ADR 006). Não é projeção para 2026. Dois municípios de MG não têm produção positiva em nenhuma das seis culturas, por isso há 851 documentos municipais e não 853.

## A5. Sistema e integração (CP8 e CP9)

**O que foi feito.** A interface é Streamlit. Há cinco páginas em `app/pages/`: `1_Dashboard.py`, `2_Analise_Municipal.py`, `3_Clusters.py`, `4_Chat_RAG.py`, `5_Mapa_de_Calor.py`. O `README.md` marca CP0–CP6 e CP8 como concluídos e CP9 como aberto. Não existe CP7. Não há diretório `api/` na árvore do repositório.

**O que os números mostram.** Os cinco objetivos do `README.md` (engenharia de dados, agrupamento, predição, RAG, plataforma) têm módulo e relatório. O objetivo geral do PDF, de plataforma integrada, tem as telas e o chat. O CP9 pede teste ponta a ponta do bruto até o chat, reprodutibilidade fechada e resultados documentados para o TCC. A análise v3 cobre pergunta, roteador, ferramenta e resposta citada. Não há, no repositório, um relatório de uma execução única que regenere v5, v6 e o `eval_report.json` a partir dos nove comandos.

**Leitura crítica.** O cluster não entra na matriz de predição. O PDF (seção 5.3.4) e o README excluem as features agregadas do CP3 para evitar vazamento. O cluster entra no RAG como documento de tipo `cluster` (12 textos) e como menção no documento de par. **Interpretação:** a narrativa clustering, predição e RAG é uma plataforma com três estudos acoplados pelos mesmos dados, não uma cadeia em que o grupo prediz a safra.

**Limitação.** `make setup` carrega o PAM e para antes de `ml.features`, `ml.clustering`, `ml.prediction` e `rag.pipeline`. Os nove comandos do capítulo 4.9 existem como módulos, e uma execução nova gera outro `run_id`. Reproduzir os números citados nesta nota exige o commit que gerou esses `run_id`, não só a lista de comandos.

# 4. Frente B

## B1. Fidelidade texto × artefatos

| Afirmação no PDF | Onde está | Valor no repositório | Fonte | Status |
|---|---|---|---|---|
| Período 2001–2024 | Resumo, linha 104; abstract, linha 132; introdução, linha 220; cap. 2, linha 271; cap. 3, linhas 324–325 | `YEAR_MIN = 2000`, `YEAR_MAX = 2025` | `etl/constants.py`; ADR 006 | incorreto |
| Período 2000–2024 | Cap. 4, linhas 408 e 508; cap. 4.6, linha 560; conclusão, linha 892 | 2000–2025 | ADR 006 | desatualizado |
| 249.300 linhas da PAM | Linhas 465, 484 e 901 | 259.272 = 1.662 × 6 × 26. 249.300 = 1.662 × 6 × 25 (2000–2024). 2001–2024 dariam 239.328, valor não encontrado | `db/constants.py`, `EXPECTED_PRODUCAO_COUNT` | desatualizado; e incoerente com o início em 2001 dentro do próprio PDF |
| 70.620 linhas de predições | Linha 583, “execução v4” | v4: `rows_persisted` 70620. v6: 84255. 70.620 = soma das linhas de teste da v4 × 5 modelos | `results-v4/report.json`; `results-v6/report.json` | OK para a v4; desatualizado como contagem vigente |
| Cerca de 9.972 linhas em `features_ml` | Linhas 531–532 | `EXPECTED_FEATURES_COUNT` = 9972 | `db/constants.py` | OK |
| Cerca de 6.858 linhas de MG com features completas | Linhas 532–533 | 6858 é `rows_persisted` do clustering v2 (3.429 pares × 2 algoritmos). A v5 persiste 6868. A contagem de `features_ml` só de MG com features completas não está nesse campo | `results-v2/report.json`; `results-v5/report.json` | incorreto |
| 1.662 municípios | Linha 481 | `EXPECTED_MUNICIPIO_COUNT` = 1662 | `db/constants.py` | OK |
| 853 municípios em MG | Linha 672 | usados + descartados = 853 em cada cultura da v2 e da v5 | `results-v5/report.json` | OK |
| Cap. 5 usa clustering v2 e predição v4 | Linhas 668–669 | Vigentes para leitura atual: clustering v5 e predição v6 | ADR 011; `docs/cp5-prediction/README.md`; `docs/index.md` | desatualizado |
| K = 2 em todas as culturas | Linha 707 | `k_selected` = 2 nas seis, v2 e v5 | ambos os `report.json` | OK |
| Tabela de Silhouette do cap. 5.2.1 | Linhas 711–718 | Reproduz a v2 arredondada a três casas (cana 0,7492828850132157; milho 0,707946791924138; soja 0,6994051142403854; canephora 0,5895051790115362; café 0,5809682725314235; arábica 0,4841894203083079). A v5 muda soja para 0,7236209736835828, cana para 0,7666991776551553, canephora para 0,8111588303760147, café para 0,5680682568126213, arábica para 0,4898215442693622; milho permanece 0,7078271795385401 | `results-v2` e `results-v5` | OK em relação à v2 citada; desatualizado em relação à v5 |
| Cobertura: soja 307 (36,0%) e canephora 86 (10,1%) | Linhas 684–689 | v2: soja 307, canephora 86. v5: soja 310 e 543 descartados; canephora 88 e 765 descartados | `results-v2`; `results-v5` | OK para a v2; desatualizado para a v5 |
| Teste 2020–2024 | Linhas 560 e 699 | v4: `test_start_year` 2020 e anos de cadeia até 2024. v6: teste 2020–2025 | `results-v4`; `results-v6`; ADR 006 | OK para a v4; desatualizado para a v6 |
| 12 features na v4 | Linhas 575–578 | 11 nomes em `FEATURE_COLUMNS`. O dicionário de importância do XGBoost de milho na v4 e na v6 tem 11 chaves | `ml/prediction/constants.py`; `feature_importances` | incorreto |
| Evolução v1 a v4 como versão final | Linhas 575 e 770–776 | Existem v5 (janela até 2025, rótulo pelo RMSE de teste) e v6 (rótulo por 2018–2019) | ADR 006; ADR 011 | desatualizado |
| R² pooled 0,87–0,98 na v1 e na v2, com R² within negativo em todas | Linhas 772–773 | v1: `r2` mínimo 0,7459905028817531; campo `r2_within` não encontrado. v2: `r2` mínimo 0,7911904662106013; todos os `r2_within` negativos, máximo −0,058402855381988195 | `results-v1`; `results-v2` | incorreto como faixa de todos os modelos; não verificável para o within da v1; OK para o sinal do within na v2 |
| Resumo: soja, milho, cana e café | Linha 106 | Seis slugs: `cafe`, `cafe_arabica`, `cafe_canephora`, `cana_de_acucar`, `milho`, `soja` | `db/constants.py` | incorreto como descrição do experimento; o cap. 4 usa as seis |
| Tabela 5.3.2 com quatro culturas; canephora excluído por 154 linhas de treino | Linhas 779–785 e 701 | A v6 reporta as seis. Canephora: `train_rows` 154, `test_rows` 333, `best_model` persistence. Arábica também está fora da tabela e está no relatório | `results-v6/report.json` | incorreto como descrição da v6; o 154 de treino permanece |
| Milho, XGBoost, RMSE 9.601, R² 0,881, R² within −0,073 | Linhas 781 | v4, XGBoost: `rmse` 9601,079376709113; `r2` 0,8869882553374001; `r2_within` −0,07265770255141746. O 0,881 aproxima o `r2` da regressão (0,8820965767737055), não o do XGBoost | `results-v4` | RMSE e within OK como arredondamento; R² pooled incorreto |
| Cana, persistência, RMSE 75.173, R² 0,978, R² within +0,106 | Linhas 782–783 | v4, persistência: `rmse` 75173,08280015422; `r2` 0,9808698864987839; `r2_within` −0,09557550919643965. O +0,106 é o `r2_within` da regressão (0,10511019667703003) | `results-v4` | RMSE OK; R² pooled e R² within incorretos para o modelo da linha |
| Soja, persistência, RMSE 12.728, R² 0,961, R² within +0,218 | Linhas 784 | v4, persistência: `rmse` 12727,738346228401; `r2` 0,9676539672250636; `r2_within` −0,2643299198950271. O 0,961 e o +0,218 são da regressão (`r2` 0,9606646926227831; `r2_within` 0,21843471748191978) | `results-v4` | RMSE OK; R² pooled e R² within incorretos para o modelo da linha |
| Café, Ridge, RMSE 2.279, R² 0,866, R² within −0,324 | Linha 785 | v4, Ridge: `rmse` 2279,100373915946; `r2` 0,8662669113449036; `r2_within` −0,3242304467993218 | `results-v4` | OK como arredondamento |
| R² within positivo em cana e soja indica que a persistência antecipa a variação intra-municipal | Linhas 789–793 | Na v4, o within positivo é da regressão, e o da persistência é negativo | `results-v4`, campos `best_model` e `r2_within` | incorreto |
| `lag_2` e `rolling_mean_3` concentram a importância no XGBoost de milho | Linhas 796–797 | `rolling_mean_3` = 0,27779043225284056; `lag_2` = 0,0015167719959999005, uma das menores | `feature_importances` da v4 | incorreto para `lag_2`; OK para `rolling_mean_3` |
| DBSCAN superou K-Means em Silhouette e Davies-Bouldin em 5 de 6 culturas | Linha 723 | Na tabela do PDF a soja empata no Silhouette (0,699) e o canephora piora (0,590 contra 0,499). A tabela do PDF não traz Davies-Bouldin do DBSCAN. Na v2, Davies-Bouldin do DBSCAN é menor nas seis; Silhouette só é maior em quatro, com empate arredondado na soja. Na v5, vitória dupla do DBSCAN em quatro culturas | PDF, linhas 711–718; `results-v2`; `results-v5` | incorreto |
| Degradação multi-step: soja +22%, cana +41% | Linha 819 | v4, `multistep_forecast`, modelo `linear_regression`: soja `rmse_degradation_ratio` 1,2232879043473093; cana 1,4057854406555472. O `best_model` da v4 nessas culturas é a persistência, e o bloco multi-step não usa esse modelo. Na v6 as razões são 1,7409871997688033 e 1,7445984918602229, de novo com `model` = `linear_regression` | `results-v4`; `results-v6` | OK como arredondamento da v4 da regressão linear; incorreto se lido como degradação do modelo selecionado; desatualizado para a v6 |
| Um documento por (município, cultura) e RAG clássico vetorial | Linhas 589–593 e 850–851 | Seis tipos, 6.002 documentos; número por ferramenta SQL | ADR 007; ADR 008; `analysis-v3.md` | desatualizado |
| Embedding `text-embedding-3-small`, 1.536 dimensões | Linhas 605–606 | Continua o padrão | `rag/config.py`; `EMBEDDING_DIM` | OK |
| Geração por `gpt-4o-mini` ou `gemini-1.5-flash` | Linha 607 | Continuam os padrões. A amostra ponta a ponta usou `gpt-4o-mini` | `rag/config.py`; `e2e_model` | OK como modelos disponíveis; a arquitetura em torno deles mudou |
| Seção 5.4 apresenta o desempenho do RAG | Linhas 824–848 | Só critérios. Números de acerto não encontrados nessa seção. Os números medidos estão em `eval_report.json` (tabela da seção A4) | `/tmp/tcc.txt`; `eval_report.json` | incorreto por omissão |
| Cap. 3.2: FastAPI e React + TypeScript | Linhas 345–347 | Interface em Streamlit. Diretório `api/` não encontrado | `app/pages/`; cap. 4.1, linhas 425–426 | desatualizado; o próprio cap. 4.1 registra a troca |
| Quatro telas | Linhas 621–632 | Cinco páginas, incluindo `5_Mapa_de_Calor.py` | `app/pages/`; README, CP8 | desatualizado |
| Checkpoints CP0 a CP8 | Linha 391 | CP0–CP6 e CP8 concluídos no README; CP7 não existe; CP9 aberto. O PDF menciona CP9 nas linhas 864 e 949 como finalização | `README.md` | incorreto quanto ao intervalo e quanto ao CP7 |
| Nove comandos reproduzem o sistema | Linhas 653–661 | Os módulos existem. Faltam venv, dependências e `.env`. `make setup` não executa features, clustering, predição nem RAG | `Makefile`; README, bloco de setup | parcialmente verificável: a sequência de módulos segue válida; a receita não fixa o `run_id` da v6 |
| Resumo: XGBoost e regressão linear; “resultados esperados” | Linhas 111 e 114; abstract, linhas 138 e 141 | Cinco modelos na v6; resultados já gravados nos `report.json` | `MODELS` em `ml/prediction/constants.py` | desatualizado |

## B2. Feedback do orientador ainda pendente

Os cinco comentários continuam visíveis no corpo do PDF. Nenhum foi absorvido pelos capítulos 1 a 3.

**Capítulo 1.** Comentário nas linhas 256–257 e, no sumário, nas linhas 152–153: citar as perguntas que o sistema responde. O capítulo 1 não lista perguntas. O capítulo 4.7 (linhas 611–614) lista quatro exemplos, ainda com “previsão de milho para 2024”. Falta recolocar, na introdução, o que o sistema responde hoje e o que recusa. O conteúdo está em `docs/cp6-rag/analysis-v3.md` (ferramentas numéricas, glossário, recusa de ano futuro) e no golden set de 291 perguntas descrito por `n_golden`.

**Capítulo 2.** Comentário nas linhas 317–319 e no sumário, linhas 155–157: o referencial não cita literatura no corpo. O capítulo 2 nomeia K-Means, DBSCAN, Silhouette, Davies-Bouldin, regressão, XGBoost, MAE, RMSE, R², LlamaIndex e pgvector sem autor e sem ano. Falta a citação no parágrafo e a entrada correspondente no capítulo 7. O repositório não substitui essa bibliografia. A única obra de RAG já listada no PDF é Lewis e outros, arXiv 2005.11401 (linhas 1000–1002), e ela não é chamada no capítulo 2.

**Capítulo 3.1.** Comentário nas linhas 331–332: indicar referências e dizer quais dados serão trabalhados. O texto cita a PAM e quatro culturas, sem tabela SIDRA, sem as cinco variáveis, sem sentinelas e sem o par de anos coerente com o código. Falta um parágrafo de recorte. O conteúdo está no `README.md` (Sudeste, 2000–2025, seis culturas, área plantada, área colhida, produção, rendimento médio, valor) e em `etl/constants.py`.

**Capítulo 3.2.** Comentário nas linhas 348–349: detalhar o que cada tecnologia faz. O capítulo 3.2 é uma lista, e ainda descreve FastAPI e React. O capítulo 4.1 explica a troca pelo Streamlit, sem reescrever o 3.2. Falta, para cada item, a função no fluxo: Polars ou Pandas na transformação, PostgreSQL na carga, scikit-learn e XGBoost no ajuste, LlamaIndex na orquestração que sobrou, Streamlit nas cinco telas. O mapa está no `README.md`, seção de arquitetura, e nas ADRs 007, 008 e 012 para o que o RAG deixou de ser.

**Capítulo 3.3.** Comentário nas linhas 377–380: o texto está simplificado demais para ser replicável. As quatro subseções nomeiam etapas e não fixam anos de corte, regra de K, grade do DBSCAN, lista de modelos, fórmula do R² within nem o caminho numérico do RAG. Esse detalhe está no capítulo 4, com números velhos, e nos arquivos `docs/cp5-prediction/README.md`, ADR 011, `ml/features/compute.py` e `docs/cp6-rag/analysis-v3.md`. Falta trazer o protocolo para o capítulo 3 e deixar o capítulo 4 para a implementação.

## B3. Qualidade acadêmica do texto

### Referencial teórico

O capítulo 7 lista cinco obras: ABNT NBR 14724 (2011), Géron (2021), IBGE PAM (2024), Lewis e outros (2020) e o guia de normalização do IFTM (2024). Nenhuma delas é chamada no corpo com autor e ano. Géron e Lewis ainda carregam notas de rascunho entre parênteses (linhas 991–992 e 1002). O Censo Agropecuário (IBGE, 2017), citado na linha 747, não está no capítulo 7.

Tópicos que o texto usa e que precisam de fonte, com o tipo de documento. Onde um autor é nomeado, a obra precisa ser verificada por quem assina o TCC. Esta nota não confirma edição, página nem ficha catalográfica.

- K-Means: artigo ou livro-texto do algoritmo de particionamento (verificar MacQueen).
- DBSCAN: artigo do algoritmo de densidade (verificar Ester e outros).
- Silhouette: artigo do índice (verificar Rousseeuw).
- Davies-Bouldin: artigo do índice (verificar Davies e Bouldin).
- XGBoost: artigo do método (verificar Chen e Guestrin).
- Ridge: texto de regressão regularizada (verificar Hoerl e Kennard).
- Séries agrícolas e autocorrelação: manual da PAM/SIDRA do IBGE e um texto de previsão agrícola com baseline ingênuo. A página genérica `https://www.ibge.gov.br` do PDF não identifica a tabela 5457.
- RAG: a entrada de Lewis e outros já está na lista; falta citá-la no capítulo 2 e separar o desenho híbrido deste trabalho do RAG só vetorial daquele artigo.
- Embeddings e busca aproximada: documentação do modelo de embedding usado e texto do índice HNSW (verificar Malkov e Yashunin).
- Avaliação de RAG: texto de métricas de fidelidade e de conjunto de teste (verificar a linha RAGAS, ou equivalente). O `eval_report.json` é evidência empírica, não fundamentação.
- Validação temporal e R² within em painel: texto de painel ou de validação fora do tempo (verificar um manual de econometria de painel). O código mede o índice; o texto precisa dizer a definição com fonte.

### Resíduos de redação

- “(Sugestão de fonte externa confiável e recente para fundamentar ML)” após Géron, linhas 991–992.
- “(Fonte seminal e recente para o conceito de RAG)” após Lewis, linha 1002.
- Parênteses vazios na introdução, linhas 236–238: “PAM/IBGE ( )” e “RAG ( )”.
- “Figura — Fluxo de consulta RAG”, linha 590, sem número. A Figura 1, linha 404, tem número.
- “2 REFERENCIAL TEÓRICA”, linha 258.
- “Prof. Dr. Nome Completo, IFTM (Prof. Convidado)”, linhas 88 e 94.
- Censo Agropecuário (IBGE, 2017) na linha 747, ausente das referências.

### Estrutura

O capítulo 3 e o capítulo 4 cobrem o mesmo percurso: dado, cluster, predição, RAG e interface. O capítulo 4, linha 385, diz que o 3 é o desenho e o 4 é a implementação. Na prática, o 3 ainda descreve uma stack abandonada e o 4 descreve o sistema com números da v2 e da v4. Os dois ficam incompletos por motivos diferentes.

A pergunta de pesquisa está nas linhas 224–230: como aprendizado de máquina e RAG podem contribuir para a análise dos dados agrícolas municipais, com a hipótese de que o clustering segmenta perfis e isso possibilita previsão e consulta. A seção 5.6 (linha 868) e a conclusão respondem “confirmam parcialmente”. Não há, no capítulo 6, uma subseção que retome a pergunta com a frase da introdução e a responda em um parágrafo só.

Lista de objetivos específicos no capítulo 1: não encontrada. O `README.md` tem uma tabela de cinco objetivos. A conclusão 6.1 responde um objetivo geral narrado nas linhas 895–898, com uma lista do que foi construído. Sem a lista no capítulo 1, a conclusão não fecha objetivos que o texto tenha enumerado.

### Tom

Trechos promocionais sem medição de uso ou de comparação com outro sistema:

- “nova abordagem tecnológica”, linha 118;
- “democratização do acesso a tecnologias de Inteligência Artificial”, linha 248;
- “o chat RAG democratiza o acesso”, linha 859;
- “democratizando o acesso a insights antes restritos a analistas”, linhas 930–931.

Não há, nos relatórios, número de usuários, teste com produtor ou comparação com o SIDRA na mão. A frase é hipótese não testada apresentada como contribuição.

# 5. Análise transversal

## Uma narrativa ou três trabalhos

Há um fluxo de dados único: PAM, ETL, PostgreSQL, features, e então dois ramos. O clustering consome as seis features agregadas. A predição consome lags da produção e lags PAM, e exclui `features_ml`. O RAG lê os dois produtos e o PAM, por SQL e por documento. O cluster entra no RAG: 12 documentos de tipo `cluster` e a menção do grupo no documento de par (`analysis-v3.md`). O cluster não entra na predição. Nenhuma coluna de `FEATURE_COLUMNS` é rótulo de cluster.

**Interpretação:** o TCC é um sistema com três estudos. A integração demonstrada é de engenharia (as cinco telas leem as mesmas tabelas). A integração científica, no sentido de o perfil de cluster melhorar a previsão, não foi medida. Hipótese não testada: incluir o rótulo de cluster na regressão reduziria o RMSE.

## Veredito sobre a hipótese

A hipótese do PDF (linhas 227–230) e a do `README.md` dizem que municípios mineiros podem ser agrupados em perfis distintos a partir da série histórica, permitindo previsões e consultas em linguagem natural.

**Resultado medido.**

- Há partição: K = 2 nas seis culturas, Silhouette de 0,490 a 0,811 na v5, nomes de escala.
- Há previsão de um ano, com protocolo temporal. O modelo reportado reduz o RMSE de teste frente à persistência no café total (0,1786255026800534) e no arábica (0,18112906927105404). Não reduz na soja (−0,07432208178635566) nem na cana (−0,014350433767852463). Em milho e canephora o reportado é a persistência.
- Há consulta com citação no golden set: fidelidade 1,0 em `e2e_n` = 40, em 2026-10-23.

**Interpretação.** “Confirma parcialmente” é justo se a hipótese for de viabilidade: o sistema agrupa, prevê um passo e responde o conjunto que foi escrito para ele. É generoso se a hipótese for científica, no sentido de perfis agronômicos e de modelos que superem o ano anterior. A partição vigente é dicotomia de escala. O sinal de R² within positivo está nas culturas em que o modelo reportado perde a persistência no teste. A seção 5.6 do PDF já admite escala, baseline e cobertura desigual. A conclusão, linha 912, volta a falar em “sinal preditivo real” em cana e soja. Essa segunda frase não sobrevive à v4 nem à v6.

## Contribuição científica e contribuição de engenharia

Das quatro contribuições da seção 6.2:

- O pipeline reproduzível, com código, testes e ADRs, é contribuição de engenharia sustentada pelo repositório. Sustenta-se.
- A evidência de que o R² pooled superestima e de que o R² within é o indicador adequado fica pela metade. O código calcula os dois, e a v2 mostra within negativo com pooled alto. Usar o within positivo da regressão como prova de desempenho do modelo selecionado não se sustenta, porque esse não é o `best_model` da v4 e, na v6, o within positivo convive com perda no RMSE de teste.
- A abordagem integrada que “democratiza” o acesso não tem medição. Sustenta-se o fato de haver chat com citação. Não se sustenta o efeito social.
- O versionamento de experimentos e as análises críticas sustentam uma contribuição de método de trabalho. As inconsistências listadas no início desta nota mostram o limite: a análise v2 e a análise v4 também repetem frases mais fortes do que as suas tabelas.

## Ameaças à validade e o que a banca deve atacar

O capítulo 6.3 cita fonte única, K = 2, cobertura desigual, horizonte curto, API externa e CP9 aberto. Isso é necessário e insuficiente.

- **Validade interna.** O Silhouette e o K saem da mesma matriz. O `best_model` da v6 é escolhido em 2018–2019, e qualquer tabela que misture RMSE de um modelo com R² de outro, como a 5.3.2, quebra a ligação entre rótulo e métrica. A cadeia multi-step avalia `linear_regression`, não o modelo reportado. O forward-fill não criou histórico onde nunca houve observação.
- **Validade externa.** O recorte analítico é MG. Soja usa 310 de 853 municípios; canephora, 88. O Sudeste está no banco e não está nos relatórios de cluster e de predição. O dado de 2025 pode ser revisto pelo IBGE (ADR 006). Choques de 2020–2025 não estão modelados.
- **Validade de construto.** “Perfil produtivo” está operacionalizado como escala (`area_media`, `valor_medio`, volatilidade absoluta). “Sinal preditivo real” está operacionalizado com o R² within de um modelo que não foi o selecionado. “RAG clássico” não é mais o construto do código. O golden set foi escrito no mesmo repositório que o parser.
- **Validade estatística.** Seis culturas e cinco especificações, sem correção de multiplicidade. Três especificações lineares quase coincidem. Canephora tem 154 linhas de treino. O hit@5 tem n = 10. O Davies-Bouldin muito baixo no canephora acompanha n = 88.

O que a banca pode atacar com o material já público: a tabela 5.3.2, a frase das cinco de seis culturas, o resumo no futuro, a ausência de resultados na seção 5.4, o capítulo 2 sem citação, e a pergunta sobre por que o cluster não entra na regressão.

# 6. Pontos fortes

1. A validação temporal está no código: treino até 2019, teste a partir de 2020, sem embaralhar o tempo, e a v6 tira o voto do RMSE de teste (ADR 011).
2. A persistência está no conjunto de modelos e, na v6, é o modelo reportado quando vence a validação. O repositório não esconde o baseline.
3. As versões antigas permanecem em `docs/**/results-v*/`. Dá para mostrar o que mudou da v2 para a v5 e da v4 para a v6 sem reescrever o passado.
4. O código separa R² pooled e R² within, e a documentação da v2 registra within negativo em todos os modelos daquele arquivo.
5. O RAG numérico passa por ferramenta SQL e por verificador. No `eval_report.json`, `e2e_fidelity` = 1,0 e `e2e_fallbacks` = 0 na amostra de 40, com 26 perguntas também conferidas no parquet.

# 7. Pontos fracos e riscos

Gravidade decrescente. A mitigação cabe na redação e na documentação. Não exige modelo novo, clima ou outra fonte além da PAM.

1. **Grave.** A tabela 5.3.2 e a conclusão atribuem R² within positivo à persistência e, na conclusão, aos modelos. Mitigação: refazer a tabela com uma linha por modelo, a partir de `results-v6/report.json`, e escrever que o ganho sobre a persistência é positivo só em café total e arábica no teste.
2. **Grave.** O capítulo 5 cita v2 e v4, e o resumo ainda está no futuro e em 2001–2024. Mitigação: declarar v5 e v6 como leitura atual, manter v2 e v4 como histórico, e alinhar o período a `YEAR_MIN` e `YEAR_MAX`.
3. **Grave.** A seção 5.4 não tem resultado, e o referencial não cita. Mitigação: transcrever a tabela do `eval_report.json`, com a limitação do golden set já escrita em `analysis-v3.md`, e citar no corpo as obras que permanecerem no capítulo 7.
4. **Alto.** A frase do DBSCAN em cinco de seis culturas contradiz a tabela do PDF e a v5. Mitigação: substituir pela contagem da v5 (vitória dupla em quatro culturas) e explicar que Davies-Bouldin menor é melhor.
5. **Alto.** Os capítulos 3 e 4 se sobrepõem, e o 3.2 ainda descreve React e FastAPI. Mitigação: o 3 fica com o protocolo vigente; o 4 fica com módulos, cinco telas e a sequência de execução. Apagar a stack que o 4.1 já abandonou.
6. **Médio.** Os 6.858 estão identificados como `features_ml` de MG. Mitigação: dizer 9.972 em `features_ml` e 6.868 linhas persistidas em `clusters` na v5.
7. **Médio.** O CP9 está aberto e o README da raiz ainda aponta a predição para a v5. Mitigação: um parágrafo de reprodutibilidade que fixe os `run_id` citados e alinhe o README ao `docs/cp5-prediction/README.md`. Fechar o CP9 com teste novo é trabalho de implementação; para o texto, basta não tratar o CP9 como concluído.
8. **Médio.** Tom de democratização e de abordagem nova, sem usuário medido. Mitigação: trocar por o que foi medido (citação, fidelidade na amostra, telas).

# 8. Perguntas prováveis da banca

1. **Por que 2000–2025, se o resumo diz 2001–2024?** O código em `etl/constants.py` usa 2000 e 2025. 259.272 linhas são 1.662 municípios × 6 culturas × 26 anos (`EXPECTED_PRODUCAO_COUNT`). O 249.300 do PDF é a conta com 25 anos.
2. **O que é um perfil, se K é 2 e o nome é escala?** Na v5, `k_selected` = 2 e `cluster_names` opõe baixa escala e baixa produtividade a alta escala e alta produtividade. PC1 vai de 0,5585 a 0,5915. A partição descreve tamanho.
3. **O Silhouette de 0,81 no canephora não é o melhor resultado?** O campo é 0,8111588303760147, com `municipios_used` = 88 e `coverage_warning` verdadeiro. Milho, com 850 municípios, tem Silhouette 0,7078271795385401. O índice não corrige a cobertura.
4. **O DBSCAN não ganhou em cinco culturas?** Na v5, ganha Silhouette e Davies-Bouldin juntos em milho, café, arábica e cana. Na soja ganha só Davies-Bouldin. No canephora perde os dois. Na v2 a soja empata no Silhouette arredondado a três casas.
5. **Por que o Silhouette não foi calculado fora da amostra?** `analysis-v5.md` registra que K e Silhouette saem da mesma matriz. Holdout de K: não encontrado.
6. **Qual modelo prever soja em 2024?** Na v6 o reportado é Ridge, com `rmse` de teste 15066,393364257578, pior que a persistência (14024,093537392026). O rótulo vem de `rmse_validacao` = 8975,91524693104, menor que o da persistência na validação (10438,308031811748).
7. **Onde está o sinal preditivo de cana e soja?** Na v4, o `r2_within` da persistência é −0,0956 (cana) e −0,2643 (soja). O valor positivo da tabela do PDF é o da regressão linear. Na v6, a regressão da cana e o Ridge da soja têm within positivo e RMSE de teste pior que a persistência.
8. **Por que o milho deixou de ser XGBoost?** Na v5, o XGBoost tinha o menor RMSE de teste. Na v6, a persistência tem `rmse_validacao` 7712,640905918786 e o XGBoost tem 9510,665371351828. O teste do XGBoost (9313,346063859406) continua menor que o da persistência (10712,132855626412) e não escolhe o rótulo.
9. **Doze features ou onze?** `FEATURE_COLUMNS` tem 11 nomes. O dicionário de importância do XGBoost de milho tem 11 chaves. `lag_2` vale 0,0015; `rolling_mean_3` vale 0,278.
10. **Por que o R² pooled passa de 0,95 e o erro ainda perde para o ano anterior?** Soja, Ridge, v6: `r2` = 0,9573599625633553 e ganho de RMSE −7,43% contra a persistência. O pooled acompanha o nível do município. O within da persistência nessa cultura é −0,15343607717835783.
11. **A cadeia de vários anos presta?** Na v6, `rmse_degradation_ratio` da regressão linear é 1,741 na soja e 1,745 na cana. O bloco grava `model` = `linear_regression`, não o `best_model`. Os +22% e +41% do PDF são a v4 desse mesmo modelo (razões 1,223 e 1,406).
12. **O canephora foi excluído?** Não na v6. `train_rows` = 154, `test_rows` = 333, `best_model` = persistence, R² within = −0,02963225809344916. A amostra pequena é a limitação; a omissão na tabela é do PDF.
13. **O RAG alucina número?** Na amostra, `e2e_fidelity` = 1,0, `e2e_n` = 40, `e2e_fallbacks` = 0, modelo `gpt-4o-mini`, data 2026-10-23. Fora dessa amostra: não medido.
14. **O hit@5 de 1,0 vale para o chat inteiro?** `retrieval_n` = 10 e `hit_at_5` = 1,0. A análise v3 restringe esse hit às perguntas de glossário.
15. **Quem escreveu o gabarito?** A análise v3 diz que o SQL do golden set foi escrito neste repositório. 26 itens (`csv_checked`) também foram conferidos no parquet. A circularidade diminui nesse subconjunto e não desaparece.
16. **Onde o cluster muda a previsão?** Em lugar nenhum da matriz. `FEATURE_COLUMNS` não tem rótulo de cluster. O cluster aparece em 12 documentos RAG e no texto do par município–cultura.
17. **Por que não há CP7, e o CP9 fechou?** O README não define CP7. O CP9 está em aberto. O PDF diz “CP0 a CP8” na linha 391 e admite CP9 inacabado nas linhas 864 e 949.
18. **Dá para reproduzir os números da defesa com os nove comandos?** Os módulos existem. Uma execução nova gera outro `run_id`. Os números desta defesa estão nos arquivos da v5 (`bb80da1c-965e-4fa3-a3d3-7d16d298a1c9`) e da v6 (`d40ad180-f683-4b61-b186-036987aa9bd2`).
19. **2025 é dado fechado?** A ADR 006 trata 2025 como possivelmente preliminar. O teste da v6 inclui esse ano. Separar 2020–2024 de 2025 no mesmo relatório: não encontrado como tabela pronta.
20. **Qual a contribuição que sobra se a persistência ganha?** Sobram o pipeline auditável, a demonstração de que o R² pooled engana neste painel, o baseline explícito e o chat que devolve número pela ferramenta SQL. Não sobra, com estes dados, a tese de que o XGBoost é o preditor da safra mineira.

# 9. Plano de revisão do texto

Bloqueante antes de reenviar ao orientador: período, contagens, tabela de predição, frase do DBSCAN, resultados do RAG, resumo no presente, os cinco comentários do orientador e citação no corpo. Polimento: tom, figura sem número, nome da banca, título do capítulo 2.

**Resumo e abstract.** Reescrever no passado, com 2000–2025, seis culturas, cinco modelos e o veredito parcial. Origem: `etl/constants.py`, `db/constants.py`, tabela da seção 2 desta nota. Tirar “resultados esperados” e “nova abordagem”.

**Capítulo 1.** Inserir a pergunta, a hipótese e os cinco objetivos que hoje estão só no `README.md`. Inserir quatro perguntas que o sistema responde e uma que recusa (ano posterior a 2025), a partir de `docs/cp6-rag/analysis-v3.md`. Fechar os parênteses vazios das linhas 236–238 com a citação da PAM que for verificada. Trocar “democratização” por acesso via chat, sem número de usuários.

**Capítulo 2.** Um parágrafo por técnica, com citação. Manter Lewis, já listado, e chamá-lo no texto. Para K-Means, DBSCAN, Silhouette, Davies-Bouldin, XGBoost, Ridge, HNSW e painel, usar fonte verificada pelo autor. Não aproveitar as notas “(Sugestão de fonte…)”.

**Capítulo 3.** Substituir 2001–2024 pelo recorte da ADR 006. A seção 3.1 ganha tabela SIDRA 5457, cinco variáveis, sentinelas e seis culturas (`README.md`, `etl/constants.py`). A seção 3.2 descreve a função de cada tecnologia vigente e apaga FastAPI e React, ou os move para uma frase de desenho abandonado, já escrita nas linhas 425–426. A seção 3.3 incorpora o protocolo: K de 2 a 10, ruído máximo de 15%, treino até 2019, teste 2020–2025, `best_model` por `rmse_validacao` (ADR 011), RAG híbrido (ADRs 007, 008 e 012).

**Capítulo 4.** Trocar 249.300 por 259.272 e 2000–2024 por 2000–2025. Dizer 9.972 em `features_ml` e 6.868 em `clusters` na v5, não 6.858 como features de MG. Trocar “12 variáveis” pela lista de 11 em `docs/cp5-prediction/README.md`. Incluir a quinta tela, `app/pages/5_Mapa_de_Calor.py`. Numerar a figura do RAG. Na seção 4.9, manter os nove comandos e acrescentar o que o `Makefile` não faz, mais os `run_id` da v5 e da v6. Registrar que não há pasta `api/`.

**Capítulo 5.** Abrir com a frase de qual versão é a leitura atual (v5 e v6) e qual fica como histórico (v2 e v4). Substituir a tabela de cobertura pelos `municipios_used` da v5. Substituir a tabela de Silhouette pelos campos da seção A2, com Davies-Bouldin dos dois algoritmos. Apagar “cinco de seis”. Refazer a seção 5.3.2 com as seis culturas e os cinco modelos, a partir de `results-v6/report.json`, incluindo `rmse_validacao`, `rmse`, `r2_within` e o ganho sobre a persistência. Corrigir a importância do milho: `rolling_mean_3`, não `lag_2`. Trocar +22% e +41% pelas razões da v6 e dizer que o bloco multi-step é da regressão linear. A seção 5.4 deixa de ser só critério e passa a tabela do `eval_report.json`, com a limitação do golden set copiada de `analysis-v3.md`.

**Capítulo 6.** Responder a pergunta em um parágrafo. Ligar cada objetivo, agora enumerado no capítulo 1, a um artefato. Retirar “sinal preditivo real” em cana e soja, ou restringi-lo ao `r2_within` do modelo nomeado, ao lado do ganho negativo de RMSE. Na seção 6.2, manter pipeline e versionamento; qualificar o R² within; retirar “democratizando”. Na seção 6.3, acrescentar Silhouette in-sample, protocolo da ADR 011, golden set interno, 2025 preliminar e ausência do cluster na predição. Trabalhos futuros que pedem clima ou outra fonte ficam de fora do escopo deste repositório; ARIMA e Prophet podem permanecer como ideia não executada.

**Capítulo 7.** Apagar as notas de rascunho. Incluir o Censo Agropecuário só depois de conferir ano e veículo. Cada obra nova precisa aparecer no corpo.

# 10. Lacunas de evidência

Medir ou documentar antes da defesa, sem implementar modelo novo e sem integrar outra fonte:

- Tabela pronta, no relatório já existente, que separe o teste 2020–2024 do ano 2025. O JSON da v6 não traz esse recorte como campo. Sem isso, a banca não vê o efeito do ano preliminar.
- Estabilidade geográfica dos clusters (coincidência com Triângulo, Sul de Minas ou Zona da Mata). Não encontrada nos `report.json`.
- Seleção de K em amostra diferente daquela em que o Silhouette é calculado. Não encontrada.
- Desempenho do RAG em perguntas que não estão no golden set de 291. Não encontrado.
- Uso da interface: sessão, tarefa concluída, ou pelo menos um roteiro de cinco telas executado e anotado. Não encontrado. O CP9 continua aberto no `README.md`.
- Conferência de homonímia municipal sob a chave nome e UF. O risco está declarado; a contagem de colisões não está.
- Alinhamento do `README.md` da raiz, que ainda cita `results-v5` como arquivo do CP5, com a ADR 011. É documentação, não experimento.

Hipótese que esta nota não testa: que um texto corrigido com estes artefatos baste para a banca aceitar a contribuição preditiva além da persistência. Os números da v6, nas quatro culturas em que não há ganho de RMSE, não fornecem essa aceitação.

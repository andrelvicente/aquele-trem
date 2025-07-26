### **P0: Resolvendo a Incerteza Climática**

#### **Para o Agricultor Familiar: Ações de Baixo Custo**
* **Índice de Estresse Hídrico ($IEH$)**
    * **Cenário:** Em uma pequena plantação de feijão em Minas Gerais, a plataforma detecta um $IEH$ de 0.6 em novembro, indicando umidade abaixo do ideal.
    * **Exemplo Prático:** A plataforma envia um aviso simples: *"Atenção! A umidade do solo está baixa para o feijão. Se a chuva não vier em 3 dias, considere a irrigação manual ou o uso de palhada para reter a umidade. O estresse hídrico agora pode reduzir em até 20% sua produção."*
* **Janela de Plantio Otimizada**
    * **Cenário:** Um agricultor familiar quer plantar milho para a próxima safra.
    * **Exemplo Prático:** A plataforma exibe: *"A melhor época para plantar milho na sua região é entre 15 de setembro e 10 de outubro. Dados históricos mostram que plantar nesse período diminui o risco de veranico e aumenta em 10% a chance de uma colheita mais farta."*

#### **Para o Cientista da Área: Acesso a Dados e Métricas**
* **Índice de Estresse Hídrico ($IEH$)**
    * **Cenário:** Um pesquisador na Embrapa está estudando a resiliência de cultivares de café.
    * **Exemplo Prático:** A plataforma oferece uma API para o pesquisador extrair séries históricas do $IEH$ diário por município, permitindo correlacionar os dados com a produtividade final e o comportamento genético das plantas sob estresse hídrico. A plataforma também disponibiliza o código-fonte do cálculo do $IEH$.
* **Janela de Plantio Otimizada**
    * **Cenário:** Um cientista de dados no IBGE está desenvolvendo modelos de previsão de safra.
    * **Exemplo Prático:** A plataforma disponibiliza os datasets agregados da camada Gold, contendo o período de plantio ideal por cultura e município, junto com as métricas de validação usadas para chegar a essa conclusão. O cientista pode usar esses dados para refinar seus próprios modelos.

---

### **P1: Integrando a Dimensão de Mercado**

#### **Para o Agricultor Familiar: Estratégias de Venda**
* **Análise de Variação de Preço por Região**
    * **Cenário:** Um produtor de hortaliças precisa vender 100 quilos de alface.
    * **Exemplo Prático:** A plataforma mostra os preços de atacado na CEASA mais próxima e em outras duas, a 200 km de distância. O produtor pode ver: *"Preço em Belo Horizonte: R$ 3,50/kg. Preço em Juiz de Fora: R$ 4,00/kg. Com um frete de R$ 0,30/kg para Juiz de Fora, seu lucro pode ser 14% maior. Sugerimos tentar a venda lá."*
* **Índice de Correlação Preço-Produtividade**
    * **Cenário:** O produtor de milho está com a colheita pronta. A plataforma detecta uma safra recorde na região.
    * **Exemplo Prático:** A plataforma avisa: *"Atenção! A produção de milho na sua microrregião está 20% acima da média. Historicamente, isso causa uma queda de 5-10% nos preços após a colheita. Recomendamos guardar parte da produção em armazém por 2-3 meses para negociar em um momento de maior valorização."*

#### **Para o Cientista da Área: Acesso a Padrões de Mercado**
* **Análise de Variação de Preço por Região**
    * **Cenário:** Um economista da CONAB está estudando a formação de preços no atacado.
    * **Exemplo Prático:** A plataforma fornece acesso a um painel de BI com dados históricos de preço por CEASA e produto, permitindo que o economista identifique padrões de sazonalidade e anomalias de preço em diferentes regiões.
* **Índice de Correlação Preço-Produtividade**
    * **Cenário:** Um cientista da área econômica está analisando o impacto de eventos climáticos no mercado de commodities.
    * **Exemplo Prático:** A plataforma expõe um dataset na camada Gold que cruza dados de clima (chuva, geada) com a produtividade e o preço. Isso permite que o cientista construa modelos econométricos para isolar o impacto climático sobre o preço final.

---

### **P2: Predição e Inteligência**

#### **Para o Agricultor Familiar: Inteligência Proativa**
* **Previsão de Produtividade Agrícola**
    * **Cenário:** O produtor está na metade do ciclo da soja.
    * **Exemplo Prático:** A plataforma envia um aviso: *"Com base nas condições climáticas dos últimos 30 dias, nossos modelos preveem uma produtividade de 48 sacas/ha na sua fazenda, 5% abaixo do seu recorde histórico. Isso pode impactar sua receita em R$ 1.500. Considere negociar o preço com antecedência para se proteger."*
* **Sistema de Recomendação**
    * **Cenário:** O produtor quer planejar o próximo plantio.
    * **Exemplo Prático:** A plataforma usa dados de clima, solo e mercado para sugerir: *"Analisando a rentabilidade histórica, o risco climático e a demanda local, a cultura do alho pode ser 20% mais rentável para a próxima safra do que a do milho na sua propriedade. Queremos te ajudar a encontrar as sementes e o mercado."*

#### **Para o Cientista da Área: Modelos e Metadados**
* **Previsão de Produtividade Agrícola**
    * **Cenário:** Um pesquisador quer validar um novo modelo de previsão de safra.
    * **Exemplo Prático:** A plataforma disponibiliza os datasets de treinamento dos modelos de Machine Learning, os metadados dos experimentos (como a acurácia, as variáveis de entrada e o algoritmo usado), e permite que o pesquisador use a mesma base para testar seu próprio modelo.
* **Sistema de Recomendação**
    * **Cenário:** Um cientista está investigando o impacto das mudanças climáticas em diferentes culturas.
    * **Exemplo Prático:** A plataforma fornece acesso a um repositório de modelos treinados para diferentes culturas e cenários. O cientista pode usar esses modelos como base para suas pesquisas, alterando as variáveis de entrada para simular cenários de aquecimento global e entender quais culturas se tornarão inviáveis em quais regiões.
### **Visão de Projeto: Aquele Trem**

#### **Ao Final do P0: Resolvendo a Incerteza Climática**

**Objetivo:** Oferecer ao produtor uma ferramenta para tomar decisões sobre plantio e irrigação com base em dados.

**Requisitos Funcionais (P0):**
* **RF1.1:** Ingestão de dados meteorológicos diários do INMET e BDMEP.
* **RF1.2:** Ingestão de dados de produção agrícola anual do IBGE (PAM).
* **RF1.3:** Ingestão de dados de zoneamento agrícola do ZARC/MAPA.
* **RF1.4:** Cálculo e exibição do IEH e da Janela de Plantio Otimizada.
* **RF1.5:** Dashboard com mapa de calor e calendário para visualização dos indicadores.

**Requisitos Não Funcionais (P0):**
* **RNF1.1 - Resiliência e Durabilidade:** A arquitetura do Data Lake (Camada Bronze) deve garantir a imutabilidade dos dados brutos com uma durabilidade mínima de 99,999999999%.
* **RNF1.2 - Escala:** A arquitetura deve ser capaz de processar um volume inicial de até 1 TB de dados brutos por mês, com capacidade de crescimento.
* **RNF1.3 - Disponibilidade:** O dashboard de visualização deve ter uma disponibilidade de 99% do tempo.
* **RNF1.4 - Performance de Consulta:** As consultas no dashboard do MVP devem carregar em no máximo **5 segundos**.
* **RNF1.5 - Segurança:** A plataforma deve garantir a segurança dos dados em repouso e em trânsito, com acesso restrito, autenticação e autorização.

---

#### **Ao Final do P1: Integrando a Dimensão de Mercado**

**Objetivo:** Expandir a plataforma para incluir a dimensão econômica, ajudando o produtor a otimizar a comercialização de sua produção.

**Requisitos Funcionais (P1):**
* **RF2.1:** Ingestão de dados diários de preços de mercado da CONAB e CEASA.
* **RF2.2:** Ingestão de dados meteorológicos adicionais do CPTEC/INPE.
* **RF2.3:** Cálculo e exibição da Análise de Variação de Preço por Região e do Índice de Correlação Preço-Produtividade.
* **RF2.4:** Dashboard com gráficos de série temporal e análises de mercado.
* **RF2.5:** Simulação de cenários de rentabilidade.

**Requisitos Não Funcionais (P1):**
* **RNF2.1 - Escala:** A arquitetura de processamento (Camada Silver) deve ser capaz de lidar com um volume de dados de até **5 TB por mês**.
* **RNF2.2 - Latência de Ingestão:** A latência entre a disponibilização de dados de preço nas fontes e sua exibição na plataforma (quase em tempo real) deve ser de no máximo **30 minutos**.
* **RNF2.3 - Tolerância a Falhas:** O sistema deve ter mecanismos automatizados para reprocessar dados em caso de falhas nas fontes originais ou nos pipelines.
* **RNF2.4 - Acurácia dos Dados:** A taxa de erro de dados processados na Camada Silver deve ser inferior a **1%**, garantindo a confiabilidade dos indicadores de mercado.
---

#### **Ao Final do P2: A Era da Predição e Inteligência Artificial**

**Objetivo:** Transformar a plataforma em uma consultora digital, utilizando modelos preditivos para fornecer insights proativos e estratégicos.

**Requisitos Funcionais (P2):**
* **RF3.1:** Implementação de modelos de Machine Learning para prever a produtividade agrícola.
* **RF3.2:** Implementação de modelos preditivos para estimar preços de mercado futuros.
* **RF3.3:** Sistema de recomendação para as melhores culturas e práticas de plantio.
* **RF3.4:** Análise de risco econômico e simulação de rentabilidade futura.
* **RF3.5:** Alertas preditivos e proativos baseados nas previsões dos modelos.

**Requisitos Não Funcionais (P2):**
* **RNF3.1 - Arquitetura de Machine Learning:** Deve ser criado um pipeline de MLOps (Machine Learning Operations) para o ciclo de vida dos modelos (treinamento, implantação, monitoramento).
* **RNF3.2 - Performance Preditiva:** Os modelos preditivos devem ser capazes de gerar previsões com atualizações semanais, ou no máximo quinzenais, para manter a relevância.
* **RNF3.3 - Explicabilidade do Modelo:** O sistema deve ter a capacidade de explicar a razão por trás das previsões, mostrando as variáveis mais relevantes para aumentar a confiança do usuário.
* **RNF3.4 - Modularidade da Arquitetura:** A arquitetura deve permitir a fácil substituição e atualização de modelos de Machine Learning sem impactar o resto do sistema.

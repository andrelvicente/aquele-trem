# Proposta Executiva para Edital Científico

## Título do Projeto
**Aquele Trem**: Plataforma Aberta de Inteligência Agroclimática para Agricultura Familiar e Pesquisa Aplicada

---

## 1. Resumo Executivo

O projeto **Aquele Trem** propõe o desenvolvimento de uma plataforma digital gratuita, aberta e escalável, voltada à **comunidade acadêmica** e à **agricultura familiar**, para integrar dados meteorológicos, agrícolas e econômicos de fontes públicas. A plataforma utilizará tecnologias modernas como Python, Apache Hudi, PySpark e S3, fornecendo painéis interativos, alertas climáticos e relatórios analíticos que apoiem a tomada de decisão, o ensino técnico e a pesquisa aplicada.

---

## 2. Objetivos

### Objetivo Geral
Criar uma infraestrutura pública e escalável de dados agroclimáticos com acesso simplificado, promovendo a autonomia técnica e científica de agricultores familiares, técnicos de extensão e instituições de ensino.

### Objetivos Específicos
- Integrar dados de fontes públicas como INMET, IBGE, CONAB, CEASA e ZARC/MAPA.
- Criar pipelines robustos de ingestão, processamento e agregação com Apache Hudi.
- Armazenar dados versionados e acessíveis via API e dashboards.
- Gerar indicadores e alertas baseados em séries históricas e previsões climáticas.
- Apoiar projetos de extensão, TCCs, iniciações científicas e produção acadêmica.

---

## 3. Justificativa

A agricultura familiar representa a base da produção de alimentos no Brasil, mas enfrenta desafios como acesso à informação climática, riscos de produtividade e baixa digitalização. Simultaneamente, universidades e institutos federais carecem de repositórios acessíveis de dados públicos para fins de pesquisa e ensino. O projeto "Aquele Trem" atua como ponte entre o campo e a academia, democratizando o uso estratégico de dados.

---

## 4. Público-Alvo

- Agricultores familiares e cooperativas locais
- Estudantes, docentes e pesquisadores de cursos técnicos e superiores
- Técnicos de extensão rural e órgãos municipais de agricultura

---

## 5. Metodologia

- Coleta automatizada de dados públicos (INMET, IBGE, CONAB, etc.)
- Armazenamento em S3 com Apache Hudi, em formato particionado
- Processamento com PySpark, estrutura de camadas (Bronze, Silver, Gold)
- Desenvolvimento de API RESTful com FastAPI
- Visualização com Superset, Dash ou Grafana
- Treinamentos e oficinas com agricultores e estudantes

---

## 6. Arquitetura de Dados

- **Bronze:** dados brutos (JSON, CSV, XLSX)
- **Silver:** dados tratados, normalizados e integrados
- **Gold:** indicadores agregados, análises e previsões

---

## 7. Fontes de Dados Utilizadas

| Fonte      | Dados coletados                          | Frequência         |
|------------|-------------------------------------------|--------------------|
| INMET/BDMEP| Clima diário/histórico                    | Diária ou 6h       |
| CPTEC/INPE | Previsões meteorológicas                  | 2x por dia         |
| IBGE       | Produção agrícola e pecuária              | Anual / mensal     |
| CONAB      | Safras, preços, custos de produção        | Mensal             |
| CEASA      | Preços hortifrutigranjeiros               | Semanal / quinzenal|
| MAPA/ZARC  | Zoneamento agrícola de risco climático    | Anual              |

---

## 8. Requisitos do Sistema

### Requisitos Funcionais (RF)

- RF01: Coletar dados de clima, produção e preços de fontes públicas.
- RF02: Armazenar dados brutos na camada Bronze com versionamento.
- RF03: Normalizar e enriquecer dados na camada Silver.
- RF04: Gerar indicadores e agregações na camada Gold.
- RF05: Expor API RESTful para consumo de dados.
- RF06: Exibir dashboards com mapas e gráficos interativos.
- RF07: Emitir alertas climáticos baseados em séries históricas.
- RF08: Permitir download de relatórios CSV e Excel.
- RF09: Autenticar usuários e controlar permissões por perfil.

### Requisitos Não Funcionais (RNF)

- RNF01: Suportar milhões de registros/mês com desempenho consistente.
- RNF02: API com tempo de resposta < 1 segundo para consultas comuns.
- RNF03: Armazenamento em Parquet com compressão (Snappy).
- RNF04: Processamento distribuído com PySpark.
- RNF05: Contêineres Docker para portabilidade.
- RNF06: Disponibilidade mínima de 99,5%.
- RNF07: Dados versionados e auditáveis.
- RNF08: Interface responsiva para dispositivos móveis.
- RNF09: Documentação técnica completa e cobertura de testes > 70%.

---

## 9. Resultados Esperados

- Plataforma funcional e aberta com dados confiáveis e atualizados
- Relatórios e visualizações acessíveis para agricultores e estudantes
- Base de dados para pesquisas científicas e políticas públicas
- Oficinas e materiais educativos distribuídos em formato digital
- Publicações acadêmicas, artigos e projetos derivados

---

## 10. Alinhamento com Políticas Públicas

- Apoio aos programas PRONAF, PNAE e ZARC
- Contribuição aos ODS da ONU:  
  - ODS 2: Fome Zero e Agricultura Sustentável  
  - ODS 4: Educação de Qualidade  
  - ODS 13: Ação Climática

---

## 11. Cronograma (12 meses)

| Mês | Atividade |
|-----|-----------|
| 1–2 | Modelagem e estruturação do banco de dados |
| 3–5 | Desenvolvimento dos pipelines de ingestão |
| 6–7 | Implementação de API e dashboards |
| 8–9 | Validação com agricultores e docentes |
| 10–11 | Produção de relatórios e publicações |
| 12 | Lançamento oficial e apresentação pública |

---

## 12. Recursos Estimados

| Item                         | Valor (R$) |
|------------------------------|------------|
| Bolsas (IC, extensão)        | 24.000,00  |
| Infraestrutura cloud         | 8.000,00   |
| Oficinas e materiais didáticos | 5.000,00 |
| Equipamentos e divulgação    | 3.000,00   |
| **Total estimado**           | **R$ 40.000,00** |

---

## 13. Anexos (sugeridos)

- Modelo de banco de dados em camadas (Bronze, Silver, Gold)
- Diagrama da arquitetura de dados
- Mockup do dashboard e da identidade visual
- Cartas de apoio de agricultores e instituições parceiras
- Currículos Lattes da equipe técnica

---

*Documento elaborado por: André Luiz Vicente Silva*  
*Ano-base: 2025*

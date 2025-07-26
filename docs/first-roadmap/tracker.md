### 🧱 **1. Infraestrutura e Fundamentos (base para RNF1.1, RNF1.2, RNF1.5)**

#### 1.1. Provisionamento da Arquitetura

* [ ] Definir e provisionar armazenamento em Data Lake (ex: Amazon S3, GCS ou MinIO).
* [ ] Definir estrutura de pastas por camada: `/bronze`, `/silver`, `/gold`.
* [ ] Configurar versionamento e imutabilidade (S3 Object Lock, por exemplo).
* [ ] Criar catálogo de metadados (ex: AWS Glue Data Catalog ou Apache Hive Metastore).
* [ ] Definir política de segurança (criptografia em trânsito e repouso).
* [ ] Criar sistema de autenticação/autorização (ex: Keycloak + JWT ou Cognito).

#### 1.2. Definição de Pipelines

* [ ] Escolher ferramenta de orquestração (ex: Apache Airflow, Dagster ou Prefect).
* [ ] Criar pipelines modulares por fonte (INMET, BDMEP, IBGE, ZARC).

---

### 🌧️ **2. Ingestão de Dados (RF1.1, RF1.2, RF1.3)**

#### 2.1. INMET + BDMEP (Diários)

* [ ] Criar cliente para download diário via API (ou scraping) das estações meteorológicas.
* [ ] Validar e persistir arquivos brutos em `bronze/meteorologia/YYYY/MM/DD/`.
* [ ] Adicionar esquema de partição por data e estação.
* [ ] Registrar no catálogo.

#### 2.2. IBGE – PAM (Anual)

* [ ] Ingestão dos arquivos XLS/CSV da série histórica.
* [ ] Armazenar em `bronze/producao_agricola/ano=YYYY/`.
* [ ] Validar consistência por município e cultura.

#### 2.3. ZARC – MAPA

* [ ] Baixar e padronizar PDFs, XLS ou bases GeoJSON.
* [ ] Armazenar em `bronze/zarc/` e extrair dados relevantes via OCR/parsers.

---

### ⚙️ **3. Processamento Silver (normalização e curadoria)**

#### 3.1. Meteorologia

* [ ] Tratar valores ausentes e normalizar unidades (°C, mm, etc).
* [ ] Enriquecer com dados de estação, município e localização geográfica.
* [ ] Calcular estatísticas diárias/mensais para IEH.
* [ ] Salvar em `silver/meteorologia/`.

#### 3.2. Produção Agrícola

* [ ] Padronizar nomes de culturas.
* [ ] Associar a municípios e regiões.
* [ ] Salvar em `silver/producao_agricola/`.

#### 3.3. Zoneamento Agrícola

* [ ] Estruturar informações por cultura, solo, município, janela de plantio.
* [ ] Salvar em `silver/zarc/`.

---

### 🧠 **4. Cálculo de Indicadores (RF1.4)**

* [ ] Definir fórmula do IEH (Índice de Estresse Hídrico).
* [ ] Definir regras para a “Janela de Plantio Otimizada” (baseado em ZARC + IEH).
* [ ] Calcular diariamente por município/cultura.
* [ ] Persistir resultados em `gold/indicadores/ieh/` e `gold/indicadores/janela_plantio/`.

---

### 📊 **5. Visualização e API (RF1.5, RNF1.3, RNF1.4)**

#### 5.1. Backend/API

* [ ] Criar FastAPI ou Flask API para servir os dados de IEH e janela de plantio.
* [ ] Implementar cache em memória (Redis ou similar).
* [ ] Garantir tempo de resposta < 5s para consultas comuns.
* [ ] Implementar autenticação (JWT) e autorização por token.

#### 5.2. Frontend

* [ ] Criar dashboard com mapa de calor por município (Leaflet.js, Deck.gl ou Kepler.gl).
* [ ] Criar componente de calendário interativo para janelas de plantio.
* [ ] Disponibilizar filtros por cultura, município e faixa de tempo.
* [ ] Hospedar em ambiente com SLA 99% (ex: Vercel, Netlify, S3 + CloudFront).

---

### 🔒 **6. Segurança e Qualidade (RNF1.5)**

* [ ] Ativar criptografia no armazenamento (AES256 ou KMS).
* [ ] Garantir HTTPS em todas as interfaces.
* [ ] Limitar acesso aos dados brutos (apenas pipeline e admins).
* [ ] Criar política de auditoria e logs (ex: CloudTrail ou Loguru + Loki).

---

### 📈 **7. Monitoramento e Escalabilidade (RNF1.2)**

* [ ] Definir métricas chave (tempo de ingestão, falhas, tempo de consulta).
* [ ] Integrar Prometheus + Grafana para alertas e dashboards internos.
* [ ] Criar testes de carga nas APIs (Locust ou k6).
* [ ] Validar que a arquitetura suporta ingestão de até 1TB/mês com paralelismo.

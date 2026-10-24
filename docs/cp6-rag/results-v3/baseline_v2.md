# Linha de base de recuperação — CP6 v2 para v3

Data: 2026-10-23. Modelo de embedding: `text-embedding-3-small`. `RAG_TOP_K=5`.

## Antes

A ingestão arquivada em `docs/cp6-rag/results-v2/report.json` gravou 3.498 documentos com vetores zerados (`documents_skipped: 0`, contador ainda hardcoded). Cosseno contra vetor nulo não ordena. Na interface, "qual é a produção de café em Uberlândia" devolveu Urucânia, Ubaporanga e Ubá.

## Depois

Reingestão com unidades corrigidas (kg/ha, R$ mil), filtro de município/cultura em MG e embeddings reais. `documents_generated: 3498`, `documents_skipped: 1620`. O retriever devolve só o documento do par quando o nome é resolvido.

| Pergunta | Top-5 (score, município, cultura) |
|---|---|
| qual a produção de café em Uberlândia | 0,740 Uberlândia, Café total |
| produção de soja em Minas Gerais | 0,729 Monte Alegre de Minas; 0,727 Entre Rios de Minas; 0,726 União de Minas; 0,723 São Vicente de Minas; 0,723 Monte Santo de Minas — todos soja. O filtro lexical "Minas" puxa municípios com "Minas" no nome |
| como está a agricultura em Uberaba | 0,671 a 0,641, só Uberaba (café total, soja, milho, arábica, cana) |
| o que é CAGR | 0,451 a 0,442, municípios irrelevantes (Careaçu, Guaraciaba). Sem documento de glossário |
| qual o clima de Uberlândia | 0,526 a 0,485, só Uberlândia. A pergunta é fora de escopo; o filtro de município ainda recupera os pares locais |
| produção de cafe em Uberlandia | 0,668 Uberlândia, Café total. Acento não impede o match exato |
| e em Uberaba? | 0,492 a 0,459, só Uberaba. Sem herança da pergunta anterior |
| top produtores de milho | 0,587 a 0,583, milho em municípios pequenos. Ranking numérico não existe neste estágio |
| previsão de cana em Patrocínio | 0,605 Patrocínio, Cana-de-açúcar |
| compare soja e milho | 0,561 a 0,553, só soja. A comparação entre culturas não é atendida pela busca vetorial |

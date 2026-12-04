# ADR 012: Resposta vetorial permanece filtrada

## Status

Aceito

## Contexto

A busca vetorial relaxava o filtro até o corpus inteiro quando o município da pergunta não tinha documento. O texto devolvido pelo modelo não passava por `verify_numbers`. Recusas e respostas vetoriais não eram registradas.

## Decisão

Município resolvido não sai do filtro. O texto vetorial só chega ao usuário se `verify_numbers` aceitar os números e os municípios contra o texto recuperado. Recusa, esclarecimento e resposta vetorial entram em `rag_query_log`.

## Consequências

Mais perguntas ficam sem documento. Um número novo na narrativa vetorial é substituído por uma frase fixa.

## Referências

- `rag/query/retriever.py`
- `rag/answer/verify.py`
- `rag/query/engine.py`

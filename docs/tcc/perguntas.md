# Moldes de pergunta do chat

O chat não enumera os 853 municípios. Qualquer município de Minas Gerais, as seis culturas (soja, milho, cana-de-açúcar, café total, café arábica, café canephora), as cinco variáveis (quantidade produzida, área plantada, área colhida, rendimento médio, valor da produção) e os anos 2000–2025 preenchem o molde. “Café” sem variante é o total. Somar total, arábica e canephora conta a lavoura duas vezes. O produtor da pergunta é o município. Não existe conta de fazenda na PAM.

Uma resposta traz o número da ferramenta e uma frase de leitura só com fato que a ferramenta devolveu: posição, nome do cluster, CAGR ou CV. Não recomenda plantio, não cita clima e não compara região que não veio na consulta.

## O que o parser já respondia

| Molde | Intenção | Leitura |
| --- | --- | --- |
| Qual a produção de soja em Uberlândia em 2020? | valor de um ano | o número e o ano |
| Histórico de soja em Uberlândia de 2010 a 2020 | série | a tabela ano a ano |
| A soja cresceu em Patrocínio entre 2010 e 2020? | variação | diferença, variação e CAGR dos dois anos |
| Quais os 5 maiores produtores de café de Minas em 2023? | ranking | a posição, com o ano na frase |
| Compare Uberlândia e Uberaba na soja em 2020 | comparação | os dois números do mesmo ano |
| Total de soja em Minas Gerais em 2020 | total do estado | a soma |
| Qual a fatia da soja de Minas que cabe a Uberlândia em 2020? | participação | o percentual e o ano |
| A qual cluster pertence a soja de Uberlândia? | cluster | o nome do grupo |
| Previsão de soja em Uberlândia em 2025 | backtest | previsto e observado; não é ordem de plantio |
| Uberlândia tem dados de soja? | cobertura | anos com produção, zero e nulo |

O seguimento herda o que faltou: “e em Uberaba?”, “e o rendimento?”.

## O que esta rodada acrescenta

| Molde | O que muda |
| --- | --- |
| O que já produzi de soja em Uberlândia? | série do município, não conta de fazenda |
| Qual produz mais café? | ranking; o ano ausente é dito como o último com dado |
| Uberlândia está entre os maiores produtores de soja? | ranking, com o ano na frase |
| Como evoluiu a soja em Uberlândia? E a área plantada? | duas ferramentas: quantidade e área |
| A produção de café em Patrocínio é estável? | CV de `features_ml` |
| Compare a estabilidade da soja em Uberlândia e Unaí | o mesmo CV, lado a lado |
| Quais municípios se parecem com Uberlândia na soja? | pares do cluster, não o valor de 2025 |
| Patrocínio produz mais café que Varginha? | comparação; o par de cluster é escala parecida, não a mesma região |
| A previsão de soja para 2025 em Uberlândia ficou acima ou abaixo do realizado? | backtest; a persistência ganha em MAE no modelo reportado |

Ano ausente não vira 2025 em silêncio. A frase diz o ano usado, o último com dado.

## Recusa

Devo plantar mais soja? Qual o clima? Qual o preço? Quanto vai ser em 2027? Município de outro estado. A resposta recusa e aponta uma pergunta do catálogo. Sul de Minas e Zona da Mata não saem como grupos.

## O que este arquivo não é

Não é a lista das 291 perguntas do gabarito, nem um teste de generalização. Frases escritas por outra pessoa ficam em `docs/cp6-rag/externas/perguntas.txt`. Enquanto esse arquivo não tiver frases, o texto não afirma avaliação externa.

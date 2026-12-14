# Replicação dos resultados dos artigos

Todos os valores abaixo são conferidos automaticamente pelos testes (`backend/tests/test_bwm.py` e `test_api.py`) e aparecem na página **O artigo** do app (rota `GET /replicacao` da API).

## 1. Exemplo 1 de Rezaei (2015): escolha do meio de transporte

Critérios: C1 = flexibilidade de carga, C2 = acessibilidade, C3 = custo.
Melhor critério: C3 (custo). Pior critério: C1 (flexibilidade de carga).

| | C1 | C2 | C3 |
|---|---|---|---|
| A_B (custo sobre cada um) | 8 | 2 | 1 |
| A_W (cada um sobre flexibilidade) | 1 | 5 | 8 |

### Resultado

| | Artigo | App | Diferença |
|---|---|---|---|
| w1 (flexibilidade) | 0,0714 | 0,0714 | 0 |
| w2 (acessibilidade) | 0,3387 | 0,3387 | 0 |
| w3 (custo) | 0,5899 | 0,5899 | 0 |
| ξ* | 0,2583 | 0,258342 | 0 (4 casas) |
| CR = ξ*/CI | 0,2583 / 4,47 | 0,0578 | – |

### Conferência analítica

Com 3 critérios, há três comparações não triviais (w3/w1 ≈ 8, w3/w2 ≈ 2, w2/w1 ≈ 5), e elas não fecham: 2 × 5 = 10 ≠ 8. No ótimo o erro se distribui igualmente:

- w3/w1 = 8 + ξ
- w3/w2 = 2 − ξ
- w2/w1 = 5 − ξ

Como (w3/w2)(w2/w1) = w3/w1, vem (2 − ξ)(5 − ξ) = 8 + ξ, ou seja, ξ² − 8ξ + 2 = 0, e ξ* = 4 − √14 ≈ 0,258343. O teste `test_transporte_xi_exato` confere isso com tolerância de 10⁻⁶. O teste `test_nao_linear_e_otimo_global_em_grade` confirma, por força bruta numa grade de pesos, que nenhum vetor tem erro máximo menor.

As razões resultantes são w3/w1 = 8,258, w3/w2 = 1,742 e w2/w1 = 4,742, e os pesos (normalizando w1 = 1, w2 = 4,742, w3 = 8,258) são 0,0714, 0,3387 e 0,5899.

### Consistência de entrada (extensão)

O CR de entrada de Liang, Brunelli e Rezaei (2020) usa só as respostas: para cada critério j, CR_j = |a_Bj · a_jW − a_BW| / (a_BW² − a_BW). Para acessibilidade, |2 · 5 − 8| / (64 − 8) = 2/56 = 0,0357, o que aponta a acessibilidade como origem da incoerência.

## 2. Exemplo do carro de Rezaei (2016): vários ótimos e modelo linear

Critérios: qualidade, preço, conforto, segurança, estilo. Melhor critério: preço. Pior critério: estilo.

| | Qualidade | Preço | Conforto | Segurança | Estilo |
|---|---|---|---|---|---|
| A_B | 2 | 1 | 4 | 3 | 8 |
| A_W | 4 | 8 | 2 | 3 | 1 |

Com 5 critérios e respostas não totalmente consistentes, o modelo não linear tem infinitos ótimos. Rezaei (2016) mostra os intervalos de cada peso. Os valores publicados foram conferidos com a reprodução de Wu, Liu e Zhou (2024, Exemplo 5).

| Critério | Intervalo publicado | Intervalo do app |
|---|---|---|
| Qualidade | [0,2145; 0,2289] | [0,2145; 0,2289] |
| Preço | [0,4461; 0,4571] | [0,4461; 0,4571] |
| Conforto | [0,1085; 0,1176] | [0,1085; 0,1176] |
| Segurança | [0,1563; 0,1602] | [0,1563; 0,1602] |
| Estilo | [0,0545; 0,0561] | [0,0548; 0,0561] |
| ξ* | 0,1459 | 0,1459 |

**Sobre a única diferença (limite inferior de Estilo).** A restrição |w_preço/w_estilo − 8| ≤ ξ* dá w_estilo ≥ w_preço / 8,1459. Como w_preço ≥ 0,4461 em qualquer solução ótima, w_estilo ≥ 0,4461 / 8,1459 = 0,0548. Logo 0,0545 não é atingível com ξ* = 0,1459; a diferença deve vir de arredondamento ou de digitação na fonte. O teste usa tolerância de 5 × 10⁻⁴.

### Modelo linear

Comparado com a saída do BWM-Solver linear oficial (planilha distribuída pelo autor) para os mesmos vetores:

| Critério | Solver oficial | App |
|---|---|---|
| Qualidade | 0,2295 | 0,2295 |
| Preço | 0,4481 | 0,4481 |
| Conforto | 0,1148 | 0,1148 |
| Segurança | 0,1530 | 0,1530 |
| Estilo | 0,0546 | 0,0546 |
| ξᴸ | 0,0109 | 0,0109 |

### Segunda variante (A_W = 4, 8, 4, 2, 1)

Também usada em Rezaei (2016) e Wu et al. (2024, Exemplo 6): ξ* = 1 e intervalos [0,1579; 0,2469], [0,4286; 0,4932], [0,1429; 0,1644], [0,1111; 0,1579], [0,0476; 0,0548]. O app reproduz os cinco intervalos com 4 casas (teste `test_carro_segunda_versao_xi_1`).

## 3. O que o app acrescenta ao artigo

- Solução exata e global do modelo não linear (busca binária em ξ com programação linear), em vez de um otimizador local.
- Intervalos de peso e escolha de uma solução representativa (a mais próxima do centro dos intervalos).
- Modelo linear lado a lado com o não linear, incluindo o ranking das opções com cada um.
- Diagnóstico de qual resposta está incoerente, antes e depois do cálculo.
- Ranking das opções e análise de sensibilidade com a faixa exata de estabilidade do 1º lugar.
- Importação e exportação em CSV e relatório em PDF.

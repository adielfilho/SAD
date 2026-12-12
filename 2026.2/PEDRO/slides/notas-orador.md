# Notas do orador — seminário de SAD (TOPSIS e VIKOR)

Tempo total: 20 minutos. Cada bloco traz o tempo estimado e o que dizer.

## Capa — 0:30

Bom dia. Hoje eu mostro dois métodos multicritério de apoio à decisão, o TOPSIS e o
VIKOR, com o mesmo exemplo numérico, e o sistema que eu implementei para rodar os
dois. A ideia é que vocês consigam reproduzir cada conta que eu mostrar.

## 1. O problema — 2:00

Comece pelo problema: quase toda decisão real tem critérios que brigam entre si.
Custo contra qualidade, prazo contra risco. A média ponderada só funciona quando
os critérios são independentes e comparáveis, e quase nunca é o caso. Os métodos
multicritério existem para deixar o trade-off explícito e a decisão auditável.
Diga que os dois métodos vão usar o mesmo exemplo, então a comparação fica justa.

## 2. TOPSIS: a ideia — 2:00

TOPSIS é de Hwang e Yoon, 1981. A regra é simples de enunciar: a melhor
alternativa é a mais próxima do melhor cenário possível e a mais distante do pior.
Enfatize que o ideal e o anti-ideal são construções matemáticas, não alternativas
reais. E que a direção do critério importa: em custo, o menor valor é o ideal; em
disponibilidade, o maior.

## 3. TOPSIS: passos — 3:00

Percorra os cinco passos olhando a fórmula. O ponto que costuma gerar dúvida é a
normalização: ela divide cada valor pela raiz da soma dos quadrados da coluna, o
que deixa todas as colunas na mesma escala sem destruir a diferença entre
alternativas. Depois vêm os pesos, o ideal e o anti-ideal, as duas distâncias
euclidianas e o coeficiente de proximidade, que fica sempre entre zero e um.

## 4. TOPSIS: exemplo — 2:30

Apresente a matriz: quatro fornecedores de nuvem, quatro critérios, dois de custo
e dois de benefício. Diga os pesos. Depois mostre só os coeficientes finais e o
ranking. Não leia a matriz inteira em voz alta; aponte que a Nuvem A ganha porque
é boa em disponibilidade e suporte sem ser a mais cara.

## 5. VIKOR: a ideia — 2:00

VIKOR é de Opricovic e Tzeng, 1998 e 2004. A diferença de espírito: o TOPSIS
procura a mais próxima do ideal, o VIKOR procura um compromisso aceitável. Ele
usa duas medidas, a soma ponderada das distâncias e a pior distância, e o
parâmetro v equilibra consenso e veto. Com v igual a meio, os dois lados pesam
igual.

## 6. VIKOR: passos — 3:00

Explique a normalização por distância ao melhor, que é diferente da normalização
vetorial do TOPSIS: aqui o valor é medido em relação ao melhor e ao pior de cada
critério, então zero é o melhor e um é o pior. Depois S, R e Q. Feche com as duas
condições de aceitabilidade, que é o que diferencia o VIKOR: ele só entrega uma
única alternativa se a vantagem for suficiente e a escolha for estável.

## 7. VIKOR: exemplo — 2:30

Use a mesma matriz. Mostre S, R e Q e destaque a consequência das condições: a
diferença de Q entre as duas primeiras é 0,3286 e o limiar é 0,3333, então a
condição de vantagem não é atendida. Como a condição de estabilidade é atendida,
o método devolve o conjunto Nuvem A e Nuvem C. Esse é o resultado mais
interessante do seminário: o método diz que a decisão entre as duas é do gestor.

## 8. TOPSIS ou VIKOR — 1:30

Resuma: TOPSIS devolve uma escolha, VIKOR pode devolver um conjunto. Quando os
critérios conflitam muito, o conjunto é mais honesto. Cite as limitações: os dois
dependem dos pesos, não capturam dependência entre critérios e a escolha de v é
uma decisão do analista, não do método.

## 9. Onde são usados — 1:30

Dê os quatro domínios e diga que as aplicações clássicas estão nas referências de
Hwang e Yoon e de Opricovic e Tzeng. Não invente estudos específicos: o objetivo
aqui é mostrar o alcance do método, não revisar a literatura.

## 10. O sistema — 1:00

Feche mostrando que os dois métodos estão implementados e testados, em Python e
em JavaScript, com a aplicação publicada. Diga o endereço. Convide a plateia a
abrir e trocar os pesos para ver o ranking mudar, que é a melhor forma de
entender o papel dos pesos.

# Sistema de Apoio à Decisão: TOPSIS e VIKOR

Aplicação didática de apoio multicritério à decisão. Implementa os métodos
**TOPSIS** e **VIKOR** duas vezes, com o mesmo algoritmo: em Python (núcleo e
linha de comando) e em JavaScript (aplicação web). Todos os passos intermediários
ficam visíveis, para que qualquer pessoa possa conferir o resultado.

## Caso do exemplo

Escolha de fornecedor de infraestrutura de nuvem para um laboratório, com quatro
alternativas e quatro critérios, dois de custo e dois de benefício:

| Alternativa | Custo mensal (R$ mil) | Disponibilidade (%) | Tempo de resposta (ms) | Qualidade do suporte (0-10) |
|---|---|---|---|---|
| Nuvem A | 12,0 | 99,5 | 180 | 8 |
| Nuvem B | 10,5 | 99,0 | 220 | 7 |
| Nuvem C | 14,0 | 99,9 | 150 | 9 |
| Nuvem D | 11,0 | 99,2 | 200 | 6 |

Pesos: custo 0,30; disponibilidade 0,30; tempo de resposta 0,20; suporte 0,20.
Parâmetro do VIKOR: v = 0,5.

Resultados do exemplo:

- **TOPSIS:** Nuvem A > Nuvem C > Nuvem B > Nuvem D (coeficiente de proximidade
  de Nuvem A = 0,6012).
- **VIKOR:** Nuvem A < Nuvem C < Nuvem D < Nuvem B (Q de Nuvem A = 0,1714).
  A condição de vantagem não é atendida e a de estabilidade é, então a solução
  de compromisso é o conjunto **Nuvem A, Nuvem C**.

## Estrutura

```
sad.py                  núcleo em Python (TOPSIS e VIKOR) e exemplo na linha de comando
tests/test_sad.py       testes do núcleo em Python (unittest)
tests/verifica-web.js   confere que web/sad.js devolve os mesmos números de sad.py
tests/verifica-ui.js    confere que a interface calcula, desenha e valida os pesos
web/index.html          aplicação web
web/sad.js              núcleo em JavaScript
web/exemplo.js          exemplo numérico compartilhado pela aplicação e pelos testes
web/app.js              interface
slides/seminario-sad.typ  fonte dos slides do seminário
slides/seminario-sad.pdf  deck em 16:9
slides/notas-orador.md    notas do orador com o tempo de cada slide
requirements.txt        dependências
```

## Instalação

O núcleo usa apenas a biblioteca padrão do Python 3.10 ou superior.

```bash
python3 --version
python3 -m venv .venv && source .venv/bin/activate   # opcional
pip install -r requirements.txt                      # só para rodar os testes
```

## Uso

Linha de comando, com o exemplo resolvido passo a passo:

```bash
python3 sad.py
```

Aplicação web: abra `web/index.html` no navegador, ou sirva a pasta:

```bash
python3 -m http.server 8000 --directory web
# depois acesse http://localhost:8000
```

Na aplicação é possível editar nomes, pesos, o tipo de cada critério (minimizar
ou maximizar), a matriz de decisão e o parâmetro v. A página mostra a matriz
normalizada, a matriz ponderada, as soluções ideal e anti-ideal, as distâncias,
o coeficiente de proximidade, os valores S, R e Q, as duas condições de
aceitabilidade do VIKOR e a solução de compromisso. Há também exportação em JSON
e impressão.

Uso como biblioteca:

```python
from sad import Criterio, topsis, vikor

criterios = [Criterio("Custo", 0.5, custo=True), Criterio("Qualidade", 0.5)]
matriz = {"A": [10.0, 8.0], "B": [12.0, 9.0]}
print(topsis(["A", "B"], criterios, matriz).ranking)
print(vikor(["A", "B"], criterios, matriz, v=0.5).solucao_compromisso)
```

## Testes

```bash
python3 -m unittest discover -s tests -v
node tests/verifica-web.js
node tests/verifica-ui.js
```

## Artigos base

- Hwang, C.-L. e Yoon, K. (1981). *Multiple Attribute Decision Making: Methods
  and Applications*. Springer-Verlag, Berlim. Base do TOPSIS.
- Opricovic, S. e Tzeng, G.-H. (2004). Compromise solution by MCDM methods: a
  comparative analysis of VIKOR and TOPSIS. *European Journal of Operational
  Research*, 156(2), 445-455. Base do VIKOR.
- Opricovic, S. e Tzeng, G.-H. (2007). Extended VIKOR method in comparison with
  outranking methods. *European Journal of Operational Research*, 178(2), 514-529.

## Autores

Pedro Henrique Souza Balbino, Sistemas de Informação, CIn/UFPE, matrícula
20230043697. Disciplina CIN0192, Sistemas de Apoio à Decisão, 2026.2.

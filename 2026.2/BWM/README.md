# BWM: Best-Worst Method

Projeto da disciplina Sistemas de Apoio à Decisão, CIn-UFPE, 2026.2, Prof. Adiel Filho.

**Best-Worst Method (BWM)** é um método de tomada de decisões com vários critérios sem precisar conhecer o método, no qual o decisor lista os critérios, aponta o mais e o menos importante e compara os outros com esses dois, de 1 a 9. Nossa aplicação calcula o peso de cada critério seguindo o BWM, mede se as respostas foram coerentes, ordena as opções e mostra quanto o resultado aguenta mudanças nos pesos.

O sistema replica o Exemplo 1 do artigo de Rezaei (2015), a escolha do meio de transporte, e estende o trabalho com o modelo linear e a análise de vários ótimos de Rezaei (2016).

- Aplicação: `https://SEU-PROJETO.vercel.app` *(preencher após o deploy)*
- API: `https://SEU-SERVICO.onrender.com/docs` *(preencher após o deploy; no plano gratuito do Render a primeira chamada pode levar até 1 minuto)*
- Artigo base: REZAEI, J. Best-worst multi-criteria decision-making method. *Omega*, v. 53, p. 49-57, 2015. DOI: [10.1016/j.omega.2014.11.009](https://doi.org/10.1016/j.omega.2014.11.009)
- Extensão: REZAEI, J. Best-worst multi-criteria decision-making method: Some properties and a linear model. *Omega*, v. 64, p. 126-130, 2016. DOI: [10.1016/j.omega.2015.12.001](https://doi.org/10.1016/j.omega.2015.12.001)
- Slides do seminário: [docs/seminario_bwm.pdf](docs/seminario_bwm.pdf)

![Tela inicial](docs/img/inicio.png)

## Equipe

- Isaac Manoel Teixeira da Silva
- Isabelle Tenório Vaz Bezerra
- Lucas Ronaldo Torres da Silva

## Funcionalidades

- Assistente em 4 passos: critérios, comparações, opções e resultado
- Cadastro de critérios com sentido (maior é melhor ou menor é melhor) e unidade
- Comparações de 1 a 9 escritas como frases ("Custo é 8× mais importante que Flexibilidade"), com a escala verbal ao lado
- Aviso de incoerência antes de calcular: se B = 2× j e j = 5× W, mas B = 8× W, o app mostra a contradição
- **BWM não linear** (Rezaei, 2015), resolvido de forma exata (ótimo global, ver abaixo)
- **Intervalo de cada peso** quando há mais de uma solução ótima (Rezaei, 2016)
- **BWM linear** (Rezaei, 2016), comparado lado a lado com o não linear
- Taxa de consistência CR = ξ*/CI (Rezaei, 2015) e CR de entrada (Liang, Brunelli e Rezaei, 2020), apontando o critério mais incoerente
- Tabela "o que você disse × o que os pesos dizem" para cada comparação
- Ranking das opções com barras empilhadas mostrando a contribuição de cada critério
- Análise de sensibilidade: gráfico da pontuação de cada opção ao variar um peso, com a faixa exata em que o 1º lugar se mantém
- Página "O artigo" com a conta do Exemplo 1 passo a passo e a tabela publicado × calculado
- Importação dos dados por CSV (aceita o CSV do Excel em português, com `;` e vírgula decimal)
- Exportação do relatório em PDF, dos resultados em CSV e dos dados de entrada em CSV
- Exemplos prontos: os dois do artigo e dois do dia a dia (notebook e apartamento perto do campus)
- Os dados ficam salvos no navegador entre visitas

![Resultado](docs/img/resultado.png)

## Tecnologias

- Backend: Python 3.12, FastAPI, NumPy, SciPy (HiGHS para programação linear), ReportLab e Matplotlib (PDF)
- Frontend: React 18, Vite e Recharts
- Testes: pytest (backend) e Vitest (frontend)
- Deploy: Render (API) e Vercel (frontend)

## Estrutura

```
2026.2/BWM/
  backend/
    app/
      bwm.py          implementação do método (não linear, linear, intervalos, consistência, ranking, sensibilidade)
      schemas.py      modelos da API (Pydantic)
      io_csv.py       leitura e escrita de CSV
      report_pdf.py   relatório em PDF
      exemplos.py     exemplos e valores publicados (gabarito da replicação)
      main.py         rotas FastAPI
    tests/            testes contra os valores do artigo, da API, do CSV e do PDF
  frontend/
    src/App.jsx       páginas: #inicio, #decidir/1..4, #artigo
    src/components/   Início, Assistente (passos 1 a 3), Resultado e Artigo
    src/util.js       regras do BWM no front (sincronização de a_BW, checagem de coerência)
    public/modelo_bwm.csv  modelo de CSV para baixar
  docs/
    replicacao.md     comparação detalhada com os artigos
    seminario_bwm.pdf slides do seminário (fase 1)
  render.yaml         configuração do Render
```

## O método

1. O decisor escolhe os critérios C₁, …, Cₙ.
2. Aponta o melhor critério B (mais importante) e o pior W (menos importante).
3. Compara B com cada critério: vetor melhor-para-outros A_B = (a_B1, …, a_Bn), com notas de 1 a 9.
4. Compara cada critério com W: vetor outros-para-pior A_W = (a_1W, …, a_nW).
5. Encontra os pesos resolvendo

   ```
   min ξ
   s.a. |w_B / w_j − a_Bj| ≤ ξ   para todo j
        |w_j / w_W − a_jW| ≤ ξ   para todo j
        Σ w_j = 1,  w_j ≥ 0
   ```

6. Consistência: CR = ξ* / CI, em que CI é o maior ξ possível para aquele a_BW (Tabela 5 do artigo: 0,44 para a_BW = 2, …, 4,47 para 8 e 5,23 para 9). Quanto mais perto de 0, mais coerentes as respostas. O app usa as faixas indicativas até 0,1 (boa) e até 0,25 (aceitável).

### Como o app resolve o modelo não linear

O modelo não é convexo por causa das razões w_B/w_j, e um otimizador local pode parar num ótimo local. Para um ξ fixo, porém, cada restrição vira linear quando multiplicamos pelo denominador (que é positivo):

```
−ξ·w_j ≤ w_B − a_Bj·w_j ≤ ξ·w_j
```

Então a pergunta "existe w com erro máximo ≤ ξ?" é um problema de programação linear, e a resposta só muda de "não" para "sim" uma vez quando ξ cresce. Uma busca binária em ξ encontra o **ótimo global** ξ* com precisão de 10⁻⁷. No ótimo, o app resolve mais 2n PLs para achar o menor e o maior valor de cada peso (o intervalo de Rezaei, 2016). O peso mostrado é a solução ótima mais próxima do centro desses intervalos.

O modelo linear de Rezaei (2016) troca as razões por diferenças (|w_B − a_Bj·w_j| ≤ ξᴸ) e é resolvido diretamente como PL, com solução única.

### Avaliação das opções

Cada coluna da tabela de opções é normalizada para [0, 1], com 1 para o melhor valor: x/máx quando maior é melhor e mín/x quando menor é melhor (se houver valor ≤ 0 na coluna, usa (x − mín)/(máx − mín)). A pontuação é a soma ponderada pelos pesos do BWM. Na sensibilidade, o peso de um critério varia de 0 a 1 e os outros são reescalados na mesma proporção. Como cada pontuação vira uma reta nesse peso, a faixa em que o 1º lugar se mantém é calculada exatamente, pelos cruzamentos das retas.

## Replicação do artigo

Exemplo 1 de Rezaei (2015), meio de transporte: Custo é o melhor critério, Flexibilidade de carga é o pior, A_B = (8, 2, 1) e A_W = (1, 5, 8).

| Critério | Peso no artigo | Peso calculado |
|---|---|---|
| Flexibilidade de carga | 0,0714 | 0,0714 |
| Acessibilidade | 0,3387 | 0,3387 |
| Custo | 0,5899 | 0,5899 |
| ξ* | 0,2583 | 0,2583 |

O valor exato é ξ* = 4 − √14, porque no ótimo as três razões erram o mesmo valor: (2 − ξ)(5 − ξ) = 8 + ξ. CR = 0,2583 / 4,47 = 0,058.

O exemplo do carro de Rezaei (2016), com 5 critérios e vários ótimos, e o modelo linear também batem com os valores publicados. Detalhes em [docs/replicacao.md](docs/replicacao.md).

## Como rodar localmente

Requisitos: Python 3.11 ou mais novo e Node.js 20 ou mais novo.

Backend:

```bash
cd 2026.2/BWM/backend
python -m venv .venv
.venv\Scripts\activate          # no Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements-dev.txt
uvicorn app.main:app --reload --port 8000
```

A documentação interativa da API fica em http://localhost:8000/docs. Para rodar os testes:

```bash
python -m pytest
```

Frontend (em outro terminal):

```bash
cd 2026.2/BWM/frontend
npm install
cp .env.example .env.local      # no Windows: copy .env.example .env.local
npm run dev
```

O app abre em http://localhost:5173. A variável `VITE_API_URL` do `.env.local` define o endereço da API. Testes do frontend: `npm test`.

## Como usar

1. Na tela inicial, clique em **Começar uma decisão** ou escolha um exemplo.
2. **Critérios:** dê um nome a cada critério, diga se para as opções é melhor ter mais ou menos dele, e marque o **mais importante** e o **menos importante**. Também dá para importar um CSV.
3. **Comparações:** para cada frase, escolha de 1 a 9 quantas vezes um critério é mais importante que o outro. Se as respostas se contradisserem, aparece um aviso.
4. **Opções (opcional):** cadastre as opções e o valor de cada uma em cada critério. Sem opções, o app calcula só os pesos.
5. **Resultado:** veja a melhor opção, os pesos, a consistência, o ranking e a sensibilidade. Baixe o relatório em PDF, o resultado em CSV ou salve os dados para importar depois.

A página **O artigo** refaz o exemplo do transporte passo a passo e compara com os números publicados.

### Formato do CSV

Uma linha por critério. As colunas depois das cinco primeiras são as opções.

```csv
criterio,sentido,papel,melhor_sobre,sobre_pior,Rodoviário,Ferroviário,Hidroviário,Aéreo
Flexibilidade de carga,max,pior,8,1,9,6,7,3
Acessibilidade,max,,2,5,10,5,3,6
Custo,min,melhor,1,8,0.25,0.10,0.06,1.80
```

| Coluna | Significado |
|---|---|
| `criterio` | nome do critério |
| `sentido` | `max` (maior é melhor) ou `min` (menor é melhor) |
| `papel` | `melhor` no mais importante, `pior` no menos importante, vazio nos outros (opcional: sem ela, o app deduz pelos valores 1) |
| `melhor_sobre` | quanto o mais importante é preferido a este critério (1 a 9) |
| `sobre_pior` | quanto este critério é preferido ao menos importante (1 a 9) |

Separador `,` com ponto decimal, ou `;` com vírgula decimal (padrão do Excel em português). Há um modelo em [frontend/public/modelo_bwm.csv](frontend/public/modelo_bwm.csv) e um botão para baixá-lo no app.

## API

| Método | Rota | O que faz |
|---|---|---|
| GET | `/health` | verificação de saúde |
| GET | `/exemplos`, `/exemplos/{id}` | exemplos prontos |
| POST | `/resolver` | pesos (não linear e linear), intervalos, consistência, ranking e sensibilidade |
| POST | `/csv/importar` | lê um CSV e devolve o problema |
| POST | `/csv/problema` | devolve os dados de entrada em CSV |
| POST | `/csv/resultado` | devolve o resultado em CSV |
| POST | `/pdf` | relatório em PDF |
| GET | `/replicacao` | valores calculados × publicados |

## Deploy

**API no Render.** New > Web Service > conecte o fork do repositório e use:

- Root Directory: `2026.2/BWM/backend`
- Build Command: `pip install -r requirements.txt`
- Start Command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Variável `PYTHON_VERSION` = `3.12.8`

O arquivo `render.yaml` tem a mesma configuração para usar como Blueprint (Blueprint Path: `2026.2/BWM/render.yaml`). A API libera por padrão qualquer domínio `*.vercel.app`; para outro domínio, preencha `CORS_ORIGINS`.

**Frontend na Vercel.** Add New > Project > importe o fork e use:

- Root Directory: `2026.2/BWM/frontend`
- Framework: Vite (detectado automaticamente)
- Variável `VITE_API_URL` = endereço do Render, sem barra no final

## Referências

- REZAEI, J. Best-worst multi-criteria decision-making method. *Omega*, v. 53, p. 49-57, 2015.
- REZAEI, J. Best-worst multi-criteria decision-making method: Some properties and a linear model. *Omega*, v. 64, p. 126-130, 2016.
- LIANG, F.; BRUNELLI, M.; REZAEI, J. Consistency issues in the best worst method: Measurements and thresholds. *Omega*, v. 96, 102175, 2020.
- WU, Q.; LIU, X.; ZHOU, L. An analytical framework for the best–worst method. *Omega*, v. 123, 102974, 2024. (fonte dos intervalos do exemplo do carro usados na conferência)

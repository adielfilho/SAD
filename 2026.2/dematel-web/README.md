# DEMATEL Web — Apoio à decisão multicritério

Aplicação web desenvolvida para a disciplina **CIN0192 – Sistemas de Informação (SAD)** do Centro de Informática da Universidade Federal de Pernambuco (CIn-UFPE). Apoia análises de decisão multicritério pelo **DEMATEL clássico** e pelo **DEMATEL hierárquico**, que organiza subsistemas e fatores por meio da super matriz IDR (*Influence-Direct-Relation*).

> **Aplicação em produção:** https://seu-link.vercel.app (atualizar após o deploy)

A API é sem estado: não usa banco de dados e não armazena matrizes ou arquivos enviados.

## Artigos-base

- Du, Y.-W., & Li, X.-X. (2021). *Hierarchical DEMATEL method for complex systems*. Expert Systems With Applications, 167, 113871. [DOI: 10.1016/j.eswa.2020.113871](https://doi.org/10.1016/j.eswa.2020.113871).
- Si, S.-L., You, X.-Y., Liu, H.-C., & Zhang, P. (2018). *DEMATEL Technique: A Systematic Review of the State-of-the-Art Literature on Methodologies and Applications*. Mathematical Problems in Engineering, 2018, 3696457. [DOI: 10.1155/2018/3696457](https://doi.org/10.1155/2018/3696457).

## Instalação e execução local

Pré-requisitos: Python 3.13+, Node.js 22+ e npm.

### Backend — FastAPI

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export CORS_ORIGINS="http://localhost:3000,http://127.0.0.1:3000"
uvicorn app.main:app --reload --port 8000
```

API: <http://localhost:8000>; documentação: <http://localhost:8000/docs>; saúde: <http://localhost:8000/health>.

### Frontend — Next.js

Em outro terminal, na raiz do projeto:

```bash
cd frontend
npm ci
cp .env.example .env.local
npm run dev
```

Acesse <http://localhost:3000>. `NEXT_PUBLIC_API_URL` aponta para a API; o valor local padrão está em `frontend/.env.example`. No deploy, configure a URL pública antes de compilar o frontend. No backend, defina `CORS_ORIGINS` com a origem exata do frontend publicado; aceite mais de uma origem separando-as por vírgula.

### Docker Compose

Na raiz do projeto, com Docker Compose instalado:

```bash
docker compose up --build
```

O Compose publica o backend em `localhost:8000` e o frontend em `localhost:3000`. Para interromper: `docker compose down`.

## Testes e verificações

```bash
cd backend
source .venv/bin/activate
pytest --cov=app/core
ruff check .

cd ../frontend
npm run lint
npm run build
```

## Guia rápido de uso

1. Escolha o modo **Clássico** ou **Hierárquico**.
2. Informe os fatores e as avaliações de influência direta nas matrizes, ou importe um CSV/ZIP compatível.
3. No modo hierárquico, organize os fatores em subsistemas, informe a matriz superior e, se necessário, configure regras e pesos.
4. Execute a análise. **Proeminência** (`R+C`) indica a importância relacional; **Relação** (`R−C`) distingue fatores causadores de receptores. O IRM mostra fatores, quadrantes e setas de influência filtradas por `θ`.
5. Exporte o resultado em PDF ou CSV.

### Exemplos em `examples/`

- `classic_4x4.csv`: matriz clássica didática com quatro fatores.
- `hier_5x5_long.csv`: exemplo didático hierárquico com cinco fatores e dois subsistemas.
- `aspi_like.csv`: estrutura ilustrativa com 30 fatores em sete dimensões, útil para demonstrar volume e organização.

Os arquivos `aspi_like.csv` e `hier_5x5_long.csv` **não contêm as matrizes originais dos casos ASPI ou KMA**. São exemplos estruturais; seus resultados não reproduzem os valores dos artigos.

## Escopo científico: réplica e extensões

### Implementação dos métodos publicados

- **Si et al. (2018), DEMATEL clássico:** agregação da matriz direta, normalização, matriz total `T = X(I−X)⁻¹`, vetores `R` e `C`, proeminência, relação, papéis causa/efeito e quadrantes.
- **Du & Li (2021), DEMATEL hierárquico:** proeminência interna, coeficientes `δ`, distribuição dos blocos entre subsistemas, super matriz IDR, normalização conforme a Definição 2 e combinação horizontal `T = Σ wₕTₕ`. O parâmetro `μ` seleciona fatores críticos por `R+C`.
- **Níveis recursivos `L ≥ 3`:** fazem parte da formulação de Du & Li (2021, Seção 4.4 e Algoritmo 2), e não são classificados como extensão experimental. A aplicação constrói a super matriz recursivamente.

### Funcionalidades adicionais da aplicação

- Pesos configuráveis para agregar avaliações de múltiplos especialistas.
- Limiar `θ` configurável para filtrar as setas do IRM (média, média mais desvio-padrão ou valor manual). `θ` filtra relações desenhadas; não substitui `μ`, que filtra fatores por proeminência.
- Calculadora de economia de julgamentos baseada em `N(N−1)` e na estrutura informada.
- Exibição e exportação do ranking de pesos da Equação 9 de Si et al. A equação é do artigo; sua disponibilização como recurso de ranking/exportação — e sua aplicação ao modo hierárquico — é funcionalidade adicional do produto.
- Importação de formatos CSV/ZIP, relatórios PDF/CSV e opções de interface para parâmetros do método.

## Limites e honestidade científica

- Du & Li (2021) reportam no caso **ASPI** 153 julgamentos hierárquicos contra 870 no clássico (30 fatores, sete dimensões, dois níveis, uma regra, `μ = 1,6`) e, no **KMA**, 229 contra 600 (25 fatores, duas regras com pesos 0,6 e 0,4). Esses números são benchmarks publicados, não resultados recalculados pelos CSVs didáticos deste repositório.
- As matrizes originais completas de ASPI e KMA não estão incluídas nos exemplos locais. Os testes que usam os exemplos estruturais não devem ser interpretados como reprodução integral desses casos.
- A distribuição das influências entre subsistemas proporcionalmente à proeminência interna é uma premissa do modelo hierárquico. Ela pode produzir resultados diferentes do DEMATEL clássico; Du & Li também discutem limitações de realismo no KMA.
- O esforço clássico cresce como `N(N−1)` por especialista (por exemplo, 30 fatores exigem 870 julgamentos). `μ` seleciona fatores críticos; `θ` define as setas exibidas no IRM.

## Formatos de arquivo

- **Matriz clássica:** CSV quadrado com rótulos na primeira linha e coluna; aceita `,` ou `;` e separador decimal `.` ou `,`.
- **Clássico longo:** `especialista;de;para;nota` para avaliações por especialista.
- **Hierárquico longo:** `nivel;subsistema;de;para;nota`; use `superior` para a matriz entre subsistemas (incluindo a diagonal) e `interno` para as matrizes locais.
- **ZIP hierárquico:** `X_sup.csv` (ou `superior.csv`) e um CSV quadrado por subsistema.

Arquivos aceitos usam UTF-8/BOM ou Latin-1. A API limita uploads a 1 MB e o núcleo aceita até 100 fatores.

## API

| Método e rota | Descrição |
|---|---|
| `GET /health` | Estado e versão da API. |
| `POST /api/classic/solve` | Executa a análise clássica. |
| `POST /api/hierarchical/solve` | Executa a análise hierárquica com subsistemas ou regras. |
| `POST /api/import/csv` | Importa CSV ou ZIP. |
| `POST /api/export/csv` | Exporta resultados em CSV. |
| `POST /api/export/pdf` | Gera relatório PDF. |
| `GET /api/examples` | Retorna os exemplos clássicos e hierárquicos embutidos na API. |

Erros de validação usam HTTP 422 e retornam código, mensagem e campo quando aplicável.

## Integrantes e licença

- **Equipe:** Dayane Lima, Gabriel Marvin, Jose Leandro e Vinicius Nobre
- **Disciplina:** CIN0192 – Sistemas de Informação (SAD), CIn-UFPE.
- **Licença:** [MIT](LICENSE).

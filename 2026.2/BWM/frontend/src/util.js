// Funções puras do frontend (testadas em util.test.js).

export const ESCALA = {
  1: 'igual',
  2: 'um pouco mais',
  3: 'moderadamente mais',
  4: 'entre moderada e forte',
  5: 'fortemente mais',
  6: 'entre forte e muito forte',
  7: 'muito mais',
  8: 'entre muito e extremamente',
  9: 'extremamente mais',
}

export const CORES_CRITERIOS = ['#2B5C8A', '#0E7C66', '#D99A1E', '#A23B5A', '#6B5CA5', '#3E8FB0', '#8A6B2B', '#5F7F3A', '#B35C2E']

/** Converte texto digitado ("1.500,50", "0,25", "12") em número, ou NaN. */
export function lerNumero(v) {
  if (typeof v === 'number') return v
  let t = String(v ?? '').trim().replace(/\s/g, '')
  if (!t) return NaN
  if (t.includes(',')) t = t.replace(/\./g, '').replace(',', '.')
  const n = Number(t)
  return Number.isFinite(n) ? n : NaN
}

export function fmt(x, casas = 4) {
  if (x === null || x === undefined || Number.isNaN(x)) return '–'
  return Number(x).toLocaleString('pt-BR', { minimumFractionDigits: casas, maximumFractionDigits: casas })
}

export function pct(x, casas = 1) {
  return `${fmt(x * 100, casas)}%`
}

export function problemaVazio() {
  return {
    titulo: '',
    criterios: [
      { nome: '', sentido: 'max', unidade: '', bo: 2, ow: 2 },
      { nome: '', sentido: 'max', unidade: '', bo: 2, ow: 2 },
      { nome: '', sentido: 'max', unidade: '', bo: 2, ow: 2 },
    ],
    melhor: null,
    pior: null,
    alternativas: [],
  }
}

/** Formato da API -> estado interno (índices para melhor/pior, valores como texto). */
export function daApi(p) {
  const nomes = p.criterios.map((c) => c.nome)
  const u = p.unidades || []
  return ajustar({
    titulo: p.titulo || '',
    descricao: p.descricao || '',
    criterios: p.criterios.map((c, j) => ({
      nome: c.nome, sentido: c.sentido, unidade: u[j] || '', bo: c.melhor_sobre, ow: c.sobre_pior,
    })),
    melhor: nomes.indexOf(p.melhor),
    pior: nomes.indexOf(p.pior),
    alternativas: (p.alternativas || []).map((a) => ({ nome: a.nome, valores: a.valores.map((v) => String(v).replace('.', ',')) })),
  })
}

/** Estado interno -> formato da API. */
export function paraApi(s) {
  return {
    titulo: s.titulo,
    descricao: s.descricao || '',
    criterios: s.criterios.map((c) => ({
      nome: c.nome.trim(), sentido: c.sentido, melhor_sobre: Number(c.bo), sobre_pior: Number(c.ow),
    })),
    melhor: s.criterios[s.melhor]?.nome.trim() ?? '',
    pior: s.criterios[s.pior]?.nome.trim() ?? '',
    alternativas: s.alternativas.map((a) => ({ nome: a.nome.trim(), valores: a.valores.map(lerNumero) })),
  }
}

/**
 * Mantém as regras do BWM: o melhor comparado com ele mesmo vale 1, o pior também,
 * e a comparação melhor-sobre-pior é a mesma nos dois vetores.
 */
export function ajustar(s, origem = 'bo') {
  const { melhor: b, pior: w } = s
  if (b == null || w == null || b < 0 || w < 0 || b === w) return s
  const criterios = s.criterios.map((c) => ({ ...c }))
  criterios[b].bo = 1
  criterios[w].ow = 1
  const abw = origem === 'ow' ? criterios[b].ow : criterios[w].bo
  const v = abw > 1 ? abw : Math.max(2, criterios[w].bo, criterios[b].ow)
  criterios[w].bo = v
  criterios[b].ow = v
  return { ...s, criterios }
}

/** Problemas que impedem avançar em cada passo (lista vazia = pode avançar). */
export function pendencias(s, passo) {
  const erros = []
  if (passo >= 1) {
    const nomes = s.criterios.map((c) => c.nome.trim())
    if (s.criterios.length < 2) erros.push('Cadastre pelo menos 2 critérios.')
    if (nomes.some((n) => !n)) erros.push('Dê um nome a todos os critérios.')
    const vistos = new Set()
    for (const n of nomes) {
      const k = n.toLowerCase()
      if (n && vistos.has(k)) erros.push(`O critério "${n}" aparece duas vezes.`)
      vistos.add(k)
    }
    if (s.melhor == null || s.melhor < 0) erros.push('Marque qual critério é o mais importante.')
    if (s.pior == null || s.pior < 0) erros.push('Marque qual critério é o menos importante.')
    if (s.melhor != null && s.melhor === s.pior && s.melhor >= 0) erros.push('O mais importante e o menos importante precisam ser diferentes.')
  }
  if (passo >= 3) {
    const nomes = s.alternativas.map((a) => a.nome.trim())
    if (nomes.some((n) => !n)) erros.push('Dê um nome a todas as opções.')
    if (new Set(nomes.map((n) => n.toLowerCase())).size !== nomes.length) erros.push('Há opções com o mesmo nome.')
    s.alternativas.forEach((a) => {
      a.valores.forEach((v, j) => {
        if (Number.isNaN(lerNumero(v))) erros.push(`Preencha "${s.criterios[j]?.nome}" de ${a.nome || 'uma opção'} com um número.`)
      })
    })
  }
  return [...new Set(erros)]
}

/**
 * Coerência das respostas antes de calcular: se B é a× j e j é b× W, então B deveria ser a·b× W.
 * Devolve o critério em que a diferença relativa é maior.
 */
export function incoerencia(s) {
  const { melhor: b, pior: w } = s
  if (b == null || w == null || b === w || b < 0 || w < 0) return null
  const abw = s.criterios[w].bo
  let pior = null
  s.criterios.forEach((c, j) => {
    if (j === b || j === w) return
    const produto = c.bo * c.ow
    const cr = abw > 1 ? Math.abs(produto - abw) / (abw * abw - abw) : 0
    if (cr > 0 && (!pior || cr > pior.cr)) pior = { indice: j, nome: c.nome, produto, esperado: abw, cr }
  })
  return pior
}

export function interpretarCR(cr) {
  if (cr <= 0.1) return { nivel: 'boa', texto: 'Respostas coerentes. Dá para confiar nos pesos.' }
  if (cr <= 0.25) return { nivel: 'media', texto: 'Respostas razoavelmente coerentes. Vale conferir o ponto indicado abaixo.' }
  return { nivel: 'ruim', texto: 'Respostas pouco coerentes entre si. Revise as comparações antes de usar o resultado.' }
}

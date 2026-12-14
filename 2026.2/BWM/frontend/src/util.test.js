import { describe, expect, it } from 'vitest'
import { ajustar, daApi, incoerencia, lerNumero, paraApi, pendencias } from './util.js'

const transporte = {
  titulo: 'T',
  criterios: [
    { nome: 'Flexibilidade de carga', sentido: 'max', melhor_sobre: 8, sobre_pior: 1 },
    { nome: 'Acessibilidade', sentido: 'max', melhor_sobre: 2, sobre_pior: 5 },
    { nome: 'Custo', sentido: 'min', melhor_sobre: 1, sobre_pior: 8 },
  ],
  melhor: 'Custo',
  pior: 'Flexibilidade de carga',
  alternativas: [{ nome: 'Rodoviário', valores: [9, 10, 0.25] }],
}

describe('util', () => {
  it('lê números no formato brasileiro', () => {
    expect(lerNumero('1.500,50')).toBe(1500.5)
    expect(lerNumero('0,25')).toBe(0.25)
    expect(lerNumero('12')).toBe(12)
    expect(lerNumero('abc')).toBeNaN()
    expect(lerNumero('')).toBeNaN()
  })

  it('converte de e para a API sem perder dados', () => {
    const volta = paraApi(daApi(transporte))
    expect(volta.melhor).toBe('Custo')
    expect(volta.criterios).toEqual(transporte.criterios)
    expect(volta.alternativas[0].valores).toEqual([9, 10, 0.25])
  })

  it('mantém as regras do BWM ao trocar o melhor e o pior', () => {
    const s = daApi(transporte)
    const t = ajustar({ ...s, melhor: 1, pior: 2 })
    expect(t.criterios[1].bo).toBe(1)
    expect(t.criterios[2].ow).toBe(1)
    expect(t.criterios[2].bo).toBe(t.criterios[1].ow)
  })

  it('sincroniza a_BW quando muda na coluna dos outros-para-pior', () => {
    const s = daApi(transporte)
    s.criterios[2].ow = 6
    const t = ajustar(s, 'ow')
    expect(t.criterios[0].bo).toBe(6)
  })

  it('aponta a incoerência do exemplo do artigo', () => {
    const inc = incoerencia(daApi(transporte))
    expect(inc.nome).toBe('Acessibilidade')
    expect(inc.produto).toBe(10)
    expect(inc.cr).toBeCloseTo(2 / 56)
  })

  it('lista pendências', () => {
    const s = daApi(transporte)
    expect(pendencias(s, 3)).toEqual([])
    s.criterios[1].nome = 'custo'
    expect(pendencias(s, 1).join(' ')).toMatch(/duas vezes/)
    s.alternativas[0].valores[0] = 'x'
    expect(pendencias(s, 3).join(' ')).toMatch(/com um número/)
  })
})

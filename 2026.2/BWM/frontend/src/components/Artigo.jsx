import { useEffect, useState } from 'react'
import { api } from '../api.js'
import { fmt } from '../util.js'

function Diferenca({ a, b }) {
  if (a == null || b == null) return <td>–</td>
  const d = Math.abs(a - b)
  return <td className={d < 5e-4 ? 'bate' : 'difere'}>{d < 5e-5 ? 'igual' : fmt(d, 4)}</td>
}

export default function Artigo({ aoExemplo }) {
  const [rep, setRep] = useState(null)
  const [erro, setErro] = useState('')
  const [lento, setLento] = useState(false)

  useEffect(() => {
    api.replicacao(setLento).then(setRep).catch((e) => setErro(e.message))
  }, [])

  const t = rep?.find((x) => x.id === 'transporte_rezaei2015')
  const car = rep?.find((x) => x.id === 'carro_rezaei2016')

  return (
    <div className="pagina artigo">
      <section className="hero-artigo">
        <h1>O exemplo do artigo, conta por conta</h1>
        <p className="lead">
          Rezaei (2015) apresenta o BWM com uma empresa escolhendo como transportar carga. São três critérios:
          flexibilidade de carga, acessibilidade e custo. Aqui refazemos a conta e comparamos com os números publicados.
        </p>
        <p className="ref">
          Rezaei, J. (2015). Best-worst multi-criteria decision-making method. <i>Omega</i>, 53, 49-57.{' '}
          <a href="https://doi.org/10.1016/j.omega.2014.11.009">doi:10.1016/j.omega.2014.11.009</a>
        </p>
      </section>

      <ol className="conta">
        <li>
          <h2>O decisor aponta os dois extremos</h2>
          <p>
            Para ele, <span className="tag melhor">Custo</span> é o critério mais importante e{' '}
            <span className="tag pior">Flexibilidade de carga</span> é o menos importante.
          </p>
        </li>
        <li>
          <h2>Compara o resto com esses dois</h2>
          <div className="rolagem">
            <table className="tabela">
              <thead><tr><th /><th>Flexibilidade</th><th>Acessibilidade</th><th>Custo</th></tr></thead>
              <tbody>
                <tr><th scope="row">Custo sobre… (a<sub>Bj</sub>)</th><td>8</td><td>2</td><td>1</td></tr>
                <tr><th scope="row">… sobre Flexibilidade (a<sub>jW</sub>)</th><td>1</td><td>5</td><td>8</td></tr>
              </tbody>
            </table>
          </div>
          <p>Foram 2n − 3 = 3 comparações, contra n(n − 1)/2 = 3 do AHP. Com 9 critérios seriam 15 contra 36.</p>
        </li>
        <li>
          <h2>As respostas não fecham perfeitamente</h2>
          <p>
            Se Custo vale 2× Acessibilidade e Acessibilidade vale 5× Flexibilidade, Custo deveria valer
            2 × 5 = <b>10×</b> Flexibilidade. Mas o decisor disse <b>8×</b>. Não existe conjunto de pesos que acerte as três
            respostas ao mesmo tempo.
          </p>
        </li>
        <li>
          <h2>O modelo busca o menor erro máximo</h2>
          <div className="formula" role="math" aria-label="Modelo do BWM">
            <p>min ξ</p>
            <p>sujeito a |w<sub>B</sub>/w<sub>j</sub> − a<sub>Bj</sub>| ≤ ξ e |w<sub>j</sub>/w<sub>W</sub> − a<sub>jW</sub>| ≤ ξ para todo j</p>
            <p>Σ w<sub>j</sub> = 1, w<sub>j</sub> ≥ 0</p>
          </div>
          <p className="nota">
            O app resolve esse modelo de forma exata: para cada ξ fixo, as restrições viram lineares
            (−ξ·w<sub>j</sub> ≤ w<sub>B</sub> − a<sub>Bj</sub>·w<sub>j</sub> ≤ ξ·w<sub>j</sub>), e uma busca binária em ξ acha o menor valor viável.
          </p>
        </li>
        <li>
          <h2>O erro se espalha por igual</h2>
          <p>
            No ótimo, as três razões erram exatamente o mesmo ξ: (2 − ξ)(5 − ξ) = 8 + ξ, o que dá ξ* = 4 − √14 ≈ <b>0,2583</b>.
            Custo/Flexibilidade fica 8,26×, Custo/Acessibilidade 1,74× e Acessibilidade/Flexibilidade 4,74×.
          </p>
        </li>
        <li>
          <h2>Pesos e consistência</h2>
          {erro && <p className="erro" role="alert">{erro}</p>}
          {!rep && !erro && <p className="nota">Buscando o cálculo no servidor…{lento && ' O servidor gratuito pode levar até 1 minuto para acordar.'}</p>}
          {t && (
            <>
              <div className="rolagem">
                <table className="tabela">
                  <thead><tr><th>Critério</th><th>Artigo</th><th>Este app</th><th>Diferença</th></tr></thead>
                  <tbody>
                    {t.criterios.map((c) => (
                      <tr key={c.criterio}><td>{c.criterio}</td><td>{fmt(c.peso_publicado)}</td><td>{fmt(c.peso_calculado)}</td><Diferenca a={c.peso_publicado} b={c.peso_calculado} /></tr>
                    ))}
                    <tr><td>ξ*</td><td>{fmt(t.xi_publicado)}</td><td>{fmt(t.xi_calculado)}</td><Diferenca a={t.xi_publicado} b={t.xi_calculado} /></tr>
                  </tbody>
                </table>
              </div>
              <p>
                Taxa de consistência: CR = ξ* / CI = 0,2583 / 4,47 = <b>{fmt(t.taxa_consistencia, 3)}</b>. O CI = 4,47 é o maior
                erro possível quando a<sub>BW</sub> = 8 (Tabela 5 do artigo). Bem perto de zero: respostas coerentes.
              </p>
              <button className="btn primario" onClick={() => aoExemplo('transporte_rezaei2015')}>Abrir o exemplo do carro</button>
            </>
          )}
        </li>
      </ol>
    </div>
  )
}

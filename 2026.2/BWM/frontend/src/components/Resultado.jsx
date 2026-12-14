import { useEffect, useMemo, useState } from 'react'
import {
  CartesianGrid, Legend, Line, LineChart, ReferenceArea, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts'
import { api } from '../api.js'
import { CORES_CRITERIOS, fmt, interpretarCR, paraApi, pct } from '../util.js'

export default function Resultado({ problema, ir }) {
  const corpo = useMemo(() => paraApi(problema), [problema])
  const [res, setRes] = useState(null)
  const [erro, setErro] = useState('')
  const [lento, setLento] = useState(false)
  const [baixando, setBaixando] = useState('')

  useEffect(() => {
    let vivo = true
    setRes(null)
    setErro('')
    api.resolver(corpo, setLento)
      .then((r) => { if (vivo) setRes(r) })
      .catch((e) => { if (vivo) setErro(e.message) })
    return () => { vivo = false }
  }, [corpo])

  async function baixar(tipo) {
    setBaixando(tipo)
    setErro('')
    try {
      if (tipo === 'pdf') await api.baixar('/pdf', corpo, 'relatorio_bwm.pdf')
      if (tipo === 'csv') await api.baixar('/csv/resultado', corpo, 'resultado_bwm.csv')
      if (tipo === 'dados') await api.baixar('/csv/problema', corpo, 'problema_bwm.csv')
    } catch (e) {
      setErro(e.message)
    } finally {
      setBaixando('')
    }
  }

  if (erro && !res) {
    return (
      <section className="passo">
        <p className="erro" role="alert">{erro}</p>
        <button className="btn" onClick={() => ir('decidir/2')}>Revisar as comparações</button>
      </section>
    )
  }
  if (!res) {
    return (
      <section className="passo carregando" aria-busy="true">
        <p>Calculando os pesos…</p>
        {lento && <p className="nota">O servidor gratuito estava dormindo. A primeira resposta pode levar até 1 minuto.</p>}
      </section>
    )
  }

  const nl = res.nao_linear
  const ordemPesos = res.criterios.map((nome, j) => ({ nome, j })).sort((a, b) => nl.pesos[b.j] - nl.pesos[a.j])
  const maisPesado = ordemPesos[0]
  const cr = interpretarCR(nl.taxa_consistencia)
  const ce = res.consistencia_entrada
  const top = res.ranking[0]

  return (
    <div className="resultado">
      <section className="veredito">
        {top ? (
          <>
            <p className="nota">Melhor opção</p>
            <h2>{top.alternativa}</h2>
            <p>
              Ficou em 1º lugar com {fmt(top.pontuacao, 3)} pontos de 1 possível
              {res.ranking[1] && <>, {fmt(top.pontuacao - res.ranking[1].pontuacao, 3)} à frente de {res.ranking[1].alternativa}</>}.
              O critério que mais pesou foi <b>{maisPesado.nome}</b> ({pct(nl.pesos[maisPesado.j])}).
            </p>
          </>
        ) : (
          <>
            <p className="nota">Critério que mais pesa</p>
            <h2>{maisPesado.nome}, com {pct(nl.pesos[maisPesado.j])}</h2>
            <p>Cadastre opções no passo 3 para ver qual delas é a melhor.</p>
          </>
        )}
        <div className="acoes">
          <button className="btn primario" onClick={() => baixar('pdf')} disabled={!!baixando}>{baixando === 'pdf' ? 'Gerando…' : 'Baixar relatório PDF'}</button>
          <button className="btn" onClick={() => baixar('csv')} disabled={!!baixando}>Baixar resultado CSV</button>
          <button className="btn discreto" onClick={() => baixar('dados')} disabled={!!baixando}>Salvar dados em CSV</button>
        </div>
        {erro && <p className="erro" role="alert">{erro}</p>}
      </section>

      <section className="bloco">
        <h3>Peso de cada critério</h3>
        <p className="nota">
          {nl.multiplos_otimos
            ? 'Com essas respostas, mais de uma combinação de pesos tem o mesmo erro mínimo. A faixa azul mostra até onde cada peso pode ir; a barra é a solução do meio.'
            : 'Essa é a única combinação de pesos com o menor erro possível.'}
        </p>
        <ul className="barras-pesos">
          {ordemPesos.map(({ nome, j }) => {
            const [lo, hi] = nl.intervalos[j]
            const escala = Math.max(...nl.pesos, ...nl.intervalos.map((x) => x[1]))
            return (
              <li key={nome}>
                <span className="rotulo">
                  {nome}
                  {nome === res.melhor && <span className="tag melhor mini">mais importante</span>}
                  {nome === res.pior && <span className="tag pior mini">menos importante</span>}
                </span>
                <span className="trilho">
                  <span className="barra" style={{ width: `${(nl.pesos[j] / escala) * 100}%` }} />
                  {hi - lo > 1e-4 && (
                    <span className="intervalo" title={`de ${pct(lo)} a ${pct(hi)}`}
                      style={{ left: `${(lo / escala) * 100}%`, width: `${((hi - lo) / escala) * 100}%` }} />
                  )}
                  <span className="barra-linear" title={`modelo linear: ${pct(res.linear.pesos[j])}`}
                    style={{ width: `${(res.linear.pesos[j] / escala) * 100}%` }} />
                </span>
                <span className="valor">{pct(nl.pesos[j])}</span>
              </li>
            )
          })}
        </ul>
        <p className="legenda"><span><i className="lg nl" /> modelo original (Rezaei, 2015)</span><span><i className="lg lin" /> modelo linear (Rezaei, 2016)</span>{nl.multiplos_otimos && <span><i className="lg int" /> faixa de pesos com o mesmo erro mínimo</span>}</p>
      </section>

      <section className="bloco">
        <h3>As respostas foram coerentes?</h3>
        <div className={`regua cr-${cr.nivel}`}>
          <div className="regua-faixa" aria-hidden="true">
            <span style={{ left: `${Math.min(100, nl.taxa_consistencia * 100)}%` }} className="marcador" />
          </div>
          <div className="regua-legenda" aria-hidden="true"><span>0 (perfeito)</span><span>1 (o mais incoerente possível)</span></div>
        </div>
        <p><b>Taxa de consistência: {fmt(nl.taxa_consistencia, 3)}.</b> {cr.texto}</p>
        <p className="nota">
          O maior erro entre as respostas e os pesos calculados é ξ* = {fmt(nl.xi)}. A taxa divide esse erro pelo pior caso
          possível quando o mais importante vale {res.criterios.length && corpo.criterios.find((c) => c.nome === res.pior)?.melhor_sobre}× o menos importante (CI = {fmt(nl.indice_consistencia, 2)}).
          {ce.mais_incoerente && <> A resposta que mais destoa envolve <b>{ce.mais_incoerente}</b>.</>}
        </p>
        <details>
          <summary>Ver cada comparação: o que você disse e o que os pesos dizem</summary>
          <div className="rolagem">
            <table className="tabela">
              <thead><tr><th>Comparação</th><th>Você disse</th><th>Pelos pesos</th><th>Diferença</th></tr></thead>
              <tbody>
                {nl.erros.filter((e, i, arr) => arr.findIndex((x) => x.de === e.de && x.para === e.para) === i).map((e) => (
                  <tr key={`${e.de}-${e.para}`}>
                    <td>{e.de} sobre {e.para}</td>
                    <td>{fmt(e.informado, 0)}×</td>
                    <td>{fmt(e.obtido, 2)}×</td>
                    <td className={Math.abs(e.erro - nl.xi) < 1e-4 && nl.xi > 1e-6 ? 'destaque' : ''}>{fmt(e.erro, 3)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </details>
      </section>

      {res.ranking.length > 0 && <Ranking res={res} />}
      {res.sensibilidade.length > 0 && <Sensibilidade res={res} />}

      <div className="rodape-passo">
        <div className="acoes">
          <button className="btn" onClick={() => ir('decidir/2')}>Mudar as comparações</button>
          <button className="btn" onClick={() => ir('decidir/3')}>Mudar as opções</button>
        </div>
      </div>
    </div>
  )
}

function Ranking({ res }) {
  const posLinear = Object.fromEntries(res.ranking_linear.map((r) => [r.alternativa, r.posicao]))
  const max = Math.max(...res.ranking.map((r) => r.pontuacao))
  return (
    <section className="bloco">
      <h3>Ranking das opções</h3>
      <p className="nota">
        Cada valor vira uma nota de 0 a 1 dentro da coluna (1 é o melhor valor entre as opções) e é multiplicado pelo peso do
        critério. As cores mostram de onde vem a pontuação.
      </p>
      <ol className="ranking">
        {res.ranking.map((r) => (
          <li key={r.alternativa}>
            <span className="pos">{r.posicao}º</span>
            <span className="nome">{r.alternativa}</span>
            <span className="pilha" role="img" aria-label={`Pontuação ${fmt(r.pontuacao, 3)}`}>
              {r.contribuicoes.map((c, j) => (
                <span key={j} title={`${res.criterios[j]}: ${fmt(c, 3)}`}
                  style={{ width: `${(c / max) * 100}%`, background: CORES_CRITERIOS[j % CORES_CRITERIOS.length] }} />
              ))}
            </span>
            <span className="valor">{fmt(r.pontuacao, 3)}</span>
            {posLinear[r.alternativa] !== r.posicao && <span className="nota mini">({posLinear[r.alternativa]}º no modelo linear)</span>}
          </li>
        ))}
      </ol>
      <p className="legenda">
        {res.criterios.map((c, j) => (
          <span key={c}><i className="lg" style={{ background: CORES_CRITERIOS[j % CORES_CRITERIOS.length] }} /> {c} </span>
        ))}
      </p>
    </section>
  )
}

function Sensibilidade({ res }) {
  const maisSensivel = [...res.sensibilidade].sort((a, b) =>
    Math.min(a.peso_atual - a.estavel_de, a.estavel_ate - a.peso_atual) - Math.min(b.peso_atual - b.estavel_de, b.estavel_ate - b.peso_atual))[0]
  const [crit, setCrit] = useState(maisSensivel.criterio)
  const s = res.sensibilidade.find((x) => x.criterio === crit) || maisSensivel
  const dados = s.pesos.map((t, k) => {
    const linha = { peso: Math.round(t * 100) }
    s.pontuacoes[k].forEach((v, i) => { linha[res.alternativas[i]] = v })
    return linha
  })
  const lider = res.ranking[0].alternativa
  return (
    <section className="bloco">
      <h3>E se o peso mudar?</h3>
      <p className="nota">
        Escolha um critério para variar o peso dele de 0% a 100%; os outros mudam na mesma proporção. A faixa sombreada é
        onde <b>{lider}</b> continua em 1º lugar.
      </p>
      <label className="campo">
        Critério
        <select value={crit} onChange={(e) => setCrit(e.target.value)}>
          {res.sensibilidade.map((x) => <option key={x.criterio}>{x.criterio}</option>)}
        </select>
      </label>
      <p>
        {lider} segue em 1º enquanto o peso de <b>{s.criterio}</b> ficar entre <b>{pct(s.estavel_de, 0)}</b> e <b>{pct(s.estavel_ate, 0)}</b> (hoje é {pct(s.peso_atual, 0)}).
      </p>
      <div className="grafico">
        <ResponsiveContainer width="100%" height={300}>
          <LineChart data={dados} margin={{ top: 24, right: 16, bottom: 8, left: 0 }}>
            <CartesianGrid stroke="#d3dce6" strokeDasharray="3 3" />
            <ReferenceArea x1={Math.round(s.estavel_de * 100)} x2={Math.round(s.estavel_ate * 100)} fill="#0E7C66" fillOpacity={0.08} />
            <XAxis dataKey="peso" type="number" domain={[0, 100]} unit="%" tick={{ fontSize: 12 }} />
            <YAxis tick={{ fontSize: 12 }} domain={[0, 1]} width={40} />
            <Tooltip formatter={(v) => fmt(v, 3)} labelFormatter={(l) => `peso de ${s.criterio}: ${l}%`} />
            <Legend />
            <ReferenceLine x={Math.round(s.peso_atual * 100)} stroke="#14233A" strokeDasharray="4 3" label={{ value: 'hoje', position: 'top', fontSize: 11 }} />
            {res.alternativas.map((a, i) => (
              <Line key={a} dataKey={a} name={a} dot={false} strokeWidth={a === lider ? 3 : 1.8}
                stroke={CORES_CRITERIOS[(i + 3) % CORES_CRITERIOS.length]} isAnimationActive={false} />
            ))}
          </LineChart>
        </ResponsiveContainer>
      </div>
    </section>
  )
}

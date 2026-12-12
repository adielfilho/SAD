import { useRef, useState } from 'react'
import { api } from '../api.js'
import { ajustar, daApi, ESCALA, incoerencia, lerNumero, pendencias } from '../util.js'
import Resultado from './Resultado.jsx'

const PASSOS = ['Critérios', 'Comparações', 'Opções', 'Resultado']

export default function Assistente({ passo, problema, setProblema, ir, aoNovo }) {
  const faltando = pendencias(problema, Math.min(passo, 3))
  const podeIr = (n) => n <= 1 || pendencias(problema, Math.min(n - 1, 3)).length === 0

  return (
    <div className="pagina assistente">
      <div className="assistente-topo">
        <textarea className="titulo-problema" rows={1} value={problema.titulo} placeholder="Que decisão você está tomando?"
          aria-label="Título da decisão" onChange={(e) => setProblema({ ...problema, titulo: e.target.value.replace(/\n/g, ' ') })} />
        <button className="btn discreto" onClick={() => { if (window.confirm('Apagar tudo e começar do zero?')) aoNovo() }}>
          Começar do zero
        </button>
      </div>
      {problema.descricao && <p className="nota">{problema.descricao}</p>}

      <nav className="trilha" aria-label="Passos">
        <ol>
          {PASSOS.map((nome, i) => {
            const n = i + 1
            const ok = podeIr(n)
            return (
              <li key={nome} className={n === passo ? 'atual' : n < passo ? 'feito' : ''}>
                <button disabled={!ok} aria-current={n === passo ? 'step' : undefined} onClick={() => ir(`decidir/${n}`)}>
                  <span className="n">{n}</span>{nome}
                </button>
              </li>
            )
          })}
        </ol>
      </nav>

      {passo === 1 && <PassoCriterios problema={problema} setProblema={setProblema} />}
      {passo === 2 && <PassoComparacoes problema={problema} setProblema={setProblema} />}
      {passo === 3 && <PassoOpcoes problema={problema} setProblema={setProblema} />}
      {passo === 4 && <Resultado problema={problema} ir={ir} />}

      {passo < 4 && (
        <div className="rodape-passo">
          {faltando.length > 0 && (
            <ul className="pendencias" aria-live="polite">{faltando.map((f) => <li key={f}>{f}</li>)}</ul>
          )}
          <div className="acoes">
            {passo > 1 && <button className="btn" onClick={() => ir(`decidir/${passo - 1}`)}>Voltar</button>}
            <button className="btn primario" disabled={faltando.length > 0} onClick={() => ir(`decidir/${passo + 1}`)}>
              {passo === 3 ? (problema.alternativas.length ? 'Calcular resultado' : 'Calcular só os pesos') : 'Continuar'}
            </button>
          </div>
        </div>
      )}
    </div>
  )
}

/* ------------------------------------------------------------------ */

function PassoCriterios({ problema, setProblema }) {
  const arquivo = useRef(null)
  const [msgCsv, setMsgCsv] = useState('')
  const { criterios, melhor, pior } = problema

  const mudar = (j, campo, valor) => {
    const c = criterios.map((x, k) => (k === j ? { ...x, [campo]: valor } : x))
    setProblema({ ...problema, criterios: c })
  }
  const marcar = (papel, j) => {
    let s = { ...problema, [papel]: j }
    if (papel === 'melhor' && s.pior === j) s.pior = null
    if (papel === 'pior' && s.melhor === j) s.melhor = null
    setProblema(ajustar(s))
  }
  const adicionar = () => setProblema({
    ...problema,
    criterios: [...criterios, { nome: '', sentido: 'max', unidade: '', bo: 2, ow: 2 }],
    alternativas: problema.alternativas.map((a) => ({ ...a, valores: [...a.valores, ''] })),
  })
  const remover = (j) => {
    const ajusta = (i) => (i === j ? null : i > j ? i - 1 : i)
    setProblema(ajustar({
      ...problema,
      criterios: criterios.filter((_, k) => k !== j),
      melhor: melhor == null ? null : ajusta(melhor),
      pior: pior == null ? null : ajusta(pior),
      alternativas: problema.alternativas.map((a) => ({ ...a, valores: a.valores.filter((_, k) => k !== j) })),
    }))
  }

  async function importar(e) {
    const f = e.target.files?.[0]
    e.target.value = ''
    if (!f) return
    setMsgCsv('Lendo o arquivo…')
    try {
      const p = await api.importarCsv(f)
      p.titulo = problema.titulo || f.name.replace(/\.csv$/i, '')
      setProblema(daApi(p))
      setMsgCsv(`Importado: ${p.criterios.length} critérios e ${p.alternativas.length} opções.`)
    } catch (err) {
      setMsgCsv(err.message)
    }
  }

  return (
    <section className="passo" aria-labelledby="t1">
      <div className="passo-cabeca">
        <div>
          <h2 id="t1">Quais critérios importam nessa decisão?</h2>
          <p className="nota">Depois marque o que mais pesa (verde) e o que menos pesa (vinho). Os outros ficam entre os dois.</p>
        </div>
        <div className="csv-acoes">
          <button className="btn" onClick={() => arquivo.current.click()}>Importar CSV</button>
          <a className="link" href="/modelo_bwm.csv" download>Baixar modelo de CSV</a>
          <input ref={arquivo} type="file" accept=".csv,text/csv" hidden onChange={importar} />
        </div>
      </div>
      {msgCsv && <p className="nota" role="status">{msgCsv}</p>}

      <div className="tabela-criterios" role="table" aria-label="Critérios">
        <div className="linha-crit cab" role="row">
          <span role="columnheader">Critério</span>
          <span role="columnheader">Para as opções, é melhor ter</span>
          <span role="columnheader">Unidade (opcional)</span>
          <span role="columnheader">Importância</span>
          <span />
        </div>
        {criterios.map((c, j) => (
          <div key={j} role="row" className={`linha-crit ${j === melhor ? 'eh-melhor' : ''} ${j === pior ? 'eh-pior' : ''}`}>
            <input role="cell" value={c.nome} placeholder={`Critério ${j + 1}`} aria-label={`Nome do critério ${j + 1}`}
              onChange={(e) => mudar(j, 'nome', e.target.value)} />
            <div role="cell" className="segmento" aria-label="Sentido">
              <button className={c.sentido === 'max' ? 'on' : ''} aria-pressed={c.sentido === 'max'} onClick={() => mudar(j, 'sentido', 'max')}>mais</button>
              <button className={c.sentido === 'min' ? 'on' : ''} aria-pressed={c.sentido === 'min'} onClick={() => mudar(j, 'sentido', 'min')}>menos</button>
            </div>
            <input role="cell" value={c.unidade || ''} placeholder="R$, km, nota…" aria-label={`Unidade de ${c.nome || 'critério'}`}
              onChange={(e) => mudar(j, 'unidade', e.target.value)} />
            <div role="cell" className="papel">
              <button className={`pil melhor ${j === melhor ? 'on' : ''}`} aria-pressed={j === melhor} onClick={() => marcar('melhor', j)}>Mais importante</button>
              <button className={`pil pior ${j === pior ? 'on' : ''}`} aria-pressed={j === pior} onClick={() => marcar('pior', j)}>Menos importante</button>
            </div>
            <button role="cell" className="remover" aria-label={`Remover ${c.nome || 'critério'}`} disabled={criterios.length <= 2} onClick={() => remover(j)}>×</button>
          </div>
        ))}
      </div>
      <button className="btn discreto" onClick={adicionar} disabled={criterios.length >= 9}>+ Adicionar critério</button>
    </section>
  )
}

/* ------------------------------------------------------------------ */

function Escala({ valor, onChange, rotulo }) {
  return (
    <div className="escala" role="radiogroup" aria-label={rotulo}>
      {Object.keys(ESCALA).map((n) => (
        <button key={n} role="radio" aria-checked={Number(n) === valor} title={ESCALA[n]}
          className={Number(n) === valor ? 'on' : ''} onClick={() => onChange(Number(n))}>{n}</button>
      ))}
    </div>
  )
}

function PassoComparacoes({ problema, setProblema }) {
  const { criterios, melhor: b, pior: w } = problema
  const nB = criterios[b].nome
  const nW = criterios[w].nome
  const mudar = (j, campo, v) => {
    const c = criterios.map((x, k) => (k === j ? { ...x, [campo]: v } : x))
    setProblema(ajustar({ ...problema, criterios: c }, campo))
  }
  const inc = incoerencia(problema)

  return (
    <section className="passo" aria-labelledby="t2">
      <h2 id="t2">Quanto mais importante?</h2>
      <p className="nota">1 é igual, 3 é moderadamente, 5 é fortemente, 7 é muito e 9 é extremamente mais importante. Os números do meio também valem.</p>

      <div className="duas-colunas">
        <div className="coluna-comp">
          <h3><span className="tag melhor">{nB}</span> comparado com os outros</h3>
          {criterios.map((c, j) => j === b ? null : (
            <div className="comp" key={j}>
              <p><span className="tag melhor">{nB}</span> é <b className="vezes">{c.bo}×</b> mais importante que <span className={`tag ${j === w ? 'pior' : ''}`}>{c.nome}</span></p>
              <Escala valor={c.bo} rotulo={`${nB} sobre ${c.nome}`} onChange={(v) => mudar(j, 'bo', v)} />
              <small>{ESCALA[c.bo]}</small>
            </div>
          ))}
        </div>
        <div className="coluna-comp">
          <h3>Os outros comparados com <span className="tag pior">{nW}</span></h3>
          {criterios.map((c, j) => j === w ? null : (
            <div className="comp" key={j}>
              <p><span className={`tag ${j === b ? 'melhor' : ''}`}>{c.nome}</span> é <b className="vezes">{c.ow}×</b> mais importante que <span className="tag pior">{nW}</span></p>
              <Escala valor={c.ow} rotulo={j === b ? `${c.nome} sobre ${nW}, repetida da outra coluna` : `${c.nome} sobre ${nW}`} onChange={(v) => mudar(j, 'ow', v)} />
              <small>{j === b ? 'é a mesma resposta da outra coluna' : ESCALA[c.ow]}</small>
            </div>
          ))}
        </div>
      </div>

      {inc && (
        <aside className="aviso" role="status">
          <b>Uma checagem rápida:</b> você disse que {nB} é {criterios[inc.indice].bo}× {inc.nome} e
          que {inc.nome} é {criterios[inc.indice].ow}× {nW}. Juntando as duas, {nB} seria {inc.produto}× {nW}, mas a resposta direta foi {inc.esperado}×.
          {inc.cr > 0.25 ? ' A diferença é grande; vale rever.' : ' Pequenas diferenças são normais; o método acomoda.'}
        </aside>
      )}
    </section>
  )
}

/* ------------------------------------------------------------------ */

function PassoOpcoes({ problema, setProblema }) {
  const { criterios, alternativas } = problema
  const mudarNome = (i, v) => setProblema({ ...problema, alternativas: alternativas.map((a, k) => (k === i ? { ...a, nome: v } : a)) })
  const mudarValor = (i, j, v) => setProblema({
    ...problema,
    alternativas: alternativas.map((a, k) => (k === i ? { ...a, valores: a.valores.map((x, m) => (m === j ? v : x)) } : a)),
  })
  const adicionar = () => setProblema({
    ...problema,
    alternativas: [...alternativas, { nome: `Opção ${alternativas.length + 1}`, valores: criterios.map(() => '') }],
  })
  const remover = (i) => setProblema({ ...problema, alternativas: alternativas.filter((_, k) => k !== i) })

  return (
    <section className="passo" aria-labelledby="t3">
      <h2 id="t3">Quais opções você está avaliando?</h2>
      <p className="nota">
        Preencha o valor de cada opção em cada critério. Notas subjetivas também servem (de 1 a 10, por exemplo).
        Este passo é opcional: sem opções, o app calcula só os pesos.
      </p>
      {alternativas.length > 0 && (
        <div className="rolagem">
          <table className="matriz">
            <thead>
              <tr>
                <th scope="col">Opção</th>
                {criterios.map((c, j) => (
                  <th scope="col" key={j}>
                    {c.nome}
                    <small>{c.sentido === 'max' ? 'maior é melhor' : 'menor é melhor'}{c.unidade ? ` · ${c.unidade}` : ''}</small>
                  </th>
                ))}
                <th />
              </tr>
            </thead>
            <tbody>
              {alternativas.map((a, i) => (
                <tr key={i}>
                  <th scope="row"><input value={a.nome} aria-label={`Nome da opção ${i + 1}`} onChange={(e) => mudarNome(i, e.target.value)} /></th>
                  {criterios.map((c, j) => (
                    <td key={j}>
                      <input inputMode="decimal" value={a.valores[j] ?? ''} aria-label={`${c.nome} de ${a.nome}`}
                        className={a.valores[j] !== '' && Number.isNaN(lerNumero(a.valores[j])) ? 'invalido' : ''}
                        onChange={(e) => mudarValor(i, j, e.target.value)} />
                    </td>
                  ))}
                  <td><button className="remover" aria-label={`Remover ${a.nome}`} onClick={() => remover(i)}>×</button></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <button className="btn discreto" onClick={adicionar}>+ Adicionar opção</button>
    </section>
  )
}

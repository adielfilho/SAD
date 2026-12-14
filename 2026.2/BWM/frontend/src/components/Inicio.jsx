import { useState } from 'react'
import { ESCALA } from '../util.js'

const EXEMPLOS = [
  { id: 'notebook', titulo: 'Notebook para a faculdade', detalhe: '5 critérios, 4 modelos' },
  { id: 'apartamento', titulo: 'Apartamento perto do campus', detalhe: '4 critérios, 4 bairros do Recife' },
  { id: 'transporte_rezaei2015', titulo: 'Meio de transporte de carga', detalhe: 'Exemplo 1 do artigo de Rezaei (2015)' },
  { id: 'carro_rezaei2016', titulo: 'Compra de um carro', detalhe: 'Exemplo de Rezaei (2016), com intervalos de peso' },
]

/** Demonstração do hero: as três respostas do exemplo do artigo, com o valor editável. */
function Demo() {
  const [a, setA] = useState({ custoAcesso: 2, acessoFlex: 5, custoFlex: 8 })
  const esperado = a.custoAcesso * a.acessoFlex
  const coerente = esperado === a.custoFlex
  const num = (k) => (
    <select className="demo-num" value={a[k]} aria-label="Quantas vezes"
      onChange={(e) => setA({ ...a, [k]: Number(e.target.value) })}>
      {Object.keys(ESCALA).map((n) => <option key={n} value={n}>{n}×</option>)}
    </select>
  )
  return (
    <div className="demo" aria-live="polite">
      <div className="eixo" aria-hidden="true">
        <span className="polo pior">menos importante</span>
        <span className="linha" />
        <span className="polo melhor">mais importante</span>
      </div>
      <p className="frase"><span className="tag melhor">Custo</span> é {num('custoFlex')} mais importante que <span className="tag pior">Flexibilidade</span></p>
      <p className="frase"><span className="tag melhor">Custo</span> é {num('custoAcesso')} mais importante que <span className="tag">Acessibilidade</span></p>
      <p className="frase"><span className="tag">Acessibilidade</span> é {num('acessoFlex')} mais importante que <span className="tag pior">Flexibilidade</span></p>
      <p className={`demo-veredito ${coerente ? 'ok' : 'alerta'}`}>
        {coerente
          ? 'Respostas totalmente coerentes: os pesos saem exatos.'
          : `Pelas duas últimas, Custo valeria ${esperado}× Flexibilidade, não ${a.custoFlex}×. O BWM acha os pesos que erram o mínimo possível.`}
      </p>
    </div>
  )
}

export default function Inicio({ aoComecar, aoExemplo, erro }) {
  return (
    <div className="pagina inicio">
      <section className="hero">
        <div className="hero-texto">
          <h1>Decida comparando tudo com o melhor e com o pior.</h1>
          <p className="lead">
            Diga qual critério mais importa e qual menos importa na sua escolha. Compare os outros com esses dois,
            de 1 a 9. O app calcula o peso de cada critério, avisa se as respostas se contradizem e ordena as suas opções.
          </p>
          <div className="acoes">
            <button className="btn primario" onClick={aoComecar}>Começar uma decisão</button>
            <a className="btn" href="#artigo">Ver o exemplo do artigo</a>
          </div>
        </div>
      </section>

      <section className="faixa">
        <h2>Como funciona</h2>
        <ol className="passos-como">
          <li><b>Liste os critérios</b> e marque o mais e o menos importante.</li>
          <li><b>Compare</b> o mais importante com cada um, e cada um com o menos importante.</li>
          <li><b>Cadastre as opções</b> que você está avaliando, se quiser um ranking.</li>
          <li><b>Veja o resultado:</b> pesos, coerência das respostas, ranking e o quanto ele aguenta mudanças.</li>
        </ol>
      </section>

      <section className="faixa">
        <h2>Comece por um exemplo</h2>
        {erro && <p className="erro" role="alert">{erro}</p>}
        <ul className="lista-exemplos">
          {EXEMPLOS.map((e) => (
            <li key={e.id}>
              <button onClick={() => aoExemplo(e.id)}>
                <span className="ex-titulo">{e.titulo}</span>
                <span className="ex-detalhe">{e.detalhe}</span>
              </button>
            </li>
          ))}
        </ul>
      </section>
    </div>
  )
}

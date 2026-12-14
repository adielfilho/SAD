import { useEffect, useState } from 'react'
import { api } from './api.js'
import { daApi, problemaVazio } from './util.js'
import Inicio from './components/Inicio.jsx'
import Assistente from './components/Assistente.jsx'
import Artigo from './components/Artigo.jsx'

const CHAVE = 'bwm-problema-v1'

function lerRota() {
  const h = window.location.hash.replace('#', '')
  const [pagina, passo] = h.split('/')
  if (pagina === 'decidir') return { pagina, passo: Math.min(4, Math.max(1, Number(passo) || 1)) }
  if (pagina === 'artigo') return { pagina }
  return { pagina: 'inicio' }
}

function carregar() {
  try {
    const t = localStorage.getItem(CHAVE)
    return t ? JSON.parse(t) : problemaVazio()
  } catch {
    return problemaVazio()
  }
}

export default function App() {
  const [rota, setRota] = useState(lerRota)
  const [problema, setProblema] = useState(carregar)
  const [erroExemplo, setErroExemplo] = useState('')

  useEffect(() => {
    const f = () => { setRota(lerRota()); window.scrollTo({ top: 0 }) }
    window.addEventListener('hashchange', f)
    return () => window.removeEventListener('hashchange', f)
  }, [])

  useEffect(() => {
    try { localStorage.setItem(CHAVE, JSON.stringify(problema)) } catch { /* modo privado */ }
  }, [problema])

  const ir = (h) => { window.location.hash = h }

  async function abrirExemplo(id, passo = 4) {
    setErroExemplo('')
    try {
      const ex = await api.exemplo(id)
      setProblema(daApi(ex))
      ir(`decidir/${passo}`)
    } catch (e) {
      setErroExemplo(e.message)
    }
  }

  function novo() {
    setProblema(problemaVazio())
    ir('decidir/1')
  }

  return (
    <>
      <a className="pular" href="#conteudo">Pular para o conteúdo</a>
      <header className="topo">
        <a className="marca" href="#inicio" aria-label="Início">
          <span className="marca-polos" aria-hidden="true"><i className="m" /><b /><i className="p" /></span>
          Best-Worst Method
        </a>
        <nav aria-label="Principal">
          <a href="#inicio" aria-current={rota.pagina === 'inicio' ? 'page' : undefined}>Início</a>
          <a href="#decidir/1" aria-current={rota.pagina === 'decidir' ? 'page' : undefined}>Decidir</a>
          <a href="#artigo" aria-current={rota.pagina === 'artigo' ? 'page' : undefined}>O artigo</a>
        </nav>
      </header>
      <main id="conteudo">
        {rota.pagina === 'inicio' && <Inicio aoComecar={novo} aoExemplo={abrirExemplo} erro={erroExemplo} />}
        {rota.pagina === 'decidir' && (
          <Assistente passo={rota.passo} problema={problema} setProblema={setProblema} ir={ir} aoNovo={novo} />
        )}
        {rota.pagina === 'artigo' && <Artigo aoExemplo={abrirExemplo} />}
      </main>
      <footer className="rodape">
        <p>
          Projeto de Sistemas de Apoio à Decisão | CIn-UFPE - 2026.2 | Isaac Manoel Teixeira da Silva,
          Isabelle Tenório Vaz Bezerra e Lucas Ronaldo Torres da Silva.
        </p>
        <p>
          Método: Rezaei, J. (2015). <a href="https://doi.org/10.1016/j.omega.2014.11.009">Best-worst multi-criteria
          decision-making method</a>. <i>Omega</i>, 53, 49-57.
        </p>
      </footer>
    </>
  )
}

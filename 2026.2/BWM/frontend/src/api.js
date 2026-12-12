export const API_URL = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '')

async function pedir(caminho, opcoes = {}, aoDemorar) {
  // O plano gratuito do Render "dorme"; a primeira chamada pode levar até 1 minuto.
  const aviso = aoDemorar ? setTimeout(() => aoDemorar(true), 4000) : null
  try {
    const r = await fetch(`${API_URL}${caminho}`, opcoes)
    if (!r.ok) {
      let msg = `Erro ${r.status}`
      try {
        const corpo = await r.json()
        msg = typeof corpo.detail === 'string'
          ? corpo.detail
          : (corpo.detail || []).map((d) => d.msg).join(' ') || msg
      } catch { /* resposta sem JSON */ }
      throw new Error(msg)
    }
    return r
  } catch (e) {
    if (e instanceof TypeError) throw new Error('Não foi possível falar com o servidor. Confira sua conexão e tente de novo.')
    throw e
  } finally {
    if (aviso) { clearTimeout(aviso); aoDemorar(false) }
  }
}

const json = (corpo) => ({ method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(corpo) })

export const api = {
  exemplos: () => pedir('/exemplos').then((r) => r.json()),
  exemplo: (id) => pedir(`/exemplos/${id}`).then((r) => r.json()),
  resolver: (problema, aoDemorar) => pedir('/resolver', json(problema), aoDemorar).then((r) => r.json()),
  replicacao: (aoDemorar) => pedir('/replicacao', {}, aoDemorar).then((r) => r.json()),
  importarCsv: (arquivo) => {
    const fd = new FormData()
    fd.append('arquivo', arquivo)
    return pedir('/csv/importar', { method: 'POST', body: fd }).then((r) => r.json())
  },
  baixar: async (caminho, problema, nome) => {
    const r = await pedir(caminho, json(problema))
    const blob = await r.blob()
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = nome
    document.body.appendChild(a)
    a.click()
    a.remove()
    setTimeout(() => URL.revokeObjectURL(url), 1000)
  },
}

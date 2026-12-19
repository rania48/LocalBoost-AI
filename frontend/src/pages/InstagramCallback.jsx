import { useEffect, useRef, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { Card, Spinner } from '../components/ui.jsx'
import { api } from '../services/api.js'

// Page de retour après l'autorisation chez Instagram : le code est transmis au backend, qui l'échange contre un jeton.
export default function InstagramCallback() {
  const [params] = useSearchParams()
  const [state, setState] = useState({ status: 'loading', message: '' })
  const sent = useRef(false)
  useEffect(() => {
    if (sent.current) return
    sent.current = true
    if (params.get('error')) return setState({ status: 'error', message: 'Autorisation refusée sur Instagram.' })
    api.instagramCallback(params.get('code') || '', params.get('state') || '')
      .then(() => setState({ status: 'ok', message: 'Compte Instagram connecté en lecture seule.' }))
      .catch((e) => setState({ status: 'error', message: e.message }))
  }, [params])
  return (
    <Card title="Connexion Instagram">
      {state.status === 'loading' ? <Spinner /> : <p className={state.status === 'ok' ? 'success' : 'error'}>{state.message}</p>}
      <Link to="/app">Retour à mon commerce</Link>
    </Card>
  )
}

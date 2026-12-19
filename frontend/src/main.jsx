import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter, Route, Routes } from 'react-router-dom'
import 'leaflet/dist/leaflet.css'
import './styles.css'
import { AuthProvider, ProtectedLayout, PublicLayout } from './components/Layout.jsx'
import { ConfigProvider, ToastProvider } from './components/ui.jsx'
import Home from './pages/Home.jsx'
import { Confirm, Forgot, Login, Register, Reset } from './pages/Auth.jsx'
import Business from './pages/Business.jsx'
import AnalysisRun from './pages/AnalysisRun.jsx'
import Report from './pages/Report.jsx'
import Plan from './pages/Plan.jsx'
import Results from './pages/Results.jsx'
import Review from './pages/Review.jsx'
import Settings from './pages/Settings.jsx'
import InstagramCallback from './pages/InstagramCallback.jsx'

function NotFound() {
  return <div className="center-page"><h1>Page introuvable</h1><a href="/">Retour à l'accueil</a></div>
}

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <BrowserRouter>
      <ToastProvider>
        <ConfigProvider>
          <AuthProvider>
            <Routes>
              <Route element={<PublicLayout />}>
                <Route path="/" element={<Home />} />
                <Route path="/inscription" element={<Register />} />
                <Route path="/connexion" element={<Login />} />
                <Route path="/confirmer" element={<Confirm />} />
                <Route path="/mot-de-passe-oublie" element={<Forgot />} />
                <Route path="/reinitialiser" element={<Reset />} />
              </Route>
              <Route path="/app" element={<ProtectedLayout />}>
                <Route index element={<Business />} />
                <Route path="analyses/:id/progression" element={<AnalysisRun />} />
                <Route path="analyses/:id" element={<Report />} />
                <Route path="plans/:id" element={<Plan />} />
                <Route path="plans/:id/resultats" element={<Results />} />
                <Route path="plans/:id/bilan" element={<Review />} />
                <Route path="parametres" element={<Settings />} />
              </Route>
              <Route path="/instagram/callback" element={<ProtectedLayout />}>
                <Route index element={<InstagramCallback />} />
              </Route>
              <Route path="*" element={<NotFound />} />
            </Routes>
          </AuthProvider>
        </ConfigProvider>
      </ToastProvider>
    </BrowserRouter>
  </React.StrictMode>,
)

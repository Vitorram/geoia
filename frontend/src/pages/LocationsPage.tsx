import { Navigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import { DashboardLayout } from '../components/DashboardLayout'
import { LocationExplorer } from '../components/LocationExplorer'

export function LocationsPage() {
  const { user } = useAuth()
  if (!user) return <Navigate to="/login" replace />
  return <DashboardLayout><div className="explore-page-heading"><p>SEU GUIA LOCAL <span>·</span> EXPLORAR</p><h1>Encontre o que tem por perto.</h1><span>Pesquise um endereço, escolha uma categoria e explore no mapa.</span></div><LocationExplorer/></DashboardLayout>
}

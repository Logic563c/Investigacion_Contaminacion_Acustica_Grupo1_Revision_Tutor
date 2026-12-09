import React, { lazy, Suspense, useCallback } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Link, Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { api } from './api.js'
import { Aviso, EstadoConsulta, Panel, useConsulta } from './comunes.jsx'
import Cierre from './participante/Cierre.jsx'
import Consentimiento from './participante/Consentimiento.jsx'
import Cuestionario from './participante/Cuestionario.jsx'
import Identificacion from './participante/Identificacion.jsx'
import Inicio from './participante/Inicio.jsx'
import Instrucciones from './participante/Instrucciones.jsx'
import Practica from './participante/Practica.jsx'
import Tarea from './participante/Tarea.jsx'
import './styles.css'

const Investigador = lazy(() => import('./investigador/Investigador.jsx'))
export const VERSION_INTERFAZ = '0.5.0-sprint4'

function PrepararTarea({ pantalla: Pantalla }) {
  const cargar = useCallback(async signal => {
    const d = await api.versiones(signal)
    const configuracion = d.versiones[d.version_activa]
    if (!configuracion) throw new Error('La configuración de la tarea no está disponible. Vuelva a intentarlo.')
    return configuracion
  }, [])
  const consulta = useConsulta(cargar)
  if (consulta.datos) return <Pantalla configuracion={consulta.datos} />
  return <Panel titulo="Preparación de la tarea">
    <EstadoConsulta consulta={consulta} cargando="Cargando configuración de la tarea…">{() => null}</EstadoConsulta>
  </Panel>
}

function App() {
  const ubicacion = useLocation()
  const enInvestigador = ubicacion.pathname.startsWith('/investigador')
  const salud = useConsulta(api.salud)
  const estado = salud.cargando ? 'Comprobando conexión' : salud.datos?.ok
    ? (salud.datos.entorno === 'demo' ? 'Modo demostración' : 'Piloto autorizado') : 'Aplicación sin conexión'
  return <>
    <a className="saltar" href="#contenido">Saltar al contenido</a>
    <header className="cabecera"><div className="cabecera-interior">
      <Link className="marca" to={enInvestigador ? '/investigador' : '/'} aria-label="ESPE Grupo 1">
        <b>ESPE</b><span>Investigación · Grupo 1</span>
      </Link>
      <nav aria-label="Principal">
        {enInvestigador ? <Link to="/">Vista participante</Link> : <Link to="/">Inicio</Link>}
        <span className={`estado ${salud.datos?.ok ? 'estado-listo' : salud.error ? 'estado-fallo' : ''}`} role="status">{estado}</span>
      </nav>
    </div></header>
    <main className={`contenido${enInvestigador ? ' contenido-investigador' : ''}`} id="contenido" tabIndex={-1}>
      <Suspense fallback={<Aviso>Cargando módulo del investigador…</Aviso>}>
        <Routes>
          <Route path="/" element={<Inicio />} />
          <Route path="/consentimiento" element={<Consentimiento />} />
          <Route path="/identificacion" element={<Identificacion />} />
          <Route path="/instrucciones" element={<PrepararTarea pantalla={Instrucciones} />} />
          <Route path="/practica" element={<PrepararTarea pantalla={Practica} />} />
          <Route path="/tarea" element={<Tarea />} />
          <Route path="/cuestionario" element={<Cuestionario />} />
          <Route path="/cierre" element={<Cierre />} />
          <Route path="/investigador/*" element={<Investigador />} />
          <Route path="*" element={<Navigate to="/" />} />
        </Routes>
      </Suspense>
    </main>
    <footer><div className="pie-interior">
      <span>ESPE · Grupo 1 · Prototipo {VERSION_INTERFAZ}</span>
      {!enInvestigador && <Link to="/investigador">Acceso del investigador</Link>}
    </div></footer>
  </>
}

createRoot(document.getElementById('root')).render(<React.StrictMode><BrowserRouter><App /></BrowserRouter></React.StrictMode>)

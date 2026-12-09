import { Navigate, useNavigate } from 'react-router-dom'
import { Panel, Pasos } from '../comunes.jsx'
import { leerEstado } from '../estado.js'

export default function Instrucciones({ configuracion }) {
  const navigate = useNavigate()
  if (!leerEstado().sesionId) return <Navigate to="/consentimiento" />
  const c = configuracion
  return <Panel titulo="Instrucciones">
    <Pasos actual={3} />
    <p>Use un teclado físico y mantenga la ventana de la tarea visible.</p><ol className="lista">
      <li>Primero aparece una cruz (+). Mire el centro de la pantalla.</li>
      <li>Si aparece <strong>{c.caracter_objetivo}</strong>, pulse la barra <kbd>ESPACIO</kbd> una sola vez, lo antes posible.</li>
      <li>Si aparece <strong>{c.caracter_no_objetivo}</strong>, no pulse nada.</li>
      <li>No cambie de pestaña ni de ventana hasta terminar: los ensayos interrumpidos se excluyen.</li>
    </ol>
    <p>Antes de la evaluación hará una práctica de {c.practica_n_ensayos ?? 6} ensayos con retroalimentación.
      Para continuar se piden {c.practica_min_correctas ?? 5} respuestas correctas.</p>
    <button className="btn" onClick={() => navigate('/practica')}>Ir a la práctica</button>
  </Panel>
}

import { useMemo, useRef, useState } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { Aviso, Panel, Pasos } from '../comunes.jsx'
import CorredorEnsayos, { esCorrectoPractica } from '../components/CorredorEnsayos.jsx'
import { guardarEstado, leerEstado } from '../estado.js'

// Secuencia fija de práctica (no se guarda en la base: no es un bloque de evaluación).
const PRACTICA = [
  { orden: 1, tipo_estimulo: 'objetivo' }, { orden: 2, tipo_estimulo: 'no_objetivo' },
  { orden: 3, tipo_estimulo: 'objetivo' }, { orden: 4, tipo_estimulo: 'no_objetivo' },
  { orden: 5, tipo_estimulo: 'objetivo' }, { orden: 6, tipo_estimulo: 'objetivo' },
]

export default function Practica({ configuracion }) {
  const navigate = useNavigate()
  const [intento, setIntento] = useState(0)
  const [estado, setEstado] = useState('inicio') // inicio | corriendo | resultado
  const [correctas, setCorrectas] = useState(0)
  const conteo = useRef(0)
  const conf = useMemo(() => ({ ...configuracion }), [configuracion])
  const minimo = conf.practica_min_correctas ?? 5
  const maxIntentos = conf.practica_max_intentos ?? 3
  if (!leerEstado().sesionId) return <Navigate to="/consentimiento" />

  function iniciar() {
    conteo.current = 0
    setIntento(i => i + 1)
    setEstado('corriendo')
    if (document.activeElement instanceof HTMLElement) document.activeElement.blur()
  }
  function terminar() {
    setCorrectas(conteo.current)
    if (conteo.current >= minimo) guardarEstado({ practicaSuperada: true })
    setEstado('resultado')
  }
  const supero = correctas >= minimo

  return <Panel titulo="Práctica Go/No-Go">
    <Pasos actual={4} />
    {estado !== 'corriendo' && <p className="subtle">Intentos realizados: {intento} de {maxIntentos}.</p>}<p>Ante <strong>{conf.caracter_objetivo}</strong> pulse <kbd>ESPACIO</kbd>; ante <strong>{conf.caracter_no_objetivo}</strong> no pulse.
      Verá si cada respuesta fue correcta. La práctica no se guarda como resultado.</p>
    {estado === 'inicio' && <button className="btn" onClick={iniciar}>Iniciar práctica</button>}
    {estado === 'corriendo' && <CorredorEnsayos key={intento} secuencia={PRACTICA} configuracion={conf} practica
      enEnsayo={() => null} alRetroalimentar={r => { if (esCorrectoPractica(r, conf)) conteo.current += 1 }}
      alCompletar={terminar} alFallar={terminar} />}
    {estado === 'resultado' && <>
      <Aviso tipo={supero ? 'info' : 'error'}>Respuestas correctas: {correctas} de {PRACTICA.length}
        {supero ? '. Puede pasar a la evaluación.' : ` (se requieren ${minimo}).`}</Aviso>
      {supero && <button className="btn" onClick={() => navigate('/tarea')}>Ir a la evaluación</button>}
      {!supero && intento < maxIntentos && <button className="btn" onClick={iniciar}>
        Repetir la práctica (intento {intento + 1} de {maxIntentos})</button>}
      {!supero && intento >= maxIntentos && <Aviso tipo="error">Se alcanzó el número máximo de intentos. Consulte al
        investigador antes de continuar.</Aviso>}
    </>}
  </Panel>
}

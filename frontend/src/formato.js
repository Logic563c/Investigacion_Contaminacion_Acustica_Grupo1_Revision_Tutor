// Formatos de presentación. Un valor nulo o ausente es «NC» (no calculable), nunca 0 (F7).
export const NC = 'NC'
export const LOCALE = 'es-EC'
const general = new Intl.NumberFormat(LOCALE, { maximumFractionDigits: 6, useGrouping: false })
const decimal = new Intl.NumberFormat(LOCALE, { minimumFractionDigits: 1, maximumFractionDigits: 1, useGrouping: false })
const nivel = new Intl.NumberFormat(LOCALE, { maximumFractionDigits: 3, useGrouping: false })
const esNumero = valor => (typeof valor === 'number' || (typeof valor === 'string' && valor.trim() !== ''))
  && Number.isFinite(Number(valor))

function formatear(valor, unidad, formato) {
  if (!esNumero(valor)) return NC
  return formato.format(valor) + (unidad ? ' ' + unidad : '')
}

export const numeroLocal = (valor, unidad) => formatear(valor, unidad, general)
export const pct = valor => esNumero(valor) ? formatear(valor * 100, '%', decimal) : NC
export const ms = valor => formatear(valor, 'ms', decimal)
export const db = valor => formatear(valor, 'dB(A)', nivel)

export function fecha(iso) {
  return iso ? new Date(iso).toLocaleString(LOCALE, { timeZoneName: 'short' }) : '—'
}

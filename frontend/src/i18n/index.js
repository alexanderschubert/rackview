import { ref } from 'vue'

const dateien = import.meta.glob('./locales/*.json', { eager: true, import: 'default' })
const kataloge = Object.fromEntries(Object.entries(dateien).map(([pfad, inhalt]) => [pfad.split('/').pop().replace('.json', ''), { ...inhalt }]))
// Feature-Dateien: locales/en/racks.json wird als racks.* eingebunden.
const bereichsDateien = import.meta.glob('./locales/*/*.json', { eager: true, import: 'default' })
for (const [pfad, inhalt] of Object.entries(bereichsDateien)) {
  const teile = pfad.split('/')
  const kennung = teile[teile.length - 2]
  const bereich = teile[teile.length - 1].replace('.json', '')
  if (!kataloge[kennung]) kataloge[kennung] = {}
  kataloge[kennung][bereich] = inhalt
}
export const sprachen = Object.keys(kataloge).sort()
export const sprache = ref('de')
const speicherschluessel = 'rackview-language'

export function spracheSetzen(wert) {
  sprache.value = sprachen.includes(wert) ? wert : 'de'
  if (typeof document !== 'undefined') document.documentElement.lang = sprache.value
  try { localStorage.setItem(speicherschluessel, sprache.value) } catch {}
}

export function spracheLaden() {
  let gespeichert = 'de'
  try { gespeichert = localStorage.getItem(speicherschluessel) || 'de' } catch {}
  spracheSetzen(gespeichert)
}

function nachschlagen(katalog, schluessel) {
  return schluessel.split('.').reduce((wert, teil) => wert && Object.prototype.hasOwnProperty.call(wert, teil) ? wert[teil] : undefined, katalog)
}

export function uebersetzen(schluessel, werte = {}) {
  const text = nachschlagen(kataloge[sprache.value], schluessel) ?? nachschlagen(kataloge.en, schluessel)
  if (typeof text !== 'string') return schluessel
  return text.replace(/\{(\w+)\}/g, (treffer, name) => Object.prototype.hasOwnProperty.call(werte, name) ? String(werte[name]) : treffer)
}

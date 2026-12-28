import * as THREE from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { ZONE, GRUPPI, MUSCOLI, ESERCIZI, SEGNATE } from './dati.js'

const $ = (id) => document.getElementById(id)
const per = Object.fromEntries(MUSCOLI.map((m) => [m.id, m])), perZona = Object.fromEntries(ZONE.map((z) => [z.id, z]))
const ORIGINE = '#e0218a', INSERZIONE = '#00897b'
const VERSO = { davanti: [0, 0, 1], dietro: [0, 0, -1], interno: [1, 0, 0.12], esterno: [-1, 0, 0.12], lato: [-1, 0, 0.35] }

let zona = null, scelto = null, attorno = 'trasparenti', segna = false, coste = true, ultima = 'davanti'
const nascosti = new Set(), parti = {}, segni = {}, file = {}

// --- scena
const tela = $('tela')
let resa
try { resa = new THREE.WebGLRenderer({ canvas: tela, antialias: true, alpha: true }) }
catch { $('stato').textContent = 'Questo browser non riesce a mostrare il 3D. Prova con Chrome aggiornato.'; throw new Error('WebGL') }
const scena = new THREE.Scene(), camera = new THREE.PerspectiveCamera(28, 1, 0.03, 20)
scena.add(new THREE.HemisphereLight('#ffffff', '#b9a596', 2.1))
const luce = new THREE.DirectionalLight('#fff4e6', 2.2); camera.add(luce); luce.position.set(-0.6, 0.9, 0.7); scena.add(camera)
const giro = new OrbitControls(camera, tela)
giro.enableDamping = true; giro.dampingFactor = 0.12; giro.minDistance = 0.2; giro.maxDistance = 6

let sporco = true, volo = null
const ridisegna = () => { sporco = true }
giro.addEventListener('change', ridisegna)
giro.addEventListener('start', () => { volo = null })

/** Il volume da inquadrare: il muscolo scelto, oppure tutti i muscoli della zona. */
function volume() {
  const b = new THREE.Box3()
  for (const m of scelto ? [per[scelto]] : MUSCOLI.filter((x) => x.z === zona && !x.lungo)) if (parti[m.id]) b.expandByObject(parti[m.id].nodo)
  return b
}
function vista(nome, subito) {
  ultima = nome
  const b = volume(); if (b.isEmpty()) return
  const centro = b.getCenter(new THREE.Vector3()), s = b.getSize(new THREE.Vector3()), tg = Math.tan(THREE.MathUtils.degToRad(14))
  const largo = nome === 'davanti' || nome === 'dietro' ? s.x : s.z, r = Math.max(0.42, (Math.max(s.y / tg, largo / tg / camera.aspect) / 2) * (scelto ? 1.7 : 1.5)); centro.y += r * tg * 0.09
  const fine = new THREE.Spherical().setFromVector3(new THREE.Vector3(...VERSO[nome]))
  const arrivo = { centro, r, phi: fine.phi, theta: fine.theta }
  if (subito || matchMedia('(prefers-reduced-motion: reduce)').matches) { giro.target.copy(centro); camera.position.setFromSpherical(new THREE.Spherical(r, fine.phi, fine.theta)).add(centro); giro.update(); return ridisegna() }
  const da = new THREE.Spherical().setFromVector3(camera.position.clone().sub(giro.target)), d = fine.theta - da.theta
  volo = { t: performance.now(), da, dove: giro.target.clone(), giro: Math.atan2(Math.sin(d), Math.cos(d)), a: arrivo }
}
function misura() {
  const r = tela.parentElement.getBoundingClientRect(); if (!r.width) return
  resa.setPixelRatio(Math.min(devicePixelRatio, 2)); resa.setSize(r.width, r.height, false)
  camera.aspect = r.width / r.height; camera.updateProjectionMatrix(); ridisegna()
}
const occhio = new ResizeObserver(misura); occhio.observe(tela.parentElement); misura()
resa.setAnimationLoop(() => {
  if (volo) {
    const k = Math.min(1, (performance.now() - volo.t) / 600), s = k * k * (3 - 2 * k), { da, a } = volo, va = (x, y) => x + (y - x) * s
    giro.target.lerpVectors(volo.dove, a.centro, s)
    camera.position.setFromSpherical(new THREE.Spherical(va(da.radius, a.r), va(da.phi, a.phi), da.theta + volo.giro * s)).add(giro.target)
    if (k === 1) volo = null; sporco = true
  }
  giro.update()
  if (sporco) { sporco = false; resa.render(scena, camera) }
})

// --- modelli: ogni zona si scarica la prima volta che la apri
const materia = (c, r = 0.62) => new THREE.MeshStandardMaterial({ color: c, roughness: r })
const osso = materia('#eadfc6', 0.75), ossoCoste = materia('#eadfc6', 0.75), tendineFisso = materia('#f3ead8', 0.5)
const carica = (nome) => (file[nome] ??= new GLTFLoader().loadAsync(nome + '.glb').then((f) => {
  for (const nodo of f.scene.children) {
    const [id, segno] = nodo.name.split('__'), maglie = []
    nodo.traverse((o) => o.isMesh && maglie.push(o))
    if (per[id] && segno) {
      const m = new THREE.MeshBasicMaterial({ color: segno === 'o' ? ORIGINE : INSERZIONE, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4, side: THREE.DoubleSide })
      maglie.forEach((o) => { o.material = m }); nodo.visible = false; (segni[id] ??= []).push(nodo)
    } else if (per[id]) {
      const g = GRUPPI[per[id].g], pari = MUSCOLI.filter((m) => m.g === per[id].g), k = pari.length > 1 ? pari.indexOf(per[id]) / (pari.length - 1) - 0.5 : 0
      const fibre = materia(new THREE.Color(g.colore).offsetHSL(k * 0.035, 0, k * 0.17)), tendine = materia('#f3ead8', 0.5)
      fibre.side = tendine.side = THREE.DoubleSide
      maglie.forEach((o) => { o.material = o.material.name === 'm_tendine' ? tendine : fibre; o.userData.id = id })
      parti[id] = { nodo, maglie, fibre, tendine }
    } else maglie.forEach((o) => { o.material = id === 'coste' ? ossoCoste : id === 'achille' ? tendineFisso : osso })
  }
  f.scene.visible = false; scena.add(f.scene); return f.scene
}).catch((e) => { delete file[nome]; throw e }))

async function apri(id, muscolo = null) {
  const nuova = id !== zona
  zona = id; scelto = muscolo; coste = true; if (nuova) nascosti.clear()
  indirizzo(); testata(); scheda()
  $('stato').textContent = 'Carico il modello…'; $('stato').hidden = !nuova
  try {
    const scene = await Promise.all(perZona[id].file.map(carica))
    if (zona !== id) return
    const tutte = await Promise.all(Object.values(file).map((p) => p.catch(() => null)))
    if (zona !== id) return
    tutte.forEach((s) => { if (s) s.visible = scene.includes(s) })
    $('stato').hidden = true; vista(scelto ? per[scelto].vista : 'davanti', nuova); mostra()
  } catch { if (zona === id) { $('stato').hidden = false; $('stato').textContent = 'Il modello non si è caricato. Controlla la connessione e ricarica la pagina.' } }
}
function opaco(m, o) { m.transparent = o < 1; m.opacity = o; m.depthWrite = o === 1; m.needsUpdate = true }
function mostra() {
  for (const [id, p] of Object.entries(parti)) {
    if (per[id].z !== zona) continue
    const lui = id === scelto, altri = scelto && !lui
    p.nodo.visible = !nascosti.has(id) && !(altri && attorno === 'nascosti')
    const o = altri && attorno === 'trasparenti' ? 0.1 : lui && segna ? 0.4 : 1
    opaco(p.fibre, o); opaco(p.tendine, o)
  }
  for (const [id, l] of Object.entries(segni)) l.forEach((n) => { n.visible = segna && id === scelto })
  opaco(ossoCoste, !coste || (scelto && per[scelto].coste) ? 0.12 : 1)
  ridisegna()
}

// --- tocco sul modello
const raggio = new THREE.Raycaster(); let giu = null
tela.addEventListener('pointerdown', (e) => { giu = e.isPrimary ? [e.clientX, e.clientY] : null })
tela.addEventListener('pointerup', (e) => {
  if (!giu || Math.hypot(e.clientX - giu[0], e.clientY - giu[1]) > 6) return
  const r = tela.getBoundingClientRect()
  raggio.setFromCamera(new THREE.Vector2(((e.clientX - r.left) / r.width) * 2 - 1, 1 - ((e.clientY - r.top) / r.height) * 2), camera)
  const colpo = raggio.intersectObjects(Object.entries(parti).filter(([id, p]) => per[id].z === zona && p.nodo.visible).flatMap(([, p]) => p.maglie), false)[0]
  if (colpo) scegli(colpo.object.userData.id, false)
})

// --- scheda
const pulsante = (testo, premuto, f) => { const b = document.createElement('button'); b.textContent = testo; if (premuto !== null) b.setAttribute('aria-pressed', premuto); b.onclick = f; return b }
const el = (tag, classe, testo) => { const e = document.createElement(tag); if (classe) e.className = classe; if (testo) e.textContent = testo; return e }
const riga = (...n) => { const d = el('div', 'riga'); d.append(...n); return d }
function testa(sopra, titolo, g) { const t = el('div', 'testa'); t.style.setProperty('--g', g?.colore ?? '#17120f'); t.style.setProperty('--gt', g?.testo ?? '#fff'); t.append(el('p', '', sopra), el('h2', '', titolo)); return t }
const rifai = (f) => () => { f(); scheda(); mostra() }

function indirizzo() { const h = scelto ?? zona; if (location.hash.slice(1) !== h) history.replaceState(null, '', '#' + h) }
function scegli(id, gira = true) {
  scelto = id; if (id) nascosti.delete(id)
  indirizzo(); if (gira) vista(id ? per[id].vista : ultima)
  scheda(true); mostra()
}
function testata() {
  $('zone').replaceChildren(...ZONE.map((z) => pulsante(z.nome, z.id === zona, () => apri(z.id))))
  $('zone').querySelector('[aria-pressed=true]')?.scrollIntoView({ block: 'nearest', inline: 'center' })
  const b = perZona[zona].viste.map((v) => pulsante(v[0].toUpperCase() + v.slice(1), null, () => vista(v)))
  if (perZona[zona].file.includes('ossa-tronco')) { const c = pulsante('Coste', true, () => { coste = !coste; c.setAttribute('aria-pressed', coste); mostra() }); b.push(c) }
  $('viste').replaceChildren(...b)
}
function mancano(id) {
  const s = SEGNATE[id] ?? ''; if (per[id].manca) return per[id].manca
  return s.length === 2 ? '' : 'Nel modello ' + (s === 'o' ? 'non è segnata l\'inserzione.' : s === 'i' ? 'non è segnata l\'origine.' : 'non sono segnate origine e inserzione di questo muscolo.')
}
function scheda(su) {
  const s = $('scheda'), c = el('div', 'corpo')
  if (!scelto) {
    const suoi = MUSCOLI.filter((m) => m.z === zona), l = el('div', 'elenco')
    s.replaceChildren(testa(`${suoi.length} muscoli. Toccane uno`, perZona[zona].nome), c)
    for (const g of new Set(suoi.map((m) => m.g))) {
      const b = el('b'), q = el('i'), v = el('div'); q.style.background = GRUPPI[g].colore; b.append(q, GRUPPI[g].nome)
      v.append(b, riga(...suoi.filter((m) => m.g === g).map((m) => pulsante(m.nome, null, () => scegli(m.id))))); l.append(v)
    }
    c.append(l); if (nascosti.size) c.append(pulsante('Rimetti i muscoli tolti', null, rifai(() => nascosti.clear())))
    return
  }
  const m = per[scelto], d = el('dl')
  for (const [t, v, col] of [['Origine', m.o, ORIGINE], ['Inserzione', m.i, INSERZIONE]]) { const dt = el('dt'), p = el('i'); p.style.background = col; dt.append(p, t); d.append(dt, el('dd', '', v)) }
  c.append(el('p', 'azione', m.a), d)
  if (SEGNATE[m.id]) c.append(pulsante(segna ? 'Nascondi origine e inserzione' : 'Mostra origine e inserzione', segna, rifai(() => { segna = !segna })))
  if (m.nota && segna) c.append(el('p', 'piccolo', m.nota))
  if (mancano(m.id) && (segna || !SEGNATE[m.id])) c.append(el('p', 'piccolo', mancano(m.id)))
  c.append(el('p', '', m.n))
  const altri = el('div'); altri.append(el('p', 'piccolo', 'Gli altri muscoli'), riga(...['trasparenti', 'interi', 'nascosti'].map((v) => pulsante(v[0].toUpperCase() + v.slice(1), attorno === v, rifai(() => { attorno = v })))))
  c.append(altri)
  if (m.e.length) {
    const es = el('div', 'es'); es.append(el('p', 'piccolo', 'Apri l\'esercizio in 3D'))
    for (const id of m.e) { const a = el('a', '', ESERCIZI[id]); a.href = '../#' + id + '/male'; a.target = '_blank'; a.rel = 'noopener'; es.append(a) }
    c.append(es)
  }
  c.append(riga(pulsante('Togli questo muscolo', null, () => { nascosti.add(m.id); scegli(null, false) }), pulsante('Tutti i muscoli', null, () => scegli(null))))
  s.replaceChildren(testa(GRUPPI[m.g].nome === m.nome ? perZona[zona].nome : GRUPPI[m.g].nome, m.nome, GRUPPI[m.g]), c)
  if (su) document.querySelector('.lato').scrollTop = 0
}
function daIndirizzo() {
  const h = location.hash.slice(1)
  if (per[h]) { if (per[h].z !== zona) apri(per[h].z, h); else if (h !== scelto) scegli(h) }
  else if (perZona[h]) { if (h !== zona || scelto) apri(h) }
  else if (!zona) apri('coscia')
}
addEventListener('hashchange', daIndirizzo)
daIndirizzo()

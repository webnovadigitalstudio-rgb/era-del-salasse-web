/* L'Era del Salasse · animacions i interacció */
(() => {
  'use strict';
  const ES = (window.ERA && window.ERA.lang) === 'es';
  const T = (ca, es) => (ES ? es : ca);
  const $ = (s, c = document) => c.querySelector(s);
  const $$ = (s, c = document) => Array.from(c.querySelectorAll(s));
  const root = document.documentElement;
  const QUIET = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const HAS_GSAP = typeof window.gsap !== 'undefined' && typeof window.ScrollTrigger !== 'undefined';
  const MOTION = HAS_GSAP && !QUIET;
  if (!MOTION) root.classList.add('sense-moviment');
  if (HAS_GSAP) {
    gsap.registerPlugin(ScrollTrigger, ...(window.SplitText ? [SplitText] : []));
    ScrollTrigger.config({ ignoreMobileResize: true });
  }

  /* ------------------------------------------------------------ scroll suau */
  let lenis = null;
  if (MOTION && window.Lenis) {
    lenis = new Lenis({ lerp: 0.11, wheelMultiplier: 0.9 });
    lenis.on('scroll', ScrollTrigger.update);
    gsap.ticker.add((t) => lenis.raf(t * 1000));
    gsap.ticker.lagSmoothing(0);
  }
  const cap = $('[data-cap]');
  const offsetCap = () => (cap ? cap.offsetHeight + 12 : 0);
  function anarA(target, immediate) {
    const el = typeof target === 'string' ? $(target) : target;
    if (!el) return;
    if (lenis) lenis.scrollTo(el, { offset: -offsetCap(), immediate: !!immediate, duration: 1.4 });
    else window.scrollTo({ top: el.getBoundingClientRect().top + window.scrollY - offsetCap(), behavior: QUIET ? 'auto' : 'smooth' });
  }
  window.__eraAnar = anarA;
  document.addEventListener('click', (e) => {
    const a = e.target.closest('a[href^="#"]');
    if (!a) return;
    const id = a.getAttribute('href');
    if (id.length < 2) return;
    const el = $(id);
    if (!el) return;
    e.preventDefault();
    tancaMenu();
    anarA(el);
    history.replaceState(null, '', id);
  });

  /* ------------------------------------------------------------ menú mòbil */
  const menu = $('.menu');
  const menuBoto = $('.menu-obre');
  function tancaMenu() {
    if (!menu || !menu.classList.contains('obert')) return;
    menu.classList.remove('obert');
    menuBoto.setAttribute('aria-expanded', 'false');
    if (lenis) lenis.start();
  }
  if (menuBoto) {
    menuBoto.addEventListener('click', () => {
      const obre = !menu.classList.contains('obert');
      menu.classList.toggle('obert', obre);
      menuBoto.setAttribute('aria-expanded', String(obre));
      if (lenis) (obre ? lenis.stop() : lenis.start());
      if (obre && MOTION) gsap.from($$('#menu-llista li'), { y: 24, autoAlpha: 0, stagger: 0.05, duration: 0.5, ease: 'power3.out' });
    });
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape') tancaMenu(); });
  }

  /* ------------------------------------------------------------ capçalera i botó de trucar */
  const trucaMobil = $('.truca-mobil');
  const peu = $('.peu');
  let ultimY = 0;
  let fiHero = 0; // on acaba el vol del hero (el posa el ScrollTrigger)
  function enScroll() {
    const y = window.scrollY;
    if (cap) {
      cap.classList.toggle('amb-fons', y > 40);
      const baixant = y > ultimY + 4;
      const pujant = y < ultimY - 4;
      if (baixant && y > window.innerHeight * 0.6 && !(menu && menu.classList.contains('obert'))) cap.classList.add('amagat');
      else if (pujant || y < 80) cap.classList.remove('amagat');
    }
    if (trucaMobil && peu) {
      const peuVisible = peu.getBoundingClientRect().top < window.innerHeight;
      trucaMobil.classList.toggle('amagat', y < Math.max(window.innerHeight * 0.35, fiHero - window.innerHeight * 0.2) || peuVisible);
    }
    ultimY = y;
  }
  if (lenis) lenis.on('scroll', enScroll);
  else window.addEventListener('scroll', enScroll, { passive: true });
  enScroll();

  /* ------------------------------------------------------------ obert o tancat (hora de Salàs) */
  const DIES_OBERT = [0, 4, 5, 6]; // diumenge, dijous, divendres, dissabte
  const NOMS_DIA = ES
    ? ['domingo', 'lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado']
    : ['diumenge', 'dilluns', 'dimarts', 'dimecres', 'dijous', 'divendres', 'dissabte'];
  function araASalas() {
    const parts = new Intl.DateTimeFormat('en-GB', { timeZone: 'Europe/Madrid', weekday: 'short', hour: '2-digit', minute: '2-digit', hour12: false }).formatToParts(new Date());
    const v = Object.fromEntries(parts.map((p) => [p.type, p.value]));
    const dia = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].indexOf(v.weekday);
    return { dia, h: parseInt(v.hour, 10) % 24, m: parseInt(v.minute, 10) };
  }
  function proximDia(dia) {
    for (let i = 1; i <= 7; i++) {
      const d = (dia + i) % 7;
      if (DIES_OBERT.includes(d)) return { d, dema: i === 1 };
    }
    return { d: 4, dema: false };
  }
  function actualitzaEstat() {
    const { dia, h } = araASalas();
    const avuiObre = DIES_OBERT.includes(dia);
    let estat, text, curt;
    if (avuiObre && h >= 19) {
      estat = 'obert';
      text = T('Obert ara, fins a les 00 h. Truca per reservar taula.', 'Abierto ahora, hasta las 00 h. Llama para reservar mesa.');
      curt = T('Obert ara', 'Abierto ahora');
    } else if (avuiObre) {
      estat = 'aviat';
      text = T('Avui obrim a les 19 h. Les reserves, per telèfon a partir de llavors.', 'Hoy abrimos a las 19 h. Las reservas, por teléfono a partir de entonces.');
      curt = T('Avui, des de les 19 h', 'Hoy, desde las 19 h');
    } else {
      const p = proximDia(dia);
      estat = 'tancat';
      text = p.dema
        ? T('Ara tanquem. Demà obrim a les 19 h.', 'Ahora cerramos. Mañana abrimos a las 19 h.')
        : T(`Ara tanquem. Tornem el ${NOMS_DIA[p.d]} a les 19 h.`, `Ahora cerramos. Volvemos el ${NOMS_DIA[p.d]} a las 19 h.`);
      curt = p.dema ? T('Demà, des de les 19 h', 'Mañana, desde las 19 h') : T('Truca', 'Llama');
    }
    $$('[data-estat-punt]').forEach((el) => {
      el.classList.toggle('obert', estat === 'obert');
      el.classList.toggle('aviat', estat === 'aviat');
    });
    $$('[data-estat-text]').forEach((el) => { el.textContent = text; });
    $$('[data-estat-curt]').forEach((el) => { el.textContent = curt; });
    $$('[data-dies] [data-dia]').forEach((li) => li.classList.toggle('avui', Number(li.dataset.dia) === dia));
  }
  actualitzaEstat();
  setInterval(actualitzaEstat, 60000);
  $$('[data-any]').forEach((el) => { el.textContent = String(new Date().getFullYear()); });

  /* ------------------------------------------------------------ HERO: seqüència de fotogrames */
  const hero = $('[data-hero]');
  const canvas = $('.hero-canvas');
  const ctx = canvas ? canvas.getContext('2d') : null;
  const MOBIL = window.matchMedia('(max-width: 860px)').matches;
  const N = MOBIL ? 75 : 150;
  const BASE = canvas ? canvas.dataset.seq + (MOBIL ? 'm/' : 'd/') : '';
  const frames = new Array(N);
  const carregat = new Array(N).fill(false);
  let actual = 0;
  let dibuixat = -1;

  function ajustaCanvas() {
    if (!canvas) return;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = Math.round(canvas.clientWidth * dpr);
    const h = Math.round(canvas.clientHeight * dpr);
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; dibuixat = -1; }
  }
  function mesProper(i) {
    if (carregat[i]) return i;
    for (let d = 1; d < N; d++) {
      if (i - d >= 0 && carregat[i - d]) return i - d;
      if (i + d < N && carregat[i + d]) return i + d;
    }
    return -1;
  }
  function dibuixa(i) {
    if (!ctx) return;
    const k = mesProper(Math.max(0, Math.min(N - 1, Math.round(i))));
    if (k < 0 || k === dibuixat) return;
    const img = frames[k];
    const cw = canvas.width, ch = canvas.height;
    const s = Math.max(cw / img.naturalWidth, ch / img.naturalHeight);
    const w = img.naturalWidth * s, h = img.naturalHeight * s;
    // en vertical la càmera es desplaça cap a la pizza de la dreta, que és la que llueix més al final
    const p = k / (N - 1);
    const fx = cw < ch ? 0.5 + 0.22 * p * p * (3 - 2 * p) : 0.5;
    ctx.drawImage(img, (cw - w) * fx, (ch - h) / 2, w, h);
    dibuixat = k;
  }
  function carregaFrame(i) {
    return new Promise((res) => {
      const img = new Image();
      img.decoding = 'async';
      img.onload = () => { frames[i] = img; carregat[i] = true; if (Math.abs(i - actual) < Math.abs(dibuixat - actual) || dibuixat < 0) { dibuixat = -1; dibuixa(actual); } res(true); };
      img.onerror = () => res(false);
      img.src = BASE + String(i + 1).padStart(4, '0') + '.webp';
    });
  }
  async function carregaResta(primer) {
    // de gruixut a fi: primer un de cada 16, després 8, 4, 2 i 1
    const ordre = [];
    const vist = new Set([primer]);
    for (const pas of [16, 8, 4, 2, 1]) {
      for (let i = 0; i < N; i += pas) if (!vist.has(i)) { vist.add(i); ordre.push(i); }
    }
    if (!vist.has(N - 1)) ordre.unshift(N - 1);
    let idx = 0;
    const treballador = async () => { while (idx < ordre.length) await carregaFrame(ordre[idx++]); };
    await Promise.all([treballador(), treballador(), treballador(), treballador()]);
  }
  const primerFrame = canvas ? (MOTION ? 0 : N - 1) : -1;
  const llestHero = canvas
    ? carregaFrame(primerFrame).then(() => { ajustaCanvas(); actual = primerFrame; dibuixa(actual); })
    : Promise.resolve();
  if (canvas) {
    window.addEventListener('resize', () => { ajustaCanvas(); dibuixa(actual); });
    if (MOTION) llestHero.then(() => carregaResta(primerFrame));
  }

  /* ------------------------------------------------------------ càrrega */
  const carrega = $('.carrega');
  let introFeta = false;
  function treuCarrega() {
    if (introFeta) return;
    introFeta = true;
    if (carrega) carrega.classList.add('fora');
    introHero();
  }
  Promise.race([
    Promise.all([llestHero, document.fonts ? document.fonts.ready : Promise.resolve()]),
    new Promise((r) => setTimeout(r, 3200)),
  ]).then(() => setTimeout(treuCarrega, 350));

  /* ------------------------------------------------------------ text que entra per línies */
  function revelaText(el, extra = {}) {
    if (!window.SplitText) return gsap.from(el, { y: 30, autoAlpha: 0, duration: 1, ease: 'power3.out', ...extra });
    const split = new SplitText(el, { type: 'lines', linesClass: 'split-linia' });
    return gsap.from(split.lines, {
      yPercent: 70, autoAlpha: 0, rotate: 1.5, transformOrigin: '0 100%', duration: 1.1, stagger: 0.09, ease: 'expo.out',
      onComplete: () => split.revert(),
      ...extra,
    });
  }

  const pasos = $$('.hero-pas');
  function introHero() {
    if (!MOTION) return;
    const t = $('.hero-titol');
    const tl = gsap.timeline({ delay: 0.15 });
    tl.from($('.hero-pas[data-pas="0"] .etiqueta'), { y: 16, autoAlpha: 0, duration: 0.8, ease: 'power3.out' })
      .add(revelaText(t), 0.1)
      .from($('.hero-pas[data-pas="0"] .hero-sub'), { y: 20, autoAlpha: 0, duration: 0.9, ease: 'power3.out' }, 0.55)
      .from('.hero-baix', { autoAlpha: 0, duration: 0.8 }, 0.8)
      .from('.cap', { autoAlpha: 0, duration: 1, ease: 'power1.out' }, 0.2); // la capçalera té transició CSS de transform: només opacitat
  }

  if (hero && MOTION) {
    gsap.set(pasos, { autoAlpha: 0 });
    gsap.set(pasos[0], { autoAlpha: 1 });
    pasos.forEach((p) => p.classList.remove('is-actiu'));
    const estat = { f: 0 };
    const tl = gsap.timeline({
      defaults: { ease: 'none' },
      scrollTrigger: {
        trigger: hero, start: 'top top', end: () => '+=' + Math.round(window.innerHeight * (MOBIL ? 2.6 : 3.2)),
        pin: true, scrub: 0.6, invalidateOnRefresh: true,
        onUpdate: (st) => gsap.set('[data-hero-progres]', { scaleX: st.progress }),
        onRefresh: (st) => { fiHero = st.end; },
      },
    });
    tl.to(estat, { f: N - 1, duration: 1, onUpdate: () => { actual = estat.f; dibuixa(actual); } }, 0);
    const surt = (el, at) => tl.to(el, { autoAlpha: 0, y: -40, duration: 0.07, ease: 'power1.in' }, at);
    const entra = (el, at) => tl.fromTo(el, { autoAlpha: 0, y: 40 }, { autoAlpha: 1, y: 0, duration: 0.08, ease: 'power2.out' }, at);
    surt(pasos[0], 0.2);
    entra(pasos[1], 0.31);
    surt(pasos[1], 0.56);
    entra(pasos[2], 0.68);
    tl.to('.hero-scroll', { autoAlpha: 0, duration: 0.05 }, 0.08);
  } else if (hero) {
    // sense moviment: l'última imatge (les tres pizzes) i els botons al primer text
    const acc = $('.hero-accions');
    if (acc && pasos[0]) pasos[0].appendChild(acc);
  }

  if (!MOTION) return; // la resta són animacions; els comptadors ja porten el valor final

  /* ------------------------------------------------------------ títols de secció */
  document.fonts && document.fonts.ready.then(() => {
    $$('[data-split]').forEach((el) => {
      if (el.classList.contains('hero-titol')) return;
      revelaText(el, { scrollTrigger: { trigger: el, start: 'top 85%', once: true } });
    });
  });

  /* ------------------------------------------------------------ aparicions */
  ScrollTrigger.batch('[data-reveal]', {
    start: 'top 90%', once: true,
    onEnter: (els) => gsap.to(els, { autoAlpha: 1, y: 0, duration: 1, stagger: 0.09, ease: 'power3.out', overwrite: true }),
  });

  /* ------------------------------------------------------------ comptadors */
  $$('[data-compta]').forEach((el) => {
    const fi = parseFloat(el.dataset.compta);
    const dec = parseInt(el.dataset.dec || '0', 10);
    const inici = fi > 1000 ? fi - 60 : 0;
    const obj = { v: inici };
    const pinta = () => { el.textContent = obj.v.toFixed(dec).replace('.', ','); };
    pinta();
    gsap.to(obj, {
      v: fi, duration: fi > 1000 ? 1.8 : 1.6, ease: 'power2.out', onUpdate: pinta,
      scrollTrigger: { trigger: el, start: 'top 90%', once: true },
    });
  });

  /* ------------------------------------------------------------ paral·laxi */
  $$('[data-parallax]').forEach((fig) => {
    const v = parseFloat(fig.dataset.parallax) || 0;
    const dins = fig.classList.contains('g');
    const target = dins ? fig.querySelector('img') : fig;
    const amp = dins ? Math.min(Math.abs(v), 7) * Math.sign(v) : v;
    gsap.fromTo(target, { yPercent: -amp }, {
      yPercent: amp, ease: 'none',
      scrollTrigger: { trigger: fig, start: 'top bottom', end: 'bottom top', scrub: true },
    });
  });
  $$('.galeria .g').forEach((g, i) => {
    gsap.from(g, { clipPath: 'inset(100% 0% 0% 0%)', duration: 1.3, ease: 'expo.out', delay: (i % 3) * 0.08, scrollTrigger: { trigger: g, start: 'top 88%', once: true } });
  });

  /* ------------------------------------------------------------ cinta que corre segons l'scroll */
  const cinta = $('[data-cinta]');
  if (cinta) {
    cinta.style.animation = 'none';
    const loop = gsap.to(cinta, { xPercent: -50, duration: 38, ease: 'none', repeat: -1 });
    if (lenis) {
      lenis.on('scroll', ({ velocity }) => {
        const ts = 1 + Math.min(Math.abs(velocity) * 0.25, 5);
        gsap.to(loop, { timeScale: velocity < -0.5 ? -ts : ts, duration: 0.4, overwrite: true });
      });
    }
  }

  /* ------------------------------------------------------------ la carta (paper que s'acosta) */
  const paper = $('[data-paper]');
  if (paper) {
    gsap.fromTo(paper, { y: 80, rotate: -1.6, scale: 0.96 }, {
      y: 0, rotate: 0, scale: 1, ease: 'none',
      scrollTrigger: { trigger: paper, start: 'top bottom', end: 'top 25%', scrub: 0.8 },
    });
  }

  /* ------------------------------------------------------------ garlanda que s'encén */
  const garlanda = $('[data-garlanda]');
  let bombetes = [];
  function dibuixaGarlanda() {
    if (!garlanda) return;
    const W = Math.max(320, garlanda.clientWidth), H = 90;
    const tram = W < 700 ? W / 2 : W / 4;
    let d = 'M0,8';
    const punts = [];
    for (let x0 = 0; x0 < W - 1; x0 += tram) {
      const x1 = Math.min(W, x0 + tram);
      const cx = (x0 + x1) / 2;
      d += ` Q${cx},${8 + 72} ${x1},8`;
      const n = Math.max(4, Math.round(tram / 46));
      for (let j = 1; j < n; j++) {
        const t = j / n;
        const x = (1 - t) * (1 - t) * x0 + 2 * (1 - t) * t * cx + t * t * x1;
        const y = (1 - t) * (1 - t) * 8 + 2 * (1 - t) * t * 80 + t * t * 8;
        punts.push([x, y]);
      }
    }
    const ns = 'http://www.w3.org/2000/svg';
    const svg = document.createElementNS(ns, 'svg');
    svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
    svg.setAttribute('preserveAspectRatio', 'none');
    const fil = document.createElementNS(ns, 'path');
    fil.setAttribute('d', d); fil.setAttribute('class', 'fil');
    svg.appendChild(fil);
    bombetes = punts.map(([x, y]) => {
      const c = document.createElementNS(ns, 'ellipse');
      c.setAttribute('cx', x.toFixed(1)); c.setAttribute('cy', (y + 6).toFixed(1));
      c.setAttribute('rx', '3.6'); c.setAttribute('ry', '5');
      c.setAttribute('class', 'bom');
      svg.appendChild(c);
      return c;
    });
    garlanda.replaceChildren(svg);
  }
  if (garlanda) {
    dibuixaGarlanda();
    let ampleG = garlanda.clientWidth;
    window.addEventListener('resize', () => { if (Math.abs(garlanda.clientWidth - ampleG) > 40) { ampleG = garlanda.clientWidth; dibuixaGarlanda(); } });
    ScrollTrigger.create({
      trigger: garlanda, start: 'top 95%', end: 'bottom 30%', scrub: true,
      onUpdate: (st) => {
        const n = Math.round(st.progress * bombetes.length * 1.15);
        // s'encenen des del centre cap als costats, com quan algú endolla la terrassa
        const mig = (bombetes.length - 1) / 2;
        const ordre = bombetes.map((b, i) => [b, Math.abs(i - mig)]).sort((a, b) => a[1] - b[1]);
        ordre.forEach(([b], k) => b.classList.toggle('on', k < n));
      },
    });
  }
})();

/* ================================================================ interacció que funciona sense GSAP */
(() => {
  'use strict';
  const ES = (window.ERA && window.ERA.lang) === 'es';
  const $ = (s, c = document) => c.querySelector(s);
  const $$ = (s, c = document) => Array.from(c.querySelectorAll(s));
  const QUIET = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const G = !QUIET && typeof window.gsap !== 'undefined' ? window.gsap : null;

  /* ------------------------------------------------------------ pestanyes de la carta */
  const tabs = $$('.pestanyes [role="tab"]');
  function activa(tab, focus) {
    tabs.forEach((t) => {
      const on = t === tab;
      t.setAttribute('aria-selected', String(on));
      t.tabIndex = on ? 0 : -1;
      const p = document.getElementById(t.getAttribute('aria-controls'));
      if (p) p.hidden = !on;
      if (on && p && G) G.from(p.querySelectorAll('.plat:not(.amagat), .pasta > *, .postres > div, .filtres'), { y: 18, autoAlpha: 0, duration: 0.55, stagger: 0.035, ease: 'power3.out', clearProps: 'all' });
    });
    if (focus) tab.focus();
    if (window.ScrollTrigger) window.ScrollTrigger.refresh();
  }
  tabs.forEach((t, i) => {
    t.addEventListener('click', () => activa(t));
    t.addEventListener('keydown', (e) => {
      let j = null;
      if (e.key === 'ArrowRight') j = (i + 1) % tabs.length;
      if (e.key === 'ArrowLeft') j = (i - 1 + tabs.length) % tabs.length;
      if (e.key === 'Home') j = 0;
      if (e.key === 'End') j = tabs.length - 1;
      if (j !== null) { e.preventDefault(); activa(tabs[j], true); }
    });
  });

  /* ------------------------------------------------------------ filtres de pizzes */
  const filtres = $$('[data-filtre]');
  const plats = $$('[data-plats] .plat');
  const buit = $('.plats-buit');
  filtres.forEach((f) => f.setAttribute('aria-pressed', String(f.classList.contains('is-actiu'))));
  filtres.forEach((f) => f.addEventListener('click', () => {
    const v = f.dataset.filtre;
    filtres.forEach((x) => { const on = x === f; x.classList.toggle('is-actiu', on); x.setAttribute('aria-pressed', String(on)); });
    const visibles = [];
    plats.forEach((p) => {
      const tags = (p.dataset.tags || '').split(/\s+/);
      const mostra = v === 'totes' || tags.includes(v);
      p.classList.toggle('amagat', !mostra);
      if (mostra) visibles.push(p);
    });
    if (buit) buit.hidden = visibles.length > 0;
    if (G && visibles.length) G.fromTo(visibles, { y: 14, autoAlpha: 0 }, { y: 0, autoAlpha: 1, duration: 0.5, stagger: 0.03, ease: 'power3.out', clearProps: 'all' });
    if (window.ScrollTrigger) window.ScrollTrigger.refresh();
  }));

  /* ------------------------------------------------------------ la carta és un mapa */
  const mapa = $('[data-mapa]');
  const fitxa = $('[data-fitxa]');
  const pins = $$('.m-pin');
  const noms = $$('[data-mapa-noms] [data-pin]');
  const LLOCS = [
    ['Salàs de Pallars', ES ? 'A dos pasos de la era' : 'A tocar de l\'era'],
    ['Salàs de Pallars', ES ? 'En el mismo término de Salàs' : 'Al mateix terme de Salàs'],
    ['la Pobla de Segur', ''],
    ['Conca de Dalt', ''],
    [ES ? 'Sierra de Boumort' : 'Serra de Boumort', ''],
    ['Toralla', ''],
    ['Aramunt', ''],
    ['Talarn', ''],
    ['Talarn', ''],
  ];
  function platDelPin(i) { return $(`.plat[data-lloc="${i}"]`); }
  function triaPin(i, desdeLlista) {
    pins.forEach((p) => p.classList.toggle('is-actiu', Number(p.dataset.pin) === i));
    noms.forEach((b) => { const on = Number(b.dataset.pin) === i; b.classList.toggle('is-actiu', on); b.setAttribute('aria-pressed', String(on)); });
    const plat = platDelPin(i);
    if (!fitxa || !plat) return;
    const tipus = plat.closest('#p-amanides') ? (ES ? 'Entrante y ensalada' : 'Entrant i amanida') : 'Pizza';
    const [lloc, nota] = LLOCS[i] || ['', ''];
    fitxa.innerHTML = '';
    const pl = document.createElement('p'); pl.className = 'lloc'; pl.textContent = `${tipus} · ${lloc}`;
    const h = plat.querySelector('h3').cloneNode(true);
    const d = document.createElement('p'); d.textContent = plat.querySelector('p').textContent;
    const pr = document.createElement('p'); pr.innerHTML = `<b>${plat.querySelector('.preu').textContent}</b>${nota ? ' · ' + nota : ''}`;
    fitxa.append(pl, h, d, pr);
    fitxa.hidden = false;
    if (G) G.fromTo(fitxa, { y: 14, autoAlpha: 0 }, { y: 0, autoAlpha: 1, duration: 0.45, ease: 'power3.out' });
    const pin = pins.find((p) => Number(p.dataset.pin) === i);
    if (pin && G) G.fromTo(pin.querySelector('.m-pin-cos'), { scale: 1 }, { scale: 1.35, duration: 0.18, yoyo: true, repeat: 1, transformOrigin: '50% 100%', ease: 'power2.out' });
    if (desdeLlista && pin) pin.parentNode.appendChild(pin); // el pin triat, a sobre dels altres
  }
  noms.forEach((b) => b.addEventListener('click', () => triaPin(Number(b.dataset.pin), true)));
  pins.forEach((p) => {
    const i = Number(p.dataset.pin);
    p.addEventListener('click', () => triaPin(i, false));
    p.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); triaPin(i, false); } });
  });

  // botó «mira on és» a cada plat amb lloc
  const tpl = $('#tpl-lloc');
  if (tpl) {
    $$('.plat[data-lloc]').forEach((p) => {
      const b = tpl.content.firstElementChild.cloneNode(true);
      b.addEventListener('click', () => {
        const i = Number(p.dataset.lloc);
        const desti = $('#mapa');
        if (window.__eraAnar) window.__eraAnar(desti); else desti.scrollIntoView({ behavior: QUIET ? 'auto' : 'smooth' });
        setTimeout(() => triaPin(i, true), QUIET ? 0 : 900);
      });
      p.appendChild(b);
    });
  }

  if (mapa && G && window.ScrollTrigger) {
    const riu = mapa.querySelector('.m-riu');
    const tl = G.timeline({ scrollTrigger: { trigger: mapa, start: 'top 75%', once: true }, onComplete: () => { if (!pins.some((p) => p.classList.contains('is-actiu'))) triaPin(0); } });
    if (riu) tl.fromTo(riu, { strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: 2.2, ease: 'power2.inOut' }, 0);
    tl.from(mapa.querySelectorAll('.m-panta, .m-panta-ones'), { autoAlpha: 0, duration: 1.2 }, 0.2)
      .from(mapa.querySelectorAll('.m-muntanyes path'), { autoAlpha: 0, y: 10, stagger: 0.05, duration: 0.6 }, 0.2)
      .from(mapa.querySelectorAll('.m-poble, .m-aigua, .m-serra'), { autoAlpha: 0, duration: 0.8, stagger: 0.05 }, 0.6)
      .from(mapa.querySelector('.m-casa'), { autoAlpha: 0, scale: 0.4, transformOrigin: '50% 50%', duration: 0.7, ease: 'back.out(2)' }, 0.9)
      .from(pins, { autoAlpha: 0, y: '-=24', duration: 0.6, stagger: 0.07, ease: 'bounce.out' }, 1.1);
  } else if (pins.length) {
    triaPin(0);
  }
})();

/* ================================================================ productors en horitzontal (escriptori) */
(() => {
  'use strict';
  if (typeof window.gsap === 'undefined' || !window.ScrollTrigger) return;
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const sec = document.querySelector('[data-producte]');
  const pista = document.querySelector('[data-producte-pista]');
  if (!sec || !pista) return;
  const mm = gsap.matchMedia();
  mm.add('(min-width: 861px)', () => {
    const dist = () => Math.max(0, pista.scrollWidth - window.innerWidth);
    const tw = gsap.to(pista, {
      x: () => -dist(), ease: 'none',
      scrollTrigger: { trigger: sec, start: 'top top', end: () => '+=' + dist(), pin: true, scrub: 0.6, invalidateOnRefresh: true },
    });
    gsap.from(pista.querySelectorAll('.prod'), {
      y: 60, rotate: (i) => (i % 2 ? 2 : -2), autoAlpha: 0, duration: 1, stagger: 0.08, ease: 'power3.out',
      scrollTrigger: { trigger: sec, start: 'top 70%', once: true },
    });
    return () => tw.kill();
  });
  mm.add('(max-width: 860px)', () => {
    gsap.utils.toArray('.prod').forEach((p) => gsap.from(p, { y: 40, autoAlpha: 0, duration: 0.9, ease: 'power3.out', scrollTrigger: { trigger: p, start: 'top 88%', once: true } }));
  });
  // les imatges carregades tard canvien alçades: recalcula
  window.addEventListener('load', () => ScrollTrigger.refresh());
})();

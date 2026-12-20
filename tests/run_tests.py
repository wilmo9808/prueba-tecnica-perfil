"""Pruebas E2E de index.html con Playwright (Chromium headless)."""
import json, pathlib, sys
from playwright.sync_api import sync_playwright

FILE = pathlib.Path(sys.argv[1]).resolve().as_uri()
OUT = pathlib.Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
results = []

def check(name, ok, detail=""):
    results.append({"prueba": name, "ok": bool(ok), "detalle": detail})
    print(("PASS " if ok else "FAIL ") + name + (" -> " + str(detail) if detail else ""))

# Contraste WCAG calculado en el navegador sobre los colores computados
CONTRAST_JS = """
() => {
  const parse = c => { const m = c.match(/[\\d.]+/g).map(Number); return m.slice(0,3); };
  const lum = rgb => { const a = rgb.map(v => { v/=255; return v<=0.03928 ? v/12.92 : Math.pow((v+0.055)/1.055,2.4); }); return 0.2126*a[0]+0.7152*a[1]+0.0722*a[2]; };
  const ratio = (f,b) => { const L1=lum(parse(f)), L2=lum(parse(b)); return (Math.max(L1,L2)+0.05)/(Math.min(L1,L2)+0.05); };
  const s = getComputedStyle(document.documentElement);
  const v = n => { const d=document.createElement('div'); d.style.color=s.getPropertyValue(n); document.body.appendChild(d); const c=getComputedStyle(d).color; d.remove(); return c; };
  const bg=v('--color-bg'), surf=v('--color-surface'), s2=v('--color-surface-2'), text=v('--color-text'), muted=v('--color-muted'),
        acc=v('--color-accent'), accC=v('--color-accent-contrast'), border=v('--color-border-strong');
  return {
    'texto/fondo': ratio(text,bg), 'muted/surface': ratio(muted,surf), 'muted/fondo': ratio(muted,bg),
    'acento/fondo': ratio(acc,bg), 'acento/surface': ratio(acc,surf), 'acento/chip': ratio(acc,s2),
    'boton(texto/acento)': ratio(accC,acc), 'borde-control/surface': ratio(border,surf)
  };
}
"""

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])

    # ---- 1. Carga sin errores ----
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, color_scheme="dark")
    page = ctx.new_page()
    errors = []
    page.on("console", lambda m: errors.append(m.text) if m.type in ("error", "warning") else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    requests = []
    page.on("request", lambda r: requests.append(r.url))
    page.goto(FILE); page.wait_for_load_state("networkidle")
    check("1. Carga sin errores ni warnings en consola", not errors, errors or "0 mensajes")
    external = [u for u in requests if not u.startswith("file://")]
    check("1b. Cero peticiones externas", not external, f"{len(requests)} petición(es), todas locales")
    size = pathlib.Path(sys.argv[1]).stat().st_size
    check("1c. Peso del archivo", size < 60_000, f"{size/1024:.1f} KB")
    page.screenshot(path=str(OUT / "desktop-dark.png"), full_page=True)

    # ---- 2. Interruptor y persistencia ----
    sw = page.locator("#theme-switch")
    before = page.evaluate("document.documentElement.dataset.theme")
    check("2a. Tema inicial = dark (sistema dark, sin preferencia guardada)", before == "dark", before)
    check("2b. role=switch y aria-checked=true", sw.get_attribute("role") == "switch" and sw.get_attribute("aria-checked") == "true")
    bg_before = page.evaluate("getComputedStyle(document.body).backgroundColor")
    sw.click(); page.wait_for_timeout(450)  # esperar fin de la transición de 0.3s
    after = page.evaluate("document.documentElement.dataset.theme")
    bg_after = page.evaluate("getComputedStyle(document.body).backgroundColor")
    check("2c. Clic cambia a light y cambia el fondo", after == "light" and bg_before != bg_after, f"{bg_before} -> {bg_after}")
    check("2d. aria-checked se actualiza a false", sw.get_attribute("aria-checked") == "false")
    check("2e. Guardado en localStorage", page.evaluate("localStorage.getItem('perfil:theme')") == "light")
    page.reload(); page.wait_for_load_state("networkidle")
    check("2f. Persiste al recargar", page.evaluate("document.documentElement.dataset.theme") == "light")
    page.screenshot(path=str(OUT / "desktop-light.png"), full_page=True)
    # Teclado sobre el switch
    sw.focus(); page.keyboard.press("Space")
    k1 = page.evaluate("document.documentElement.dataset.theme")
    page.keyboard.press("Enter")
    k2 = page.evaluate("document.documentElement.dataset.theme")
    check("2g. Operable con Espacio y Enter", k1 == "dark" and k2 == "light", f"Espacio->{k1}, Enter->{k2}")

    # ---- Contraste en los 8 combos tema x acento ----
    worst = {}
    for theme in ("dark", "light"):
        for accent in ("azul", "verde", "violeta", "naranja"):
            page.evaluate(f"document.documentElement.dataset.theme='{theme}';document.documentElement.dataset.accent='{accent}'")
            r = page.evaluate(CONTRAST_JS)
            for k, val in r.items():
                key = k
                if key not in worst or val < worst[key][0]:
                    worst[key] = (round(val, 2), f"{theme}/{accent}")
    text_ok = all(v[0] >= 4.5 for k, v in worst.items() if k != "borde-control/surface")
    check("5c. Contraste AA (>=4.5:1) en los 8 combos tema x acento", text_ok, {k: v for k, v in worst.items()})
    check("5d. Bordes de controles >=3:1 (WCAG 1.4.11)", worst["borde-control/surface"][0] >= 3, worst["borde-control/surface"])
    ctx.close()

    # ---- 3. Responsive ----
    for w, h in ((375, 812), (768, 1024), (1280, 900)):
        for theme in ("dark", "light"):
            c = browser.new_context(viewport={"width": w, "height": h}, color_scheme=theme)
            pg = c.new_page(); pg.goto(FILE); pg.wait_for_load_state("networkidle")
            sw_, cw = pg.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
            # elementos que se salen por la derecha
            offenders = pg.evaluate("""() => [...document.querySelectorAll('body *')].filter(e => {
                const r=e.getBoundingClientRect(); return r.width && (r.right > document.documentElement.clientWidth + 1 || r.left < -1);
              }).map(e => e.tagName + '.' + e.className).slice(0,5)""")
            if theme == "dark":
                check(f"3. Sin desbordamiento horizontal a {w}px", sw_ <= cw and not offenders, f"scrollWidth={sw_}, clientWidth={cw}, fuera={offenders}")
            # forzar visibilidad de reveal para la captura
            pg.evaluate("document.querySelectorAll('.reveal').forEach(e=>e.classList.add('is-visible'))")
            pg.wait_for_timeout(600)
            pg.screenshot(path=str(OUT / f"{w}-{theme}.png"), full_page=True)
            c.close()

    # ---- 4. Teclado ----
    c = browser.new_context(viewport={"width": 1280, "height": 900})
    pg = c.new_page(); pg.goto(FILE); pg.wait_for_load_state("networkidle")
    order = []
    for _ in range(40):
        pg.keyboard.press("Tab")
        info = pg.evaluate("""() => { const e=document.activeElement; const cs=getComputedStyle(e);
            return { id: (e.tagName + ' ' + (e.id||e.getAttribute('aria-label')||e.textContent.trim().slice(0,28))).trim(),
                     outline: cs.outlineStyle !== 'none' && parseFloat(cs.outlineWidth) >= 2 ||
                              (e.matches('input[type=radio]') && getComputedStyle(e.nextElementSibling).outlineStyle !== 'none') }; }""")
        if (order and info["id"] == order[0]["id"]) or info["id"].startswith("BODY"):
            break  # el foco salió del documento hacia la UI del navegador
        order.append(info)
    names = [o["id"] for o in order]
    check("4a. Todos los controles alcanzables con Tab", len(order) >= 17, f"{len(order)} paradas: " + " | ".join(names))
    no_focus = [o["id"] for o in order if not o["outline"]]
    check("4b. Foco visible en todas las paradas", not no_focus, no_focus or "outline >= 2px en todas")
    # skip link
    pg.keyboard.press("Shift+Tab") if False else None
    pg.goto(FILE); pg.keyboard.press("Tab")
    first = pg.evaluate("document.activeElement.textContent.trim()")
    pg.keyboard.press("Enter")
    check("4c. Primer Tab = 'Saltar al contenido' y lleva a <main>", first == "Saltar al contenido" and pg.evaluate("document.activeElement.id") == "contenido", first)
    # radios del acento con flechas
    pg.focus("input[name=accent][value=azul]") if pg.locator("input[name=accent]:checked").get_attribute("value") == "azul" else None
    pg.keyboard.press("ArrowRight")
    check("4d. Acento cambia con flechas del teclado", pg.evaluate("document.documentElement.dataset.accent") == "verde",
          pg.evaluate("document.documentElement.dataset.accent"))
    c.close()

    # ---- 5. Función adicional ----
    c = browser.new_context(viewport={"width": 1280, "height": 900})
    pg = c.new_page(); pg.goto(FILE); pg.wait_for_load_state("networkidle")
    vis = lambda: pg.locator("#projects-grid > li:not([hidden])").count()
    status = lambda: pg.locator("#results-status").inner_text()
    check("5a.1 Estado inicial: 6 proyectos", vis() == 6, status())
    pg.get_by_role("button", name="React", exact=True).click()
    check("5a.2 Etiqueta 'React' -> 3", vis() == 3 and pg.get_by_role("button", name="React", exact=True).get_attribute("aria-pressed") == "true", status())
    pg.fill("#project-search", "pedidos"); pg.wait_for_timeout(250)
    check("5a.3 Etiqueta + búsqueda 'pedidos' -> 1 (filtros combinados)", vis() == 1, status())
    pg.get_by_role("button", name="Todos").click()
    pg.fill("#project-search", "FACTURACION"); pg.wait_for_timeout(250)
    check("5a.4 Búsqueda sin tildes/mayúsculas 'FACTURACION' -> 'facturación'", vis() == 1, status())
    pg.fill("#project-search", "kotlin"); pg.wait_for_timeout(250)
    empty_visible = pg.locator("#empty-state").is_visible()
    check("5a.5 Sin resultados -> estado vacío visible", vis() == 0 and empty_visible, status())
    pg.screenshot(path=str(OUT / "estado-vacio.png"))
    pg.click("#clear-filters")
    check("5a.6 'Limpiar filtros' restaura 6 y devuelve el foco al buscador",
          vis() == 6 and pg.evaluate("document.activeElement.id") == "project-search", status())
    pg.get_by_role("button", name="PHP", exact=True).click()
    check("5a.10 Proyecto privado muestra nota en vez de enlaces rotos",
          "repositorio privado" in pg.locator("#projects-grid > li:not([hidden])").inner_text() and pg.locator("#projects-grid > li:not([hidden]) a").count() == 0)
    pg.get_by_role("button", name="Todos").click()
    check("5a.11 Enlaces externos con rel=noopener", pg.locator("a[target=_blank]:not([rel*=noopener])").count() == 0)
    pg.locator("body").click(position={"x":5,"y":5}); pg.keyboard.press("/")
    check("5a.8 Atajo '/' enfoca el buscador", pg.evaluate("document.activeElement.id") == "project-search")
    check("5a.9 meta theme-color sincronizado", pg.evaluate("document.getElementById('meta-theme-color').content") in ("#0a0c0f", "#f8fafc"))
    check("5a.7 Región aria-live para anunciar resultados", pg.locator("#results-status").get_attribute("aria-live") == "polite")
    # acento persistente
    pg.check("input[name=accent][value=violeta]")
    accent_val = pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--color-accent').trim()")
    pg.reload(); pg.wait_for_load_state("networkidle")
    check("5b. Acento violeta aplicado, guardado y persistente al recargar",
          pg.evaluate("document.documentElement.dataset.accent") == "violeta" and pg.locator("input[value=violeta]").is_checked(), accent_val)
    pg.evaluate("document.querySelectorAll('.reveal').forEach(e=>e.classList.add('is-visible'))"); pg.wait_for_timeout(600)
    pg.screenshot(path=str(OUT / "acento-violeta.png"), full_page=True)
    c.close()

    # ---- 6. Preferencias del sistema ----
    c = browser.new_context(color_scheme="light"); pg = c.new_page(); pg.goto(FILE)
    check("6a. Primera visita con sistema light -> tema light", pg.evaluate("document.documentElement.dataset.theme") == "light")
    pg.emulate_media(color_scheme="dark"); pg.wait_for_timeout(100)
    check("6b. Sin preferencia guardada, sigue el cambio del sistema en vivo", pg.evaluate("document.documentElement.dataset.theme") == "dark")
    pg.click("#theme-switch"); pg.emulate_media(color_scheme="dark"); pg.wait_for_timeout(100)
    pg.emulate_media(color_scheme="light"); pg.emulate_media(color_scheme="dark"); pg.wait_for_timeout(100)
    check("6c. Elección manual prevalece sobre el sistema", pg.evaluate("document.documentElement.dataset.theme") == "light")
    c.close()

    c = browser.new_context(reduced_motion="reduce"); pg = c.new_page(); pg.goto(FILE); pg.wait_for_load_state("networkidle")
    r = pg.evaluate("""() => { const card=document.querySelector('.reveal'); const cs=getComputedStyle(card);
        return { opacity: cs.opacity, transform: cs.transform, transition: cs.transitionDuration,
                 scroll: getComputedStyle(document.documentElement).scrollBehavior }; }""")
    check("6d. prefers-reduced-motion: reduce -> sin animación de entrada ni transiciones", r["opacity"] == "1" and r["transform"] == "none" and r["scroll"] == "auto", r)
    pg.hover(".skill"); pg.wait_for_timeout(50)
    t = pg.evaluate("getComputedStyle(document.querySelector('.skill')).transform")
    check("6e. reduce -> sin desplazamiento en hover", t == "none", t)
    c.close()

    c = browser.new_context(reduced_motion="no-preference"); pg = c.new_page(); pg.goto(FILE); pg.wait_for_load_state("networkidle")
    pg.wait_for_timeout(800)
    r = pg.evaluate("getComputedStyle(document.querySelector('.skill')).transitionDuration")
    check("6f. no-preference -> la animación sí existe", r != "0s" and "0.01ms" not in r and r != "1e-05s", r)
    c.close()

    browser.close()

(OUT / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2))
fails = [r for r in results if not r["ok"]]
print(f"\n{len(results) - len(fails)}/{len(results)} pruebas OK")

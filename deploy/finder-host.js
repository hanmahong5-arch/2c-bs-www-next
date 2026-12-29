// Child pages share the homepage finder without inheriting page-specific dialog styles.
;(() => {
  const nav = document.querySelector('nav')
  const brand = nav?.querySelector(':scope > .brand')
  if (!brand || nav.querySelector('[data-site-search]') ||
      typeof HTMLDialogElement === 'undefined' || !HTMLDialogElement.prototype.showModal) return

  const host = document.createElement('span')
  host.setAttribute('data-site-search', '')
  const root = host.attachShadow({mode: 'open'})
  const style = document.createElement('style')
  style.textContent = `
    html[data-searching]{overflow:hidden}
    nav:has(> [data-site-search]){column-gap:clamp(12px,1.8vw,26px);flex-wrap:nowrap}
    @media(max-width:860px){
      nav:has(> [data-site-search]){column-gap:10px}
      nav:has(> [data-site-search]) .links{column-gap:12px}
    }
    @media(max-width:610px){
      nav:has(> [data-site-search]){column-gap:6px}
    }
    @media(max-width:375px){
      nav:has(> [data-site-search]) .brand{font-size:14px;gap:3px}
      nav:has(> [data-site-search]) .brand img{width:25px;height:25px}
      nav:has(> [data-site-search]){column-gap:3px;font-size:13px}
    }
  `
  const reset = `
    :host{display:inline-flex;flex:none;margin-inline-start:auto;text-align:left;
      --ink:#191914;--paper:#f8f6ef;--muted:#55554c;--line:#d6d3c8;--orange:#e5541e;--rust:#aa3814;
      font:16px/1.8 "PingFang SC","Microsoft YaHei",sans-serif;letter-spacing:normal}
    *{box-sizing:border-box}
    [hidden]{display:none!important}
    a{color:inherit;text-decoration:none}
    p{margin:0}
    input,button{font:inherit;color:inherit}
    a:focus-visible,button:focus-visible{outline:3px solid #98411d;outline-offset:4px}
  `
  // All elements, styles and the search index come from the same audited homepage.
  root.innerHTML = '<style>' + reset + 'FINDER_STYLE' + '</style>' + 'FINDER_HTML'
  const byId = id => root.getElementById(id)
  const menu = null
  const dialog = byId('finder')
  new MutationObserver(() => {
    document.documentElement.toggleAttribute('data-searching', dialog.open)
  }).observe(dialog, {attributes: true, attributeFilter: ['open']})

  document.head.append(style)
  brand.after(host)
  /* FINDER_SCRIPT */
})()

/* Cairn: scroll effects, menu, copy buttons.
   Every effect is computed from the scroll position alone, so a jump from the menu lands on a finished
   picture. On scroll only transform and opacity change. Without this file, and with reduced motion, the
   page is complete and still: the route is dashed and the cairns are outlines. */
(function () {
  'use strict'

  var root = document.documentElement
  var byId = function (id) { return document.getElementById(id) }
  var all = function (sel) { return Array.prototype.slice.call(document.querySelectorAll(sel)) }
  var clamp = function (v, a, b) { return v < a ? a : v > b ? b : v }
  var docTop = function (el) { return el.getBoundingClientRect().top + window.pageYOffset }
  var numbers = function (el, name) { return el.getAttribute(name).split(' ').map(Number) }
  var move = function (el, x, y) { el.style.transform = 'translate3d(' + x.toFixed(1) + 'px,' + y.toFixed(1) + 'px,0)' }
  // a curve the generator sampled at even steps: its value at step t
  var sample = function (list, t) {
    t = clamp(t, 0, list.length - 1)
    var i = Math.floor(t), j = Math.min(list.length - 1, i + 1)
    return list[i] + (list[j] - list[i]) * (t - i)
  }

  var READING_LINE = 0.55 // the pen sits at this share of the window height (see .pen in site.css)
  var MAP_W = 1440        // width of the map in map units (tools/site-map/terrain.mjs)
  var PAN_DRIFT = 60      // the far ridge of a panorama moves this many of the plate's units against the near one, half each way

  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)')
  var narrow = window.matchMedia('(max-width: 1099.98px)')

  // ---------------------------------------------------------------- the map and the route
  var map = document.querySelector('.plates'), sheet = document.querySelector('.sheet')
  var walked = byId('walked'), walkedIn = byId('walked-in')
  var pen = byId('pen'), penTrack = byId('pen-track')
  var plates = all('.plate[data-f]').map(function (el) { return { el: el, f: Number(el.getAttribute('data-f')), top: 0 } })
  var route = byId('route-xs') // x of the route at even steps of y (data-step map units), from the trailhead down
  var routeXs = numbers(route, 'data-xs'), routeStep = Number(route.getAttribute('data-step'))
  var routeY0 = Number(route.getAttribute('data-y0')), cairnY = Number(route.getAttribute('data-cairn'))
  var cairn = document.querySelector('.r-reach')

  // ---------------------------------------------------------------- the strip in the margin
  var trail = byId('trail'), stripWalked = byId('strip-walked')
  var rings = all('.ring')
  // the panoramas: the box of each plate and its ridges (far, mid, near)
  var pans = all('.pan').map(function (el) { return { el: el, far: el.children[0], mid: el.children[1], top: 0, h: 1, unit: 1 } })

  // ---------------------------------------------------------------- Fig. 2
  var profile = byId('profile'), profilePen = byId('profile-pen')
  var stops = numbers(profilePen, 'data-stops') // x of the pen at each level
  var groundYs = numbers(profilePen, 'data-ys') // y of the ground at even steps of x (data-step units), from the first stop
  var groundStep = Number(profilePen.getAttribute('data-step'))
  var inked = all('.p-ink'), steps = all('.step')
  var level = -1

  // ---------------------------------------------------------------- menu
  var bar = byId('bar'), nav = byId('nav'), toggle = byId('nav-toggle'), progress = byId('progress')
  var links = all('.nav-list a')
  var sections = links.map(function (a) { return document.querySelector(a.getAttribute('href')) })
  var current = -1

  // ---------------------------------------------------------------- measuring (at the start, and whenever the window or the page changes size)
  var vh = 0, docH = 1, barH = 64, mapTop = 0, mapH = 1, mapLeft = 0, scale = 1, penLift = 0
  var trailTop = 0, trailH = 1, stripX = 0, stepLine = 0.44, notesEnd = 0, closeTop = 0
  var tops = [], stepTops = [], stepRest = [], ringTops = []
  function measure() {
    var topsOf = function (list) { return list.map(docTop) }
    vh = window.innerHeight
    barH = bar.offsetHeight
    mapTop = docTop(map)
    mapH = map.offsetHeight
    mapLeft = plates[0].el.getBoundingClientRect().left
    scale = plates[0].el.offsetWidth / MAP_W
    plates.forEach(function (p) { p.top = p.el.offsetTop })
    var ring = rings[0].getBoundingClientRect()
    stripX = ring.left + ring.width / 2
    // below 1100 px the route leaves the map where it meets the line in the gutter: the line starts at that
    // height, however far above the strip that is (the ground can be taller than the map)
    var join = 0
    if (narrow.matches) {
      var i = routeXs.length - 1
      while (i > 0 && routeXs[i] < (stripX - mapLeft) / scale) i--
      join = docTop(trail) - mapTop - (routeY0 + routeStep * (i + 1)) * scale
    }
    trail.style.setProperty('--join', join.toFixed(1) + 'px')
    trailTop = docTop(trail) - join
    trailH = trail.offsetHeight + join
    ringTops = topsOf(rings)
    tops = topsOf(sections)
    closeTop = docTop(byId('close'))
    stepTops = topsOf(steps)
    pans.forEach(function (p) { p.top = docTop(p.el); p.h = p.el.offsetHeight; p.unit = Math.min(1, p.far.getBoundingClientRect().width / MAP_W) })
    notesEnd = stepTops[steps.length - 1] + steps[steps.length - 1].offsetHeight
    // the pen rests on a cairn while the first part of its note passes the reading line, then walks on
    stepRest = stepTops.map(function (t, i) { return i < stepTops.length - 1 ? Math.min(0.45 * (stepTops[i + 1] - t), 170) : 0 })
    // where a note counts as "being read": 44% down the window, where the first note starts (.steps-key in
    // site.css), or the middle of what the pinned figure leaves free
    var pinned = barH + profile.offsetHeight
    stepLine = narrow.matches && getComputedStyle(profile).position === 'sticky' ? (pinned + 0.3 * (vh - pinned)) / vh : 0.44
    // the pen may travel from the trailhead to the last ring
    var start = mapTop + routeY0 * scale
    penTrack.style.top = (start - docTop(penTrack.parentNode)).toFixed(1) + 'px'
    penTrack.style.height = (ringTops[rings.length - 1] + rings[rings.length - 1].offsetHeight / 2 - start).toFixed(1) + 'px'
    // where the window is so low that the trailhead stands above the reading line, the pen still starts on it
    penLift = Math.max(0, parseFloat(getComputedStyle(pen.parentNode).top) - start)
    docH = Math.max(1, root.scrollHeight - vh)
  }

  // ---------------------------------------------------------------- one frame
  var motion = false, ticking = false
  function frame() {
    ticking = false
    var y = window.pageYOffset
    var i

    if (motion) {
      // the stylesheet keeps the pen on its track, at the reading line. Over the first half window of scroll
      // it comes down to that line from the trailhead
      var lift = penLift * (1 - clamp(y / (0.5 * vh), 0, 1))
      var penY = pen.parentNode.getBoundingClientRect().top + y - lift
      // once the map has left the window its plates stay as they left it: a load or a jump to a place further
      // down leaves the map in the same state as a walk there
      var free = Math.min(y + READING_LINE * vh - mapTop, mapH + vh)
      var p = clamp(penY - mapTop, 0, mapH)

      // the map: plates in register at the reading line, the route inked down to the pen
      for (i = 0; i < plates.length; i++) {
        plates[i].el.style.transform = 'translate3d(0,' + ((1 - plates[i].f) * (free - plates[i].top)).toFixed(1) + 'px,0) scaleY(' + plates[i].f + ')'
      }
      move(walked, 0, p - mapH)
      move(walkedIn, 0, mapH - p)
      // the one change of state: the ground below the first cairn is surveyed once the pen stands on it
      var reached = p / scale >= cairnY - 2
      sheet.classList.toggle('surveyed', reached)
      cairn.classList.toggle('on', reached)
      var x = penY - mapTop < mapH ? mapLeft + sample(routeXs, (p / scale - routeY0) / routeStep) * scale : stripX
      move(pen, narrow.matches ? Math.max(x, stripX) : x, -lift)

      // the strip: inked down to the pen; a ring is walked once the pen has passed
      stripWalked.style.transform = 'scaleY(' + clamp((penY - trailTop) / trailH, 0, 1).toFixed(4) + ')'
      for (i = 0; i < rings.length; i++) rings[i].classList.toggle('on', penY >= ringTops[i])

      // the panoramas: while a plate crosses the window its far ridge lags behind the near one. In register,
      // as drawn, when the plate is half way; the plates were checked over this travel and no further
      for (i = 0; i < pans.length; i++) {
        var pass = clamp((vh - pans[i].top + y) / (vh + pans[i].h), 0, 1) // 0 coming in at the foot, 1 gone at the top
        var drift = (pass - 0.5) * PAN_DRIFT * pans[i].unit // never more than 30 px either way
        move(pans[i].far, 0, drift)
        move(pans[i].mid, 0, drift / 2)
      }

      // Fig. 2: the pen stands at the level whose note is being read and that cairn fills with ink
      var line = y + stepLine * vh, t = -1
      if (line >= stepTops[0] && line < notesEnd) {
        t = steps.length - 1
        for (i = 0; i < steps.length - 1; i++) {
          if (line < stepTops[i + 1]) {
            var from = stepTops[i] + stepRest[i]
            t = i + clamp((line - from) / (stepTops[i + 1] - from), 0, 1)
            break
          }
        }
      }
      if (t >= 0) {
        var px = sample(stops, t)
        profilePen.style.transform = 'translate(' + px.toFixed(1) + 'px,' + sample(groundYs, (px - stops[0]) / groundStep).toFixed(1) + 'px)'
      }
      var now = Math.floor(t + 0.001)
      if (now !== level) {
        if (steps[level]) { steps[level].classList.remove('is-current'); inked[level].classList.remove('on') }
        if (steps[now]) { steps[now].classList.add('is-current'); inked[now].classList.add('on') }
        profile.classList.toggle('reading', now >= 0)
        level = now
      }

      progress.style.transform = 'scaleX(' + clamp(y / docH, 0, 1).toFixed(4) + ')'
    }

    // the menu marks the section under a line one third down the screen. The hero and the close have no
    // entry: there none is marked, and the button says "Menu"
    var mark = y + barH + 0.3 * vh, here = -1
    if (mark < closeTop && y < docH - 1) for (i = 0; i < tops.length; i++) if (tops[i] <= mark) here = i
    if (here !== current) {
      if (links[current]) links[current].removeAttribute('aria-current')
      if (links[here]) links[here].setAttribute('aria-current', 'location')
      current = here
      label()
    }
  }
  function onScroll() {
    if (!ticking) { ticking = true; window.requestAnimationFrame(frame) }
  }

  function setMotion() {
    motion = !reduce.matches
    root.classList.toggle('motion', motion)
    if (!motion) {
      // back to the still picture: everything in register
      plates.map(function (p) { return p.el }).concat(walked, walkedIn, pen, stripWalked, progress, profilePen, pans.map(function (p) { return p.far }), pans.map(function (p) { return p.mid }))
        .forEach(function (el) { el.style.transform = '' })
    }
    measure()
    frame()
  }
  function remeasure() { measure(); frame() }

  setMotion()
  window.addEventListener('scroll', onScroll, { passive: true })
  window.addEventListener('resize', remeasure)
  // whatever makes the page longer or shorter moves what was measured, and none of it resizes the window:
  // fonts that arrive, a panel that opens, a translation, a reader's own text size
  if (window.ResizeObserver) new ResizeObserver(remeasure).observe(byId('main'))
  if (reduce.addEventListener) reduce.addEventListener('change', setMotion)
  // smooth scrolling starts with the reader's first press or key (see .pressed in site.css): until then the
  // browser puts the reader at a section, or back where a reload found them, in one step
  function pressed() { root.classList.add('pressed') }
  window.addEventListener('pointerdown', pressed, { once: true })
  window.addEventListener('keydown', pressed, { once: true })

  // ---------------------------------------------------------------- menu on narrow screens
  // the button names the section the reader is in, as in "03 Levels", and says "Close" while the list is open
  function label() {
    var open = nav.classList.contains('open')
    toggle.textContent = open ? 'Close' : links[current] ? '0' + (current + 1) + ' ' + links[current].textContent : 'Menu'
    toggle.setAttribute('aria-expanded', open ? 'true' : 'false')
  }
  function closeMenu() { nav.classList.remove('open'); label() }
  toggle.addEventListener('click', function () { nav.classList.toggle('open'); label() })
  links.forEach(function (a) { a.addEventListener('click', closeMenu) })
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && nav.classList.contains('open')) { closeMenu(); toggle.focus() }
  })
  // a press beside the open list closes it. Not on click: an iPhone sends none for a tap on plain text
  document.addEventListener('pointerdown', function (e) { if (!nav.contains(e.target)) closeMenu() })
  // so does focus that leaves the menu: the open list would lie over the control that has it
  nav.addEventListener('focusout', function (e) { if (e.relatedTarget && !nav.contains(e.relatedTarget)) closeMenu() })

  // ---------------------------------------------------------------- copy buttons
  // a button copies the command that stands before it and says so for two seconds
  var status = byId('copy-status')
  function copied(button) {
    button.firstChild.nodeValue = 'Copied'
    status.textContent = 'Copied'
    window.setTimeout(function () {
      button.firstChild.nodeValue = 'Copy'
      status.textContent = ''
    }, 2000)
  }
  function copyOldWay(text) {
    var ta = document.createElement('textarea')
    ta.value = text
    ta.setAttribute('readonly', '')
    ta.style.position = 'fixed'
    ta.style.opacity = '0'
    document.body.appendChild(ta)
    ta.select()
    var ok = false
    try { ok = document.execCommand('copy') } catch (err) { ok = false }
    document.body.removeChild(ta)
    return ok
  }
  all('.copy').forEach(function (button) {
    button.addEventListener('click', function () {
      var text = button.previousElementSibling.textContent
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(function () { copied(button) }, function () { if (copyOldWay(text)) copied(button) })
      } else if (copyOldWay(text)) copied(button)
    })
  })
})()

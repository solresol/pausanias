'use strict';
(() => {
  const data = window.MANTO_DATA;
  const byId = id => document.getElementById(id);
  if (!data) {
    byId('load-error').hidden = false;
    return;
  }
  const params = new URLSearchParams(location.search);
  const el = (tag, text) => {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    return node;
  };
  const link = (text, href) => {
    const node = el('a', text);
    node.href = href;
    return node;
  };
  const url = values => '?' + new URLSearchParams(values).toString();
  const normal = s => (s || '').normalize('NFD').replace(/\p{Mark}/gu, '').toLowerCase().trim();
  const nameKey = s => normal((s || '').split(' (')[0]).replace(/trapezous/g, 'trapezus');
  const places = [...data.places].sort((a, b) => a.name.localeCompare(b.name));
  const placeIndex = new Map(places.map(place => [place.id, place]));
  const placeLink = place => link(place.name, url({place: place.id}));
  const figureNames = ids => ids.map(id => data.figures[id] || id).sort((a, b) => a.localeCompare(b));
  const passageLink = id => /^\d+\.\d+\.\d+$/.test(id)
    ? link('Pausanias ' + id, 'https://pausanias.symmachus.org/translation/' + id.replaceAll('.', '/') + '.html')
    : el('span', 'Pausanias ' + id);

  function heading(text, level = 2) {
    return el('h' + level, text);
  }

  function passageEntry(claim, showMatches) {
    const entry = el('article');
    const title = heading(claim.canonical_place_name, 4);
    const citation = el('p');
    citation.append(passageLink(claim.passage_id));
    entry.append(title, citation);
    if (claim.evidence_quote) {
      const quote = el('blockquote', claim.evidence_quote);
      quote.lang = 'grc';
      entry.append(quote);
    }
    const details = el('details');
    details.append(el('summary', 'Read the passage'));
    if (claim.greek_text) {
      const greek = el('p', claim.greek_text);
      greek.lang = 'grc';
      details.append(greek);
    }
    if (claim.english_translation) details.append(el('p', claim.english_translation));
    if (showMatches) {
      const candidates = (claim.candidate_manto_ids || []).map(id => placeIndex.get(id)).filter(Boolean);
      if (candidates.length) {
        details.append(el('p', 'Possible catalogue matches:'));
        const list = el('ul');
        for (const place of candidates) {
          const item = el('li');
          item.append(placeLink(place));
          list.append(item);
        }
        details.append(list);
      }
    }
    entry.append(details);
    return entry;
  }

  function listPages(target, rows, render, size, label, asList = false) {
    let page = 0;
    function draw() {
      target.replaceChildren();
      if (!rows.length) {
        target.append(el('p', 'No ' + label + ' found.'));
        return;
      }
      const count = el('p', rows.length.toLocaleString('en') + ' ' + label);
      const content = el(asList ? 'ul' : 'div');
      for (const row of rows.slice(page * size, (page + 1) * size)) content.append(render(row));
      target.append(count, content);
      if (rows.length <= size) return;
      const controls = el('nav');
      controls.setAttribute('aria-label', label + ' pages');
      const previous = el('button', 'Previous');
      const next = el('button', 'Next');
      const pageNumber = el('span', `Page ${page + 1} of ${Math.ceil(rows.length / size)}`);
      previous.disabled = page === 0;
      next.disabled = (page + 1) * size >= rows.length;
      controls.append(previous, next, pageNumber);
      target.append(controls);
      for (const [button, step] of [[previous, -1], [next, 1]]) {
        button.addEventListener('click', () => {
          page += step;
          draw();
          const buttons = [...target.querySelectorAll('nav button')];
          (buttons[step === 1 ? 1 : 0].disabled ? buttons.find(b => !b.disabled) : buttons[step === 1 ? 1 : 0]).focus();
        });
      }
    }
    draw();
  }

  function renderResults(raw, browse) {
    byId('study').hidden = true;
    byId('results').hidden = false;
    const headingNode = byId('results-heading');
    headingNode.textContent = browse ? 'All places' : 'Search results';
    const needle = nameKey(raw) || normal(raw);
    const allMatches = places.filter(p => browse || nameKey(p.name).includes(needle) ||
      normal(p.name).includes(normal(raw)) || normal(p.parent).includes(normal(raw)) || p.id === raw);
    if (!browse) allMatches.sort((a, b) => Number(nameKey(b.name) === needle) - Number(nameKey(a.name) === needle));
    const placeResults = byId('place-results');
    const placeRows = el('div');
    if (!browse) placeResults.append(heading('Places', 3));
    placeResults.append(placeRows);
    listPages(placeRows, allMatches, place => {
      const row = el('li');
      row.append(placeLink(place));
      if (place.parent) row.append(el('small', ' · ' + place.parent));
      return row;
    }, 30, 'places', true);
    if (browse) return;
    const claims = data.claims.filter(c =>
      [c.canonical_place_name, c.exact_place_text, c.evidence_quote].some(s => nameKey(s).includes(needle)) ||
      c.passage_id === raw);
    const passageResults = byId('passage-results');
    const passageRows = el('div');
    passageResults.append(heading('Passages in Pausanias', 3),
      el('p', 'These passages were selected automatically and may refer to different places.'), passageRows);
    listPages(passageRows, claims, c => passageEntry(c, true), 12, 'passage entries');
  }

  function distance(from, to) {
    const rad = Math.PI / 180;
    const h = Math.sin((to.lat - from.lat) * rad / 2) ** 2
      + Math.cos(from.lat * rad) * Math.cos(to.lat * rad) * Math.sin((to.lon - from.lon) * rad / 2) ** 2;
    return 6371.0088 * 2 * Math.asin(Math.sqrt(Math.min(1, h)));
  }

  function renderPlace(place) {
    const target = byId('record');
    byId('study').hidden = true;
    target.hidden = false;
    if (!place) {
      const title = heading('Place not found');
      title.id = 'place-heading';
      target.append(title);
      return;
    }
    document.title = place.name + ' · Epimanto';
    const title = heading(place.name);
    title.id = 'place-heading';
    target.append(title);
    const catalogue = el('p');
    catalogue.append('MANTO ' + place.id);
    if (place.parent) catalogue.append(' · In or near ' + place.parent);
    if (Number.isFinite(place.lat) && Number.isFinite(place.lon)) {
      const coord = (v, positive, negative) => Math.abs(v).toFixed(3) + '°' + (v < 0 ? negative : positive);
      catalogue.append(' · ' + coord(place.lat, 'N', 'S') + ', ' + coord(place.lon, 'E', 'W'));
    }
    if (/^\d+$/.test(place.pleiades_id)) {
      catalogue.append(' · ', link('Pleiades record', 'https://pleiades.stoa.org/places/' + place.pleiades_id));
    }
    target.append(catalogue);
    const others = places.filter(p => p.id !== place.id && nameKey(p.name) === nameKey(place.name));
    if (others.length) {
      const line = el('p', 'Other entries with this name: ');
      others.forEach((p, index) => {
        if (index) line.append('; ');
        line.append(placeLink(p));
      });
      target.append(line);
    }
    const figures = figureNames(place.figures);
    target.append(heading('Figures in MANTO', 3),
      el('p', figures.length ? figures.join(', ') : 'None in the links used for this index.'));

    target.append(heading('Passages in Pausanias', 3));
    if (place.id === '9615108') {
      const example = el('p');
      example.append(passageLink('8.27.6'), ' distinguishes this Arcadian town from the Trapezous on the Black Sea.');
      target.append(example);
    }
    const matched = data.claims.filter(c => c.candidate_manto_ids?.includes(place.id) ||
      nameKey(c.canonical_place_name) === nameKey(place.name));
    if (matched.length) {
      target.append(el('p', 'The following are name matches, not identifications.'));
      const rows = el('div');
      target.append(rows);
      listPages(rows, matched, c => passageEntry(c, false), 12, 'passage entries');
    } else {
      target.append(el('p', 'No passage entries match this name.'));
    }
    const more = el('p');
    more.append(link('Search for this name in all passages', url({q: place.name.split(' (')[0]})));
    target.append(more);

    const hasCoordinates = p => Number.isFinite(p.lat) && Number.isFinite(p.lon);
    const requestedRadius = Number(params.get('radius'));
    const radius = [25, 50, 100].includes(requestedRadius) ? requestedRadius : 100;
    const nearby = !hasCoordinates(place) ? [] : places.filter(p => p.id !== place.id && hasCoordinates(p))
      .map(other => ({other, km: distance(place, other)}))
      .filter(pair => pair.km <= radius)
      .sort((a, b) => a.km - b.km);
    if (nearby.length) {
      const details = el('details');
      details.append(el('summary', 'Nearby places and shared figures'));
      const rows = el('div');
      details.append(el('p', 'Places within ' + radius + ' km, nearest first.'), rows);
      target.append(details);
      listPages(rows, nearby, pair => {
        const other = pair.other;
        const row = el('li');
        row.append(placeLink(other), ' (' + pair.km.toFixed(1) + ' km)');
        const shared = other.figures.filter(id => place.figures.includes(id));
        if (shared.length) row.append(': ' + figureNames(shared).join(', '));
        return row;
      }, 15, 'nearby places', true);
    }
  }

  function renderComparison() {
    const form = byId('compare');
    const output = byId('comparison');
    const local = byId('local');
    const hub = byId('hub');
    const dataPlaces = places.filter(place => Number.isFinite(place.lat) && Number.isFinite(place.lon));
    for (const place of dataPlaces) {
      for (const box of [local, hub]) {
        const option = el('option', place.name);
        option.value = place.id;
        box.append(option);
      }
    }
    const pick = (name, fallback) => dataPlaces.some(p => p.id === params.get(name)) ? params.get(name) : fallback;
    local.value = pick('local', '8253955');
    hub.value = pick('hub', '8228853');

    function draw() {
      output.replaceChildren();
      const a = placeIndex.get(local.value);
      const b = placeIndex.get(hub.value);
      if (!a || !b) {
        output.append(el('p', 'The two places could not be found in this snapshot.'));
        return;
      }
      if (a.id === b.id) {
        output.append(el('p', 'Choose two different places.'));
        return;
      }
      const aIds = new Set(a.figures);
      const bIds = new Set(b.figures);
      const shared = [...aIds].filter(id => bIds.has(id));
      const onlyA = [...aIds].filter(id => !bIds.has(id));
      const onlyB = [...bIds].filter(id => !aIds.has(id));
      const headingNode = el('h4');
      headingNode.append(placeLink(a), ' and ', placeLink(b));
      output.append(headingNode, el('p', distance(a,b).toFixed(1) + ' km apart. ' + aIds.size +
        ' figures linked to the local place; ' + bIds.size + ' to the comparison city.'));
      if (!aIds.size || !bIds.size) {
        output.append(el('p', 'No overlap score: one or both places have no figure links in this export.'));
        return;
      }
      output.append(el('p', shared.length + ' of the local place’s ' + aIds.size +
        ' figures also appear at the city. ' + shared.length + ' of the city’s ' + bIds.size +
        ' figures also appear at the local place.'));
      const list = el('dl');
      for (const [label, ids] of [['Shared', shared], ['Only in the local place’s record', onlyA],
        ['Only in the comparison city’s record', onlyB]]) {
        list.append(el('dt', label), el('dd', ids.length ? figureNames(ids).join(', ') : 'None in this export.'));
      }
      output.append(list);
    }

    form.addEventListener('submit', event => {
      event.preventDefault();
      history.replaceState(null, '', url({local: local.value, hub: hub.value}));
      draw();
    });
    draw();
  }

  const raw = (params.get('q') || '').trim();
  byId('query').value = raw;
  if (params.has('place') && params.get('view') !== 'evidence') renderPlace(placeIndex.get(params.get('place')));
  else if (raw || params.has('browse')) renderResults(raw, params.has('browse'));
  else {
    renderComparison();
    if (params.get('view') === 'methods') byId('sources').open = true;
  }
})();

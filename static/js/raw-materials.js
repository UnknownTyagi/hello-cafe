(() => {
    const {menu, materials} = window.CAFE;
    const $ = id => document.getElementById(id);
    const esc = s => String(s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
    const usedIn = m => menu.filter(x => String(m.id) in x.uses);
    const cell = (label, html) => `<td data-label="${label}">${html}</td>`;
    const button = (text, attr) => `<button type="button" class="cbm-btn" ${attr}>${text}</button>`;

    function render() {
        $('raw-rows').innerHTML = materials.map((m, i) => '<tr>' + cell('No.', i + 1) + cell('Material', `<b>${esc(m.name)}</b>`) +
            cell('Price per unit (with GST)', '₹' + m.price.toFixed(2) + ' / ' + m.unit) +
            cell('Remaining / capacity', `${m.remaining} / ${m.capacity} ${m.unit}`) +
            cell('Storage', m.storage) +
            cell('Used in', button('View', `data-used="${i}"`)) +
            cell('Analysis', button('Analyse', `data-analysis="${i}"`)) +
            cell('Actions', `<span>${button('Edit', `data-edit="${i}"`)} ${button('Delete', `data-del="${i}"`)}</span>`) + '</tr>').join('');
    }

    const pop = $('raw-pop');
    const input = (label, name, value, type = 'number', extra = 'min="0" step="any" required') =>
        `<label>${label}<input name="${name}" type="${type}" value="${esc(value)}" ${extra}></label>`;

    const select = (label, name, value, list) =>
        `<label>${label}<select name="${name}">${list.map(o => `<option ${o === value ? 'selected' : ''}>${o}</option>`).join('')}</select></label>`;

    function open(old) {
        const m = old || {name: '', unit: 'kg', price: '', remaining: '', capacity: '', storage: 'Dry store'};
        pop.popover = 'manual';
        $('raw-title').textContent = old ? 'Edit material' : 'New material';
        $('raw-body').innerHTML = `<form class="cbm-form" data-id="${old ? old.id : ''}">
      ${input('Material name', 'name', m.name, 'text', 'required')}
      ${select('Unit', 'unit', m.unit, ['kg', 'g', 'l', 'ml', 'pcs'])}
      ${input('Price per unit with GST (₹)', 'price', m.price)}
      ${input('Remaining quantity', 'qty', m.remaining)}
      ${input('Total storage quantity', 'capacity', m.capacity)}
      ${select('Storage', 'storage', m.storage, ['Fridge', 'Freezer', 'Dry store', 'Shelf', 'Counter'])}
      <p>Quantity used to make 1 of each item (leave empty if not used)</p>
      ${menu.map(x => input(esc(x.name), 'use' + x.id, old ? x.uses[old.id] || '' : '', 'number', 'min="0" step="0.001"')).join('')}
      <button type="submit">Save material</button></form>`;
        pop.showPopover();
    }

    // popup with a list; used = quantity for 1 item, today / month = quantity consumed
    function show(m, isAnalysis) {
        const items = usedIn(m), n = m.id;
        const sum = key => +items.reduce((t, x) => t + x.uses[n] * x[key], 0).toFixed(2);
        const row = cells => `<tr>${cells.map(c => `<td>${c}</td>`).join('')}</tr>`;
        const head = isAnalysis ? ['Menu item', 'Today', 'This month'] : ['Menu item', 'Quantity for 1'];
        const rows = items.map(x => row(isAnalysis
            ? [esc(x.name), +(x.uses[n] * x.today).toFixed(2), +(x.uses[n] * x.month).toFixed(2)]
            : [esc(x.name), x.uses[n]])).join('');
        if (pop.matches(':popover-open')) pop.hidePopover();
        pop.popover = 'auto';
        $('raw-title').textContent = `${m.name}: ${isAnalysis ? 'consumption' : 'used in'}`;
        $('raw-body').innerHTML = (isAnalysis ? `<div class="cbm-cards"><p><b>${sum('today')}</b>consumed today</p><p><b>${sum('month')}</b>consumed this month</p></div>` : '') +
            (items.length ? `<table class="cbm-mini"><tr>${head.map(h => `<th>${h}</th>`).join('')}</tr>${rows}</table>` : '<p>Not used in any menu item.</p>');
        pop.showPopover();
    }

    $('raw-add').onclick = () => open(null);

    $('promise').addEventListener('click', e => {
        const btn = e.target.closest('button');
        if (!btn) return;
        const {edit, del, used, analysis} = btn.dataset;
        if (used !== undefined) show(materials[used]);
        if (analysis !== undefined) show(materials[analysis], true);
        if (edit !== undefined) open(materials[edit]);
        if (del !== undefined) {
            const m = materials[del], count = usedIn(m).length;
            if (confirm(`Delete ${m.name}?${count ? ` It is used in ${count} menu item(s).` : ''}`))
                window.cafeSend('material', {action: 'delete', id: m.id});
        }
    });

    $('promise').addEventListener('submit', e => {
        e.preventDefault();
        const d = new FormData(e.target);
        d.set('id', e.target.dataset.id);
        window.cafeSend('material', d);
    });

    render();
})();
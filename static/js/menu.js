(() => {
    const {menu, materials, staff} = window.CAFE;

    const $ = id => document.getElementById(id);
    const esc = s => String(s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
    const cell = (label, html) => `<td data-label="${label}">${html}</td>`;
    const button = (text, attr) => `<button type="button" class="cbm-btn" ${attr}>${text}</button>`;

    function render() {
        $('mnu-rows').innerHTML = menu.map((m, i) => '<tr>' +
            cell('No.', i + 1) + cell('Item', `<b>${esc(m.name)}</b>`) +
            cell('Chefs', button('View', `data-chefs="${i}"`)) +
            cell('Price (with GST)', '₹' + m.price.toFixed(2)) +
            cell('Items left', m.left || '<b style="color:var(--color-7)">Out of stock</b>') +
            cell('Orders today', m.today) + cell('Orders this month', m.month) +
            cell('Profit per item', '₹' + m.profit.toFixed(2)) +
            cell('Raw materials', button('View', `data-mats="${i}"`)) +
            cell('Actions', `<span>${button('Edit', `data-edit="${i}"`)} ${button('Delete', `data-del="${i}"`)}</span>`) + '</tr>').join('');
    }

    const pop = $('mnu-pop');

    function show(title, html, isForm) {
        if (pop.matches(':popover-open')) pop.hidePopover();
        pop.popover = isForm ? 'manual' : 'auto';   // a form stays open on outside clicks
        $('mnu-title').textContent = title;
        $('mnu-body').innerHTML = html;
        pop.showPopover();
    }

    const input = (label, name, value = '', type = 'text') =>
        `<label>${label}<input name="${name}" type="${type}" value="${esc(value)}" ${type === 'number' ? 'min="0" step="any"' : ''} required></label>`;
    const options = (list, value) => list.map(([v, t]) => `<option value="${v}" ${String(v) === String(value) ? 'selected' : ''}>${esc(t)}</option>`).join('');
    const material = id => materials.find(r => String(r.id) === String(id));
    const matRow = ([id, per] = ['', '']) => `<div class="cbm-item">
    <label>Material<select name="mat">${options([['', '– choose –'], ...materials.map(r => [r.id, `${r.name} (${r.unit})`])], id)}</select></label>
    <label>Per item<input name="per" type="number" min="0" step="0.001" value="${per}"></label>
    <button type="button" data-drop aria-label="Remove material">×</button></div>`;
    const chefBoxes = ids => staff.filter(s => s.role === 'Chef').map(s =>
        `<label><input type="checkbox" name="chefs" value="${s.id}" ${ids.includes(s.id) ? 'checked' : ''}> ${esc(s.name)}</label>`).join('');
    const categories = [['COFFEE', 'Hot coffee'], ['COLD', 'Cold drinks'], ['CAKE', 'Cakes & sweets'], ['FOOD', 'Snacks & food'], ['OTHER', 'Other']];

    function form(m, i) {
        return `<form class="cbm-form" data-i="${i}">
      ${input('Item name', 'name', m.name)}
      <label>Category<select name="category">${options(categories, m.category)}</select></label>
      ${input('Price with GST (₹)', 'price', m.price, 'number')}${input('GST %', 'gst', m.gst, 'number')}
      ${input('Stock (used only if no raw materials)', 'stock', m.stock, 'number')}
      <label>Photo<input name="image" type="file" accept="image/*"></label>
      <label><input type="checkbox" name="special" ${m.special ? 'checked' : ''}> Show in Specialities</label>
      <p>Chefs</p>${chefBoxes(m.chefIds)}
      <div id="mnu-mats">${Object.entries(m.uses).map(matRow).join('') || matRow()}</div>
      <button type="button" data-more>+ Add material</button><button type="submit">Save item</button></form>`;
    }

    $('mnu-add').onclick = () => show('New item', form({
        name: '', category: 'COFFEE', price: '', gst: 5, stock: 0, special: false, chefIds: [], uses: {}
    }, -1), true);

    $('work').addEventListener('click', e => {
        const btn = e.target.closest('button');
        if (!btn) return;
        const {chefs, mats, edit, del, more, drop} = btn.dataset;
        if (more !== undefined) return $('mnu-mats').insertAdjacentHTML('beforeend', matRow());
        if (drop !== undefined) return btn.parentElement.remove();
        if (edit !== undefined) return show('Edit item', form(menu[edit], Number(edit)), true);
        if (del !== undefined) {
            if (confirm(`Delete ${menu[del].name}?`)) window.cafeSend('menu', {action: 'delete', id: menu[del].id});
            return;
        }
        if (chefs !== undefined) {
            const m = menu[chefs];
            show(`Who can make ${m.name}`, `<ul>${m.chefs.map(c => `<li>${esc(c)}</li>`).join('')}</ul>`);
        } else if (mats !== undefined) {
            const m = menu[mats];
            show(`${m.name}: raw materials`, `<table class="cbm-mini"><tr><th>Material</th><th>Per item</th><th>In stock</th></tr>
        ${Object.entries(m.uses).map(([k, per]) => `<tr><td>${esc(material(k).name)}</td><td>${per} ${material(k).unit}</td><td>${material(k).remaining} ${material(k).unit}</td></tr>`).join('')}</table>`);
        }
    });

    $('work').addEventListener('submit', e => {
        e.preventDefault();
        const i = Number(e.target.dataset.i), d = new FormData(e.target);
        if (i >= 0) d.set('id', menu[i].id);
        window.cafeSend('menu', d);
    });

    render();
})();
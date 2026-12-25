(() => {
    const {expenses, categories} = window.CAFE;

    const $ = id => document.getElementById(id);
    const esc = s => String(s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
    const money = n => '₹' + n.toLocaleString('en-IN', {maximumFractionDigits: 2});
    const today = () => new Date().toLocaleDateString('en-CA');      // YYYY-MM-DD
    const total = list => list.reduce((t, x) => t + x.qty * x.price, 0);
    const cell = (label, html) => `<td data-label="${label}">${html}</td>`;

    function render() {
        $('exp-rows').innerHTML = expenses.map((x, i) => '<tr>' +
            cell('No.', i + 1) + cell('Item', `<b>${esc(x.name)}</b>`) + cell('Category', x.category) +
            cell('Date', new Date(x.date).toLocaleDateString('en-IN', {
                day: 'numeric',
                month: 'short',
                year: 'numeric'
            })) +
            cell('Quantity', x.qty) + cell('Price per item', money(x.price)) + cell('Total', `<b>${money(x.qty * x.price)}</b>`) +
            cell('Bought from', esc(x.vendor || '–')) +
            cell('Actions', `<span><button type="button" class="cbm-btn" data-edit="${i}">Edit</button> <button type="button" class="cbm-btn" data-del="${i}">Delete</button></span>`) +
            '</tr>').join('');
        const month = expenses.filter(x => x.date.startsWith(today().slice(0, 7)));
        $('exp-summary').textContent = `This month: ${money(total(month))} · All time: ${money(total(expenses))}`;
    }

    const pop = $('exp-pop');
    const input = (label, name, value, type = 'text', extra = 'required') =>
        `<label>${label}<input name="${name}" type="${type}" value="${esc(value)}" ${extra}></label>`;

    function open(x, i) {
        pop.popover = 'manual';   // stays open on outside clicks
        $('exp-title').textContent = i < 0 ? 'New expense' : 'Edit expense';
        $('exp-body').innerHTML = `<form class="cbm-form" data-i="${i}">
      ${input('Item name', 'name', x.name)}
      <label>Category<select name="category">${categories.map(c => `<option ${c === x.category ? 'selected' : ''}>${c}</option>`).join('')}</select></label>
      ${input('Date', 'date', x.date, 'date')}
      ${input('Quantity', 'qty', x.qty, 'number', 'min="1" step="1" required')}
      ${input('Price per item (₹)', 'price', x.price, 'number', 'min="0" step="any" required')}
      ${input('Bought from (optional)', 'vendor', x.vendor, 'text', '')}
      <button type="submit">Save expense</button></form>`;
        pop.showPopover();
    }

    $('exp-add').onclick = () => open({date: today(), name: '', category: 'Other', qty: 1, price: '', vendor: ''}, -1);

    $('contact').addEventListener('click', e => {
        const btn = e.target.closest('button');
        if (!btn) return;
        const {edit, del} = btn.dataset;
        if (edit !== undefined) open(expenses[edit], Number(edit));
        if (del !== undefined && confirm(`Delete ${expenses[del].name}?`)) {
            window.cafeSend('expense', {action: 'delete', id: expenses[del].id});
        }
    });

    $('contact').addEventListener('submit', e => {
        e.preventDefault();
        const i = Number(e.target.dataset.i), d = new FormData(e.target);
        if (i >= 0) d.set('id', expenses[i].id);
        window.cafeSend('expense', d);
    });

    render();
})();
(() => {
    const {bills, staff, menu} = window.CAFE;

    const $ = id => document.getElementById(id);
    const esc = s => String(s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
    const money = n => '₹' + n.toFixed(2);
    const day = d => new Date(d).toLocaleDateString('en-IN', {day: 'numeric', month: 'short', year: 'numeric'});
    const sums = b => {
        const sub = b.items.reduce((t, [, p, q]) => t + p * q, 0);
        const gst = b.items.reduce((t, [, p, q, g]) => t + p * q * g / 100, 0);
        return {sub, gst, grand: sub + gst};
    };
    const person = (n, r, text) => `<span><b>${esc(n || '–')}</b><small>★ ${r ? r + '/10' : '–'}</small>${text ? `<small>“${esc(text)}”</small>` : ''}</span>`;
    const cell = (label, html) => `<td data-label="${label}">${html}</td>`;

    function render() {
        $('cbm-rows').innerHTML = bills.map((b, i) => {
            const s = sums(b);
            return '<tr>' + cell('No.', i + 1) +
                cell('Customer', `<span><b>${esc(b.name)}</b><small>${day(b.date)}</small></span>`) +
                cell('Phone', esc(b.phone)) + cell('Subtotal', money(s.sub)) + cell('GST', money(s.gst)) +
                cell('Total', `<b>${money(s.grand)}</b>`) +
                cell('Waiter', person(b.waiterName, b.wr, b.wrv)) + cell('Chef', person(b.chefName, b.cr, b.crv)) +
                cell('Bill', `<button type="button" class="cbm-btn" data-bill="${i}">View</button>`) +
                cell('Analysis', `<button type="button" class="cbm-btn" data-analysis="${i}">Analyse</button>`) + '</tr>';
        }).join('');
    }

    function billView(b, i) {
        const s = sums(b);
        return `<p class="cbm-meta">${esc(b.name)} · ${esc(b.phone)}<br>${day(b.date)}</p>
      <table class="cbm-mini"><tr><th>Item</th><th>Qty</th><th>Amount</th></tr>
      ${b.items.map(([n, p, q]) => `<tr><td>${esc(n)}</td><td>${q}</td><td>${money(p * q)}</td></tr>`).join('')}</table>
      <p class="cbm-total">Subtotal <b>${money(s.sub)}</b></p><p class="cbm-total">GST <b>${money(s.gst)}</b></p>
      <p class="cbm-total cbm-total--grand">Grand total <b>${money(s.grand)}</b></p>
      <button type="button" class="cbm-btn cbm-btn--main" data-pdf="${i}">Download as PDF</button>
      <div class="cbm-actions"><button type="button" class="cbm-btn" data-edit="${i}">Edit</button><button type="button" class="cbm-btn" data-del="${i}">Delete</button></div>`;
    }

    function analysis(b) {
        const visits = bills.filter(x => (b.phone ? x.phone === b.phone : x.name === b.name)).sort((x, y) => x.date.localeCompare(y.date));
        const spent = visits.reduce((t, v) => t + sums(v).grand, 0);
        const max = Math.max(...visits.map(v => sums(v).grand));
        return `<div class="cbm-cards"><p><b>${visits.length}</b>visits</p><p><b>${money(spent)}</b>total spent</p></div>
      <h4>Purchases (grand total)</h4>
      ${visits.map(v => `<div class="cbm-buy"><span>${day(v.date)}</span><span class="cbm-bar"><i style="width:${sums(v).grand / max * 100}%"></i></span><b>${money(sums(v).grand)}</b></div>`).join('')}
      <h4>Ratings given</h4>
      <table class="cbm-mini"><tr><th>Date</th><th>Waiter</th><th>Chef</th></tr>
      ${visits.map(v => `<tr><td>${day(v.date)}</td><td>${person(v.waiterName, v.wr)}</td><td>${person(v.chefName, v.cr)}</td></tr>`).join('')}</table>`;
    }

    function download(b, i) {
        if (!window.jspdf) return alert('PDF library did not load. Check your internet connection.');
        const doc = new window.jspdf.jsPDF(), s = sums(b);
        const rs = n => 'Rs. ' + n.toFixed(2);           // built-in PDF fonts have no ₹ sign
        let y = 20;
        const line = (left, right = '', size = 11) => {
            if (y > 280) {
                doc.addPage();
                y = 20;
            }
            doc.setFontSize(size);
            doc.text(left, 20, y);
            doc.text(right, 190, y, {align: 'right'});
            y += size * 0.7;
        };
        line('Hello Cafe', '', 20);
        line(`Bill no. ${i + 1}`, day(b.date));
        line(`${b.name}, ${b.phone}`);
        line(`Waiter: ${b.waiterName || '-'}`, `Chef: ${b.chefName || '-'}`);
        doc.line(20, y, 190, y);
        y += 8;
        b.items.forEach(([n, p, q]) => line(`${n} x ${q}`, rs(p * q)));
        doc.line(20, y, 190, y);
        y += 8;
        line('Subtotal', rs(s.sub));
        line('GST', rs(s.gst));
        line('Grand total', rs(s.grand), 14);
        doc.save(`bill-${i + 1}-${b.name.replace(/\W+/g, '-')}.pdf`);
    }

    const pop = $('cbm-pop');

    function show(title, html, isForm) {
        if (pop.matches(':popover-open')) pop.hidePopover();
        pop.popover = isForm ? 'manual' : 'auto';
        $('cbm-title').textContent = title;
        $('cbm-body').innerHTML = html;
        pop.showPopover();
    }

    const input = (label, name, value = '', type = 'text', extra = 'required') =>
        `<label>${label}<input name="${name}" type="${type}" value="${esc(value)}" ${extra}></label>`;
    const select = (label, name, value, options) =>
        `<label>${label}<select name="${name}">${options.map(([v, t]) => `<option value="${esc(v)}" ${String(v) === String(value) ? 'selected' : ''}>${esc(t)}</option>`).join('')}</select></label>`;
    const itemRow = ([n, , q] = [menu[0]?.name || '', 0, 1]) => {
        const names = menu.map(m => m.name);
        if (n && !names.includes(n)) names.push(n);             // item removed from the menu later
        return `<div class="cbm-item">${select('Item', 'item', n, names.map(x => [x, x]))}${input('Qty', 'qty', q, 'number', 'min="1" required')}
    <button type="button" data-drop aria-label="Remove item">×</button></div>`;
    };
    const people = role => [['', '– none –'], ...staff.filter(s => s.role === role).map(s => [s.id, s.name])];
    const stars = 'min="1" max="10"';

    function form(x, i) {
        return `<form class="cbm-form" data-i="${i}">
      ${input('Date', 'date', x.date, 'date')}${input('Customer name', 'name', x.name)}${input('Phone', 'phone', x.phone, 'tel', '')}
      <div id="cbm-items">${x.items.map(itemRow).join('')}</div>
      <button type="button" data-more>+ Add item</button>
      ${select('Waiter', 'waiter', x.waiter, people('Waiter'))}${input('Waiter rating (1-10)', 'wr', x.wr, 'number', stars)}
      ${select('Chef', 'chef', x.chef, people('Chef'))}${input('Chef rating (1-10)', 'cr', x.cr, 'number', stars)}
      <button type="submit">Save bill</button></form>`;
    }

    const add = document.createElement('button');
    add.type = 'button';
    add.className = 'cbm-btn cbm-add';
    add.textContent = '+ Add bill';
    document.querySelector('#services .cbm__scroll').before(add);
    add.onclick = () => show('New bill', form({
        date: new Date().toLocaleDateString('en-CA'),
        name: '',
        phone: '',
        items: [undefined],
        waiter: '',
        chef: '',
        wr: '',
        cr: ''
    }, -1), true);

    $('services').addEventListener('click', e => {
        const btn = e.target.closest('button');
        if (!btn) return;
        const {bill, analysis: who, pdf, edit, del, more, drop} = btn.dataset;
        if (more !== undefined) return $('cbm-items').insertAdjacentHTML('beforeend', itemRow());
        if (drop !== undefined) {
            if ($('cbm-items').children.length > 1) btn.parentElement.remove();
            return;
        }
        if (pdf !== undefined) return download(bills[pdf], bills[pdf].id - 1);
        if (edit !== undefined) return show('Edit bill', form(bills[edit], Number(edit)), true);
        if (del !== undefined) {
            if (confirm('Delete this bill?')) window.cafeSend('bill', {action: 'delete', id: bills[del].id});
            return;
        }
        if (bill !== undefined) show(`Bill no. ${bills[bill].id}`, billView(bills[bill], Number(bill)));
        else if (who !== undefined) show(`${bills[who].name}: analysis`, analysis(bills[who]));
    });

    $('services').addEventListener('submit', e => {
        e.preventDefault();
        const i = Number(e.target.dataset.i), d = new FormData(e.target);
        if (i >= 0) d.set('id', bills[i].id);
        window.cafeSend('bill', d);
    });

    render();
})();
(() => {
    const {staff} = window.CAFE;

    const $ = id => document.getElementById(id);
    const esc = s => String(s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
    const total = a => a.reduce((x, y) => x + y, 0);
    const average = r => total(r) ? (total(r.map((n, i) => n * (i + 1))) / total(r)).toFixed(1) : '–';
    const orderText = s => s.role === 'Chef' ? `${s.orders} made` : s.role === 'Waiter' ? `${s.orders} delivered` : '–';


    const initials = n => esc(n.split(/\s+/).map(w => w[0]).join('').slice(0, 2));
    const days = s => s.present + s.leave + s.absent || 1;
    const avatar = (s, big = '') => s.photo ? `<img class="stf-avatar ${big}" src="${s.photo.url}" alt="">` : `<span class="stf-avatar ${big}">${initials(s.name)}</span>`;

    function render() {
        $('stf-rows').innerHTML = staff.map((s, i) => `
    <tr>
      <td data-label="No.">${i + 1}</td>
      <td class="stf-person"><button type="button" class="stf-profile" data-view="profile" data-i="${i}">${avatar(s)}<span><b>${esc(s.name)}</b><small>${esc(s.role)}</small></span></button></td>
      <td data-label="Today"><span class="stf-tag stf-tag--${s.today.split(' ')[0].toLowerCase()}">${s.today}</span></td>
      <td data-label="Attendance"><button type="button" class="stf-att" data-view="attendance" data-i="${i}">
        <span>${s.present}/${days(s)} days</span><span class="stf-bar"><i style="width:${s.present / days(s) * 100}%"></i></span></button></td>
      <td data-label="Salary"><span>₹${s.salary.toLocaleString('en-IN')}<small class="${s.paid ? 'stf-ok' : 'stf-due'}">${s.paid ? 'Paid' : 'Pending'}</small></span></td>
      <td data-label="Orders">${orderText(s)}</td>
      <td data-label="Rating"><button type="button" class="stf-score" data-view="rating" data-i="${i}">★ ${average(s.ratings)}<small>/10</small></button></td>
    </tr>`).join('');
        const count = t => staff.filter(s => s.today === t).length;
        $('stf-stats').innerHTML = [['Staff', staff.length], ['Present', count('Present')], ['Leave', count('Leave')], ['Absent', count('Absent')]]
            .map(([label, n]) => `<li><b>${n}</b>${label}</li>`).join('');
    }

    function attendance(s) {
        const a = s.present / days(s) * 100, b = a + s.leave / days(s) * 100;
        const row = (type, label, n) => `<li><i class="stf-dot stf-dot--${type}"></i>${label}<b>${n} days</b><small>${Math.round(n / days(s) * 100)}%</small></li>`;
        return `<div class="stf-donut" style="--a:${a}%;--b:${b}%" role="img" aria-label="Attendance chart"><span><b>${Math.round(a)}%</b>present</span></div>
      <ul class="stf-legend">${row('present', 'Present', s.present)}${row('leave', 'Leave', s.leave)}${row('absent', 'Absent', s.absent)}</ul>`;
    }

    function rating(s) {
        const max = Math.max(...s.ratings, 1);
        return `<p class="stf-avg"><b>${average(s.ratings)}</b> out of 10 · ${total(s.ratings)} customers</p>
      <ol class="stf-ratings">${s.ratings.map((n, i) => `<li><span>${i + 1}</span><span class="stf-bar"><i style="width:${n / max * 100}%"></i></span><b>${n}</b></li>`).join('')}</ol>`;
    }

    function profile(s, i) {
        const d = s.doc;
        const proof = !d ? 'Not uploaded' : (/\.(jpe?g|png|gif|webp)$/i.test(d.name) ? `<img class="stf-doc" src="${d.url}" alt="ID proof">` : '') + `<a href="${d.url}" target="_blank">${esc(d.name)}</a>`;
        const rows = [['Phone', s.phone], ['Date of birth', s.dob], ['Address', s.address]]
            .map(([k, v]) => `<dt>${k}</dt><dd>${esc(v || 'Not added')}</dd>`).join('');
        return `<div class="stf-card">${avatar(s, 'stf-avatar--big')}<b>${esc(s.name)}</b><span>${esc(s.role)}</span></div>
      <dl class="stf-info">${rows}<dt>ID proof</dt><dd>${proof}</dd></dl>
      <div class="stf-actions"><button type="button" data-edit="${i}">Edit</button><button type="button" data-del="${i}">Delete</button></div>`;
    }

    const input = (label, name, value = '', type = 'text', extra = '') =>
        `<label>${label}<input name="${name}" type="${type}" value="${esc(value)}" ${extra}></label>`;
    const select = (label, name, value, options) =>
        `<label>${label}<select name="${name}">${options.map(o => `<option ${o === value ? 'selected' : ''}>${o}</option>`).join('')}</select></label>`;
    const num = (label, name, value) => input(label, name, value, 'number', 'min="0" required');

    function form(s, i) {
        return `<form class="stf-form" data-i="${i}">
      ${input('Full name', 'name', s.name, 'text', 'required pattern=".*\\S.*"')}${select('Role', 'role', s.role, ['Chef', 'Waiter'])}
      ${input('Login username', 'username', s.username, 'text', 'required')}
      ${input(i < 0 ? 'Password' : 'New password (leave empty to keep)', 'password', '', 'password', i < 0 ? 'required' : '')}
      ${input('Phone', 'phone', s.phone, 'tel')}${input('Date of birth', 'dob', s.dob, 'date')}${input('Address', 'address', s.address)}
      ${input('Photo', 'photo', '', 'file', 'accept="image/*"')}${input('ID proof (image or PDF)', 'doc', '', 'file', 'accept="image/*,.pdf"')}
      ${select('Today', 'today', s.today, ['Not marked', 'Present', 'Leave', 'Absent'])}
      ${num('Salary (₹)', 'salary', s.salary)}${select('Salary status', 'paid', s.paid ? 'Paid' : 'Pending', ['Paid', 'Pending'])}
      <button type="submit">Save</button></form>`;
    }

    const pop = $('stf-pop');

    function show(title, html, isForm) {
        if (pop.matches(':popover-open')) pop.hidePopover();
        pop.popover = isForm ? 'manual' : 'auto';   // a form stays open on outside clicks
        $('stf-pop-title').textContent = title;
        $('stf-pop-body').innerHTML = html;
        pop.showPopover();
    }

    const add = document.createElement('button');
    add.type = 'button';
    add.className = 'stf-add';
    add.textContent = '+ Add staff';
    document.querySelector('.stf__scroll').before(add);
    add.onclick = () => show('Add staff', form({
        name: '', username: '', role: 'Waiter', today: 'Not marked', salary: 0, paid: false
    }, -1), true);

    $('staff').addEventListener('click', e => {
        const btn = e.target.closest('[data-view],[data-edit],[data-del]');
        if (!btn) return;
        const {view, i, edit, del} = btn.dataset;
        if (edit !== undefined) return show('Edit staff', form(staff[edit], Number(edit)), true);
        if (del !== undefined) {
            if (confirm(`Delete ${staff[del].name}?`)) window.cafeSend('staff', {action: 'delete', id: staff[del].id});
            return;
        }
        const s = staff[i];
        if (view === 'profile') show('Staff profile', profile(s, i));
        else show(`${s.name}: ${view === 'attendance' ? 'monthly attendance' : 'customer ratings'}`, view === 'attendance' ? attendance(s) : rating(s));
    });

    $('staff').addEventListener('submit', e => {
        e.preventDefault();
        const i = Number(e.target.dataset.i), d = new FormData(e.target);
        if (i >= 0) d.set('id', staff[i].id);
        window.cafeSend('staff', d);
    });

    render();
})();
(() => {
    const {me: chefs, holidays} = window.CAFE;

    const $ = id => document.getElementById(id);
    const esc = s => String(s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
    const total = a => a.reduce((x, y) => x + y, 0);
    const average = r => total(r) ? (total(r.map((n, i) => n * (i + 1))) / total(r)).toFixed(1) : '–';
    const days = c => c.present + c.leave + c.absent || 1;
    const today = new Date().toLocaleDateString('en-CA');          // YYYY-MM-DD
    // 'present', 'leave', 'absent', or '' when nothing is marked for that date
    const status = (c, date) => (date > today || holidays[date]) ? '' : c.records[date] || '';
    chefs.forEach(c => {                        // monthly totals come from the same records as the calendar
        c.present = c.leave = c.absent = 0;
        for (let d = 1; d <= Number(today.slice(8)); d++) {
            const s = status(c, today.slice(0, 8) + String(d).padStart(2, '0'));
            if (s) c[s]++;
        }
    });
    const cell = (label, html) => `<td data-label="${label}">${html}</td>`;
    const button = (text, view, i) => `<button type="button" class="cbm-btn" data-view="${view}" data-i="${i}">${text}</button>`;

    $('chef-rows').innerHTML = chefs.map((c, i) => '<tr>' +
        cell('No.', i + 1) + cell('Name', `<b>${esc(c.name)}</b>`) +
        cell('Today', `<span class="stf-tag stf-tag--${c.today.split(' ')[0].toLowerCase()}">${c.today}</span>`) +
        cell('Attendance', button(`${c.present}/${days(c)} days`, 'attendance', i)) +
        cell('Salary', `<span class="stf-tag stf-tag--${c.paid ? 'present' : 'leave'}">${c.paid ? 'Paid' : 'Pending'}</span>`) +
        cell('Avg rating', button(`★ ${average(c.ratings)}/10`, 'rating', i)) +
        cell('Holidays', button('Calendar', 'calendar', i)) +
        cell('Leave', button('Raise leave', 'leave', i)) + '</tr>').join('');

    function attendance(c) {
        const a = c.present / days(c) * 100, b = a + c.leave / days(c) * 100;
        const row = (type, label, n) => `<li><i class="stf-dot stf-dot--${type}"></i>${label}<b>${n} days</b><small>${Math.round(n / days(c) * 100)}%</small></li>`;
        return `<div class="stf-donut" style="--a:${a}%;--b:${b}%" role="img" aria-label="Attendance chart"><span><b>${Math.round(a)}%</b>present</span></div>
      <ul class="stf-legend">${row('present', 'Present', c.present)}${row('leave', 'Leave', c.leave)}${row('absent', 'Absent', c.absent)}</ul>`;
    }

    function rating(c) {
        const max = Math.max(...c.ratings, 1);
        return `<p class="stf-avg"><b>${average(c.ratings)}</b> out of 10 · ${total(c.ratings)} customers</p>
      <ol class="stf-ratings">${c.ratings.map((n, i) => `<li><span>${i + 1}</span><span class="stf-bar"><i style="width:${n / max * 100}%"></i></span><b>${n}</b></li>`).join('')}</ol>`;
    }

    let month, current;                       // month shown in the calendar
    function calendar() {
        const y = month.getFullYear(), m = month.getMonth(), pad = n => String(n).padStart(2, '0');
        let cells = '<span></span>'.repeat(new Date(y, m, 1).getDay()), list = '';
        for (let d = 1; d <= new Date(y, m + 1, 0).getDate(); d++) {
            const md = `${pad(m + 1)}-${pad(d)}`, date = `${y}-${md}`;
            const leave = current.leaves.find(l => l.status === 'Pending' && date >= l.from && date <= l.to);
            const day = status(current, date);
            const request = date > today && leave && !holidays[date];
            const note = holidays[date] || (request ? 'Leave requested (pending)' : '');
            const type = holidays[date] ? 'chef-holiday' : day ? `chef-${day}` : request ? 'chef-request' : '';
            cells += `<span class="${type}" title="${note || day}">${d}</span>`;
            if (note) list += `<li><b>${d}</b> ${note}</li>`;
        }
        $('chef-pop-body').innerHTML = `<div class="chef-nav">
        <button type="button" class="cbm-btn" data-move="-1">‹ Prev</button>
        <b>${month.toLocaleDateString('en-IN', {month: 'long', year: 'numeric'})}</b>
        <button type="button" class="cbm-btn" data-move="1">Next ›</button></div>
      <div class="chef-cal">${['Su', 'Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa'].map(d => `<b>${d}</b>`).join('')}${cells}</div>
      <p class="chef-key">${[['present', 'Present'], ['leave', 'Leave'], ['absent', 'Absent'], ['holiday', 'Holiday']].map(([k, t]) => `<span><i class="chef-${k}"></i>${t}</span>`).join('')}</p>
      <ul>${list || '<li>No holidays this month</li>'}</ul>`;
    }

    function leaveForm(c, i) {
        const sent = c.leaves.map(l => `<li>${l.from} to ${l.to}: ${esc(l.reason)} <b>(${l.status})</b></li>`).join('');
        return `<form class="cbm-form" data-i="${i}">
      <label>From<input type="date" name="from" min="${today}" required></label>
      <label>To<input type="date" name="to" min="${today}" required></label>
      <label>Reason<textarea name="reason" rows="3" required></textarea></label>
      <button type="submit">Send request</button></form>${sent ? `<ul>${sent}</ul>` : ''}`;
    }

    const pop = $('chef-pop');

    function show(title, html, isForm) {
        if (pop.matches(':popover-open')) pop.hidePopover();
        pop.popover = isForm ? 'manual' : 'auto';
        $('chef-pop-title').textContent = title;
        $('chef-pop-body').innerHTML = html;
        pop.showPopover();
    }

    $('staff').addEventListener('click', e => {
        const btn = e.target.closest('button');
        if (!btn) return;
        const {view, i, move} = btn.dataset;
        if (move) {
            month.setMonth(month.getMonth() + Number(move));
            return calendar();
        }
        if (!view) return;
        const c = chefs[i];
        if (view === 'attendance') show(`${c.name}: monthly attendance`, attendance(c));
        if (view === 'rating') show(`${c.name}: customer ratings`, rating(c));
        if (view === 'leave') show(`${c.name}: raise a leave`, leaveForm(c, i), true);
        if (view === 'calendar') {
            current = c;
            month = new Date();
            month.setDate(1);
            show(`${c.name}: holidays`, '');
            calendar();
        }
    });

    $('staff').addEventListener('submit', e => {
        e.preventDefault();
        window.cafeSend('leave', new FormData(e.target));
    });
})();
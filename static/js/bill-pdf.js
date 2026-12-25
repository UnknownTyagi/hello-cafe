// customer page: download the bill of the order just placed.
// Same layout as "Download as PDF" on the owner page (bills.js).
(() => {
    const bills = JSON.parse(document.getElementById('new-bill').textContent);
    if (!bills.length) return;

    const day = d => new Date(d).toLocaleDateString('en-IN', {day: 'numeric', month: 'short', year: 'numeric'});
    const sums = b => {
        const sub = b.items.reduce((t, [, p, q]) => t + p * q, 0);
        const gst = b.items.reduce((t, [, p, q, g]) => t + p * q * g / 100, 0);
        return {sub, gst, grand: sub + gst};
    };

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

    bills.forEach(b => download(b, b.id - 1));
})();
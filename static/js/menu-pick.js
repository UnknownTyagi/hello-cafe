// click a menu photo -> choose quantity -> it is added to the bill
(() => {
    const select = document.getElementById('bill-item-select');
    const qtyInput = document.getElementById('bill-qty-input');
    const addBtn = document.getElementById('add-bill-item-btn');
    const billList = document.getElementById('bill-items');
    const sheet = document.querySelector('#work .work__sheet');
    if (!select || !addBtn || !billList || !sheet) return;

    document.head.insertAdjacentHTML('beforeend', `<style>
      #work .work__photo { position: relative; cursor: pointer; }
      .pick-tick { position: absolute; top: 8px; right: 8px; z-index: 2; padding: 6px 12px;
        border: 0; border-radius: 99px; background: #1e8e3e; color: #fff; font: 700 14px sans-serif; cursor: pointer; }
      .pick { border: 0; border-radius: 14px; padding: 24px; width: min(320px, 90vw);
        background: #fff; color: #222; text-align: center; }
      .pick::backdrop { background: rgba(0,0,0,.55); }
      .pick button { font: inherit; border: 1px solid #222; border-radius: 8px; padding: 8px 16px;
        background: #fff; color: #222; cursor: pointer; }
      .pick__qty { display: flex; justify-content: center; align-items: center; gap: 16px; margin: 16px 0; }
      .pick .pick__add { background: #1e8e3e; border-color: #1e8e3e; color: #fff; }
      .pick__actions { display: flex; justify-content: center; gap: 10px; margin-top: 16px; }
    </style>`);

    document.body.insertAdjacentHTML('beforeend', `
    <dialog class="pick" aria-labelledby="pick-name">
      <h3 id="pick-name"></h3>
      <p class="pick__price"></p>
      <div class="pick__qty">
        <button type="button" data-step="-1" aria-label="Less">−</button>
        <b class="pick__count" aria-live="polite">1</b>
        <button type="button" data-step="1" aria-label="More">+</button>
      </div>
      <p class="pick__total"></p>
      <div class="pick__actions">
        <button type="button" class="pick__cancel">Cancel</button>
        <button type="button" class="pick__add">✓ Add to bill</button>
      </div>
    </dialog>`);

    const pop = document.querySelector('.pick');
    const $ = s => pop.querySelector(s);
    const nameOf = card => card.querySelector('img').alt;
    let option, qty;

    function draw() {
        const price = Number(option.dataset.price);
        const gst = Number(option.dataset.gst);
        $('.pick__count').textContent = qty;
        $('.pick__price').textContent = `₹${price.toFixed(2)} each + ${gst}% GST`;
        $('.pick__total').textContent = `Total with GST: ₹${(price * qty * (1 + gst / 100)).toFixed(2)}`;
    }

    function open(card) {
        option = [...select.options].find(o => o.value === nameOf(card));
        if (!option) return;
        qty = 1;
        $('#pick-name').textContent = option.value;
        draw();
        pop.showModal();
    }

    function remove(card) {
        const line = [...billList.querySelectorAll('.bill__name')]
            .find(p => p.firstChild.textContent.trim() === nameOf(card));
        line?.closest('.bill__row').querySelector('.bill__remove').click();   // your own "Remove" button
    }

    // listen on the whole grid, so photos on every menu page work
    function pick(e) {
        const photo = e.target.closest('.work__photo');
        if (!photo) return;
        if (e.target.closest('.pick-tick')) {      // the ✕ on the tick: deselect the item
            if (e.type === 'click') remove(photo.closest('.work__item'));
            return;                                // Enter / Space on it still clicks it
        }
        if (e.type === 'keydown' && e.key !== 'Enter' && e.key !== ' ') return;
        e.preventDefault();
        open(photo.closest('.work__item'));
    }

    sheet.addEventListener('click', pick);
    sheet.addEventListener('keydown', pick);

    pop.addEventListener('click', e => {
        const step = e.target.dataset.step;
        if (step) {
            qty = Math.max(1, qty + Number(step));
            draw();
        }
        if (e.target.matches('.pick__cancel') || e.target === pop) pop.close();
        if (e.target.matches('.pick__add')) {
            select.value = option.value;        // fill your billing fields
            qtyInput.value = qty;
            addBtn.click();                     // and use your own "add" button
            qtyInput.value = 1;
            pop.close();
        }
    });

    // keyboard support + green tick for the photos currently on screen
    function ticks() {
        const inBill = {};
        billList.querySelectorAll('.bill__name').forEach(p => {
            inBill[p.firstChild.textContent.trim()] = p.querySelector('.bill__qty').textContent.replace('×', '').trim();
        });
        sheet.querySelectorAll('.work__item').forEach(card => {
            const photo = card.querySelector('.work__photo');
            photo.tabIndex = 0;
            photo.setAttribute('role', 'button');
            photo.setAttribute('aria-label', `Add ${nameOf(card)} to bill`);
            photo.querySelector('.pick-tick')?.remove();
            const count = inBill[nameOf(card)];
            if (count) photo.insertAdjacentHTML('beforeend', `<button type="button" class="pick-tick" aria-label="Remove ${nameOf(card)}">✓ ${count} &nbsp;✕</button>`);
        });
    }

    new MutationObserver(ticks).observe(billList, {childList: true, subtree: true});
    new MutationObserver(ticks).observe(sheet, {childList: true});      // menu page changed
    ticks();
})();
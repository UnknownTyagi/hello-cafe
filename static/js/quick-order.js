// "Place order now" button on the menu + "See menu" button on the bill
(() => {
    const form = document.getElementById('cafe-billing-form');
    const billList = document.getElementById('bill-items');
    const json = document.getElementById('bill-json-input');
    const work = document.getElementById('work');
    if (!form || !billList || !json) return;

    document.head.insertAdjacentHTML('beforeend', `<style>
      #rate, #contact, #work { scroll-margin-top: 80px; }
      .quick-btn { position: fixed; right: 16px; bottom: 20px; z-index: 20;
        border: 0; border-radius: 99px; padding: 14px 26px; background: #1e8e3e; color: #fff;
        font: 700 15px sans-serif; white-space: nowrap; cursor: pointer; box-shadow: 0 4px 14px rgba(0,0,0,.35); }
      .quick-btn[hidden] { display: none; }
      #contact .see-menu { display: inline-flex; align-items: center; min-height: 52px; padding: 0 12px;
        color: #f57c00; font-weight: 700; font-size: 15px; text-decoration: underline; }
      .quick { border: 0; border-radius: 14px; padding: 24px; width: min(360px, 90vw); background: #fff; color: #222; }
      .quick::backdrop { background: rgba(0,0,0,.55); }
      .quick label { display: block; margin: 12px 0; }
      .quick input { display: block; width: 100%; box-sizing: border-box; margin-top: 4px; padding: 9px;
        font: inherit; border: 1px solid #888; border-radius: 8px; background: #fff; color: #222; }
      .quick ul { padding-left: 18px; max-height: 30vh; overflow: auto; }
      .quick button { font: inherit; padding: 9px 16px; border-radius: 8px; border: 1px solid #222;
        background: #fff; color: #222; cursor: pointer; }
      .quick .quick__ok { background: #1e8e3e; border-color: #1e8e3e; color: #fff; }
      .quick__actions { display: flex; justify-content: flex-end; gap: 10px; }
    </style>`);

    // under "Confirm order", with the same button style
    // sits in the same row as "Add to bill" and "Clear bill"
    form.querySelector('.bill__actions').insertAdjacentHTML('beforeend', `<a class="see-menu" href="${form.dataset.menu}">See menu</a>`);
    document.body.insertAdjacentHTML('beforeend', `
    <button type="button" class="quick-btn" hidden></button>
    <dialog class="quick" aria-labelledby="quick-title">
      <form>
        <h3 id="quick-title">Place your order</h3>
        <ul></ul>
        <p><b class="quick__total"></b></p>
        <label>Name<input name="name" autocomplete="name" required pattern=".*\\S.*"></label>
        <label>Phone number<input name="phone" type="tel" autocomplete="tel" required
               pattern="[0-9+ \\-]{10,15}" title="10 to 15 digits"></label>
        <div class="quick__actions">
          <button type="button" class="quick__cancel">Cancel</button>
          <button type="submit" class="quick__ok">Place order</button>
        </div>
      </form>
    </dialog>`);

    const btn = document.querySelector('.quick-btn');
    const pop = document.querySelector('.quick');
    const items = () => JSON.parse(json.value || '[]');
    let menuVisible = false;

    function update() {
        const count = items().reduce((t, i) => t + Number(i.qty), 0);
        btn.textContent = `Place order now (${count})`;
        btn.hidden = !menuVisible || !count;       // only with at least 1 item
    }

    const seen = new IntersectionObserver(([entry]) => {
        menuVisible = entry.isIntersecting;
        update();
    });
    if (work) seen.observe(work);          // the floating button is for the menu page
    new MutationObserver(update).observe(billList, {childList: true, subtree: true});

    btn.addEventListener('click', () => {
        const list = pop.querySelector('ul');
        list.textContent = '';
        let total = 0;
        billList.querySelectorAll('.bill__name').forEach(p => {
            list.appendChild(document.createElement('li')).textContent = p.textContent.trim();
        });
        const select = document.getElementById('bill-item-select');
        items().forEach(i => {
            const option = [...select.options].find(o => o.value === i.name);
            total += i.qty * option.dataset.price * (1 + option.dataset.gst / 100);
        });
        pop.querySelector('.quick__total').textContent = `Total with GST: ₹${total.toFixed(2)}`;
        pop.querySelector('[name=name]').value = form.elements.name.value;
        pop.querySelector('[name=phone]').value = form.elements.phone.value;
        pop.showModal();
    });

    pop.querySelector('.quick__cancel').addEventListener('click', () => pop.close());

    pop.querySelector('form').addEventListener('submit', e => {
        e.preventDefault();
        const data = e.target.elements;
        form.elements.name.value = data.name.value;     // fill your bill form
        form.elements.phone.value = data.phone.value;
        e.target.querySelector('.quick__ok').disabled = true;      // no double orders
        pop.close();
        form.requestSubmit();                           // and send it as usual
    });
})();
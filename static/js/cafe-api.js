// shared by all pages: reads the data Django put in the page, and sends changes back
window.CAFE = JSON.parse(document.getElementById('cafe-data').textContent);

window.cafeSend = async (kind, data) => {
    const body = data instanceof FormData ? data : new FormData();
    if (!(data instanceof FormData)) Object.entries(data).forEach(([k, v]) => body.set(k, v));
    try {
        const res = await fetch(`/api/${kind}/`, {
            method: 'POST',
            body,
            headers: {'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]').value}
        });
        const out = await res.json();
        if (!res.ok) return alert(out.error);
        location.reload();                      // show the fresh data from the database
    } catch {
        alert('Could not reach the server. Please reload the page and try again.');
    }
};
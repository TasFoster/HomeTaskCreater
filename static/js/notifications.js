/**
 * Notifications — fetch-based bell dropdown
 * Works with the new dark-theme base.html structure.
 */

document.addEventListener('DOMContentLoaded', function () {
    const btn = document.getElementById('notifBtn');
    if (!btn) return;

    // Load notifications when dropdown opens
    btn.addEventListener('show.bs.dropdown', loadNotifications);
});

function loadNotifications() {
    fetch('/notifications/api/list/')
        .then(r => r.json())
        .then(data => {
            const list = document.getElementById('notif-list');
            if (!list) return;

            const items = data.notifications || [];
            if (!items.length) {
                list.innerHTML = `
                    <div style="padding:2rem 1rem; text-align:center; color:var(--text-muted); font-family:var(--font-mono); font-size:0.74rem;">
                        Нет новых уведомлений
                    </div>`;
                return;
            }

            list.innerHTML = items.map(n => `
                <a class="notif-row" href="${escAttr(n.url || '#')}" onclick="markRead(${n.id}, this)">
                    <div class="ntitle">${escHTML(n.title)}</div>
                    <div class="ntext">${escHTML(n.text)}</div>
                </a>
            `).join('');
        })
        .catch(() => {
            const list = document.getElementById('notif-list');
            if (list) list.innerHTML = `
                <div style="padding:1.5rem 1rem; text-align:center; color:var(--accent-red); font-size:0.75rem;">
                    Не удалось загрузить
                </div>`;
        });
}

function markRead(id, linkEl) {
    const csrf = getCsrf();
    fetch(`/notifications/api/${id}/read/`, {
        method: 'POST',
        headers: { 'X-CSRFToken': csrf },
    }).then(() => {
        decrementBadge();
        if (linkEl) linkEl.style.opacity = '0.6';
    }).catch(() => {});
}

function markAllRead() {
    const csrf = getCsrf();
    fetch('/notifications/api/read-all/', {
        method: 'POST',
        headers: { 'X-CSRFToken': csrf },
    }).then(() => {
        const badge = document.getElementById('notif-badge');
        if (badge) badge.remove();
        const list = document.getElementById('notif-list');
        if (list) list.innerHTML = `
            <div style="padding:2rem 1rem; text-align:center; color:var(--text-muted); font-family:var(--font-mono); font-size:0.74rem;">
                Все прочитаны
            </div>`;
    }).catch(() => {});
}

function decrementBadge() {
    const badge = document.getElementById('notif-badge');
    if (!badge) return;
    const count = parseInt(badge.textContent, 10) - 1;
    if (count <= 0) badge.remove();
    else badge.textContent = count;
}

function getCsrf() {
    return document.cookie
        .split('; ')
        .find(r => r.startsWith('csrftoken='))
        ?.split('=')[1] || '';
}

function escHTML(str) {
    return String(str).replace(/[&<>"']/g, m =>
        ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m]));
}

function escAttr(str) {
    return String(str).replace(/"/g, '&quot;');
}

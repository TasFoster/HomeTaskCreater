/**
 * Account Switcher
 * Saves previously logged-in accounts to localStorage.
 * Shows them in the navbar dropdown and login page strip.
 *
 * Storage key: 'ht_accounts'  → [{username, role, roleDisplay, avatarUrl}]
 * Switch key:  'ht_switch_to' → username string (set before logout redirect)
 */

(function () {
    const STORAGE_KEY = 'ht_accounts';
    const MAX_SAVED   = 5;

    /* ── helpers ─────────────────────────────── */

    function getAccounts() {
        try { return JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]'); }
        catch { return []; }
    }

    function saveAccounts(arr) {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(arr));
    }

    function escHTML(str) {
        return String(str).replace(/[&<>"']/g, m =>
            ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m]));
    }

    function escAttr(str) {
        return String(str).replace(/"/g, '&quot;');
    }

    /* ── save / update current user ─────────── */

    function upsertCurrentUser(user) {
        let accounts = getAccounts();
        // remove existing entry for this username
        accounts = accounts.filter(a => a.username !== user.username);
        // prepend (most recent first)
        accounts.unshift(user);
        // keep at most MAX_SAVED
        accounts = accounts.slice(0, MAX_SAVED);
        saveAccounts(accounts);
    }

    /* ── render avatar HTML ──────────────────── */

    function avatarHTML(account, size) {
        const s = size || 30;
        const style = `width:${s}px;height:${s}px;`;
        if (account.avatarUrl) {
            return `<div class="acct-ava" style="${style}"><img src="${escAttr(account.avatarUrl)}" alt=""></div>`;
        }
        const initials = escHTML(account.username.slice(0, 2).toUpperCase());
        return `<div class="acct-ava" style="${style}">${initials}</div>`;
    }

    /* ── navbar switcher dropdown ────────────── */

    function renderNavSwitcher(currentUsername) {
        const list = document.getElementById('saved-accounts-list');
        if (!list) return;

        const accounts = getAccounts().filter(a => a.username !== currentUsername);

        if (!accounts.length) {
            list.innerHTML = `
                <div style="padding:1.2rem 1rem; text-align:center; color:var(--text-muted); font-size:0.75rem; font-family:var(--font-mono);">
                    Нет других аккаунтов
                </div>`;
            return;
        }

        list.innerHTML = accounts.map(a => `
            <button class="saved-acct" onclick="htSwitchTo('${escAttr(a.username)}')">
                ${avatarHTML(a)}
                <div class="acct-info">
                    <div class="aname">${escHTML(a.username)}</div>
                    <div class="arole ${a.role === 'teacher' ? 'arole-teacher' : 'arole-student'}">
                        ${escHTML(a.roleDisplay || a.role)}
                    </div>
                </div>
                <i class="bi bi-box-arrow-in-right" style="font-size:0.75rem; color:var(--text-muted); margin-left:auto;"></i>
            </button>
        `).join('');
    }

    /* ── switch account ──────────────────────── */

    window.htSwitchTo = function (username) {
        // Store the target username for the login page to pick up
        localStorage.setItem('ht_switch_to', username);
        // Submit the hidden logout form (defined in base.html)
        const form = document.getElementById('logout-form');
        if (form) {
            form.submit();
        } else {
            // fallback: navigate to login with query param
            window.location.href = '/accounts/login/?u=' + encodeURIComponent(username);
        }
    };

    /* ── init on page load ───────────────────── */

    document.addEventListener('DOMContentLoaded', function () {
        if (typeof window.CURRENT_USER === 'undefined') return;

        const user = window.CURRENT_USER;
        if (!user.username) return;

        // Save / update the current user in localStorage
        upsertCurrentUser({
            username:    user.username,
            role:        user.role,
            roleDisplay: user.roleDisplay,
            avatarUrl:   user.avatarUrl || '',
        });

        // Render the navbar account switcher
        renderNavSwitcher(user.username);
    });
})();

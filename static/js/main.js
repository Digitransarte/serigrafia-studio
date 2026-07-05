// ─── TAREFA MOVER (kanban) ────────────────────────────────────────────────────
async function moverTarefa(id, estado, btn) {
    const res = await fetch(`/projetos/tarefas/${id}/estado`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ estado })
    });
    const data = await res.json();
    if (data.ok) {
        // Reload para reflectir mudança no kanban
        window.location.reload();
    }
}

// ─── FLASH AUTO-DISMISS ───────────────────────────────────────────────────────
document.querySelectorAll('.flash').forEach(el => {
    setTimeout(() => {
        el.style.transition = 'opacity .4s';
        el.style.opacity = '0';
        setTimeout(() => el.remove(), 400);
    }, 3500);
});

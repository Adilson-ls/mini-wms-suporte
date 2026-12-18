const $ = (selector) => document.querySelector(selector);
let state = null;

function esc(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function badge(status) {
  const text = String(status || "");
  let cls = "";
  if (["CONFERIDO", "CONCLUIDA", "EXPEDIDO", "PROCESSADO", "DISPONIVEL", "PRONTO_EXPEDICAO"].includes(text)) cls = "ok";
  if (["DIVERGENCIA", "FALHA", "BLOQUEADO", "PICKING_COM_FALTA", "CONCLUIDA_COM_FALTA"].includes(text)) cls = "bad";
  if (["PENDENTE", "AGUARDANDO_PICKING"].includes(text)) cls = "warn";
  return `<span class="badge ${cls}">${esc(text.replaceAll("_", " "))}</span>`;
}

function table(el, headers, rows) {
  el.innerHTML = `
    <thead><tr>${headers.map((h) => `<th>${esc(h)}</th>`).join("")}</tr></thead>
    <tbody>${rows.length ? rows.join("") : `<tr><td class="empty" colspan="${headers.length}">Nenhum registro ainda.</td></tr>`}</tbody>`;
}

function showMessage(text, ok = true) {
  const el = $("#message");
  el.textContent = text;
  el.className = `message ${ok ? "ok" : "error"}`;
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await response.json();
  if (!response.ok || data.ok === false) throw new Error(data.error || "Erro inesperado.");
  return data;
}

async function post(path, payload = {}) {
  return api(path, { method: "POST", body: JSON.stringify(payload) });
}

function formData(form) {
  return Object.fromEntries(new FormData(form).entries());
}

function render() {
  const d = state.dashboard;
  const kpis = [
    [d.units_available, "unidades disponíveis"],
    [d.pending_tasks, "tarefas de picking pendentes"],
    [d.orders_ready, "pedidos prontos para expedir"],
    [d.integration_failures, "falhas de integração"],
    [d.skus, "SKUs cadastrados"],
    [d.locations, "endereços ativos"],
    [d.units_blocked, "unidades bloqueadas"],
    [d.receipt_divergences, "recebimentos com divergência"],
  ];
  $("#kpis").innerHTML = kpis.map(([value, label]) =>
    `<article class="kpi"><strong>${esc(value)}</strong><span>${esc(label)}</span></article>`
  ).join("");

  const productOptions = state.products.map((p) =>
    `<option value="${esc(p.sku)}">${esc(p.sku)} — ${esc(p.name)} (${esc(p.storage_zone)})</option>`
  ).join("");
  $("#receiveSku").innerHTML = productOptions;
  $("#orderSku").innerHTML = productOptions;
  $("#receiveLocation").innerHTML =
    `<option value="">Sugerir automaticamente</option>` +
    state.locations.map((l) =>
      `<option value="${esc(l.code)}">${esc(l.code)} · ${esc(l.zone)} · livre ${esc(l.free_capacity)}/${esc(l.capacity)}</option>`
    ).join("");
  $("#inventoryStock").innerHTML = state.stock
    .filter((s) => s.status === "DISPONIVEL")
    .map((s) =>
      `<option value="${esc(s.location_code)}|${esc(s.sku)}|${esc(s.lot)}">${esc(s.location_code)} · ${esc(s.sku)} · lote ${esc(s.lot)} · sistema ${esc(s.qty)}</option>`
    ).join("");

  table($("#tasksTable"),
    ["Tarefa", "Pedido", "Produto", "Origem", "Lote", "Planejado", "Feito", "Status", "Ação"],
    state.tasks.map((t) => `<tr>
      <td>#${t.id}</td><td>${t.order_id ? `#${t.order_id}` : "—"}</td>
      <td>${esc(t.sku)}</td><td>${esc(t.from_location)}</td><td>${esc(t.lot)}</td>
      <td>${t.qty_planned}</td><td>${t.qty_done}</td><td>${badge(t.status)}</td>
      <td>${t.status === "PENDENTE"
        ? `<button class="small" data-complete-task="${t.id}">Concluir</button>
           <button class="small danger" data-short-task="${t.id}">Concluir com falta</button>`
        : "—"}</td>
    </tr>`)
  );

  table($("#ordersTable"),
    ["Pedido", "Cliente", "Solic.", "Separ.", "Status", "Ação"],
    state.orders.map((o) => `<tr>
      <td>#${o.id}</td><td>${esc(o.customer)}</td><td>${o.qty_requested}</td>
      <td>${o.qty_picked}</td><td>${badge(o.status)}</td>
      <td>${o.status === "PRONTO_EXPEDICAO"
        ? `<button class="small" data-ship-order="${o.id}">Expedir</button>` : "—"}</td>
    </tr>`)
  );

  table($("#eventsTable"),
    ["Evento", "Tipo", "Tentativas", "Status", "Ação"],
    state.events.map((e) => `<tr>
      <td>#${e.id}<br><small>${esc(e.event_key)}</small></td>
      <td>${esc(e.event_type.replaceAll("_", " "))}${e.last_error ? `<br><small>${esc(e.last_error)}</small>` : ""}</td><td>${e.attempts}</td><td>${badge(e.status)}</td>
      <td>${e.status !== "PROCESSADO"
        ? `<button class="small" data-process-event="${e.id}">Reprocessar</button>
           <button class="small danger" data-fail-event="${e.id}">Simular falha</button>`
        : "—"}</td>
    </tr>`)
  );

  table($("#stockTable"),
    ["Endereço", "Produto", "Lote", "Validade", "Físico", "Reservado", "Disponível", "Status"],
    state.stock.map((s) => `<tr>
      <td><strong>${esc(s.location_code)}</strong></td>
      <td>${esc(s.sku)}<br><small>${esc(s.product_name)}</small></td>
      <td>${esc(s.lot)}</td><td>${esc(s.expiry_date || "—")}</td>
      <td>${s.qty}</td><td>${s.qty_reserved}</td><td><strong>${s.status === "DISPONIVEL" ? s.available : 0}</strong></td>
      <td>${badge(s.status)}</td>
    </tr>`)
  );

  table($("#receiptsTable"),
    ["Doc.", "Produto", "Esp.", "Rec.", "End.", "Status"],
    state.receipts.map((r) => `<tr>
      <td>${esc(r.document)}</td><td>${esc(r.sku)}<br><small>lote ${esc(r.lot)}</small></td>
      <td>${r.expected_qty}</td><td>${r.received_qty}</td>
      <td>${esc(r.location_code || "—")}</td><td>${badge(r.status)}</td>
    </tr>`)
  );

  table($("#movementsTable"),
    ["Tipo", "Produto/lote", "De", "Para", "Qtd.", "Referência"],
    state.movements.map((m) => `<tr>
      <td>${badge(m.movement_type)}</td>
      <td>${esc(m.sku)}<br><small>${esc(m.lot || "—")}</small></td>
      <td>${esc(m.from_location || "—")}</td><td>${esc(m.to_location || "—")}</td>
      <td>${m.qty}</td><td>${esc(m.reference)}</td>
    </tr>`)
  );

  bindActionButtons();
}

async function refresh(message) {
  state = await api("/api/snapshot");
  render();
  if (message) showMessage(message, true);
}

function bindActionButtons() {
  document.querySelectorAll("[data-complete-task]").forEach((btn) => {
    btn.onclick = async () => {
      try {
        await post(`/api/tasks/${btn.dataset.completeTask}/complete`);
        await refresh(`Tarefa ${btn.dataset.completeTask} concluída.`);
      } catch (error) { showMessage(error.message, false); }
    };
  });
  document.querySelectorAll("[data-short-task]").forEach((btn) => {
    btn.onclick = async () => {
      const qty = prompt("Quantidade realmente encontrada no endereço:", "0");
      if (qty === null) return;
      try {
        await post(`/api/tasks/${btn.dataset.shortTask}/complete`, { qty_done: Number(qty) });
        await refresh("Tarefa concluída com falta registrada para análise.");
      } catch (error) { showMessage(error.message, false); }
    };
  });
  document.querySelectorAll("[data-ship-order]").forEach((btn) => {
    btn.onclick = async () => {
      try {
        await post(`/api/orders/${btn.dataset.shipOrder}/ship`);
        await refresh(`Pedido ${btn.dataset.shipOrder} expedido e evento enviado ao ERP simulado.`);
      } catch (error) { showMessage(error.message, false); }
    };
  });
  document.querySelectorAll("[data-process-event]").forEach((btn) => {
    btn.onclick = async () => {
      try {
        await post(`/api/events/${btn.dataset.processEvent}/process`);
        await refresh(`Evento ${btn.dataset.processEvent} reprocessado com sucesso.`);
      } catch (error) { showMessage(error.message, false); }
    };
  });
  document.querySelectorAll("[data-fail-event]").forEach((btn) => {
    btn.onclick = async () => {
      try {
        await post(`/api/events/${btn.dataset.failEvent}/process`, { simulate_failure: true });
        await refresh("Falha de integração simulada e registrada.", false);
      } catch (error) { showMessage(error.message, false); }
    };
  });
}

$("#receiveForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  const data = formData(event.currentTarget);
  data.expected_qty = Number(data.expected_qty);
  data.received_qty = Number(data.received_qty);
  try {
    const { result } = await post("/api/receive", data);
    await refresh(`Recebimento ${result.status.toLowerCase()} no endereço ${result.location_code || "—"}. Divergência: ${result.divergence}.`);
    event.currentTarget.reset();
  } catch (error) { showMessage(error.message, false); }
});

$("#orderForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  const data = formData(event.currentTarget);
  data.qty = Number(data.qty);
  try {
    const { result } = await post("/api/orders", data);
    await refresh(`Pedido #${result.order_id} criado com ${result.task_ids.length} tarefa(s) de picking FEFO.`);
    event.currentTarget.reset();
  } catch (error) { showMessage(error.message, false); }
});

$("#inventoryForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  const data = formData(event.currentTarget);
  const [location_code, sku, lot] = data.stock_key.split("|");
  try {
    const { result } = await post("/api/inventory", {
      location_code, sku, lot,
      counted_qty: Number(data.counted_qty),
      reason: data.reason,
    });
    await refresh(`Inventário registrado. Diferença: ${result.difference} unidade(s).`);
    event.currentTarget.reset();
  } catch (error) { showMessage(error.message, false); }
});

$("#resetBtn").addEventListener("click", async () => {
  if (!confirm("Reiniciar a base fictícia e apagar as alterações da demo?")) return;
  try {
    await post("/api/reset");
    await refresh("Base demo reiniciada.");
  } catch (error) { showMessage(error.message, false); }
});

refresh().catch((error) => showMessage(error.message, false));

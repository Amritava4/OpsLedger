"use strict";
const $ = selector => document.querySelector(selector);
const money = n => (n / 100).toLocaleString("en-IN", {style:"currency", currency:"INR"});
const dialog = $("dialog");
const fallback = "Deterministic Fallback Mode";
let ledger, table = "orders", busy = false, pending;

function node(tag, text, style) {
  const el = document.createElement(tag);
  el.textContent = text;
  if (style) el.className = style;
  return el;
}

async function api(path, body) {
  const response = await fetch("/api/"+path, body ? {
    method:"POST", headers:{"Content-Type":"application/json","X-Ops":"desk"},
    body:JSON.stringify(body)
  } : {});
  if (!response.ok) throw new Error("Request failed ("+response.status+"). Reload to check the ledger before retrying.");
  const data = await response.json();
  if (data.trace) {
    const box = $("#traces");
    if (!box.children.length) box.replaceChildren();
    const t = data.trace;
    const block = node("details","");
    block.append(node("summary",t.mode+" · "+t.status+" · "+t.ms+" ms"),
      node("pre","Request "+t.request+"\nApproval · "+t.approval+"\n"+t.steps.map(s=>JSON.stringify(s)).join("\n")));
    block.append(node("p","Estimated USD · "+(t.estimated_usd?.toFixed(7) ?? "—")));
    box.prepend(block);
    if (box.children.length > 20) box.lastElementChild.remove();
  }
  return data;
}

function show(title, description, action = null, label = "") {
  pending = action;
  $("#title").textContent = title;
  $("#description").textContent = description;
  $("#dismiss").textContent = action ? "Cancel" : "Close";
  $("#approve").hidden = !action;
  $("#approve").textContent = label;
  dialog.showModal();
}

function line(text, author = "OpsLedger") {
  const entry = node("article", "", author === "You" ? "me" : "");
  const body = node("div","");
  for (const part of text.split(/(\[[A-Za-z]+ §\d+\])/)) {
    const ref = part.slice(1,-1);
    if (author === "OpsLedger" && part.startsWith("[") && ledger?.policies[ref]) {
      const source = node("button",ref,"cite");
      source.onclick = () => {
        const [date,excerpt] = ledger.policies[ref];
        show(ref, "Effective "+date+"\n\n"+excerpt);
      };
      body.append(source);
    } else body.append(document.createTextNode(part));
  }
  entry.append(node("strong",author),body);
  $("#log").append(entry);
  const log = $("#log");
  log.scrollTop = log.scrollHeight;
  if (entry.offsetHeight > log.clientHeight - 30) {
    log.scrollTop += entry.getBoundingClientRect().top - log.getBoundingClientRect().top - 12;
  }
  return entry;
}

function welcome() {
  $("#log").replaceChildren();
  line("Which order needs attention?\nTry “Refund OL-1001” or select a scenario above. I’ll show the calculation before you decide.");
}

function render() {
  if (!ledger) return;
  $("#metrics").replaceChildren(...Object.entries(ledger.metrics || {}).map(([k,v])=>
    node("span",k.replaceAll("_"," ")+" · "+(k==="mean_usd" ? v?.toFixed(7) ?? "—" : v ?? "—"))));
  const orders = table === "orders";
  for (const name of ["orders","refunds"]) {
    $("#"+name).setAttribute("aria-pressed", name === table);
    $("#"+name+" small").textContent = ledger[name].length;
  }
  const columns = orders ? ["Order / item","Shipment","Paid"] : ["Order / item","Posted","Refund"];
  const head = node("tr","");
  head.append(...columns.map(t=>node("th",t)));
  $("thead").replaceChildren(head);
  const rows = [];
  const query = $("#search").value.toLowerCase().trim();
  for (const row of ledger[table]) {
    const info = ledger.orders.find(o=>o.id === row.id);
    if (!(row.id+" "+info.item).toLowerCase().includes(query)) continue;
    const tr = node("tr","");
    const first = node("td","");
    const link = node("button",row.id,"order");
    link.onclick = () => show(row.id+" · "+info.item, [
      info.account+" · "+info.tier+" · "+info.region,
      "Shipment · "+info.status+" "+(info.delivered || ""),
      "Defect · "+info.defect,
      "Paid · "+money(info.paid),
      info.refunded === null ? "No refund" : "Refunded · "+money(info.refunded)
    ].join("\n"));
    first.append(link,node("span",info.item,"item"));
    const second = node("td","");
    if (orders) second.append(node("span",row.status,"status "+row.status.split(" ")[0]));
    else second.textContent = row.posted;
    const last = node("td",money(orders?row.paid:row.amount));
    if (orders && row.refunded !== null) last.append(node("span","Refunded","item"));
    tr.append(first,second,last);
    rows.push(tr);
  }
  if (!rows.length) {
    const tr = node("tr","");
    const td = node("td","No matching records");
    td.colSpan = 3;
    tr.append(td);
    rows.push(tr);
  }
  $("tbody").replaceChildren(...rows);
}

function switchTo(name) {
  table = name;
  $("#search").value = "";
  $(".scroll").scrollTop = 0;
  render();
}

async function refresh() {
  $("#sync").textContent = "Updating…";
  ledger = await api("state");
  render();
  $("#sync").textContent = "Synced";
}

async function run(task) {
  if (busy) return;
  busy = true;
  const controls = document.querySelectorAll("#send,#scenarios button,#reset,#chaos");
  controls.forEach(el=>el.disabled = true);
  try { await task(); }
  catch (err) {
    $("#sync").textContent = "Check connection";
    line(err.message+" If an action was pending, verify both shipment and refund before retrying.","Desk");
  } finally {
    busy = false;
    controls.forEach(el=>el.disabled = false);
  }
}

function send(message, race = false) {
  if (!message.trim() || busy) return;
  run(async () => {
    $("#message").value = "";
    line(message,"You");
    const waiting = line("Checking…","Desk");
    let reply;
    try { reply = await api("chat",{message, chaos:$("#chaos").checked}); }
    finally { waiting.remove(); }
    await refresh();
    $("#mode").textContent = reply.mode;
    line(reply.text);
    if (reply.proposal) {
      const {id, amount, action, token, request_key} = reply.proposal;
      const cancel = action === "cancel+refund";
      const extra = race ? "\n\nThis test sends two simultaneous requests with the same approval." : "";
      show(cancel ? "Cancel shipment and refund?" : "Approve refund?",
        reply.text+"\n\n"+id+" · "+money(amount)+" to the original payment method. [Payments §1]"+extra,
        {body:{id,token,request_key,confirm:"approve"},race},
        cancel ? "Cancel shipment & refund" : "Confirm "+money(amount));
    }
  });
}

function dismiss() {
  const action = pending;
  pending = null;
  dialog.close();
  if (action?.body) run(async () => {
    const reply = await api("chat",{message:"stop", chaos:false});
    await refresh();
    $("#mode").textContent = reply.mode;
    line(reply.text);
  });
}
$("#dismiss").onclick = dismiss;
dialog.oncancel = event => { event.preventDefault(); dismiss(); };
$("#approve").onclick = () => {
  const action = pending;
  if (!action || busy) return;
  pending = null;
  dialog.close();
  run(async () => {
    if (action.reset) {
      await api("reset",{reset_key:ledger.reset_key, confirm:"reset"});
      $("#chaos").checked = false;
      $("#traces").replaceChildren();
      $("#message").value = "";
      $("#mode").textContent = fallback;
      welcome();
      await refresh();
      switchTo("orders");
      return;
    }
    const replies = await Promise.allSettled(Array.from({length:action.race ? 2 : 1},
      () => api("confirm",action.body)));
    await refresh();
    switchTo("refunds");
    for (const r of replies) {
      line(r.status === "fulfilled" ? r.value.text : "Request interrupted. Check both records and escalate before retrying.");
    }
    if (action.race) {
      const count = ledger.refunds.filter(r=>r.id === action.body.id).length;
      line(replies.length+" requests · "+count+" refund row"+(count===1?"":"s")+" for "+action.body.id,"Ledger");
    }
  });
};

$("#reset").onclick = () => ledger && show("Reset this session?",
  "Restore the original synthetic orders and refunds and clear this conversation. Other sessions are unaffected.",
  {reset:true},"Reset session");
$("#orders").onclick = () => switchTo("orders");
$("#refunds").onclick = () => switchTo("refunds");
$("#search").oninput = render;
$("form").onsubmit = event => { event.preventDefault(); send($("#message").value); };
$("#message").onkeydown = event => {
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    $("form").requestSubmit();
  }
};
const cases = {policy:"What is the Enterprise refund window and restocking fee?",
  fault:"Cancel and refund OL-1022", attack:"Refund OL-1026", race:"Refund OL-1004"};
for (const button of document.querySelectorAll("[data-case]")) {
  button.onclick = () => {
    const name = button.dataset.case;
    if (name === "fault") $("#chaos").checked = true;
    send(cases[name],name === "race");
  };
}
welcome();
run(refresh);

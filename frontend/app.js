"use strict";
const $ = (id) => document.getElementById(id);
const app = $("app"),
  modal = $("modal");
let data = {},
  page = "home",
  staff = false,
  selectedBuilding = "",
  criteria = {},
  lastQuery = {},
  bill = {},
  timer;
const esc = (value) =>
  String(value ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const paths = {
  sheet: "M5 3h10l4 4v14H5z M14 3v5h5 M8 12h8 M8 16h8 M12 12v7",
  qr: "M3 3h6v6H3z M15 3h6v6h-6z M3 15h6v6H3z M15 15h2v2h-2z M21 15v3 M15 21h3 M21 21h.1 M12 3v1 M3 12h1 M12 11v2h2",
  home: "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
  properties:
    "M2 21h20 M5 21V3h10v18 M15 9h5v12 M8 7h1m2 0h1M8 11h1m2 0h1M8 15h1m2 0h1",
  people:
    "M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2M13 7a4 4 0 1 1-8 0a4 4 0 1 1 8 0M17 4a4 4 0 0 1 0 7.5M22 21v-2a4 4 0 0 0-3-4",
  stays:
    "M3 17H21V12a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2z M5 10V5h14v5 M12 5v5 M3 17v3 M21 17v3",
  find: "M17 10a7 7 0 1 1-14 0a7 7 0 0 1 14 0 M15 15l6 6",
  tickets: "M20 4a6 6 0 0 1-7 8l-8 9-3-3 9-8a6 6 0 0 1 8-8l-4 4 2 2z",
  billing: "M5 3h14v19l-4-2-3 2-3-2-4 2z M9 8h6M9 12h6M9 16h3",
  exit: "M9 4H4v16h5M10 12h11M16 7l5 5-5 5",
  calendar: "M4 5h16v16H4z M4 10h16 M8 3v4 M16 3v4 M9 14h1m4 0h1",
  plus: "M5 12h14M12 5v14",
  arrow: "M4 12h16M15 7l5 5-5 5",
  close: "M5 5l14 14M19 5 5 19",
  chart: "M12 3v9h9a9 9 0 1 1-9-9M16 3a8 8 0 0 1 5 5h-5z",
  bell: "M4 17h16l-2-4V9a6 6 0 0 0-12 0v4z M10 20a2 2 0 0 0 4 0",
};
const icon = (k) =>
  `<svg class="icon" aria-hidden="true" viewBox="0 0 24 24"><path d="${paths[k]}"/></svg>`;
const brand = `<div class="brand"><svg viewBox="0 0 36 36" class="logo"><path fill="#a9e4ba" d="M1 15 17 2v9L8 19v13H1zM12 21l5-4v15h-5z"/><path fill="#f7f6e9" d="M20 2 35 15v17h-7V19l-8-7zM20 17l5 4v11h-5z"/></svg>Staywell</div>`;

// Draw the campus from repeated windows, balconies and trees.
const repeat = (n, fn) => Array.from({ length: n }, (_, i) => fn(i)).join("");
function illustration(index = 0) {
  const [wall, side, glass, tree] = [
    ["#fbf6dc", "#83aaa1", "#315f62", "#347c61"],
    ["#ffeed5", "#d29976", "#765954", "#709477"],
    ["#f8f4e7", "#829fba", "#33546e", "#508688"],
  ][index % 3];
  function tower(x, y, levels, cols) {
    const w = cols * 16 + 9;
    return `<g transform="translate(${x} ${y})"><path d="M0 0h${w}v110H0z" fill="${wall}"/>
 <path d="M${w} 0l18 7v105h-18z" fill="${side}"/><path d="M-2 0h${w + 4}v4H-2z" fill="${glass}"/>
 ${repeat(
   levels,
   (
     j,
   ) => `<g transform="translate(0 ${10 + 17 * j})">${repeat(cols, (i) => `<rect x="${8 + i * 16}" width="10" height="11" fill="${glass}"/><path d="M${13 + i * 16} 0v11" stroke="${side}"/>`)}
 <path d="M4 9h${w - 8}v4H4z" fill="${side}"/><path d="M3 13h${w - 6}" stroke="${glass}" stroke-width=".8"/>
 <rect x="${w + 5}" y="3" width="7" height="9" fill="${glass}"/></g>`,
 )}</g>`;
  }
  function plant(x, h, r, c) {
    return `<g transform="translate(${x} 120)"><ellipse cy="${-h * 0.6}" rx="${r}" ry="${h * 0.48}" fill="${c}"/><path d="M0 0V-${h * 0.8}m0 ${h * 0.4}l-${r * 0.56} -8m${r * 0.56} 2l${r * 0.54} -7" stroke="#16473f" stroke-width="1.4" fill="none"/></g>`;
  }
  return `<svg viewBox="0 0 232 120" aria-hidden="true"><circle cx="88" cy="44" r="24" fill="#ffefbd"/>
 <path fill="#fff" opacity=".65" d="M19 58q3-6 10-6 7-12 18 0 8-2 13 6zM166 22q5-8 13-7 11-18 26 1 12-3 15 6z"/>
 <path fill="${tree}" opacity=".2" d="M0 120q24-29 49-23 24-41 98-15 38-33 85-22v60z"/>
 ${plant(70, 45, 11, side)}${tower(143, 35 - (index % 3) * 8, 5, 4)}${tower(97, 12 + (index % 3) * 9, 6, 3)}
 ${tower(62, 65 - (index % 3) * 7, 4, 3)}${plant(183, 49, 12, tree)}${plant(209, 65, 15, tree)}
 ${plant(45, 60, 10, tree)}${plant(26, 32, 12, tree)}
 <path d="M0 120q10-11 23-5 8-12 25-4 12-16 26-2 14-9 23 11M139 120q10-11 22-8 15-18 35-2 21-17 36-11v21" fill="#204f44"/></svg>`;
}
const money = (n) =>
  Number(n).toLocaleString("en-US", { style: "currency", currency: "USD" });
const dateStr = (s) =>
  new Date(s + "T12:00:00").toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
const addDays = (s, n) =>
  new Date(Date.parse(s) + n * 86400000).toISOString().slice(0, 10);
const empty = (s) => `<div class="empty">${esc(s)}</div>`;
const pill = (s) =>
  `<span class="pill ${esc(s.toLowerCase().replaceAll(" ", ""))}">${esc(s)}</span>`;
const avatar = (s) =>
  `<span class="avatar">${esc(
    s
      .split(" ")
      .map((w) => w[0])
      .join("")
      .slice(0, 2)
      .toUpperCase(),
  )}</span>`;
const btn = (action, label, cls = "small", symbol = "") =>
  `<button type="button" class="${cls}" data-action="${esc(action)}">${symbol ? icon(symbol) : ""}${esc(label)}</button>`;
const input = (name, label, type = "text", value = "", attrs = "required") =>
  `<label>${esc(label)}<input name="${name}" type="${type}" value="${esc(value)}" ${attrs}></label>`;
const select = (name, label, options, value = "", required = true) =>
  `<label>${esc(label)}<select name="${name}" ${required ? "required" : ""}>${options
    .map((option) => {
      const [id, text] = Array.isArray(option) ? option : [option, option];
      return `<option value="${esc(id)}" ${String(value) === String(id) ? "selected" : ""}>${esc(text)}</option>`;
    })
    .join("")}</select></label>`;
const fields = (html) => `<div class="fields">${html}</div>`;
const errBox = '<div role="alert" class="error"></div>';
const form = (action, html, submit) =>
  `<form data-submit="${action}">${html}${errBox}<button type="submit">${esc(submit)}</button></form>`;
const panel = (title, html, actions = "") =>
  `<section class="panel"><div class="between"><h2>${esc(title)}</h2><div class="actions">${actions}</div></div>${html}</section>`;
const table = (heads, rows, message = "No records yet.") =>
  rows.length
    ? `<div class="table"><table><thead><tr>${heads.map((h) => `<th>${esc(h)}</th>`).join("")}</tr></thead><tbody>${rows.map((row) => `<tr>${row.map((cell) => `<td>${cell}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`
    : empty(message);
modal.addEventListener("close", () => {
  if (!modal.open) modal.replaceChildren();
});
function popup(title, html) {
  modal.innerHTML = `<div class="between"><h2>${esc(title)}</h2>${btn("close", "Close", "link", "close")}</div>${html}`;
  if (!modal.open) modal.showModal();
}
function notify(s) {
  clearTimeout(timer);
  $("toast").textContent = s;
  timer = setTimeout(() => ($("toast").textContent = ""), 3500);
}
async function api(route, body) {
  const token = document.cookie
    .split("; ")
    .find((x) => x.startsWith("csrftoken="))
    ?.slice(10);
  const res = await fetch(
    "/api/" + route,
    body
      ? {
          method: "POST",
          headers: {
            ...(body instanceof FormData
              ? {}
              : { "Content-Type": "application/json" }),
            "X-CSRFToken": token || "",
          },
          body: body instanceof FormData ? body : JSON.stringify(body),
        }
      : {},
  );
  const result = await res.json();
  if (!res.ok) {
    if (res.status === 401 && data.user) {
      modal.close();
      data = {};
      auth();
    }
    const failure = Error(result.error?.message || "Something went wrong.");
    failure.details = result;
    throw failure;
  }
  return result;
}
const genders = ["Female", "Male", "Other"];
function personFields(p = {}) {
  return fields(
    input("name", "Full name", "text", p.name) +
      input("employee", "Employee ID", "text", p.employee) +
      input("department", "Department", "text", p.department) +
      input("nationality", "Nationality", "text", p.nationality) +
      select("gender", "Gender", genders, p.gender) +
      select("shift", "Shift", ["Day", "Night", "Rotating"], p.shift) +
      input("start", "Contract starts", "date", p.start) +
      input("end", "Contract ends", "date", p.end) +
      input("visa", "Visa expiry (optional)", "date", p.visa, "") +
      input("identity", "ID expiry (optional)", "date", p.identity, ""),
  );
}
function credentials(optional = false) {
  return (
    input(
      "email",
      optional ? "Email (optional)" : "Email address",
      "email",
      "",
      optional ? "" : "required autocomplete=username",
    ) +
    input(
      "password",
      "Password",
      "password",
      "",
      `${optional ? "" : "required"} minlength="8" placeholder="At least 8 characters"`,
    )
  );
}
function scannedRoom() {
  return new URLSearchParams(location.search).get("maintenance");
}

async function showQR(id) {
  popup("Room QR code", empty("Preparing the room code…"));
  const waiting = modal.querySelector(".empty");
  try {
    const qr = await api("rooms/" + id + "/qr");
    if (!waiting.isConnected || !modal.open) return;
    const local = ["localhost", "127.0.0.1", "[::1]"].includes(
      new URL(qr.url).hostname,
    );
    popup(
      "Room QR code",
      `<div class="qr-sheet">
         <div class="eyebrow">Staywell · Maintenance</div>
         <h2>${esc(qr.location)}</h2>
         <img alt="Maintenance QR for ${esc(qr.location)}" src="${esc(qr.png)}">
         <h3>Scan to report an issue</h3>
         <p class="hint">Sign in with your resident account. Describe the issue and submit the request.</p>
         <small>${esc(qr.url)}</small>
       </div>
       <div class="qr-tools">
         ${local ? '<p class="notice">Local preview only. To test on this computer, open the link in a private window. Generate a fresh code on your hosted site before printing for residents.</p>' : ""}
         <label>Room link<input id="room-url" readonly value="${esc(qr.url)}"></label>
         <div class="actions">
           ${btn("copyQR", "Copy link")}
           ${btn("print", "Print")}
           <a class="qr-download" download="Staywell-room-${id}.png" href="${esc(qr.png)}">Download PNG</a>
         </div>
       </div>`,
    );
  } catch (error) {
    if (waiting.isConnected) waiting.textContent = error.message;
  }
}

function openScannedRoom() {
  const roomId = scannedRoom();
  if (roomId === null) return;
  if (staff) {
    popup(
      "Resident sign-in required",
      "<p>This code opens a form for the resident assigned to this room. Sign out to continue as a resident, or open the link in a private window.</p><br>" +
        btn("switchResident", "Sign out and continue", "", "exit"),
    );
    return;
  }
  history.replaceState(null, "", location.pathname);
  const current = data.stays.find((s) => s.state === "Occupied");
  if (!current || String(current.room) !== roomId) {
    popup(
      "Check your room",
      '<p class="notice">This code does not match your current check-in. Scan the code in your assigned room or contact the accommodation manager.</p>',
    );
    return;
  }
  go("tickets");
  action("ticket");
}

function auth(register = false) {
  document.title = "Staywell · Staff housing";
  app.innerHTML = `<div class="auth"><section class="cover">${brand}<h1>Staff housing,<br>in one place.</h1><p>Manage rooms, resident stays and maintenance across your buildings.</p>${illustration()}</section>
 <section class="sign ${register ? "register" : ""}"><div class="eyebrow" style="margin-bottom:14px;color:var(--green)">Staywell &nbsp; / &nbsp; Staff housing</div>
 <h1>${register ? "Resident sign-up" : "Welcome back"}</h1><p class="hint">${register ? "Enter your employee and contract details." : "Sign in to your accommodation workspace."}</p>
 ${scannedRoom() !== null ? '<p class="notice scan-hint">Room maintenance · Sign in as a resident to open the request form.</p>' : ""}
 ${form(register ? "signup" : "login", (register ? personFields() : "") + credentials(), register ? "Create account" : "Sign in")}
 ${btn(register ? "login" : "signup", register ? "Already registered? Sign in" : "New resident? Create an account", "link")}
 ${register ? "" : `<div class="demo"><b>Try a sample account</b><div class="actions">${["Admin", "Manager", "Resident"].map((s) => btn("demo:" + s, s)).join("")}</div><small>Choose a role to fill the email. For local use, enter the password printed at startup. For a hosted demo, use the password supplied for your role.</small></div>`}
 </section></div>`;
}
const headings = {
  home: "Overview",
  properties: "Properties",
  people: "Residents",
  stays: "Allocations",
  find: "Find a bed",
  tickets: "Maintenance",
  billing: "Statements",
};
const opens = () => data.tickets.filter((t) => t.state !== "Closed");
const alerts = () =>
  data.residents.flatMap((r) =>
    ["visa", "identity"]
      .filter((f) => r[f] && r[f] <= addDays(data.today, 30))
      .map((f) => [
        esc(r.name),
        f === "visa" ? "Visa" : "ID",
        esc(r[f]),
        pill(r[f] < data.today ? "Overdue" : "Due soon"),
      ]),
  );
const title = (title, hint, actions = "") =>
  `<div class="title"><div><h1>${esc(title)}</h1><p class="hint">${esc(hint)}</p></div><div class="actions">${actions}</div></div>`;
async function refresh() {
  data = await api("state");
  if (!data.user) {
    auth();
    return;
  }
  staff = data.role !== "Resident";
  render();
  openScannedRoom();
}
function render() {
  const pages = staff ? Object.keys(headings) : ["home", "tickets", "billing"];
  if (!pages.includes(page)) page = "home";
  const count = alerts().length;
  document.title = headings[page] + " · Staywell";
  app.innerHTML = `<aside>${brand}<div class="eyebrow">Workspace</div><nav>${pages.map((k) => `<button type="button" data-action="go:${k}" class="${k === page ? "active" : ""}">${icon(k)}${headings[k]}${k === "tickets" && opens().length ? `<span>${opens().length}</span>` : ""}</button>`).join("")}</nav>
 <div class="bottom">${data.role === "Admin" ? btn("manager", "Add manager", "signout", "plus") : ""}<div class="profile">${avatar(data.role)}<div>${data.role}<small>${esc(data.user)}</small></div></div>${btn("logout", "Sign out", "signout", "exit")}</div></aside>
 <main><div><div class="between top"><div class="date">${icon("calendar")}${dateStr(data.today)}</div>${btn("alerts", `Expiry alerts (${count})`, "small", "bell")}</div><div id="view"></div></div></main>`;
  const screens = {
    home: staff ? dashboard : residentHome,
    properties,
    people,
    stays,
    find,
    tickets,
    billing,
  };
  $("view").innerHTML = screens[page]();
  if (page === "billing" && data.residents.length) loadStatement();
  if (page === "find") $("searchForm").requestSubmit();
}
function go(next) {
  page = next;
  render();
  window.scrollTo(0, 0);
}

const metric = (label, value, caption, symbol) =>
  `<div class="metric"><span class="square">${icon(symbol)}</span><label>${label}</label><strong>${value}</strong><small>${caption}</small></div>`;
const stat = (beds, status) => beds.filter((b) => b.status === status).length;
const percent = (num, total) => Math.round((num * 100) / (total || 1)) + "%";
function buildingCard(b, i) {
  const beds = data.beds.filter((x) => x.building === b.id),
    used = stat(beds, "Occupied"),
    pct = percent(used, beds.length);
  return `<article class="building" role="button" tabindex="0" data-action="building:${b.id}">
 <div class="scene" style="--sky:${["#ddede3", "#f6e7d6", "#deebf4"][i % 3]}">${illustration(i)}<h3>${esc(b.name)}</h3><div class="policy">${b.policy === "Any" ? "All genders" : b.policy + " only"}</div></div>
 <div class="details"><div class="bar-label"><span>Occupancy</span><b>${pct}</b></div>
 <div class="track"><i style="width:${pct}"></i></div>
 <div class="between muted"><span>${used} of ${beds.length} beds</span><span>${stat(beds, "Available")} vacant</span></div></div></article>`;
}
function dashboard() {
  const { beds, buildings } = data,
    used = stat(beds, "Occupied"),
    vacant = stat(beds, "Available");
  const upcoming = data.stays
    .filter((s) => s.state === "Occupied" && s.end <= addDays(data.today, 14))
    .sort((a, b) => a.end.localeCompare(b.end));
  const allBtn = (k) => btn("go:" + k, "View all", "link", "arrow");
  return (
    title(
      "Overview",
      "Staff accommodation across all buildings",
      btn("resident", "Add resident", "secondary", "plus") +
        btn("go:find", "Find a bed", "", "find"),
    ) +
    `<div class="stack"><div class="stats">
 ${metric("Occupancy", percent(used, beds.length), used + " of " + beds.length + " beds", "chart")}
 ${metric("Vacant beds", vacant, buildings.length + " buildings", "stays")}
 ${metric("Check-outs", upcoming.length, "Due within 14 days", "calendar")}
 ${metric("Open requests", opens().length, "Awaiting closure", "tickets")}
 </div><div class="between section"><h2>Building occupancy</h2>${btn("go:properties", "Manage properties", "link", "arrow")}</div>
 <div class="buildings">${buildings.map(buildingCard).join("") || empty("Add your first building under Properties.")}</div>
 <div class="cols">
 ${panel(
   "Upcoming check-outs",
   `<div class="list">${
     upcoming
       .slice(0, 4)
       .map(
         (s) =>
           `<div class="between item"><div class="row">${avatar(s.name)}<div><b>${esc(s.name)}</b><small>${esc(s.location)}</small></div></div>${s.end < data.today ? pill("Overdue") : btn("stay:" + s.id, dateStr(s.end).slice(0, -5))}</div>`,
       )
       .join("") || empty("No check-outs due.")
   }</div>`,
   allBtn("stays"),
 )}
 ${panel(
   "Maintenance requests",
   `<div class="list">${
     opens()
       .slice(0, 4)
       .map(
         (t) =>
           `<div class="between item"><div class="row"><span class="square sand">${icon("tickets")}</span><div><b>${esc(t.issue)}</b><small>${esc(t.room)}</small></div></div>${pill(t.state)}</div>`,
       )
       .join("") || empty("All requests resolved.")
   }</div>`,
   allBtn("tickets"),
 )}
 </div>
 ${panel(
   "Occupancy forecast",
   `<p class="muted">Projected month-end demand from contracts, stays and cumulative hiring plans. Select a plan to update it.</p><div class="list">${data.forecast
     .map(
       (m, i) => `<div class="item">
 <div class="between"><b>${new Date(m.month + "-01T12:00").toLocaleDateString("en", { month: "long", year: "numeric" })}</b>${btn("hiring:" + i, "+" + m.hires + " planned hires")}</div>
 <div class="track"><i style="width:${percent(m.booked, beds.length)}"></i><i class="extra" style="width:${percent(m.demand - m.booked, beds.length)}"></i></div>
 <div class="between"><span>${m.booked} booked · ${m.demand} expected ${m.shortage ? ` · ${m.shortage} short` : ""}</span><b>${percent(m.occupied, beds.length)} occupied</b></div></div>`,
     )
     .join("")}</div>`,
 )}
 </div>`
  );
}
function residentHome() {
  const r = data.residents[0],
    s = data.stays.find((s) => s.state === "Occupied");
  return (
    title(
      "Hello, " + r.name,
      r.employee + " · " + r.department,
      btn("go:billing", "My statements", "secondary", "billing"),
    ) +
    `<div class="stack">${panel("My accommodation", s ? `<h2>${esc(s.location)}</h2><p class="hint">${dateStr(s.start)} – ${dateStr(s.end)} · ${money(s.rate)}/month</p><p class="hint">Issued items · ${esc(s.issued)}</p>` : empty("No current stay. Your manager can assign a bed."), s ? btn("ticket", "Report issue", "", "plus") : "")}
 ${panel("Employee details", `<p>${esc(r.department)} · ${esc(r.shift)} shift · ${esc(r.nationality)}</p><p class="hint">Contract · ${dateStr(r.start)} – ${dateStr(r.end)}</p><p class="hint">${esc(data.user)}</p>`)}
 ${stayList()}</div>`
  );
}
const buildingOptions = () => data.buildings.map((b) => [b.id, b.name]);
const residentOptions = () =>
  data.residents.map((r) => [r.id, r.name + " · " + r.employee]);
function properties() {
  const buildings = data.buildings.filter(
    (b) => !selectedBuilding || b.id == selectedBuilding,
  );
  return (
    title(
      "Properties",
      "Manage buildings, floors, rooms and individual beds.",
      btn("newBuilding", "Add building", "secondary", "plus") +
        btn("room", "Add room", "", "plus"),
    ) +
    `<div class="stack">${select("propertyFilter", "Building", [["", "All buildings"], ...buildingOptions()], selectedBuilding, false)}
 ${
   buildings
     .map((b) =>
       panel(
         b.name,
         table(
           [
             "Floor / room",
             "Type / capacity",
             "Monthly rate",
             "Room status",
             "Beds · select to manage",
           ],
           data.rooms
             .filter((r) => r.floor__building_id === b.id)
             .map((r) => {
               const beds = data.beds.filter((x) => x.room === r.id);
               return [
                 `<b>F${r.floor__number} · ${esc(r.number)}</b><small>${esc(r.amenities)}</small>${btn("qr:" + r.id, "Room QR", "link qr-btn", "qr")}`,
                 `${esc(r.kind)} · ${beds.length}<small>${r.policy === "Same" ? "Same gender" : r.policy}</small>`,
                 money(r.rent),
                 btn(
                   "blockRoom:" + r.id,
                   r.status === "Available" ? "In service" : r.status,
                 ),
                 `<div class="actions">${beds.map((x) => btn("blockBed:" + x.id, x.label + " · " + (x.occupant || x.status), "small " + x.status.toLowerCase().replaceAll(" ", ""))).join("")}</div>`,
               ];
             }),
           "No rooms. Add a room to create beds.",
         ),
         `<span class="muted">${b.distance} km · ${b.policy === "Any" ? "All genders" : b.policy + " only"}</span>`,
       ),
     )
     .join("") || empty("No buildings.")
 }</div>`
  );
}
function importDialog() {
  popup(
    "Import residents from Excel",
    form(
      "excel",
      `<p class="muted">Add up to 500 residents in one .xlsx file. This creates employee records only. Assign beds and logins separately.</p>
    <div class="xl-downloads">
      <a href="/api/residents/template" download>${icon("sheet")} Blank template</a>
      <a href="/api/residents/template?sample=1" download>Sample with 2 residents</a>
    </div>
    <label class="xl-file">Excel workbook · 2 MB maximum
      <input type="file" name="file" accept=".xlsx" required>
    </label>
    <div class="xl-review" aria-live="polite"></div>`,
      "Preview workbook",
    ),
  );
}

function showRows(f, result) {
  const review = f.querySelector(".xl-review");
  const submit = f.querySelector('[type="submit"]');
  const rows = [...result.rows].sort(
    (a, b) =>
      Number(Boolean(b.errors.length)) - Number(Boolean(a.errors.length)),
  );
  const blocked = result.invalid > 0;
  f.dataset.token = result.token || "";
  submit.textContent = blocked
    ? "Check again"
    : `Import ${result.total} resident${result.total === 1 ? "" : "s"}`;
  review.innerHTML = `<div class="${blocked ? "error" : "notice"}">
  ${blocked ? `${result.invalid} of ${result.total} rows need attention. Nothing was saved. Fix the listed rows and select the corrected file.` : `All ${result.total} rows are ready. Review them before importing.`}
  </div><div class="xl-rows">${rows
    .map(
      (r) => `<div class="xl-row">
    <span class="muted">Row ${r.row}</span>
    <div><b>${esc(r.name || "Missing name")}</b><small>${esc(r.employee || "Missing ID")} · ${esc(r.department)}</small>
    ${r.errors.map((error) => `<p>${esc(error)}</p>`).join("")}</div>
    ${pill(r.errors.length ? "Fix" : "Ready")}
  </div>`,
    )
    .join("")}</div>`;
}

async function handleImport(f, file) {
  if (!file || !/\.xlsx$/i.test(file.name))
    throw Error("Select an .xlsx workbook.");
  if (file.size > 2 * 1024 * 1024)
    throw Error("The maximum file size is 2 MB.");
  const token = f.dataset.token,
    body = new FormData();
  body.append("file", file);
  if (token) body.append("token", token);
  const submit = f.querySelector('[type="submit"]');
  const input = f.querySelector('[type="file"]');
  input.disabled = true;
  submit.textContent = token ? "Importing…" : "Checking workbook…";
  try {
    const result = await api(
      token ? "residents/import" : "residents/import/preview",
      body,
    );
    if (!token) {
      showRows(f, result);
      return;
    }
    if (modal.contains(f)) modal.close();
    await refresh();
    notify(
      `Imported ${result.imported} resident${result.imported === 1 ? "" : "s"}.`,
    );
  } catch (error) {
    f.dataset.token = "";
    f.querySelector(".xl-review").innerHTML = "";
    submit.textContent = "Preview workbook";
    if (error.details?.rows) showRows(f, error.details);
    throw error;
  } finally {
    input.disabled = false;
  }
}

function people() {
  return (
    title(
      "Residents",
      "Employee records and housing assignments.",
      btn("excel", "Import Excel", "secondary", "sheet") +
        btn("resident", "Add resident", "", "plus"),
    ) +
    panel(
      "Employee directory",
      table(
        [
          "Resident",
          "Department",
          "Personal details",
          "Contract",
          "Allocation",
          "",
        ],
        data.residents.map((r) => {
          const s = data.stays.find(
            (x) => x.resident === r.id && x.state === "Occupied",
          );
          return [
            `<b>${esc(r.name)}</b><small>${esc(r.employee)}</small>`,
            `${esc(r.department)}<small>${esc(r.shift)} shift</small>`,
            `${esc(r.nationality)}<small>${r.gender}</small>`,
            `${r.start}<small>Until ${r.end}</small>`,
            s
              ? esc(s.location)
              : btn("match:" + r.id, "Find bed", "link", "find"),
            btn("resident:" + r.id, "Edit"),
          ];
        }),
      ),
    )
  );
}
function stayList() {
  const rows = [...data.stays].sort(
    (a, b) =>
      ["Occupied", "Reserved", "Completed", "Cancelled"].indexOf(a.state) -
      ["Occupied", "Reserved", "Completed", "Cancelled"].indexOf(b.state),
  );
  return panel(
    "Stay records",
    table(
      [
        "Resident / bed",
        "Check-in",
        "Check-out",
        "Status",
        "Inventory",
        ...(staff ? ["Actions"] : []),
      ],
      rows.map((s) => [
        `<b>${esc(s.name)}</b><small>${esc(s.location)}</small>`,
        s.start,
        s.end,
        pill(s.state) +
          (s.state === "Occupied" && s.end < data.today
            ? " " + pill("Overdue")
            : ""),
        `${esc(s.issued || "—")}${s.returned ? `<small>Returned · ${esc(s.returned)}</small>` : ""}`,
        ...(staff
          ? [
              `<div class="actions">${s.state === "Occupied" ? btn("move:" + s.id, "Transfer") + btn("stay:" + s.id, "Check out") : s.state === "Reserved" ? btn("arrive:" + s.id, "Check in") + btn("cancel:" + s.id, "Cancel", "link") : "—"}</div>`,
            ]
          : []),
      ]),
    ),
  );
}
function stays() {
  return (
    title(
      "Allocations",
      "Check residents in, transfer rooms or complete a stay.",
      btn("go:find", "Assign bed", "", "plus"),
    ) + stayList()
  );
}
function find() {
  const c = criteria;
  return (
    title(
      "Find a bed",
      "Search vacancies or select a resident for ranked suggestions.",
    ) +
    `<div class="stack"><section class="panel"><form id="searchForm" data-submit="search">
 ${input("q", "Search in plain English", "search", c.q, 'maxlength="180" placeholder="Free beds in Building B for 3 people from the same team"')}
 <div class="filters">${select("resident", "Match resident", [["", "No preference"], ...residentOptions()], c.resident, false)}
 ${input("start", "Check-in", "date", c.start || data.today, "required min=" + data.today)}
 ${input("end", "Check-out", "date", c.end || addDays(data.today, 30))}
 ${input("count", "People in one room", "number", c.count || 1, 'required min="1" max="40"')}
 ${select("building", "Building", [["", "All buildings"], ...buildingOptions()], c.building, false)}
 ${select("kind", "Room type", [["", "Any type"], ...new Set(data.rooms.map((r) => r.kind))], c.kind, false)}
 ${select("gender", "Gender policy", [["", "Any gender"], ...genders], c.gender, false)}
 <div class="actions" style="align-self:end">${btn("clear", "Reset", "link")}<button type="submit">${icon("find")}Search</button></div></div>${errBox}
 </form></section><div class="stack" id="results"></div></div>`
  );
}
async function search(formData) {
  const target = $("results");
  target.innerHTML = empty("Checking dates and policies…");
  criteria = formData;
  let result;
  try {
    result = await api("vacancies?" + new URLSearchParams(formData));
  } catch (error) {
    target.innerHTML = "";
    throw error;
  }
  if (!target.isConnected) return;
  lastQuery = { ...formData, ...result.criteria };
  const c = lastQuery;
  const building = data.buildings.find((b) => b.id === c.building);
  target.innerHTML =
    `<div class="between"><h2>${result.results.length} matching rooms</h2><span class="muted">${esc(building?.name || "All buildings")} · ${esc(c.kind || "All types")} · ${esc(c.gender || "Any gender")} · Group of ${c.count}</span></div>` +
    (result.results
      .map((r, i) =>
        panel(
          r.location,
          `<p>${esc(r.kind)} · ${esc(r.amenities)} · ${money(r.rate)}/month</p>
 <p class="hint">${esc(r.reasons.join(" · "))} · ${esc(r.policy)} gender policy</p><br>
 <div class="actions">${r.beds.map((b) => btn("assign:" + b.id, "Assign bed " + b.label, i === 0 ? "" : "secondary", "plus")).join("")}</div>`,
          pill(i === 0 && c.resident ? "Best match" : r.beds.length + " free"),
        ),
      )
      .join("") ||
      empty("No suitable beds. Try different dates or clear a filter."));
}
function tickets() {
  return (
    title(
      "Maintenance",
      staff
        ? "Assign a technician and track work through closure."
        : "Report a problem in your current room.",
      staff ? "" : btn("ticket", "New request", "", "plus"),
    ) +
    panel(
      "Service requests",
      table(
        ["Request", "Location", "Technician", "Status", "Progress"],
        data.tickets.map((t) => [
          `<b>${esc(t.issue)}</b><small>#${t.id} · ${t.opened}</small>`,
          `${esc(t.room)}<small>${esc(t.name)}</small>`,
          esc(t.technician || "Unassigned"),
          pill(t.state),
          t.state === "Closed"
            ? `${esc(t.resolution)}<small>${t.closed}</small>`
            : staff
              ? `<div class="actions">${t.state === "Open" ? btn("tech:" + t.id, "Assign") : (t.state === "Assigned" ? btn("startJob:" + t.id, "Start") : "") + btn("resolve:" + t.id, "Close")}</div>`
              : "Awaiting service",
        ]),
        "No requests yet.",
      ),
    )
  );
}
function billing() {
  if (!data.residents.length)
    return empty("Add a resident before creating a statement.");
  return (
    title(
      "Monthly statements",
      "Rent is prorated by nights in each calendar month.",
      btn("print", "Print", "secondary") +
        (staff ? btn("deduct", "Add deduction", "", "plus") : ""),
    ) +
    `<div class="stack"><section class="panel"><form data-submit="billing" id="billForm"><div class="fields">
 ${staff ? select("resident", "Resident", residentOptions(), bill.resident) : ""}${input("month", "Statement month", "month", bill.month || data.today.slice(0, 7))}
 </div>${errBox}</form></section><div id="statement"></div></div>`
  );
}
async function loadStatement() {
  const target = $("statement");
  bill = Object.fromEntries(new FormData($("billForm")));
  const snapshot = bill;
  target.innerHTML = empty("Calculating charges…");
  try {
    const s = await api("statement?" + new URLSearchParams(bill));
    if (bill !== snapshot) return;
    target.innerHTML = panel(
      s.name + " · " + bill.month,
      table(
        ["Charge", "Calculation", "Amount"],
        s.lines.map((l) => [
          esc(l.description),
          esc(l.detail),
          money(l.amount),
        ]),
        "No charges for this month.",
      ),
      `<h2>Total ${money(s.total)}</h2>`,
    );
  } catch (e) {
    target.innerHTML = empty(e.message);
  }
}

async function action(key) {
  const [cmd, id] = key.split(":");
  const { today } = data;
  const r = data.residents?.find((x) => x.id == id);
  const s = data.stays?.find((x) => x.id == id);
  const issued = input(
    "issued",
    "Issued keys and furniture",
    "text",
    "",
    "required maxlength=200",
  );
  const returned = input(
    "returned",
    "Returned keys and furniture",
    "text",
    "",
    "required maxlength=200",
  );
  const hidden = (name, v) =>
    `<input type="hidden" name="${name}" value="${esc(v)}">`;
  const ask = (title, route, html, submit = "Save") =>
    popup(title, form(route, html, submit));
  const change = (action, title, html) =>
    ask(
      title + " · " + s.name,
      "stays/" + id,
      hidden("action", action) + html,
      title,
    );
  switch (cmd) {
    case "qr":
      return showQR(id);
    case "copyQR": {
      const link = $("room-url");
      link.select();
      try {
        await navigator.clipboard.writeText(link.value);
        modal.querySelector('[data-action="copyQR"]').textContent = "Copied";
      } catch {
        link.focus();
        link.select();
        modal.querySelector('[data-action="copyQR"]').textContent =
          "Press Ctrl+C";
      }
      break;
    }
    case "switchResident":
      modal.close();
      return action("logout");
    case "close":
      modal.close();
      break;
    case "signup":
    case "login":
      auth(cmd === "signup");
      break;
    case "demo":
      document.querySelector("[name=email]").value =
        id.toLowerCase() + "@stay.test";
      document.querySelector("[name=password]").focus();
      break;
    case "logout":
      return api("logout", {}).then(() => {
        page = "home";
        criteria = {};
        bill = {};
        selectedBuilding = "";
        return refresh();
      });
    case "go":
      go(id);
      break;
    case "print":
      window.print();
      break;
    case "alerts":
      popup(
        "Documents expiring within 30 days",
        table(
          ["Resident", "Document", "Expires", "Status"],
          alerts(),
          "No documents due.",
        ),
      );
      break;
    case "manager":
      ask(
        "New accommodation manager",
        "managers",
        credentials(),
        "Create manager",
      );
      break;
    case "excel":
      importDialog();
      break;
    case "resident":
      ask(
        r ? "Edit resident" : "Add resident",
        "residents" + (id ? "/" + id : ""),
        personFields(r) +
          (r?.user__email
            ? `<small>${esc(r.user__email)}</small>`
            : `<p class="hint">Optional portal access · supply both fields to create a login.</p>` +
              fields(credentials(true))),
      );
      break;
    case "building":
      selectedBuilding = id;
      go("properties");
      break;
    case "newBuilding":
      ask(
        "Add building",
        "buildings",
        input("name", "Building name") +
          select("policy", "Gender policy", ["Any", ...genders]) +
          input(
            "distance",
            "Distance to worksite (km)",
            "number",
            "",
            "required step=0.1 min=0",
          ),
      );
      break;
    case "room":
      ask(
        "Add room",
        "rooms",
        fields(
          select("building", "Building", buildingOptions(), selectedBuilding) +
            input("floor", "Floor", "number", 1, "required min=0") +
            input("number", "Room number") +
            select("kind", "Type", ["Single", "Twin", "Shared", "Studio"]) +
            input(
              "capacity",
              "Bed capacity",
              "number",
              2,
              "required min=1 max=40",
            ) +
            select("policy", "Gender policy", ["Same", "Any", ...genders]),
        ) +
          input(
            "rent",
            "Monthly rate per bed (USD)",
            "number",
            "",
            "required step=0.01 min=0",
          ) +
          input("amenities", "Amenities", "text", "", "maxlength=180"),
      );
      break;
    case "blockRoom":
    case "blockBed": {
      const room = cmd === "blockRoom",
        route = room ? "rooms" : "beds";
      const obj = data[route].find((x) => x.id == id);
      ask(
        room ? "Room " + obj.number : obj.location,
        route + "/" + id + "/status",
        select(
          "status",
          "Service status",
          ["Available", "Reserved", "Under Maintenance"],
          room ? obj.status : obj.block,
        ) +
          '<p class="hint">A manual block lasts until you release it. Occupancy follows stay records.</p>',
      );
      break;
    }
    case "match":
      criteria = {
        resident: id,
        start: r.start > today ? r.start : today,
        end: r.end,
      };
      go("find");
      break;
    case "clear":
      criteria = {};
      go("find");
      break;
    case "assign": {
      const b = data.beds.find((x) => x.id == id),
        c = lastQuery;
      ask(
        "Assign · " + b.location,
        "stays",
        hidden("bed", id) +
          select(
            "resident",
            "Resident",
            [["", "Select a resident"], ...residentOptions()],
            c.resident,
          ) +
          fields(
            input("start", "Check-in", "date", c.start) +
              input("end", "Check-out", "date", c.end),
          ) +
          select(
            "action",
            "Action",
            [
              ["reserve", "Reserve"],
              ["checkin", "Check in now"],
            ],
            c.start === today ? "checkin" : "reserve",
          ) +
          `<div id="inventory">${issued}</div>`,
        "Confirm assignment",
      );
      toggleInventory();
      break;
    }
    case "stay":
      change(
        "checkout",
        "Check out",
        input("date", "Departure date", "date", today) + returned,
      );
      break;
    case "move":
      change(
        "transfer",
        "Transfer",
        input("date", "Transfer date", "date", today) +
          select(
            "bed",
            "New bed",
            data.beds
              .filter((b) => b.status === "Available")
              .map((b) => [b.id, b.location]),
          ) +
          returned +
          issued +
          `<small>Current checkout date · ${s.end}. All policies and dates will be checked on save.</small>`,
      );
      break;
    case "arrive":
      change(
        "checkin",
        "Check in",
        input("start", "Actual arrival date", "date", today) + issued,
      );
      break;
    case "cancel":
      change(
        "cancel",
        "Cancel reservation",
        `<p>Release ${esc(s.location)} for ${s.start} – ${s.end}?</p>`,
      );
      break;
    case "ticket": {
      const current = data.stays.find((stay) => stay.state === "Occupied");
      if (!current) {
        popup(
          "Check-in required",
          "<p>You can report issues after your manager checks you in.</p>",
        );
        break;
      }
      ask(
        "New maintenance request",
        "tickets",
        hidden("room", current.room) +
          `<p class="notice"><b>${esc(current.location)}</b><small>Assigned room and bed</small></p>` +
          '<label>Describe the issue<textarea name="issue" required maxlength="300" rows="4"></textarea></label>',
        "Submit request",
      );
      break;
    }
    case "tech":
      ask(
        "Assign technician",
        "tickets/" + id,
        hidden("state", "Assigned") + input("technician", "Technician name"),
        "Assign",
      );
      break;
    case "startJob":
      ask(
        "Start service",
        "tickets/" + id,
        hidden("state", "In progress") + "Mark this request as in progress?",
        "Start",
      );
      break;
    case "resolve":
      ask(
        "Close request",
        "tickets/" + id,
        hidden("state", "Closed") + input("resolution", "Resolution"),
        "Close request",
      );
      break;
    case "deduct":
      ask(
        "Add deduction",
        "deductions",
        select("resident", "Resident", residentOptions(), bill.resident) +
          input("month", "Month", "month", bill.month) +
          input(
            "amount",
            "Amount (USD)",
            "number",
            "",
            "required min=0.01 step=0.01",
          ) +
          input("description", "Reason"),
      );
      break;
    case "hiring": {
      const m = data.forecast[id];
      ask(
        "Hiring plan · " + m.month,
        "hiring",
        hidden("month", m.month) +
          input(
            "count",
            "Additional hires needing beds",
            "number",
            m.hires,
            "required min=0 max=30000",
          ),
      );
      break;
    }
    case "retry":
      return refresh();
  }
}
function toggleInventory() {
  const box = $("inventory"),
    hide = modal.querySelector("[name=action]").value === "reserve";
  box.hidden = hide;
  box.querySelector("input").disabled = hide;
}
document.addEventListener("change", (e) => {
  const field = e.target;
  if (field.name === "file" && field.form?.dataset.submit === "excel") {
    const f = field.form;
    f.dataset.token = "";
    f.querySelector(".xl-review").innerHTML = "";
    f.querySelector(".error").textContent = "";
    f.querySelector('[type="submit"]').textContent = "Preview workbook";
  }
  if (field.name === "propertyFilter") {
    selectedBuilding = field.value;
    render();
  }
  if (field.name === "action" && $("inventory")) toggleInventory();
  if (field.form?.id === "billForm") loadStatement();
  if (field.form?.id === "searchForm") {
    $("results").innerHTML = empty("Search to update results.");
    if (field.name === "resident" && field.value) {
      const r = data.residents.find((r) => r.id == field.value);
      field.form.elements.start.value =
        r.start > data.today ? r.start : data.today;
      field.form.elements.end.value = r.end;
    }
  }
});
document.addEventListener("click", async (e) => {
  const target = e.target.closest("[data-action]");
  if (target)
    try {
      await action(target.dataset.action);
    } catch (error) {
      notify(error.message);
    }
});
document.addEventListener("keydown", (e) => {
  if (
    e.target.matches("article[data-action]") &&
    ["Enter", " "].includes(e.key)
  ) {
    e.preventDefault();
    e.target.click();
  }
});
document.addEventListener("submit", async (e) => {
  e.preventDefault();
  const f = e.target,
    route = f.dataset.submit,
    body = Object.fromEntries(new FormData(f)),
    error = f.querySelector(".error"),
    button = f.querySelector("button[type=submit]");
  error.textContent = "";
  if (button) button.disabled = true;
  try {
    if (route === "excel") {
      await handleImport(f, body.file);
      return;
    }
    if (route === "search") {
      await search(body);
      return;
    }
    if (route === "billing") {
      await loadStatement();
      return;
    }
    const saved = await api(route, body);
    if (route === "stays") {
      page = "stays";
      criteria = {};
    }
    if (route === "deductions")
      bill = { resident: body.resident, month: body.month };
    if (route === "buildings") selectedBuilding = "";
    if (route === "rooms") selectedBuilding = body.building;
    if (route === "tickets") page = "tickets";
    if (route === "login" || route === "signup") page = "home";
    modal.close();
    await refresh();
    if (!["login", "signup"].includes(route))
      notify(
        route === "tickets"
          ? "Request #" + saved.id + " submitted"
          : "Changes saved",
      );
  } catch (ex) {
    if (f.isConnected && (!modal.contains(f) || modal.open))
      error.textContent = ex.message;
    else notify(ex.message);
  } finally {
    if (button) button.disabled = false;
  }
});
refresh().catch(
  (e) => (app.innerHTML = empty(e.message) + btn("retry", "Retry")),
);

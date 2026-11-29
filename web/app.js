"use strict";
const $ = s => document.querySelector(s);
const el = id => document.getElementById(id);
const esc = v => String(v ?? "").replace(/[&<>"']/g, c => ({
  "&": "&amp;",
  "<": "&lt;",
  ">": "&gt;",
  '"': "&quot;",
  "'": "&#39;"
})[c]);
const paths = {
  home: '<path d="m2 11 10-8 10 8M5 10v11h5v-7h4v7h5V10"/>',
  cart: '<path d="M2 3h3l3 12h11l3-9H6"/><circle cx="9" cy="20" r="1.4"/><circle cx="19" cy="20" r="1.4"/>',
  store: '<path d="m3 9 2-6h14l2 6M4 12v9h16v-9M9 21v-6h6v6"/><path d="M3 9v1a3 3 0 0 0 5 2 3 3 0 0 0 4 0 3 3 0 0 0 4 0 3 3 0 0 0 5-2V9Z"/>',
  bars: '<path d="M4 21v-7M10 21V9M16 21V4M21 21V1"/>',
  gear: '<path d="m9.5 3 .7-1h3.6l.8 2 2 .9 2-.5 2 3.2-1.4 1.7.2 2.2 1.5 1.5-1.7 3.3-2.1-.1-1.8 1.1-.6 2.1h-3.8l-.8-2-2-.8-2 .5L3 16l1.2-1.8-.2-2.2-1.5-1.5 1.8-3.3 2.2.2 1.9-1.3Z"/><circle cx="12" cy="11.5" r="3.3"/>',
  calendar: '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 3v4m10-4v4M3 10h18"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5m0-9v.2"/>',
  chevron: '<path d="m6 9 6 6 6-6"/>',
  arrow: '<path d="M4 12h15m-6-6 6 6-6 6"/>',
  chart: '<path d="M3 19h18M4 15l6-6 4 3 6-8m-5 0h5v5"/>',
  megaphone: '<path d="m4 9 7-1 9-4v15l-9-4-7-.5Z M7 15l2 6h3l-2-6"/>',
  coins: '<ellipse cx="15" cy="5" rx="6" ry="2.5"/><path d="M9 5v4c0 3 12 3 12 0V5m-6 8c3 0 6-1 6-3m-6 7c3 0 6-1 6-3V9"/><ellipse cx="8" cy="12.5" rx="6" ry="2.5"/><path d="M2 13v5c0 3 12 3 12 0v-5"/>',
  box: '<path d="m3 7 9-5 9 5v10l-9 5-9-5Zm0 0 9 5 9-5m-9 5v10m-5-17 9 5"/>',
  layers: '<path d="m2 9 10-6 10 6-10 6Zm1 5 9 5 9-5"/>',
  check: '<path d="m5 12 4 4 10-10"/>',
  ok: '<circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 5-6"/>',
  x: '<path d="m6 6 12 12M6 18 18 6"/>',
  bad: '<circle cx="12" cy="12" r="9"/><path d="m9 9 6 6m0-6-6 6"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 6v6l4 2"/>',
  refund: '<path d="m3 10 4-4m-4 4 4 4m-3-4h9a5 5 0 0 1 0 10"/>',
  refresh: '<path d="M3 11a9 9 0 0 1 15-6l3 3m0-5v5h-5M21 13a9 9 0 0 1-15 6l-3-3m0 5v-5h5"/>',
  monitor: '<rect x="2" y="3" width="20" height="14" rx="2"/><path d="M12 17v4m-5 0h10"/>',
  plus: '<path d="M12 4v16M4 12h16"/>',
  search: '<circle cx="10" cy="10" r="6.5"/><path d="m15 15 6 6"/>',
  download: '<path d="M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5"/>',
  lock: '<rect x="4" y="10" width="16" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/>'
};
const icon = (n) => '<svg aria-hidden="true" class="icon" viewBox="0 0 24 24">' + (paths[n] || "") + '</svg>';
const bag = '<svg class="bag" aria-hidden="true" viewBox="0 0 22 24"><path fill="#78ae38" d="m4 6 12-2 3 2 2 16-18-2Z"/><path fill="#57852d" d="m16 4 3 2 2 16-6-1Z"/><path d="M7 7c1-7 8-8 7-1M10 6c1-5 5-6 5-1" fill="none" stroke="#629334" stroke-width="1.3"/><text x="6" y="18" transform="rotate(-7 8 14)" font-family="Georgia,serif" fill="white" font-style="italic" font-weight="bold" font-size="13">S</text></svg>';
const info = msg => '<button class="info" data-info="' + esc(msg) + '" aria-label="' + esc(msg) + '" title="' + esc(msg) + '">' + icon("info") + '</button>';
const pages = {
  overview: ["Tổng quan", "Tổng hợp doanh thu, chi phí và đơn hàng từ nhiều cửa hàng Shopify.", "home"],
  orders: ["Đơn hàng", "Theo dõi nguồn đơn, thanh toán và đối soát từng giao dịch.", "cart"],
  stores: ["Cửa hàng", "Quản lý cửa hàng Shopify và kết nối proxy.", "store"],
  reports: ["Báo cáo", "Đối chiếu doanh thu cửa hàng và chi phí Shop Campaigns trong kỳ.", "bars"],
  settings: ["Cài đặt", "Tùy chỉnh cách hiển thị báo cáo trên thiết bị này.", "gear"]
};
const zones = {
  "Asia/Ho_Chi_Minh": "(UTC+07:00) Hà Nội",
  "America/Chicago": "Chicago",
  "America/New_York": "New York",
  "America/Los_Angeles": "Los Angeles",
  UTC: "UTC"
};
const presets = {
  today: "Hôm nay",
  "7": "7 ngày gần nhất",
  "30": "30 ngày gần nhất",
  month: "Tháng này",
  custom: "Tùy chọn"
};
const fin = {
  PAID: "Đã thanh toán",
  PARTIALLY_REFUNDED: "Hoàn một phần",
  REFUNDED: "Đã hoàn tiền",
  AUTHORIZED: "Đã giữ tiền",
  PENDING: "Chưa thanh toán",
  PARTIALLY_PAID: "Trả một phần",
  VOIDED: "Đã void",
  EXPIRED: "Hết hạn"
};
const fulfill = {
  FULFILLED: "Đã xử lý",
  UNFULFILLED: "Chưa xử lý",
  PARTIALLY_FULFILLED: "Xử lý một phần",
  ON_HOLD: "Tạm giữ",
  SCHEDULED: "Đã lên lịch",
  IN_PROGRESS: "Đang xử lý",
  OPEN: "Đang mở",
  RESTOCKED: "Đã nhập lại kho"
};
const colors = ["#087bfa", "#17a24b", "#8856da", "#ed8b20", "#078f99", "#d24b78", "#596eae"];
function loadPref(k, fallback) {
  try {
    return localStorage.getItem("shop.report." + k) || fallback;
  } catch {
    return fallback;
  }
}
function pref(k, v) {
  try {
    localStorage.setItem("shop.report." + k, v);
  } catch {}
}
const state = {
  page: "overview",
  stores: [],
  ids: new Set(),
  data: {},
  busy: false,
  preset: "30",
  zone: loadPref("zone", "Asia/Ho_Chi_Minh"),
  group: loadPref("group", "day"),
  start: "",
  end: "",
  mode: "compare",
  off: new Set(),
  currency: "",
  pageNo: 1,
  filter: {},
  sort: "new",
  storePop: false
};
if (!Object.hasOwn(zones, state.zone))
  state.zone = "Asia/Ho_Chi_Minh";
if (!["day", "week", "month"].includes(state.group))
  state.group = "day";
let generation = 0, formProof = "", chartState, toastTimer;
function notify(s) {
  el("toast").textContent = s;
  clearTimeout(toastTimer);
  toastTimer = setTimeout( () => el("toast").textContent = "", 3700);
}
function today() {
  return new Intl.DateTimeFormat("en-CA",{
    timeZone: state.zone,
    year: "numeric",
    month: "2-digit",
    day: "2-digit"
  }).format(new Date());
}
function shift(d, n) {
  let x = new Date(d + "T12:00:00Z");
  x.setUTCDate(x.getUTCDate() + n);
  return x.toISOString().slice(0, 10);
}
function range(p) {
  state.preset = p;
  if (p === "custom")
    return;
  state.end = today();
  state.start = p === "month" ? state.end.slice(0, 8) + "01" : shift(state.end, p === "today" ? 0 : 1 - Number(p));
}
function dateLabel(d, year=true) {
  return d ? d.slice(8, 10) + "/" + d.slice(5, 7) + (year ? "/" + d.slice(0, 4) : "") : "—";
}
function localTime(d, timeOnly=false) {
  if (!d)
    return "—";
  return new Intl.DateTimeFormat("vi-VN",{
    timeZone: state.zone,
    ...(!timeOnly ? {
      day: "2-digit",
      month: "2-digit",
      year: "numeric"
    } : {}),
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23"
  }).format(new Date(d));
}
const money = (v, c=state.currency) => v == null ? "—" : new Intl.NumberFormat("vi-VN",{
  style: "currency",
  currency: c || "USD",
  currencyDisplay: "code"
}).format(Number(v));
function has(o, k) {
  return Object.prototype.hasOwnProperty.call(o, k);
}
function options(obj, selected) {
  return Object.entries(obj).map( ([k,v]) => '<option value="' + esc(k) + '" ' + (k === selected ? "selected" : "") + '>' + esc(v) + '</option>').join("");
}
function selectList(id, all, values, selected) {
  return '<select id="' + id + '" aria-label="' + esc(all) + '">' + options(Object.fromEntries([["", all], ...values.filter(Boolean).map(x => [x, x])]), selected || "") + '</select>';
}
function selectStoreName(s) {
  return s.name || s.domain;
}
function chosen() {
  return state.stores.filter(s => state.ids.has(s.id));
}
function shopName(id) {
  return state.stores.find(s => s.id === id)?.name || "Cửa hàng";
}
function color(id) {
  return colors[Math.max(0, state.stores.findIndex(s => s.id === id)) % colors.length];
}
function balanceStatus(o) {
  if (o.cancelled)
    return ["Đã hủy", "red", "bad"];
  if (o.financial === "PAID")
    return [fin.PAID, "green", "ok"];
  if (refund(o))
    return [fin[o.financial], "purple", "refund"];
  return [fin[o.financial] || "Chưa xác định", "amber", "clock"];
}
function badge(o) {
  const [txt,cls,i] = balanceStatus(o);
  return '<span class="status ' + cls + '">' + icon(i) + esc(txt) + '</span>';
}
const refund = o => o.financial === "REFUNDED" || o.financial === "PARTIALLY_REFUNDED";
const unpaid = o => ["AUTHORIZED", "PENDING", "PARTIALLY_PAID", "EXPIRED", "VOIDED"].includes(o.financial);
const action = (act, label, cls="", data="") => '<button type="button" class="' + cls + '" data-act="' + act + '" ' + data + '>' + label + '</button>';
const blank = s => '<div class="empty">' + icon("box") + esc(s) + '</div>';
const issueLabels = {
  orders: "Đơn hàng",
  payments: "Phí Shopify Payments",
  campaigns: "Shop Campaigns",
  connection: "Kết nối"
};
function issuesFor(r) {
  return {
    ...r?.issues,
    ...r?.refreshIssues
  };
}
function model() {
  const sel = chosen();
  const unit = s => state.data[s.id]?.meta?.currency || s.currency;
  const currencies = [...new Set(sel.flatMap(s => [unit(s), ...(state.data[s.id]?.orders || []).map(o => o.currency)]).filter(Boolean))].sort();
  if (!currencies.includes(state.currency))
    state.currency = currencies[0] || "USD";
  const stores = sel.filter(s => !unit(s) || unit(s) === state.currency || state.data[s.id]?.orders?.some(o => o.currency === state.currency));
  const known = stores.filter(s => Array.isArray(state.data[s.id]?.orders) && !state.data[s.id].issues?.orders);
  const rows = known.flatMap(s => state.data[s.id].orders.filter(o => o.currency === state.currency).map(o => ({
    ...o,
    sid: s.id
  }))).sort( (a, b) => b.created.localeCompare(a.created));
  const eligible = rows.filter(o => o.eligible)
    , settled = eligible.filter(o => o.revenue != null);
  const pending = eligible.length - settled.length;
  const net = known.length && (!eligible.length || settled.length) ? settled.reduce( (a, o) => a + Number(o.revenue), 0) : null;
  const campaignStores = stores.filter(s => unit(s) === state.currency && state.data[s.id]?.campaigns != null);
  const spend = campaignStores.length ? campaignStores.reduce( (n, s) => n + Number(state.data[s.id].campaigns.spend), 0) : null;
  const history = known.some(s => state.data[s.id].historyFrom);
  const stale = stores.some(s => state.data[s.id]?.stale);
  const mixedHistory = stores.some(s => state.data[s.id]?.orders?.some(o => o.currency !== state.currency));
  const aligned = !!stores.length && known.length === stores.length && campaignStores.length === stores.length && !history && !mixedHistory;
  return {
    sel,
    stores,
    currencies,
    known,
    rows,
    eligible,
    settled,
    pending,
    net,
    spend,
    remaining: aligned && !pending && net != null && spend != null ? net - spend : null,
    history,
    stale,
    partial: pending > 0 || history || known.length !== stores.length || stale,
    campaignStores
  };
}
function nav() {
  el("nav").innerHTML = Object.entries(pages).map( ([k,v]) => '<a href="#' + k + '" ' + (state.page === k ? 'class="active" aria-current="page"' : '') + '>' + icon(v[2]) + '<span>' + v[0] + '</span></a>').join("");
}
function controls(m) {
  if (!["overview", "orders", "reports"].includes(state.page))
    return "";
  const chips = m.sel.slice(0, 2).map(s => '<span class="chip">' + bag + '<span class="ellip">' + esc(s.name) + '</span></span>').join("") + (m.sel.length > 2 ? '<span class="chip">+' + (m.sel.length - 2) + '</span>' : "");
  const picker = '<div class="field store-filter"><label id="storeLabel">Cửa hàng</label><button id="storePicker" class="picker" aria-labelledby="storeLabel" aria-expanded="' + state.storePop + '"><span>' + (chips || "Chọn cửa hàng") + '</span>' + icon("chevron") + '</button><div id="storeMenu" class="popover ' + (state.storePop ? "" : "hidden") + '"><label><input type="checkbox" data-store="all" ' + (m.sel.length === state.stores.length && m.sel.length ? "checked" : "") + '>Tất cả cửa hàng</label>' + state.stores.map(s => '<label><input type="checkbox" data-store="' + s.id + '" ' + (state.ids.has(s.id) ? "checked" : "") + '>' + esc(s.name) + '</label>').join("") + '</div></div>';
  const quick = '<div class="quick">' + [["today", "Hôm nay"], ["7", "7 ngày"], ["month", "Tháng này"], ["custom", "Tùy chọn"]].map( ([k,n]) => action("range", n + (k === "custom" ? icon("chevron") : ""), state.preset === k ? "active" : "", "data-v=" + k)).join("") + '</div>';
  const times = m.sel.map(s => state.data[s.id]?.syncedAt).filter(Boolean).sort();
  const complete = m.sel.filter(s => state.data[s.id]?.meta && !Object.keys(issuesFor(state.data[s.id])).length && !state.data[s.id].stale).length;
  const warning = !state.busy && m.sel.length && (complete !== m.sel.length || m.history);
  const meta = '<div class="meta"><span>' + icon("calendar") + 'Theo ngày tạo đơn ' + info("Đơn được tính theo ngày tạo trong múi giờ đang chọn. Hoàn tiền và hủy cập nhật lại ngày đó.") + '</span><span>' + (state.busy ? "Đang đồng bộ…" : times.length ? "Cập nhật lúc " + localTime(times[0], true) : "Chưa đồng bộ") + '</span><span>• &nbsp;Đã có dữ liệu ' + complete + '/' + m.sel.length + ' cửa hàng</span>' + (warning ? '<span class="note amber">' + icon("info") + (m.stale ? "Đang xem dữ liệu đã lưu" : m.history ? "Giới hạn lịch sử đơn hàng" : "Một số dữ liệu chưa đầy đủ") + '</span>' : "") + (m.currencies.length > 1 ? '<select id="currency" aria-label="Tiền tệ">' + options(Object.fromEntries(m.currencies.map(c => [c, c])), state.currency) + '</select>' : "") + '<button class="icon-btn refresh" data-act="refresh" aria-label="Đồng bộ lại" title="Đồng bộ lại">' + icon("refresh") + '</button></div>';
  return '<div class="filterbar">' + picker + '<div class="field period-filter"><label for="period">Khoảng ngày</label><div class="with-icon">' + icon("calendar") + '<select id="period">' + options({
    ...presets,
    custom: state.preset === "custom" ? dateLabel(state.start, false) + " – " + dateLabel(state.end, false) : "Tùy chọn"
  }, state.preset) + '</select></div></div>' + quick + '<div class="field zone-filter"><label for="timezone">Múi giờ báo cáo ' + info("Ngày tạo đơn và kỳ Shop Campaigns được tính trong múi giờ này.") + '</label><select id="timezone">' + options(zones, state.zone) + '</select></div></div>' + meta;
}
function byStore(m, id) {
  const rows = m.rows.filter(o => o.sid === id && o.eligible);
  const ready = rows.filter(o => o.revenue != null);
  return !m.known.some(s => s.id === id) || (rows.length && !ready.length) ? null : ready.reduce( (n, o) => n + Number(o.revenue), 0);
}
function kpis(m) {
  const ready = m.known.length > 0
    , count = v => ready ? v : "—";
  const flag = m.partial && ready ? '<span class="note green">Tạm tính</span>' : "";
  const primary = '<article class="kpi primary"><div class="kpi-title">' + icon("bars") + 'Doanh thu sau phí sàn ' + info("Tiền đã thu trừ tiền đã hoàn và phí sàn của đơn đủ điều kiện. Chỉ cộng các đơn đã đối soát được phí. Đã đối soát " + m.settled.length + "/" + m.eligible.length + " đơn đủ điều kiện.") + flag + '</div><strong class="big">' + money(m.net) + '</strong><small>Chưa trừ Shop Campaigns</small><div class="kpi-foot">' + m.stores.slice(0, 3).map(s => '<span class="mini">' + bag + '<span class="ellip">' + esc(s.name) + ': <b>' + money(byStore(m, s.id)) + '</b></span></span>').join("") + '</div></article>';
  const camp = '<article class="kpi campaign"><div class="kpi-title">' + icon("megaphone") + 'Chi phí Shop Campaigns ' + info("Chi tiêu theo báo cáo ShopifyQL cho các cửa hàng và kỳ đang chọn.") + '</div><strong class="big">' + money(m.spend) + '</strong><span class="note amber">' + icon("clock") + (m.spend == null ? "Chưa có dữ liệu" : "Chờ đối soát hóa đơn") + '</span><div class="kpi-foot">' + action("campaigns", "Xem chi tiết " + icon("arrow"), "link") + '</div></article>';
  const final = '<article class="kpi final"><div class="kpi-title">' + icon("coins") + 'Còn lại sau Shop Campaigns ' + info("Doanh thu sau phí sàn trừ chi phí chiến dịch trong cùng kỳ, chưa tính giá vốn và chi phí vận hành.") + '</div><strong class="big">' + money(m.remaining) + '</strong>' + (m.pending ? '<small>Chờ đối soát ' + m.pending + '/' + m.eligible.length + ' đơn</small>' : m.remaining == null ? '<small>Chưa đủ dữ liệu cùng phạm vi</small>' : '') + '</article>';
  const counts = [["cancel", "Đã hủy", "red", m.rows.filter(o => o.cancelled).length], ["unpaid", "Chưa thanh toán", "amber", m.rows.filter(unpaid).length], ["refund", "Đã hoàn tiền", "purple", m.rows.filter(refund).length]];
  return '<div class="kpis">' + primary + camp + final + '<article class="kpi count"><div class="kpi-title">' + icon("box") + 'Số đơn ' + info("Bao gồm cả đơn hủy và chưa thanh toán. Một đơn có thể xuất hiện ở nhiều trạng thái.") + '</div><strong class="big">' + count(m.rows.length) + ' đơn</strong><div class="stat-counts">' + counts.map( ([v,n,c,num]) => action("status", n + '<strong>' + count(num) + '</strong>', c, 'data-v="' + v + '"')).join("") + '</div></article></div>';
}
function heading(i, title, sub, extra="") {
  return '<div class="section-head"><div class="section-title"><span class="icon-tile">' + icon(i) + '</span><div><h2>' + title + '</h2>' + (sub ? '<p>' + sub + '</p>' : '') + '</div></div>' + extra + '</div>';
}
function chartSection() {
  return '<section class="panel section chart">' + heading("chart", "Doanh thu sau phí sàn", "Chưa trừ Shop Campaigns " + info("Mỗi điểm thể hiện tổng tiền ròng đã đối soát của các đơn đủ điều kiện theo ngày tạo."), '<div class="switch">' + action("mode", icon("bars") + " So sánh cửa hàng", state.mode === "compare" ? "active" : "", "data-v=compare") + action("mode", icon("layers") + " Tổng các cửa hàng", state.mode === "total" ? "active" : "", "data-v=total") + '</div>') + '<div id="plot" class="chart-wrap"></div><div id="legend" class="legend"></div></section>';
}
function aggregateChart(m) {
  const bins = []
    , indexByDay = new Map();
  for (let d = state.start; d <= state.end; d = shift(d, 1)) {
    let key = d;
    if (state.group === "month")
      key = d.slice(0, 7);
    if (state.group === "week")
      key = shift(d, -((new Date(d + "T12:00:00Z").getUTCDay() + 6) % 7));
    if (!bins.length || bins.at(-1).key !== key)
      bins.push({
        key,
        from: d,
        to: d
      });
    bins.at(-1).to = d;
    indexByDay.set(d, bins.length - 1);
  }
  const series = m.stores.map(s => {
    const known = m.known.some(x => x.id === s.id)
      , since = state.data[s.id]?.historyFrom;
    const points = bins.map(b => ({
      value: known && (!since || b.from >= since) ? 0 : null,
      count: 0,
      missing: 0,
      unavailable: !known || !!(since && b.from < since)
    }));
    for (const o of m.rows.filter(o => o.sid === s.id && o.eligible)) {
      const p = points[indexByDay.get(o.day)];
      if (!p || p.unavailable)
        continue;
      if (o.revenue == null)
        p.missing++;
      else {
        p.value += Number(o.revenue);
        p.count++;
      }
    }
    for (const p of points)
      if (!p.count && p.missing)
        p.value = null;
    return {
      id: s.id,
      name: s.name,
      color: color(s.id),
      points,
      total: byStore(m, s.id),
      orders: m.rows.filter(o => o.sid === s.id).length
    };
  }
  );
  if (state.mode === "total" && series.length)
    return {
      bins,
      series: [{
        id: "total",
        name: "Tổng các cửa hàng",
        color: "#078946",
        total: m.net,
        orders: m.rows.length,
        points: bins.map( (b, i) => {
          const vals = series.map(s => s.points[i]);
          const any = vals.some(x => x.value != null);
          return {
            value: any ? vals.reduce( (n, x) => n + (x.value ?? 0), 0) : null,
            count: vals.reduce( (n, x) => n + x.count, 0),
            missing: vals.reduce( (n, x) => n + x.missing + (x.unavailable ? 1 : 0), 0)
          };
        }
        )
      }]
    };
  return {
    bins,
    series
  };
}
function drawChart(m) {
  const plot = el("plot");
  if (!plot)
    return;
  const {bins, series} = aggregateChart(m)
    , visible = series.filter(s => !state.off.has(s.id));
  const units = {
    day: "Theo ngày",
    week: "Theo tuần",
    month: "Theo tháng"
  };
  el("legend").innerHTML = series.map(s => '<button aria-pressed="' + !state.off.has(s.id) + '" data-act="legend" data-v="' + s.id + '" style="--color:' + s.color + '"><span class="checkdot">' + icon("check") + '</span><b>' + esc(s.name) + '</b> · ' + money(s.total) + ' · ' + s.orders + ' đơn</button>').join("") + '<select id="group" aria-label="Đơn vị thời gian">' + options(units, state.group) + '</select>';
  if (!m.known.length || !visible.length) {
    plot.innerHTML = blank(!visible.length ? "Chọn cửa hàng để xem đường biểu diễn." : "Chưa có dữ liệu đơn hàng cho biểu đồ.");
    chartState = null;
    return;
  }
  const w = Math.max(240, Math.floor(plot.clientWidth))
    , h = plot.clientHeight
    , L = w < 550 ? 51 : 80
    , R = 18
    , T = 15
    , B = 25;
  const values = visible.flatMap(s => s.points.map(p => p.value).filter(v => v != null));
  const min = Math.min(0, ...values)
    , max = Math.max(0, ...values);
  const rough = (max - min || 1) / 5
    , base = 10 ** Math.floor(Math.log10(rough))
    , step = ([1, 2, 2.5, 5, 10].find(v => v * base >= rough) || 10) * base;
  const low = Math.floor(min / step) * step
    , high = Math.max(low + step, Math.ceil(max / step) * step);
  const X = i => bins.length === 1 ? (w + L - R) / 2 : L + (w - L - R) * i / (bins.length - 1);
  const Y = v => T + (h - B - T) * (high - v) / (high - low);
  let svg = '<svg role="img" aria-label="Đồ thị doanh thu theo ngày tạo đơn" viewBox="0 0 ' + w + ' ' + h + '"><defs>' + visible.map( (s, i) => '<linearGradient id="fill' + i + '" x1="0" y1="0" x2="0" y2="1"><stop stop-color="' + s.color + '" stop-opacity=".18"/><stop offset="1" stop-color="' + s.color + '" stop-opacity=".018"/></linearGradient>').join("") + '</defs>';
  for (let n = 0; n <= Math.round((high - low) / step); n++) {
    const val = low + n * step
      , y = Y(val);
    svg += '<path stroke="#e1e7ee" d="M' + L + ' ' + y + 'H' + (w - R) + '"/><text text-anchor="end" x="' + (L - 8) + '" y="' + (y + 4) + '">' + esc(new Intl.NumberFormat("vi-VN",{
      maximumFractionDigits: 2,
      notation: Math.abs(val) >= 10000 ? "compact" : "standard"
    }).format(val)) + (w >= 550 ? " " + state.currency : "") + '</text>';
  }
  const every = Math.max(1, Math.ceil(bins.length / (w < 600 ? 5 : 15)));
  bins.forEach( (b, i) => {
    if (i % every === 0 || i === bins.length - 1 && bins.length % every !== 1) {
      const x = X(i);
      svg += '<path d="M' + x + ' ' + T + 'V' + (h - B) + '" stroke="#edf0f5"/><text text-anchor="middle" x="' + x + '" y="' + (h - 5) + '">' + (state.group === "month" ? b.from.slice(5, 7) + "/" + b.from.slice(2, 4) : dateLabel(b.from, false)) + '</text>';
    }
  }
  );
  visible.forEach( (s, si) => {
    let part = [];
    function paint() {
      if (!part.length)
        return;
      const path = part.map( ([x,y], i) => (i ? "L" : "M") + x.toFixed(2) + " " + y.toFixed(2)).join(" ");
      svg += '<path fill="url(#fill' + si + ')" d="' + path + ' L' + part.at(-1)[0] + ' ' + Y(0) + ' L' + part[0][0] + ' ' + Y(0) + ' Z"/><path d="' + path + '" fill="none" stroke="' + s.color + '" stroke-width="2.3" stroke-linejoin="round"/>';
      if (bins.length < 100)
        svg += part.map( ([x,y]) => '<circle cx="' + x + '" cy="' + y + '" r="2.7" fill="white" stroke="' + s.color + '" stroke-width="1.7"/>').join("");
      part = [];
    }
    s.points.forEach( (p, i) => {
      if (p.value == null)
        paint();
      else
        part.push([X(i), Y(p.value)]);
    }
    );
    paint();
  }
  );
  plot.innerHTML = svg + '<g id="cross"></g></svg><div id="chartTip" class="chart-tip hidden"></div>';
  plot.tabIndex = 0;
  plot.setAttribute("aria-label", "Biểu đồ. Dùng phím mũi tên để chọn kỳ, Enter để xem đơn.");
  chartState = {
    plot,
    bins,
    visible,
    X,
    Y,
    T,
    B,
    h,
    w,
    i: null
  };
  plot.onpointermove = e => pointAt(e);
  plot.onpointerleave = hideTip;
  plot.onblur = hideTip;
  plot.onclick = e => {
    pointAt(e);
    drillChart();
  }
  ;
  plot.onkeydown = e => {
    if (e.key === "ArrowRight" || e.key === "ArrowLeft") {
      e.preventDefault();
      showTip(Math.max(0, Math.min(bins.length - 1, (chartState.i ?? -1) + (e.key === "ArrowRight" ? 1 : -1))));
    }
    if (e.key === "Enter")
      drillChart();
  }
  ;
}
function pointAt(e) {
  if (!chartState)
    return;
  const {plot, bins, X} = chartState;
  const px = e.clientX - plot.getBoundingClientRect().left;
  showTip(bins.length === 1 ? 0 : Math.max(0, Math.min(bins.length - 1, Math.round((px - X(0)) / (X(1) - X(0))))));
}
function showTip(i) {
  const c = chartState;
  if (!c)
    return;
  c.i = i;
  const x = c.X(i)
    , b = c.bins[i];
  const tip = el("chartTip");
  el("cross").innerHTML = '<path d="M' + x + ' ' + c.T + 'V' + (c.h - c.B) + '" stroke="#8595a7" stroke-dasharray="4 3"/>' + c.visible.filter(s => s.points[i].value != null).map(s => '<circle cx="' + x + '" cy="' + c.Y(s.points[i].value) + '" r="5" fill="' + s.color + '" stroke="white" stroke-width="2"/>').join("");
  tip.innerHTML = '<b>' + dateLabel(b.from) + (b.to !== b.from ? " – " + dateLabel(b.to) : "") + '</b>' + c.visible.map(s => '<div><span class="swatch" style="--color:' + s.color + '"></span><span>' + esc(s.name) + '</span><b>' + money(s.points[i].value) + '</b><small>' + s.points[i].count + ' đơn' + (s.points[i].missing ? " · tạm tính" : "") + '</small></div>').join("");
  tip.classList.remove("hidden");
  tip.style.left = Math.max(0, Math.min(c.w - tip.offsetWidth - 2, x + 12)) + "px";
  tip.style.top = "4px";
}
function hideTip() {
  el("chartTip")?.classList.add("hidden");
  if (el("cross"))
    el("cross").innerHTML = "";
}
function drillChart() {
  if (chartState?.i == null)
    return;
  const b = chartState.bins[chartState.i];
  state.filter = {
    from: b.from,
    to: b.to,
    quick: "included",
    ccy: state.currency,
    chartStores: state.mode === "compare" ? chartState.visible.map(s => s.id) : null
  };
  state.pageNo = 1;
  go("orders");
}

function table(rows, full=false) {
  if (!rows.length)
    return blank("Không có đơn hàng phù hợp với bộ lọc.");
  const columns = ["Mã đơn", "Cửa hàng", "Ngày tạo", "Kênh bán", ...(full ? ["Nguồn khách"] : []), "Thanh toán", ...(full ? ["Xử lý giao hàng"] : []), "Tổng giá đơn", "Phí sàn", "Doanh thu sau phí sàn", ...(full ? ["Phí campaign", "Còn lại sau campaign"] : [])];
  return '<div class="table-scroll"><table><thead><tr>' + columns.map( (s, i) => '<th class="' + (i >= columns.indexOf("Tổng giá đơn") ? "num" : "") + '">' + s + '</th>').join("") + '</tr></thead><tbody>' + rows.map(o => {
    const open = action("detail", esc(o.name), "order-btn", 'data-s="' + o.sid + '" data-v="' + esc(o.id) + '"');
    const closed = o.cancelled ? '<span class="status red">Đã hủy</span>' : o.test ? '<span class="status neutral">Đơn thử</span>' : '';
    return '<tr><td>' + open + ' ' + closed + '</td><td>' + bag + esc(shopName(o.sid)) + '</td><td>' + localTime(o.created) + '</td><td>' + icon("monitor") + esc(o.channel) + '</td>' + (full ? '<td>' + esc(o.source) + '</td>' : '') + '<td>' + badge(full ? {
      ...o,
      cancelled: false
    } : o) + '</td>' + (full ? '<td>' + esc(fulfill[o.fulfillment] || o.fulfillment) + '</td>' : '') + '<td class="num">' + money(o.total, o.currency) + '</td><td class="num" title="' + (o.fee == null ? "Chờ đối soát" : "Phí đã đối soát") + '">' + money(o.fee, o.currency) + '</td><td class="num"><strong>' + money(o.revenue, o.currency) + '</strong></td>' + (full ? '<td class="num quiet" title="Phí chỉ có ở cấp chiến dịch">Theo chiến dịch</td><td class="num">—</td>' : '') + '</tr>';
  }
  ).join("") + '</tbody></table></div>';
}
function allOrders(m) {
  return m.sel.flatMap(s => (state.data[s.id]?.orders || []).map(o => ({
    ...o,
    sid: s.id
  }))).sort( (a, b) => b.created.localeCompare(a.created));
}
function filterOrders(rows) {
  const f = state.filter;
  let out = rows.filter(o => (!f.q || o.name.toLowerCase().includes(f.q.toLowerCase())) && (!f.channel || o.channel === f.channel) && (!f.source || o.source === f.source) && (!f.fin || o.financial === f.fin) && (!f.ship || o.fulfillment === f.ship) && (!f.ccy || o.currency === f.ccy) && (!f.chartStores || f.chartStores.includes(o.sid)) && (!f.from || o.day >= f.from) && (!f.to || o.day <= f.to) && (!f.quick || ({
    cancel: o.cancelled,
    unpaid: unpaid(o),
    refund: refund(o),
    pending: o.eligible && o.fee == null,
    included: o.eligible && o.revenue != null,
    settled: o.fee != null
  })[f.quick]));
  out.sort( (a, b) => state.sort === "high" ? Number(b.total) - Number(a.total) : state.sort === "low" ? Number(a.total) - Number(b.total) : state.sort === "old" ? a.created.localeCompare(b.created) : b.created.localeCompare(a.created));
  return out;
}
function ordersPage(m) {
  const rows = allOrders(m)
    , f = state.filter;
  const unique = k => [...new Set(rows.map(x => x[k]))].sort();
  const qOpts = {
    "": "Mọi trạng thái",
    cancel: "Đã hủy",
    unpaid: "Chưa thanh toán",
    refund: "Đã hoàn tiền",
    pending: "Chờ đối soát",
    settled: "Đã có phí đối soát",
    included: "Được tính doanh thu"
  };
  const bar = '<div class="panel-toolbar"><div class="with-icon">' + icon("search") + '<input id="orderSearch" type="search" placeholder="Tìm mã đơn…" aria-label="Tìm mã đơn" value="' + esc(f.q) + '"></div><select id="quickFilter" aria-label="Lọc nhanh">' + options(qOpts, f.quick || "") + '</select>' + selectList("channelFilter", "Mọi kênh bán", unique("channel"), f.channel) + selectList("sourceFilter", "Mọi nguồn khách", unique("source"), f.source) + '<select id="finFilter" aria-label="Thanh toán">' + options({
    "": "Thanh toán",
    ...fin
  }, f.fin || "") + '</select><select id="shipFilter" aria-label="Xử lý giao hàng">' + options({
    "": "Xử lý giao hàng",
    ...fulfill
  }, f.ship || "") + '</select><select id="sort" aria-label="Sắp xếp">' + options({
    new: "Mới nhất",
    old: "Cũ nhất",
    high: "Tổng giá giảm dần",
    low: "Tổng giá tăng dần"
  }, state.sort) + '</select>' + action("clear", "Xóa bộ lọc") + '</div>';
  return '<section class="panel section">' + heading("cart", "Danh sách đơn hàng", f.from ? "Từ " + dateLabel(f.from) + " đến " + dateLabel(f.to) : "Theo ngày tạo đơn", action("export", icon("download") + " Xuất CSV", "btn outline")) + bar + '<div id="orderResults"></div></section>';
}
function updateResults(m) {
  if (!el("orderResults"))
    return;
  const rows = filterOrders(allOrders(m))
    , per = 20
    , pages = Math.max(1, Math.ceil(rows.length / per));
  state.pageNo = Math.min(pages, Math.max(1, state.pageNo));
  el("orderResults").innerHTML = table(rows.slice((state.pageNo - 1) * per, state.pageNo * per), true) + '<div class="pager"><span>' + rows.length + ' đơn · Trang ' + state.pageNo + '/' + pages + '</span>' + action("prev", "Trước", "", state.pageNo <= 1 ? "disabled" : "") + action("next", "Sau", "", state.pageNo >= pages ? "disabled" : "") + '</div>';
}
function breakdown(m) {
  const rows = m.stores.map(s => {
    const d = state.data[s.id]
      , net = byStore(m, s.id)
      , c = m.campaignStores.some(x => x.id === s.id) ? d.campaigns : null;
    return '<tr><td>' + bag + esc(s.name) + '</td><td class="num">' + (m.known.some(x => x.id === s.id) ? m.rows.filter(o => o.sid === s.id).length : "—") + '</td><td class="num">' + money(net) + '</td><td class="num">' + money(c?.spend) + '</td><td class="num"><b>' + money(net == null || c == null || d.historyFrom || d.orders?.some(o => o.currency !== state.currency) || m.rows.some(o => o.sid === s.id && o.eligible && o.revenue == null) ? null : net - Number(c.spend)) + '</b></td></tr>';
  }
  ).join("");
  return '<section class="panel section">' + heading("bars", "Báo cáo theo cửa hàng", dateLabel(state.start) + " – " + dateLabel(state.end) + " · " + state.currency) + '<div class="table-scroll"><table><thead><tr><th>Cửa hàng</th><th class="num">Đơn hàng</th><th class="num">Sau phí sàn</th><th class="num">Shop Campaigns</th><th class="num">Còn lại</th></tr></thead><tbody>' + rows + '</tbody></table></div></section>';
}
function campaignTable(m) {
  let rows = "";
  for (const s of m.campaignStores) {
    for (const c of state.data[s.id].campaigns.rows) {
      rows += '<tr><td>' + bag + esc(s.name) + '</td><td>' + esc(c.name) + '</td><td class="num">' + Number(c.count) + '</td><td class="num">' + money(c.spend) + '</td></tr>';
    }
  }
  return rows ? '<div class="table-scroll"><table><thead><tr><th>Cửa hàng</th><th>Chiến dịch</th><th class="num">Đơn ghi nhận</th><th class="num">Chi tiêu</th></tr></thead><tbody>' + rows + '</tbody></table></div>' : blank(m.campaignStores.length ? "Không có chiến dịch phát sinh trong kỳ." : "Chưa có báo cáo Shop Campaigns.");
}
const healthLabel = {
  ok: ["Đã kết nối", "green"],
  new: ["Chưa đồng bộ", "neutral"],
  offline: ["Mất kết nối", "red"],
  partial: ["Thiếu dữ liệu", "amber"]
};
function storesPage() {
  const cards = state.stores.map(s => {
    const d = state.data[s.id]
      , [status,cls] = healthLabel[s.status] || healthLabel.new;
    const errs = Object.entries(issuesFor(d)).map( ([k,v]) => '<div class="status-line">' + icon("info") + esc(issueLabels[k] || k) + " · " + esc(v) + '</div>').join("");
    return '<article class="store-card"><div class="heading-row">' + bag + '<span class="note ' + cls + '">' + status + '</span></div><h3>' + esc(s.name) + '</h3><p>' + esc(s.domain) + '</p><dl class="dl">' + dl("Proxy", s.proxy ? "Đã cấu hình" : "Chưa cấu hình") + dl("Tiền tệ", s.currency || "—") + dl("Cập nhật", localTime(s.updated)) + dl("Múi giờ", s.zone || "—") + '</dl>' + errs + '<div class="form-actions">' + action("storeOrders", "Xem đơn", "outline", 'data-v="' + s.id + '"') + action("editStore", "Sửa", "", 'data-v="' + s.id + '"') + action("syncStore", icon("refresh"), "icon-btn", 'data-v="' + s.id + '" aria-label="Đồng bộ cửa hàng"') + (s.fromEnv ? '<span class="quiet" title="Xóa cấu hình cửa hàng trong file .env để ngừng theo dõi">Quản lý qua .env</span>' : action("deleteStore", "Xóa", "delete-store", 'data-v="' + s.id + '"')) + '</div></article>';
  }
  ).join("");
  return '<section class="panel section">' + heading("store", "Cửa hàng đang theo dõi", state.stores.length + " cửa hàng", action("addStore", icon("plus") + " Thêm cửa hàng", "btn strong-btn")) + (cards ? '<div class="grid-cards">' + cards + '</div>' : blank("Thêm cửa hàng để bắt đầu theo dõi.")) + '</section>';
}
function settings() {
  return '<section class="panel section settings">' + heading("gear", "Hiển thị báo cáo", "Áp dụng trên trình duyệt này.") + '<label class="field">Múi giờ báo cáo<select id="settingsZone">' + options(zones, state.zone) + '</select></label><label class="field">Đơn vị thời gian biểu đồ<select id="settingsGroup">' + options({
    day: "Ngày",
    week: "Tuần",
    month: "Tháng"
  }, state.group) + '</select></label><div class="dl">' + dl("Kết nối Shopify", "Bắt buộc qua proxy của từng cửa hàng") + '</div>' + action("manage", "Quản lý kết nối cửa hàng", "outline") + '</section>';
}
function warning(m) {
  const problems = [];
  for (const s of m.sel) {
    const d = state.data[s.id];
    if (!d)
      continue;
    const issue = Object.entries(issuesFor(d));
    if (issue.length)
      problems.push(s.name + " · " + issue.map( ([k,v]) => (issueLabels[k] || k) + " — " + v).join(" / "));
    if (d.historyFrom)
      problems.push(s.name + " · Lịch sử khả dụng từ " + dateLabel(d.historyFrom));
  }
  return problems.length ? '<details class="notice amber"><summary>Chi tiết phạm vi dữ liệu (' + problems.length + ')</summary>' + problems.map(p => '<p>' + esc(p) + '</p>').join("") + '</details>' : "";
}
function render() {
  const m = model()
    , p = state.page;
  chartState = null;
  nav();
  el("title").textContent = pages[p][0];
  el("subtitle").textContent = pages[p][1];
  document.title = pages[p][0] + " · Đơn hàng & Doanh thu";
  el("controls").innerHTML = controls(m);
  let html;
  if (p === "stores")
    html = storesPage();
  else if (p === "settings")
    html = settings();
  else if (!state.stores.length)
    html = '<section class="panel empty">Chưa có cửa hàng. ' + action("addStore", "Thêm cửa hàng", "strong-btn") + '</section>';
  else if (!m.sel.length)
    html = '<section class="panel empty">Chọn ít nhất một cửa hàng trong bộ lọc.</section>';
  else if (state.busy && !m.sel.some(s => state.data[s.id]))
    html = '<section class="panel waiting">' + icon("refresh") + ' Đang đọc báo cáo qua proxy…</section>';
  else if (p === "overview")
    html = warning(m) + kpis(m) + chartSection() + '<section class="panel section recent">' + heading("box", "Đơn gần nhất", "5 đơn được tạo gần nhất trong khoảng thời gian đã chọn.", action("allOrders", "Xem tất cả đơn " + icon("arrow"), "btn outline")) + table(allOrders(m).slice(0, 5)) + '</section>';
  else if (p === "orders")
    html = warning(m) + ordersPage(m);
  else
    html = warning(m) + kpis(m) + breakdown(m) + '<section class="panel section">' + heading("megaphone", "Shop Campaigns", "Chi tiêu theo chiến dịch và cửa hàng trong kỳ.") + campaignTable(m) + '</section>';
  el("view").innerHTML = html;
  el("view").setAttribute("aria-busy", String(state.busy));
  if (el("plot"))
    drawChart(m);
  if (el("orderResults"))
    updateResults(m);
}
const dl = (k, v) => '<div><dt>' + esc(k) + '</dt><dd>' + esc(v) + '</dd></div>';
function dialog(title, body, drawer=false) {
  const d = el("dialog");
  d.classList.toggle("drawer", drawer);
  el("dialogBody").innerHTML = '<div class="heading-row"><h2>' + esc(title) + '</h2>' + action("close", icon("x"), "icon-btn", 'aria-label="Đóng"') + '</div>' + body;
  if (!d.open)
    d.showModal();
}
function orderDetail(sid, id) {
  const o = (state.data[sid]?.orders || []).find(o => o.id === id);
  if (!o)
    return;
  const status = balanceStatus(o);
  dialog("Đơn " + o.name, '<p>' + bag + ' ' + esc(shopName(sid)) + ' · ' + localTime(o.created) + '</p>' + badge(o) + '<h3>Thông tin đơn</h3><dl class="dl">' + dl("Thanh toán", fin[o.financial] || o.financial) + dl("Xử lý giao hàng", fulfill[o.fulfillment] || o.fulfillment) + dl("Kênh bán", o.channel) + dl("Nguồn khách · lượt cuối", o.source) + (o.referrer ? dl("Tên miền giới thiệu", o.referrer) : "") + Object.entries(o.utm || {}).filter( ([,v]) => v).map( ([k,v]) => dl("UTM " + k, v)).join("") + (o.cancelled ? dl("Lý do hủy", o.reason || "Không xác định") : "") + '</dl><h3>Đối soát</h3><dl class="dl">' + dl("Tổng giá đơn", money(o.total, o.currency)) + dl("Đã thu", money(o.paid, o.currency)) + dl("Đã hoàn", money(o.refunded, o.currency)) + dl("Phí sàn", o.fee == null ? "Chờ đối soát" : money(o.fee, o.currency)) + dl("Doanh thu sau phí sàn", money(o.revenue, o.currency)) + (Number(o.taxAdjustment) ? dl("Điều chỉnh thuế trong payout", money(o.taxAdjustment, o.currency)) : "") + dl("Phí Shop Campaigns", "Chỉ có dữ liệu theo chiến dịch") + dl("Còn lại sau campaign", "Chưa xác định theo đơn") + '</dl><p class="notice ' + (o.eligible && o.fee != null ? "green" : "amber") + '">' + (o.test ? "Đơn thử nghiệm được loại khỏi doanh thu." : !o.eligible ? "Đơn không đủ điều kiện tính doanh thu · " + esc(status[0]) : o.fee == null ? "Đang chờ khớp giao dịch phí. Tổng tạm tính chỉ gồm các đơn đã đối soát." : "Đơn đã được tính vào doanh thu sau phí sàn.") + '</p>', true);
}
function datesDialog() {
  dialog("Khoảng ngày tùy chọn", '<form id="datesForm"><div class="form-grid"><label class="field">Từ ngày<input type="date" id="from" required value="' + state.start + '"></label><label class="field">Đến ngày<input type="date" id="to" required value="' + state.end + '" max="' + today() + '"></label></div><div class="form-actions">' + action("close", "Hủy") + '<button class="strong-btn">Áp dụng</button></div></form>');
}
function storeForm(id="") {
  const s = state.stores.find(x => x.id === id);
  formProof = "";
  const req = s ? "" : "required"
    , placeholder = s ? "Để trống để giữ giá trị hiện tại" : "";
  dialog(s ? "Sửa cửa hàng" : "Thêm cửa hàng", '<form id="storeForm" data-id="' + esc(id) + '"><label class="field">Tên hiển thị<input name="name" autocomplete="off" maxlength="80" value="' + esc(s?.name) + '" required></label><label class="field">Store domain<input name="domain" placeholder="ten-shop hoặc URL Shopify Admin" value="' + esc(s?.domain) + '" ' + (s ? "readonly" : "required") + ' aria-describedby="domainHint"><small id="domainHint" class="quiet">Nhập tên shop, domain .myshopify.com hoặc URL Shopify Admin.</small></label><div class="form-grid"><label class="field">Client ID<input name="clientId" autocomplete="off" ' + req + ' placeholder="' + placeholder + '"></label><label class="field">Client secret<input name="secret" type="password" autocomplete="new-password" ' + req + ' placeholder="' + placeholder + '"></label></div><label class="field">Proxy bắt buộc<select id="proxyMode"><option value="paste">Dán cấu hình proxy</option><option value="fields">Nhập từng trường</option></select></label><div id="pasteProxy"><label class="field">Proxy<input name="proxy" type="password" autocomplete="new-password" placeholder="' + (s ? placeholder : "host:port:username:password") + '" ' + req + '></label></div><div class="form-grid hidden" id="partsProxy">' + [["host", "Host"], ["port", "Port"], ["user", "Username"], ["pass", "Password"]].map( ([k,n]) => '<label class="field">' + n + '<input name="' + k + '" ' + (k === "pass" ? 'type="password"' : '') + ' autocomplete="off"></label>').join("") + '</div><div id="testResult" role="status"></div><div class="form-actions">' + action("testStore", "Kiểm tra kết nối", "outline") + '<button class="strong-btn" id="saveStore" disabled>Lưu cửa hàng</button></div></form>');
}
function normalizeDomain(input) {
  let value = input.trim().toLowerCase();
  if (value.startsWith("https://")) {
    let parsed;
    try { parsed = new URL(value); } catch { throw Error("URL Shopify Admin không hợp lệ."); }
    const match = parsed.pathname.match(/^\/store\/([a-z0-9][a-z0-9-]*)\/?$/);
    if (parsed.host !== "admin.shopify.com" || parsed.username || parsed.password || parsed.search || parsed.hash || !match)
      throw Error("URL Shopify Admin phải có dạng https://admin.shopify.com/store/ten-shop.");
    value = match[1];
  } else if (value.endsWith("/")) value = value.slice(0, -1);
  if (value.endsWith(".myshopify.com")) value = value.slice(0, -".myshopify.com".length);
  if (value.length > 63 || !/^[a-z0-9](?:[a-z0-9-]*[a-z0-9])?$/.test(value))
    throw Error("Tên shop không hợp lệ. Chỉ dùng chữ, số và dấu gạch ngang.");
  return value + ".myshopify.com";
}
function deleteStoreDialog(id) {
  const s = state.stores.find(x => x.id === id);
  if (!s || s.fromEnv) return;
  dialog("Xóa cửa hàng", '<p>Bạn muốn xóa <strong>' + esc(s.name) + '</strong> (' + esc(s.domain) + ') khỏi dashboard?</p><p>Cấu hình kết nối và báo cáo đã lưu của cửa hàng sẽ bị xóa. Đơn hàng và ứng dụng trên Shopify không bị ảnh hưởng.</p><p class="quiet">Dữ liệu trong các bản sao lưu không tự động bị xóa.</p><p id="deleteError" role="status"></p><div class="form-actions">' + action("close", "Hủy") + action("confirmDelete", "Xóa cửa hàng", "danger-btn", 'data-v="' + s.id + '"') + '</div>');
}
async function deleteStore(id, button) {
  button.disabled = true;
  try {
    await jsonFetch("/api/stores/delete", {method:"POST", headers:{"Content-Type":"application/json", "X-Report-UI":"1"}, body:JSON.stringify({id})});
    ++generation;
    state.busy = false;
    state.ids.delete(id);
    state.off.delete(id);
    delete state.data[id];
    state.stores = state.stores.filter(s => s.id !== id);
    state.filter = {};
    el("dialog").close();
    render();
    notify("Đã xóa cửa hàng khỏi dashboard.");
  } catch (e) {
    el("deleteError").textContent = e.message;
    button.disabled = false;
  }
}
function formBody() {
  const f = el("storeForm");
  let v = Object.fromEntries(new FormData(f));
  v.domain = normalizeDomain(v.domain);
  if (el("proxyMode").value === "fields" && [v.host, v.port, v.user, v.pass].some(Boolean)) {
    if (![v.host, v.port, v.user, v.pass].every(Boolean))
      throw Error("Điền đủ bốn trường proxy.");
    v.proxy = "http://" + encodeURIComponent(v.user) + ":" + encodeURIComponent(v.pass) + "@" + v.host + ":" + v.port;
  }
  for (const k of ["host", "port", "user", "pass"])
    delete v[k];
  return {
    ...v,
    id: f.dataset.id,
    proof: formProof
  };
}
async function postStore(save) {
  const f = el("storeForm");
  if (!f.reportValidity())
    return;
  const result = el("testResult");
  const buttons = [...f.querySelectorAll("button")];
  buttons.forEach(b => b.disabled = true);
  try {
    const body = formBody();
    if (!save && !body.id && !body.proxy)
      throw Error("Nhập proxy cho cửa hàng.");
    const revision = JSON.stringify(body);
    result.textContent = save ? "Đang lưu…" : "Đang kiểm tra qua proxy…";
    const data = await jsonFetch("/api/stores/" + (save ? "save" : "test"), {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Report-UI": "1"
      },
      body: JSON.stringify(body)
    });
    if (!f.isConnected)
      return;
    if (save) {
      el("dialog").close();
      await listStores();
      state.ids.add(data.id);
      go("stores");
      await refresh(false, [data.id]);
      notify("Đã lưu cửa hàng.");
    } else if (revision === JSON.stringify(formBody())) {
      formProof = data.proof;
      result.innerHTML = '<div class="checklist">' + ["orders", "payments", "campaigns"].map(k => '<div class="status-line">' + icon(data.issues[k] ? "info" : "ok") + esc(issueLabels[k]) + ' · ' + esc(data.issues[k] || "Đọc được") + '</div>').join("") + '</div>';
    } else
      result.textContent = "Cấu hình đã thay đổi. Kiểm tra lại kết nối.";
  } catch (e) {
    formProof = "";
    result.textContent = e.message;
  } finally {
    if (f.isConnected) {
      buttons.forEach(b => b.disabled = false);
      el("saveStore").disabled = !formProof;
    }
  }
}
async function jsonFetch(url, opts) {
  const r = await fetch(url, opts);
  if (r.status === 401) {
    window.location.assign("/");
    throw Error("Phiên đăng nhập đã hết hạn.");
  }
  const d = await r.json();
  if (!r.ok)
    throw Error(d.error || "Không đọc được dữ liệu.");
  return d;
}
el("logout").addEventListener("click", async () => {
  try {
    await jsonFetch("/api/logout", {method: "POST", headers: {"Content-Type": "application/json", "X-Report-UI": "1"}, body: "{}"});
    window.location.assign("/");
  } catch (e) { el("toast").textContent = e.message; }
});
async function listStores() {
  state.stores = await jsonFetch("/api/stores");
}
async function refresh(force=false, ids=null) {
  const run = ++generation;
  state.busy = true;
  render();
  const selected = ids || [...state.ids];
  await Promise.all(selected.map(async id => {
    try {
      const q = new URLSearchParams({
        id,
        start: state.start,
        end: state.end,
        zone: state.zone,
        force: force ? "1" : "0"
      });
      const d = await jsonFetch("/api/report?" + q);
      if (run !== generation)
        return;
      state.data[id] = d;
    } catch (e) {
      if (run === generation)
        state.data[id] = {
          issues: {
            connection: e.message
          }
        };
    }
  }
  ));
  if (run !== generation)
    return;
  try {
    const stores = await jsonFetch("/api/stores");
    if (run !== generation)
      return;
    state.stores = stores;
  } catch {}
  state.busy = false;
  render();
}
function changeRange(p) {
  if (p === "custom") {
    datesDialog();
    return;
  }
  range(p);
  periodChanged();
}
function periodChanged() {
  state.data = {};
  state.pageNo = 1;
  delete state.filter.from;
  delete state.filter.to;
  delete state.filter.chartStores;
  refresh();
}
function changeZone(z) {
  if (!has(zones, z))
    return;
  state.zone = z;
  pref("zone", z);
  range(state.preset);
  periodChanged();
}
function go(p) {
  if (!has(pages, p))
    p = "overview";
  state.page = p;
  state.storePop = false;
  if (location.hash !== "#" + p)
    location.hash = p;
  render();
  window.scrollTo({
    top: 0
  });
}
function exportCsv() {
  const rows = filterOrders(allOrders(model()));
  const fields = ["Cửa hàng", "Mã đơn", "Ngày tạo", "Kênh bán", "Nguồn", "Thanh toán", "Hủy", "Tổng giá", "Phí sàn", "Doanh thu sau phí sàn", "Tiền tệ"];
  const quote = v => {
    let str = String(v ?? "");
    if (/^[=+@\t\r]/.test(str) || (/^-/.test(str) && !/^-\d+(\.\d+)?$/.test(str)))
      str = "'" + str;
    return '"' + str.replace(/"/g, '""') + '"';
  }
  ;
  const lines = [fields, ...rows.map(o => [shopName(o.sid), o.name, o.created, o.channel, o.source, fin[o.financial], o.cancelled ? "Có" : "", o.total, o.fee, o.revenue, o.currency])];
  const url = URL.createObjectURL(new Blob(["\uFEFF" + lines.map(r => r.map(quote).join(",")).join("\r\n")],{
    type: "text/csv;charset=utf-8"
  }));
  const a = document.createElement("a");
  a.href = url;
  a.download = "don-hang-" + state.start + "-" + state.end + ".csv";
  a.click();
  setTimeout( () => URL.revokeObjectURL(url), 1000);
}
document.addEventListener("click", e => {
  if (e.target.closest("#storePicker")) {
    state.storePop = !state.storePop;
    el("storeMenu").classList.toggle("hidden", !state.storePop);
    el("storePicker").setAttribute("aria-expanded", state.storePop);
    return;
  }
  if (state.storePop && !e.target.closest(".store-filter")) {
    state.storePop = false;
    el("storeMenu")?.classList.add("hidden");
    el("storePicker")?.setAttribute("aria-expanded", "false");
  }
  if (e.target.closest("[data-info]")) {
    notify(e.target.closest("[data-info]").dataset.info);
    return;
  }
  const b = e.target.closest("[data-act]");
  if (!b)
    return;
  const v = b.dataset.v;
  switch (b.dataset.act) {
  case "refresh":
    refresh(true);
    break;
  case "range":
    changeRange(v);
    break;
  case "mode":
    state.mode = v;
    state.off.clear();
    render();
    break;
  case "legend":
    state.off.has(v) ? state.off.delete(v) : state.off.add(v);
    drawChart(model());
    break;
  case "status":
    state.filter = {
      quick: v,
      ccy: state.currency
    };
    state.pageNo = 1;
    go("orders");
    break;
  case "allOrders":
    state.filter = {};
    state.pageNo = 1;
    go("orders");
    break;
  case "storeOrders":
    state.ids = new Set([v]);
    state.filter = {};
    state.pageNo = 1;
    go("orders");
    refresh();
    break;
  case "campaigns":
    dialog("Chi phí Shop Campaigns", '<p>' + dateLabel(state.start) + ' – ' + dateLabel(state.end) + ' · ' + state.currency + '</p>' + campaignTable(model()) + '<p>Chi tiêu theo báo cáo Shopify. Đối soát khoản đã lập hóa đơn trong Shopify Billing.</p>');
    break;
  case "detail":
    orderDetail(b.dataset.s, v);
    break;
  case "close":
    el("dialog").close();
    break;
  case "prev":
  case "next":
    state.pageNo += b.dataset.act === "prev" ? -1 : 1;
    updateResults(model());
    break;
  case "clear":
    state.filter = {};
    state.sort = "new";
    state.pageNo = 1;
    render();
    break;
  case "manage":
    go("stores");
    break;
  case "addStore":
    storeForm();
    break;
  case "editStore":
    storeForm(v);
    break;
  case "deleteStore":
    deleteStoreDialog(v);
    break;
  case "confirmDelete":
    deleteStore(v, b);
    break;
  case "syncStore":
    refresh(true, [v]);
    break;
  case "testStore":
    postStore(false);
    break;
  case "export":
    exportCsv();
    break;
  }
}
);
document.addEventListener("change", e => {
  const a = e.target
    , v = a.value;
  if (a.dataset.store) {
    if (a.dataset.store === "all")
      state.ids = new Set(a.checked ? state.stores.map(s => s.id) : []);
    else if (a.checked)
      state.ids.add(a.dataset.store);
    else
      state.ids.delete(a.dataset.store);
    state.pageNo = 1;
    state.off.clear();
    refresh();
    return;
  }
  const keys = {
    quickFilter: "quick",
    channelFilter: "channel",
    sourceFilter: "source",
    finFilter: "fin",
    shipFilter: "ship"
  };
  if (keys[a.id]) {
    state.filter[keys[a.id]] = v;
    state.pageNo = 1;
    updateResults(model());
    return;
  }
  switch (a.id) {
  case "period":
    changeRange(v);
    if (v === "custom" && state.preset !== "custom")
      a.value = state.preset;
    break;
  case "timezone":
  case "settingsZone":
    changeZone(v);
    break;
  case "group":
  case "settingsGroup":
    state.group = v;
    pref("group", v);
    render();
    break;
  case "currency":
    state.currency = v;
    render();
    break;
  case "sort":
    state.sort = v;
    state.pageNo = 1;
    updateResults(model());
    break;
  case "proxyMode":
    {
      const split = v === "fields";
      el("partsProxy").classList.toggle("hidden", !split);
      el("pasteProxy").classList.toggle("hidden", split);
      const f = el("storeForm");
      f.elements.proxy.required = !split && !f.dataset.id;
      f.elements.proxy.value = "";
      formProof = "";
      el("saveStore").disabled = true;
      break;
    }
  }
}
);
document.addEventListener("input", e => {
  if (e.target.name === "domain" && e.target.closest("#storeForm")) {
    const hint = el("domainHint");
    try { hint.textContent = e.target.value.trim() ? "Domain dự kiến: " + normalizeDomain(e.target.value) : "Nhập tên shop, domain .myshopify.com hoặc URL Shopify Admin."; }
    catch { hint.textContent = "Tên shop hoặc URL chưa hợp lệ."; }
  }
  if (e.target.id === "orderSearch") {
    state.filter.q = e.target.value;
    state.pageNo = 1;
    updateResults(model());
  }
  if (e.target.closest("#storeForm")) {
    formProof = "";
    el("saveStore").disabled = true;
    el("testResult").textContent = "";
  }
}
);
document.addEventListener("submit", e => {
  if (e.target.id === "datesForm") {
    e.preventDefault();
    const from = el("from").value
      , to = el("to").value;
    if (from > to || !from || !to) {
      el("to").setCustomValidity("Ngày kết thúc phải bằng hoặc sau ngày bắt đầu.");
      el("to").reportValidity();
      el("to").setCustomValidity("");
      return;
    }
    state.start = from;
    state.end = to;
    state.preset = "custom";
    el("dialog").close();
    periodChanged();
  }
  if (e.target.id === "storeForm") {
    e.preventDefault();
    postStore(true);
  }
}
);
el("dialog").addEventListener("click", e => {
  if (e.target === el("dialog")) {
    const r = e.target.getBoundingClientRect();
    if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom)
      e.target.close();
  }
}
);
document.addEventListener("keydown", e => {
  if (e.key === "Escape" && state.storePop) {
    state.storePop = false;
    render();
    el("storePicker")?.focus();
  }
}
);
window.addEventListener("hashchange", () => {
  const p = location.hash.slice(1);
  if (state.page !== (has(pages, p) ? p : "overview"))
    go(p);
}
);
let resizeTimer;
window.addEventListener("resize", () => {
  clearTimeout(resizeTimer);
  resizeTimer = setTimeout( () => {
    if (el("plot"))
      drawChart(model());
  }
  , 90);
}
);
(async () => {
  range("30");
  const p = location.hash.slice(1);
  state.page = has(pages, p) ? p : "overview";
  nav();
  try {
    await listStores();
    state.ids = new Set(state.stores.map(s => s.id));
    await refresh();
  } catch {
    el("view").innerHTML = blank("Không thể tải cấu hình. Kiểm tra máy chủ dashboard và tải lại trang.");
  }
}
)();

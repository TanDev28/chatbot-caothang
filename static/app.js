/* Giao diện chat của sinh viên. Không cần thư viện framework, chỉ JS thuần. */
"use strict";

// ---------------------------------------------------------------- trạng thái & lưu cục bộ
const store = {
  get(k, d = "") { try { return localStorage.getItem(k) ?? d; } catch { return d; } },
  set(k, v) { try { localStorage.setItem(k, v); } catch { /* bỏ qua nếu bị chặn */ } },
};
function uuid() {
  if (crypto.randomUUID) return crypto.randomUUID();
  return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, c => { const r = Math.random() * 16 | 0; return (c === "x" ? r : (r & 3 | 8)).toString(16); });
}
// "Danh tính ẩn danh": mã ngẫu nhiên do trình duyệt tự tạo, thay cho tài khoản đăng nhập
let clientId = store.get("ct_client_id");
if (!clientId) { clientId = uuid(); store.set("ct_client_id", clientId); }
let lop = store.get("ct_lop");
let hk = parseInt(store.get("ct_hk", "0"), 10) || 0;      // 0 = tự động theo ngày
let convId = null;          // cuộc trò chuyện đang mở (null = chưa tạo)
let busy = false;

const $ = id => document.getElementById(id);
const el = { wrap: $("wrap"), chat: $("chat"), input: $("input"), send: $("send"), form: $("form"), list: $("convList"),
  title: $("title"), lopInput: $("lopInput"), lopChip: $("lopChip"), sidebar: $("sidebar"), scrim: $("scrim") };

const GOI_Y = [
  ["Nộp học phí", "Sinh viên nộp học phí bằng cách nào?"],
  ["Học bổng", "Điều kiện xét học bổng khuyến khích học tập là gì?"],
  ["Lịch học hôm nay", null],      // điền theo lớp của sinh viên
  ["Nội quy học tập", "Nội quy học tập của sinh viên gồm những gì?"],
];

// ---------------------------------------------------------------- gọi API
async function api(path, opt = {}) {
  const res = await fetch(path, { ...opt, headers: { "X-Client-ID": clientId, "Content-Type": "application/json", ...(opt.headers || {}) } });
  if (!res.ok) {
    let msg = res.statusText;
    try { msg = (await res.json()).detail || msg; } catch { /* không phải JSON */ }
    throw new Error(msg);
  }
  return res.json();
}

// ---------------------------------------------------------------- hiển thị markdown an toàn
if (window.DOMPurify) {
  DOMPurify.addHook("afterSanitizeAttributes", n => { if (n.tagName === "A") { n.setAttribute("target", "_blank"); n.setAttribute("rel", "noopener noreferrer"); } });
}
// Giao diện không có bộ vẽ công thức: đổi LaTeX đơn giản thành chữ dễ đọc (lưới an toàn khi mô hình vẫn xuất $...$)
function latexThanhChu(t) {
  if (!/\$|\\(frac|sum|times|cdot|le|ge|text)/.test(t)) return t;
  const tin = s => (/^[\w.]+$/.test(s) ? s : "(" + s + ")");
  const xuLy = s => {
    s = s.replace(/_\{([^{}]*)\}/g, "_($1)").replace(/\^\{([^{}]*)\}/g, "^($1)");
    for (let i = 0; i < 4; i++) s = s.replace(/\\frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}/g, (_, a, b) => tin(a) + " / " + tin(b));
    s = s.replace(/\\(?:text|mathrm|mathbf)\s*\{([^{}]*)\}/g, "$1")
      .replace(/\\sum/g, "Σ").replace(/\\times/g, "×").replace(/\\cdot/g, "·").replace(/\\leq?\b/g, "≤").replace(/\\geq?\b/g, "≥")
      .replace(/\\approx/g, "≈").replace(/\\left|\\right/g, "").replace(/\\[,;! ]/g, " ").replace(/\\_/g, "_");
    s = s.replace(/_\{([^{}]*)\}/g, "_($1)").replace(/\^\{([^{}]*)\}/g, "^($1)");
    return s.replace(/[{}]/g, "").replace(/\s+/g, " ").trim();
  };
  return t.replace(/\$\$([\s\S]+?)\$\$/g, (_, m) => "\n\n" + xuLy(m) + "\n\n").replace(/\$([^$\n]+?)\$/g, (_, m) => xuLy(m));
}
// Vẽ công thức bằng KaTeX: tách công thức ra trước khi Markdown xử lý, vẽ xong thì thay lại sau khi lọc HTML
function tachCongThuc(text) {
  const kho = [];
  const giu = (tex, hienThi) => {
    let html;
    try { html = katex.renderToString(tex.trim(), { displayMode: hienThi, throwOnError: false, trust: false, strict: "ignore" }); }
    catch (e) { return null; }
    kho.push(html);
    return (hienThi ? "\n\n" : "") + "CTHUC" + (kho.length - 1) + "XONG" + (hienThi ? "\n\n" : "");
  };
  const ra = text
    .replace(/\$\$([\s\S]+?)\$\$/g, (m, t) => giu(t, true) ?? m)
    .replace(/\\\[([\s\S]+?)\\\]/g, (m, t) => giu(t, true) ?? m)
    .replace(/\\\(([\s\S]+?)\\\)/g, (m, t) => giu(t, false) ?? m)
    .replace(/\$([^$\n]+?)\$/g, (m, t) => giu(t, false) ?? m);
  return { ra, kho };
}
function renderMd(text) {
  if (window.marked && window.DOMPurify && window.katex) {
    const { ra, kho } = tachCongThuc(text);
    const html = DOMPurify.sanitize(marked.parse(ra, { breaks: true, gfm: true }));
    return html.replace(/(?:<p>)?CTHUC(\d+)XONG(?:<\/p>)?/g, (_, i) => kho[+i] ?? "");
  }
  text = latexThanhChu(text);                                    // không có KaTeX (mất mạng CDN): đổi sang chữ thường
  if (window.marked && window.DOMPurify) return DOMPurify.sanitize(marked.parse(text, { breaks: true, gfm: true }));
  const d = document.createElement("div"); d.textContent = text; return d.innerHTML.replace(/\n/g, "<br>");   // dự phòng khi mất mạng CDN
}

// ---------------------------------------------------------------- dựng các thành phần
function addMsg(role, text = "", extra = {}) {
  const row = document.createElement("div");
  row.className = "msg " + (role === "user" ? "user" : "bot");
  const av = document.createElement("div"); av.className = "avatar"; av.textContent = role === "user" ? "🧑" : "🎓"; av.setAttribute("aria-hidden", "true");
  const col = document.createElement("div"); col.className = "bubble-col";
  const b = document.createElement("div"); b.className = "bubble" + (role === "user" ? "" : " md");
  if (role === "user") b.textContent = text; else b.innerHTML = renderMd(text);
  col.append(b); row.append(av, col); el.wrap.append(row);
  if (role !== "user" && (extra.nguon || extra.log_id || extra.ttft)) col.append(metaRow(extra));
  return { row, col, bubble: b };
}

function metaRow({ nguon = [], log_id = null, ttft = 0, rating = null }) {
  const m = document.createElement("div"); m.className = "meta-row";
  nguon.forEach((d, i) => {
    const ok = /^https?:\/\//.test(d.url);
    const a = document.createElement(ok ? "a" : "span"); a.className = "src";
    if (ok) { a.href = d.url; a.target = "_blank"; a.rel = "noopener noreferrer"; }
    const n = document.createElement("b"); n.textContent = `[${i + 1}]`;
    const s = document.createElement("span"); s.textContent = d.doc_title; s.title = `${d.doc_title} › ${d.heading}`;
    a.append(n, s); m.append(a);
  });
  if (ttft > 0) { const t = document.createElement("span"); t.textContent = `⏱ ${ttft}s`; t.title = "Thời gian đến chữ đầu tiên"; m.append(t); }
  if (log_id) {
    const fb = document.createElement("span"); fb.className = "fb";
    const msg = document.createElement("span"); msg.className = "fb-msg"; msg.setAttribute("aria-live", "polite");
    const nut = {};
    const chon = (val, thongBao) => {                       // tô sáng NGAY nút đã chọn, làm mờ nút kia, hiện lời nhắn
      Object.entries(nut).forEach(([v, b]) => { b.classList.toggle("on", Number(v) === val); b.setAttribute("aria-pressed", Number(v) === val ? "true" : "false"); });
      fb.classList.add("da-chon");
      msg.textContent = thongBao;
    };
    const boChon = () => { Object.values(nut).forEach(b => { b.classList.remove("on"); b.setAttribute("aria-pressed", "false"); }); fb.classList.remove("da-chon"); };
    [["👍", 1, "up", "Câu trả lời hữu ích"], ["👎", -1, "down", "Câu trả lời chưa đúng"]].forEach(([ic, val, lop, label]) => {
      const bt = document.createElement("button"); bt.type = "button"; bt.className = lop; bt.textContent = ic; bt.title = label; bt.setAttribute("aria-label", label);
      bt.setAttribute("aria-pressed", "false");
      nut[val] = bt;
      bt.onclick = async () => {
        if (fb.classList.contains("da-chon")) return;
        chon(val, "Đang gửi…");                              // tô sáng ngay, không đợi máy chủ
        try {
          const r = await api("/api/feedback", { method: "POST", body: JSON.stringify({ log_id, rating: val }) });
          if (r.ok) msg.textContent = val === 1 ? "Bạn đã chọn: hữu ích. Cảm ơn bạn!" : "Bạn đã chọn: chưa đúng. Cảm ơn, mình sẽ ghi nhận để cải thiện.";
          else msg.textContent = "Câu này đã được đánh giá trước đó.";
        } catch (e) { boChon(); msg.textContent = "Chưa gửi được: " + e.message; }
      };
      fb.append(bt);
    });
    fb.append(msg);
    if (rating === 1 || rating === -1) chon(rating, rating === 1 ? "Bạn đã đánh giá: hữu ích" : "Bạn đã đánh giá: chưa đúng");
    m.append(fb);
  }
  return m;
}

function showWelcome() {
  el.wrap.innerHTML = "";
  const w = document.createElement("div"); w.className = "welcome";
  w.innerHTML = `<div class="big" aria-hidden="true">🎓</div><h2>Xin chào! Mình có thể giúp gì cho bạn?</h2>
    <p>Hỏi về quy chế, học phí, học bổng, nội quy hoặc tra lịch học, lịch thi theo lớp.</p><div class="suggest"></div>`;
  const box = w.querySelector(".suggest");
  GOI_Y.forEach(([ten, cau]) => {
    const q = cau || (lop ? `Lịch học hôm nay của lớp ${lop}` : "Lịch học hôm nay của lớp CĐ CNTT 24AI");
    const b = document.createElement("button"); b.type = "button";
    b.innerHTML = `<b></b><small></small>`; b.firstChild.textContent = ten; b.lastChild.textContent = q;
    b.onclick = () => guiCauHoi(q);
    box.append(b);
  });
  el.wrap.append(w);
}

function cuonXuong() { el.chat.scrollTop = el.chat.scrollHeight; }

// ---------------------------------------------------------------- danh sách hội thoại
async function taiDanhSach() {
  let ds = [];
  try { ds = await api("/api/conversations"); } catch { /* server chưa sẵn sàng */ }
  el.list.innerHTML = "";
  if (!ds.length) { el.list.innerHTML = '<div class="empty-note">Chưa có cuộc trò chuyện nào.</div>'; return; }
  ds.forEach(c => {
    const b = document.createElement("button"); b.className = "conv" + (c.id === convId ? " active" : ""); b.type = "button";
    const s = document.createElement("span"); s.textContent = c.title; s.title = c.title;
    const x = document.createElement("button"); x.className = "del"; x.type = "button"; x.textContent = "✕"; x.title = "Xóa"; x.setAttribute("aria-label", "Xóa cuộc trò chuyện");
    x.onclick = async ev => { ev.stopPropagation(); if (!confirm("Xóa cuộc trò chuyện này?")) return;
      await api("/api/conversations/" + c.id, { method: "DELETE" }); if (c.id === convId) moiCuocTroChuyen(); else taiDanhSach(); };
    b.append(s, x); b.onclick = () => moCuocTroChuyen(c.id); el.list.append(b);
  });
}

async function moCuocTroChuyen(id) {
  if (busy) return;
  try {
    const d = await api("/api/conversations/" + id);
    convId = id; el.title.textContent = d.conversation.title; el.wrap.innerHTML = "";
    if (d.conversation.lop && !lop) { lop = d.conversation.lop; el.lopInput.value = lop; capNhatChipLop(); }
    d.messages.forEach(m => addMsg(m.role, m.content, m.role === "assistant" ? { nguon: m.nguon, log_id: m.log_id, ttft: m.ttft, rating: m.rating } : {}));
    cuonXuong(); dongMenu(); taiDanhSach();
  } catch { moiCuocTroChuyen(); }
}

function moiCuocTroChuyen() {
  if (busy) return;
  convId = null; el.title.textContent = "Cuộc trò chuyện mới"; showWelcome(); taiDanhSach(); dongMenu(); el.input.focus();
}

// ---------------------------------------------------------------- gửi câu hỏi và nhận streaming
async function guiCauHoi(text) {
  text = (text || "").trim();
  if (!text || busy) return;
  busy = true; el.send.disabled = true;
  el.wrap.querySelector(".welcome")?.remove();
  addMsg("user", text); cuonXuong();
  el.input.value = ""; autoGrow();

  const bot = addMsg("bot", "");
  bot.bubble.innerHTML = '<span class="typing" aria-label="Đang trả lời"><i></i><i></i><i></i></span>';
  let full = "", pending = false;
  const veLai = () => { pending = false; bot.bubble.innerHTML = renderMd(full); cuonXuong(); };

  try {
    const res = await fetch("/api/chat", { method: "POST", headers: { "Content-Type": "application/json", "X-Client-ID": clientId },
      body: JSON.stringify({ conversation_id: convId, message: text, lop, hk }) });
    if (!res.ok) { let m = "Có lỗi xảy ra."; try { m = (await res.json()).detail || m; } catch {} throw new Error(m); }

    const reader = res.body.getReader(), dec = new TextDecoder();
    let buf = "", done = null;
    for (;;) {
      const { value, done: ketThuc } = await reader.read();
      if (ketThuc) break;
      buf += dec.decode(value, { stream: true });
      let i;
      while ((i = buf.indexOf("\n\n")) >= 0) {                 // mỗi sự kiện kết thúc bằng một dòng trống
        const line = buf.slice(0, i).trim(); buf = buf.slice(i + 2);
        if (!line.startsWith("data:")) continue;
        const ev = JSON.parse(line.slice(5));
        if (ev.type === "meta") convId = ev.conversation_id;
        else if (ev.type === "text") { full += ev.t; if (!pending) { pending = true; requestAnimationFrame(veLai); } }
        else if (ev.type === "done") done = ev;
      }
    }
    veLai();
    if (done) bot.col.append(metaRow(done));
  } catch (e) {
    bot.bubble.innerHTML = ""; const s = document.createElement("span"); s.className = "err"; s.textContent = "⚠ " + e.message; bot.bubble.append(s);
  } finally {
    busy = false; el.send.disabled = !el.input.value.trim(); cuonXuong(); taiDanhSach();
    if (convId && el.title.textContent === "Cuộc trò chuyện mới") el.title.textContent = text.slice(0, 60);
    el.input.focus();
  }
}

// ---------------------------------------------------------------- sự kiện giao diện
function autoGrow() { el.input.style.height = "auto"; el.input.style.height = Math.min(el.input.scrollHeight, 160) + "px"; el.send.disabled = busy || !el.input.value.trim(); }
el.input.addEventListener("input", autoGrow);
el.input.addEventListener("keydown", e => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); el.form.requestSubmit(); } });
el.form.addEventListener("submit", e => { e.preventDefault(); guiCauHoi(el.input.value); });
$("btnNew").onclick = moiCuocTroChuyen;

function moMenu() { el.sidebar.classList.add("open"); el.scrim.classList.add("show"); }
function dongMenu() { el.sidebar.classList.remove("open"); el.scrim.classList.remove("show"); }
$("btnMenu").onclick = moMenu; el.scrim.onclick = dongMenu;

$("btnTheme").onclick = () => {
  const root = document.documentElement, toi = (root.dataset.theme || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light")) === "dark";
  root.dataset.theme = toi ? "light" : "dark"; store.set("ct_theme", root.dataset.theme);
};
if (store.get("ct_theme")) document.documentElement.dataset.theme = store.get("ct_theme");

function capNhatChipLop() { el.lopChip.hidden = !lop; el.lopChip.textContent = "Lớp: " + lop; }
el.lopInput.value = lop; capNhatChipLop();
el.lopInput.addEventListener("change", () => { lop = el.lopInput.value.trim(); store.set("ct_lop", lop); capNhatChipLop(); if (!convId) showWelcome(); });

// học kỳ + thông tin dữ liệu
$("hkSelect").value = String(hk);
$("hkSelect").addEventListener("change", () => { hk = parseInt($("hkSelect").value, 10) || 0; store.set("ct_hk", String(hk)); });
fetch("/api/info").then(r => r.json()).then(i => {
  const nap = i.nap_luc ? ` · cập nhật ${i.nap_luc}` : "";
  $("dataInfo").textContent = `Dữ liệu lịch: năm học ${i.nam_hoc}, hiện là học kỳ ${i.hoc_ky_hien_tai}${nap}.`;
}).catch(() => { $("dataInfo").textContent = ""; });

// ---------------------------------------------------------------- khởi động
(async function init() {
  fetch("/api/lop").then(r => r.json()).then(ds => { $("lopOptions").innerHTML = ds.map(l => `<option value="${l.replace(/"/g, "&quot;")}">`).join(""); }).catch(() => {});
  showWelcome(); autoGrow();
  const ds = await api("/api/conversations").catch(() => []);
  if (ds.length) moCuocTroChuyen(ds[0].id); else taiDanhSach();      // mở lại cuộc trò chuyện gần nhất
})();

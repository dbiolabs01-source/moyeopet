// 모여펫 서버 연결(수파베이스): 회원·후기·사장님 정보·사진.
// 손님 화면(index.html)과 관리자 앱(admin/)이 같이 쓴다. 공개 키만 쓰고, 누가 무엇을 할 수 있는지는 서버의 행 단위 규칙이 지킨다.
(function () {
  const A = window.APP || {};
  // 손님 화면(/)과 사장님 앱(/admin/) 어디서 열어도 같은 방침 페이지를 가리키게, 이 파일 위치를 기준으로 주소를 만든다
  const PRIV = (() => { try { return new URL("../privacy.html", document.currentScript.src).href; } catch (e) { return "privacy.html"; } })();
  const sb = (window.supabase && A.supabaseUrl && A.supabaseKey)
    ? window.supabase.createClient(A.supabaseUrl, A.supabaseKey, { auth: { persistSession: true, autoRefreshToken: true } })
    : null;
  const esc = s => String(s == null ? "" : s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  // ---- 오류를 손님이 알아듣는 말로
  const ERR = {
    invalid_credentials: "이메일이나 비밀번호가 맞지 않아요",
    user_already_exists: "이미 가입된 이메일이에요. 로그인해 주세요",
    email_exists: "이미 가입된 이메일이에요. 로그인해 주세요",
    weak_password: "비밀번호를 6자 이상으로 만들어 주세요",
    email_address_invalid: "이메일 주소를 다시 확인해 주세요",
    validation_failed: "입력한 내용을 다시 확인해 주세요",
    email_address_not_authorized: "지금은 가입을 받을 준비 중이에요. 조금만 기다려 주세요",
    over_email_send_rate_limit: "잠시 뒤에 다시 시도해 주세요",
    over_request_rate_limit: "잠시 뒤에 다시 시도해 주세요",
    signup_disabled: "지금은 가입을 받지 않아요",
    email_not_confirmed: "이메일 확인이 아직 안 됐어요. 메일함을 확인해 주세요",
    "42501": "권한이 없어요. 다시 로그인해 주세요",
    "23514": "입력한 내용을 다시 확인해 주세요",
    "23505": "이미 등록돼 있어요",
  };
  function say(e) {
    if (!e) return "잠시 뒤에 다시 시도해 주세요";
    const m = String(e.message || e);
    if (e.code && ERR[e.code]) return ERR[e.code];
    if (/[가-힣]/.test(m)) return m;
    if (/Failed to fetch|NetworkError|Load failed|network/i.test(m)) return "인터넷 연결을 확인해 주세요";
    if (/Invalid login credentials/i.test(m)) return ERR.invalid_credentials;
    if (/row-level security|permission denied/i.test(m)) return ERR["42501"];
    if (/payload too large|exceeded the maximum allowed size/i.test(m)) return "사진이 너무 커요. 다른 사진으로 올려 주세요";
    return "잠시 뒤에 다시 시도해 주세요";
  }

  // ---- 가려진 주소: 공공데이터는 집에서 하는 가게 등의 번지를 *로 가린다 → 동네 이름만 보여 준다
  const masked = p => !!(p && p.addr && p.addr.includes("*"));
  const AREA = /(시|군|구|읍|면|동|가|리)$/, DONG = /(동|가|리|읍|면)$/;
  function area(p) {
    const a = (p.addr || "").replace(/\s+/g, " ").trim();
    const toks = [];
    for (const t of a.replace(/\(.*$/, "").split(",")[0].trim().split(" ").slice(1)) {
      if (!t || t.includes("*") || /^\d/.test(t)) break;   // 번지·건물 번호(***-**, 101동)부터는 동네 이름이 아니다
      if (AREA.test(t)) toks.push(t);
    }
    let depth = 0, from = 0, last = "";   // 도로명 주소 끝 괄호(바깥쪽)의 법정동: "(역삼동, ○○빌딩)", "(망원동, 삼성캐슬(B동))"
    for (let i = 0; i < a.length; i++) {
      if (a[i] === "(") { if (depth++ === 0) from = i + 1; }
      else if (a[i] === ")" && depth > 0 && --depth === 0) last = a.slice(from, i);
    }
    const par = last.split(",")[0].trim().split(" ")[0].replace(/\*.*$/, "");   // "모현동*가" → "모현동"
    if (par && !/^\d/.test(par) && DONG.test(par) && !toks.includes(par)) toks.push(par);
    return toks.slice(-3).join(" ") || a.split(" ")[0];
  }
  const road = p => ((p.addr || "").replace(/\(.*$/, "").split(",")[0].split(/\s+/).find(t => /(로|길)$/.test(t) && !t.includes("*")) || "");
  const hasDong = a => DONG.test(a.split(" ").pop());
  // 가게 화면·지도: "강남구 역삼동 근처" (동 이름이 없으면 길 이름까지)
  const addrText = p => { if (!masked(p)) return p.addr || "";
    const a = area(p), r = road(p); return (hasDong(a) || !r ? a : a + " " + r) + " 근처"; };
  // 목록 한 줄: "역삼동"
  const near = p => { const a = area(p), last = a.split(" ").pop(), r = road(p); return hasDong(a) || !r ? last : last + " " + r; };

  // ---- 날짜는 한국 시간으로 "2026.12.11"
  const ymd = t => { const d = new Date(new Date(t).getTime() + 9 * 3600e3); return isNaN(d) ? "" : d.toISOString().slice(0, 10).replace(/-/g, "."); };

  // ---- 한 가게가 허가를 여러 개 가진 경우(병원+미용 등) 후기·사장님 정보는 묶음의 대표 번호 하나에 모으고, 읽을 때는 묶음 전체에서 읽는다
  const sids = p => (p && Array.isArray(p.ids) && p.ids.length) ? p.ids : [p.id];
  const sid = p => sids(p)[0];

  // ---- 지금 로그인한 사람 (별명·대표 여부)
  let cache = null;
  async function current(force) {
    if (!sb) return null;
    const { data } = await sb.auth.getSession();
    const s = data && data.session;
    if (!s) { cache = null; return null; }
    if (cache && cache.user.id === s.user.id && !force) return cache;
    const { data: p } = await sb.from("profiles").select("id,nickname,role").eq("id", s.user.id).maybeSingle();
    cache = { user: s.user, profile: p || { id: s.user.id, nickname: "반려인", role: "member" } };
    cache.admin = cache.profile.role === "admin";
    return cache;
  }
  const subs = [];
  if (sb) sb.auth.onAuthStateChange(ev => {
    if (ev === "SIGNED_OUT") cache = null;
    setTimeout(() => subs.forEach(f => { try { f(ev); } catch (e) { /* 화면 하나가 실패해도 나머지는 돈다 */ } }), 0);
  });

  // ---- 화면 아래에서 올라오는 창 (로그인 등)
  let cssOn = false;
  function css() {
    if (cssOn) return; cssOn = true;
    document.head.appendChild(Object.assign(document.createElement("style"), { textContent: `
      .mp-dim{position:fixed;inset:0;z-index:200;background:rgba(20,22,30,.45);display:flex;align-items:flex-end;justify-content:center}
      .mp-sheet{width:100%;max-width:480px;max-height:92vh;overflow:auto;background:#fff;border-radius:24px 24px 0 0;padding:20px 18px calc(22px + env(safe-area-inset-bottom));box-shadow:0 -6px 30px rgba(0,0,0,.18)}
      .mp-sheet h3{margin:0 0 4px;font-size:19px;letter-spacing:-.3px}
      .mp-sub{margin:0 0 14px;color:#56655E;font-size:13px;line-height:1.5}
      .mp-tabs{display:flex;gap:6px;margin-bottom:12px}
      .mp-tabs button{flex:1;padding:10px;border:0;border-radius:12px;background:#ECF2EE;font:inherit;font-size:14px;font-weight:700;color:#56655E;cursor:pointer}
      .mp-tabs button.on{background:#0F4D3A;color:#fff}
      [hidden]{display:none!important}
      .mp-in{display:block;width:100%;margin:0 0 8px;padding:13px 14px;border:2px solid #CFE0D7;border-radius:14px;font:inherit;font-size:16px;background:#fff;outline:none;box-sizing:border-box}
      .mp-in:focus{border-color:#0F4D3A}
      .mp-go{width:100%;margin-top:4px;padding:14px;border:0;border-radius:14px;background:#13201A;color:#fff;font:inherit;font-size:15px;font-weight:700;cursor:pointer}
      .mp-go:disabled{opacity:.5}
      .mp-msg{min-height:18px;margin:8px 2px 0;font-size:13px;color:#B3261E;line-height:1.5}
      .mp-x{float:right;border:0;background:none;font-size:24px;color:#98a2b3;cursor:pointer;line-height:1;padding:0 2px}
      .mp-fine{margin-top:10px;font-size:12px;color:#56655E;line-height:1.6}
      .mp-fine a{color:#56655E;font-weight:700}
      .mp-row{display:flex;justify-content:space-between;gap:10px;margin-top:12px}
      .mp-lk{border:0;background:none;font:inherit;font-size:13px;color:#56655E;text-decoration:underline;cursor:pointer;padding:6px 2px}
      .mp-lk:disabled{opacity:.5}
      .mp-view{position:fixed;inset:0;z-index:210;background:rgba(0,0,0,.9);display:flex;align-items:center;justify-content:center}
      .mp-view img{max-width:100%;max-height:88vh;object-fit:contain}
      .mp-vx{position:absolute;top:calc(10px + env(safe-area-inset-top));right:14px;border:0;background:rgba(255,255,255,.15);color:#fff;font-size:22px;width:40px;height:40px;border-radius:50%;cursor:pointer}
      .mp-vn{position:absolute;bottom:calc(18px + env(safe-area-inset-bottom));left:0;right:0;text-align:center;color:#fff;font-size:13px}` }));
  }
  function sheet(inner, onClose) {
    css();
    const dim = document.createElement("div"); dim.className = "mp-dim";
    dim.innerHTML = `<div class="mp-sheet" role="dialog" aria-modal="true">${inner}</div>`;
    document.body.appendChild(dim);
    let shut = false;
    const close = () => { if (shut) return; shut = true; dim.remove(); onClose && onClose(); };
    dim.addEventListener("click", e => { if (e.target === dim) close(); });
    return { el: dim.firstElementChild, close };
  }

  // ---- 로그인·가입 (이메일 + 비밀번호). 끝나면 로그인한 사람, 닫으면 null
  function login(reason) {
    return new Promise(resolve => {
      if (!sb) { alert("지금은 서버에 연결할 수 없어요. 잠시 뒤에 다시 시도해 주세요."); return resolve(null); }
      let mode = "in", result = null;
      const s = sheet(`<button class="mp-x" aria-label="닫기">×</button><h3>${esc(A.name || "모여펫")} 로그인</h3>
        <p class="mp-sub">${esc(reason || "로그인하면 후기를 쓰고 내 가게를 관리할 수 있어요")}</p>
        <div class="mp-tabs"><button data-m="in" class="on">로그인</button><button data-m="up">처음이에요 (가입)</button></div>
        <input class="mp-in" id="mp-email" type="email" inputmode="email" autocomplete="email" placeholder="이메일">
        <input class="mp-in" id="mp-pw" type="password" autocomplete="current-password" placeholder="비밀번호 (6자 이상)">
        <input class="mp-in" id="mp-nick" maxlength="20" autocomplete="nickname" placeholder="별명 (후기에 이 이름이 보여요)" hidden>
        <button class="mp-go" id="mp-go">로그인</button><div class="mp-msg" id="mp-msg" role="status"></div>
        <button class="mp-lk" id="mp-forgot" type="button">비밀번호를 잊었어요</button>
        <div class="mp-fine">가입하면 별명과 내가 쓴 후기가 다른 손님에게 보여요. 이메일은 보이지 않아요. 만 14세 이상만 가입할 수 있어요. <a href="${esc(PRIV)}" target="_blank" rel="noopener">개인정보 처리방침</a></div>`,
        () => resolve(result));
      const q = id => s.el.querySelector("#" + id), msg = (t, ok) => { q("mp-msg").style.color = ok ? "#1d7a4a" : ""; q("mp-msg").textContent = t; };
      s.el.querySelector(".mp-x").onclick = s.close;
      q("mp-forgot").onclick = () => msg(A.contact ? "비밀번호를 잊었다면 운영자에게 알려 주세요: " + A.contact : "비밀번호 찾기는 아직 준비 중이에요. 조금만 기다려 주세요.");
      s.el.querySelector(".mp-tabs").onclick = e => {
        const b = e.target.closest("button"); if (!b) return; mode = b.dataset.m;
        s.el.querySelectorAll(".mp-tabs button").forEach(x => x.classList.toggle("on", x === b));
        q("mp-nick").hidden = mode !== "up"; q("mp-forgot").hidden = mode === "up"; q("mp-go").textContent = mode === "up" ? "가입하기" : "로그인";
        q("mp-pw").autocomplete = mode === "up" ? "new-password" : "current-password"; msg("");
      };
      const go = async () => {
        const email = q("mp-email").value.trim(), pw = q("mp-pw").value, nick = q("mp-nick").value.trim();
        if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return msg("이메일 주소를 다시 확인해 주세요");
        if (pw.length < 6) return msg("비밀번호를 6자 이상으로 적어 주세요");
        if (mode === "up" && !nick) return msg("별명을 적어 주세요");
        q("mp-go").disabled = true; msg("");
        try {
          if (mode === "up") {
            const { data, error } = await sb.auth.signUp({ email, password: pw, options: { data: { nickname: nick } } });
            if (error) throw error;
            if (!data.session) { q("mp-go").disabled = false; return msg("가입 확인 메일을 보냈어요. 메일의 링크를 누른 뒤 여기서 로그인해 주세요.", true); }
          } else {
            const { error } = await sb.auth.signInWithPassword({ email, password: pw });
            if (error) throw error;
          }
          result = await current(true);
          s.close();
        } catch (e) { msg(say(e)); q("mp-go").disabled = false; }
      };
      q("mp-go").onclick = go;
      s.el.addEventListener("keydown", e => { if (e.key === "Enter" && e.target.tagName === "INPUT") go(); });
      setTimeout(() => q("mp-email").focus(), 60);
    });
  }
  async function logout() { if (sb) await sb.auth.signOut(); cache = null; }

  // ---- 내 정보: 별명 바꾸기 · 로그아웃 · 탈퇴. 닫으면 끝난다
  async function account() {
    const u = await current(true);
    if (!u) return login();
    return new Promise(resolve => {
      const s = sheet(`<button class="mp-x" aria-label="닫기">×</button><h3>내 정보</h3>
        <p class="mp-sub">${esc(u.user.email || "")} 로 로그인했어요. 이메일은 다른 손님에게 보이지 않아요.</p>
        <input class="mp-in" id="mp-nick" maxlength="20" autocomplete="nickname" value="${esc(u.profile.nickname)}" placeholder="별명 (후기에 이 이름이 보여요)">
        <button class="mp-go" id="mp-save">별명 바꾸기</button><div class="mp-msg" id="mp-msg" role="status"></div>
        <div class="mp-row"><button class="mp-lk" id="mp-out" type="button">로그아웃</button><button class="mp-lk" id="mp-del" type="button">회원 탈퇴</button></div>
        <div class="mp-fine"><a href="${esc(PRIV)}" target="_blank" rel="noopener">개인정보 처리방침</a></div>`,
        () => resolve());
      const q = id => s.el.querySelector("#" + id), msg = (t, ok) => { q("mp-msg").style.color = ok ? "#1d7a4a" : ""; q("mp-msg").textContent = t; };
      s.el.querySelector(".mp-x").onclick = s.close;
      q("mp-save").onclick = async () => {
        const nick = q("mp-nick").value.trim(); if (!nick) return msg("별명을 적어 주세요");
        q("mp-save").disabled = true;
        const { error } = await sb.from("profiles").update({ nickname: nick }).eq("id", u.user.id);
        q("mp-save").disabled = false;
        if (error) return msg(say(error));
        await current(true); msg("별명을 바꿨어요", true);
      };
      q("mp-out").onclick = async () => { await logout(); s.close(); };
      q("mp-del").onclick = async () => {
        if (!confirm("탈퇴하면 계정·별명, 내가 쓴 후기와 후기 사진, 사장님 신청과 사업자등록증 사진이 지워지고 되돌릴 수 없어요.\n내가 올린 가게 정보·가게 사진과 승인된 새 가게는 가게 정보라서 남아요.\n정말 탈퇴할까요?")) return;
        q("mp-del").disabled = true; msg("지우는 중…", true);
        try {
          const dir = "reviews/" + u.user.id;   // 후기 사진 먼저 지운다 (계정을 지우면 내 사진을 지울 권한도 없어진다). 못 지우면 탈퇴도 멈춘다
          for (let n = 0; n < 50; n++) {
            const { data: fl, error: le } = await sb.storage.from("photos").list(dir, { limit: 1000 });
            if (le) throw le;
            if (!fl || !fl.length) break;
            const { data: rm, error: re } = await sb.storage.from("photos").remove(fl.map(f => dir + "/" + f.name));
            if (re) throw re;
            if (!rm || !rm.length) throw new Error("후기 사진을 지우지 못했어요. 잠시 뒤에 다시 시도해 주세요");
          }
          const { error } = await sb.rpc("delete_me");
          if (error) throw error;
          await sb.functions.invoke("check-claim", { body: { sweep: true }, region: "ap-northeast-2" }).catch(() => {});   // 사업자등록증 사진 지우기 (못 지우면 매일 도는 청소가 지운다)
          await sb.auth.signOut({ scope: "local" }); cache = null;
          s.close(); alert("탈퇴했어요. 그동안 고마웠어요.");
        } catch (e) { msg(say(e)); q("mp-del").disabled = false; }
      };
    });
  }

  // ---- 사진: 올리기 전에 휴대폰 사진을 1280px JPG로 줄인다 (무료 저장 공간 아끼기)
  async function shrink(file, max = 1280) {
    let img;
    try { img = await createImageBitmap(file); } catch (e) { throw new Error("이 사진 형식은 올릴 수 없어요. JPG나 PNG로 올려 주세요"); }
    const k = Math.min(1, max / Math.max(img.width, img.height));
    const c = Object.assign(document.createElement("canvas"), { width: Math.round(img.width * k), height: Math.round(img.height * k) });
    c.getContext("2d").drawImage(img, 0, 0, c.width, c.height);
    const blob = await new Promise(r => c.toBlob(r, "image/jpeg", 0.82));
    if (!blob) throw new Error("사진을 줄이지 못했어요. 다른 사진으로 올려 주세요");
    return blob;
  }
  async function upload(file, folder, { bucket = "photos", max } = {}) {
    if (!sb) throw new Error("지금은 서버에 연결할 수 없어요");
    const blob = await shrink(file, max);
    const path = `${folder}/${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}.jpg`;
    const { error } = await sb.storage.from(bucket).upload(path, blob, { contentType: "image/jpeg", upsert: false });
    if (error) throw error;
    return path;
  }
  const photoUrl = p => `${A.supabaseUrl}/storage/v1/object/public/photos/${String(p).split("/").map(encodeURIComponent).join("/")}`;

  // ---- 사진 크게 보기 (누르면 다음 장, 바깥을 누르면 닫기)
  function viewer(urls, i = 0) {
    css();
    const d = document.createElement("div"); d.className = "mp-view";
    const show = () => { d.innerHTML = `<img src="${esc(urls[i])}" alt=""><button class="mp-vx" aria-label="닫기">×</button>${urls.length > 1 ? `<div class="mp-vn">${i + 1} / ${urls.length} · 사진을 누르면 다음 장</div>` : ""}`; };
    show();
    d.onclick = e => { if (e.target.tagName === "IMG" && urls.length > 1) { i = (i + 1) % urls.length; show(); } else d.remove(); };
    document.body.appendChild(d);
  }

  window.MP = { sb, esc, say, masked, area, road, addrText, near, ymd, sid, sids, current, login, logout, account, onAuth: f => subs.push(f), upload, photoUrl, sheet, viewer };
})();

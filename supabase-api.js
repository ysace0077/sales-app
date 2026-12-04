/* ============================================================================
 * supabase-api.js
 * index.html 이 호출하는 /api/* 요청을 Supabase(PostgREST) 로 연결하는 어댑터
 *  - 프로젝트: cepeweianvazyigbyyem
 *  - 테이블  : data_ACE, data_ESSA
 *  - index.html 의 <head> 에서 Chart.js 다음에 로드되어야 합니다.
 *  - 되돌리려면 index.html 에서 <script src="supabase-api.js"> 한 줄만 지우면 됩니다.
 * ========================================================================== */
(function () {
  'use strict';

  const SB_URL = 'https://cepeweianvazyigbyyem.supabase.co';
  const SB_KEY = 'sb_publishable_X5bodaX40BE2v6oNyygwQg_6pKqFc-7';
  const TABLE = { ACE: 'data_ACE', ESSA: 'data_ESSA' };
  const PREFIX = { ACE: 'A', ESSA: 'E' };
  const CACHE_MS = 30000;
  const _fetch = window.fetch.bind(window);

  const COLS = {
    ACE: new Set(['NO','판매일','요일','YEAR','MONTH','DAYS','고객명','지역1','지역2','지역3','상품명','타입','규격','등급','grade','색상','수량','고객CT','건수','분류','분류2','구매용도','웨딩멤버스','출고_방법','정상가','할인가','D_C','카드','현금','지역상품권','카드형상품권','QR결제','잔금','현금증빙','현금영수증','세금계산서','출고가','공급가','배송비','카드수수료','사은품비','M_G','M_G율_정상가','M_G율_할인가','배송일','판매자','웨딩등록','섬섬페이','방수커버','베개속통','차렵이불','통합_차렵','통합_호텔','웨딩사은품','디퓨져','온열패드','출고_유무','합계','연락처','년간_주차','D_MONTH','딜리버리_텀']),
    ESSA: new Set(['NO','판매일','요일','YEAR','MONTH','DAYS','고객명','지역1','지역2','지역3','상품명','규격','스툴옵션','헤드레스트_허그쿠션','소재','소재타입','색상','수량','고객CT','건수','구매용도','연령대','출고','정상가','할인가','D_C','카드','현금','지역상품권','카드형상품권','QR결제','잔금','사은품비','M_G','배송일','판매자','섬섬페이','네이버페이','A_S_접수','연락처','년간_주차','패브릭쿠션','기타','합계'])
  };
  // 숫자형 컬럼 (두 테이블 합집합)
  const NUM = new Set(['YEAR','MONTH','DAYS','수량','고객CT','건수','정상가','할인가','D_C','카드','현금','지역상품권','카드형상품권','QR결제','잔금','현금영수증','세금계산서','출고가','공급가','배송비','카드수수료','사은품비','M_G','M_G율_정상가','M_G율_할인가','방수커버','베개속통','차렵이불','통합_차렵','웨딩사은품','디퓨져','온열패드','출고_유무','합계','년간_주차','D_MONTH','딜리버리_텀','패브릭쿠션']);
  const GIFTS = ['방수커버','베개속통','차렵이불','통합_차렵','통합_호텔','웨딩사은품','디퓨져','온열패드'];

  // ── 공통 유틸 ──────────────────────────────────────────────────────────────
  const num = v => { const n = Number(v); return isFinite(n) ? n : 0; };
  const sum = (rows, c) => rows.reduce((t, r) => t + num(r[c]), 0);
  const round2 = x => Math.round(x * 100) / 100;
  const enc = encodeURIComponent;
  const noNum = r => parseInt(String(r.NO || '').replace(/\D/g, ''), 10) || 0;
  const uniq = (rows, c) => [...new Set(rows.map(r => String(r[c] == null ? '' : r[c]).trim()).filter(Boolean))].sort((a, b) => a.localeCompare(b, 'ko'));
  const todayKST = () => new Date(Date.now() + 9 * 3600 * 1000).toISOString().slice(0, 10);

  async function rest(path, opts = {}) {
    const res = await _fetch(SB_URL + '/rest/v1/' + path, {
      ...opts,
      headers: { apikey: SB_KEY, 'Content-Type': 'application/json', ...(opts.headers || {}) }
    });
    if (!res.ok) {
      let msg = res.status + ' ' + res.statusText;
      try { const j = await res.json(); msg = j.message || j.hint || JSON.stringify(j); } catch (e) {}
      throw new Error(msg);
    }
    const txt = await res.text();
    return txt ? JSON.parse(txt) : null;
  }

  // ── 전체 테이블 캐시 (30초) ────────────────────────────────────────────────
  const cache = {};
  async function fetchAllRows(store) {
    const t = enc(TABLE[store]);
    const size = 1000;
    const out = [];
    for (let from = 0; ; from += size) {
      const part = await rest(`${t}?select=*&order=NO.asc&limit=${size}&offset=${from}`);
      out.push(...part);
      if (part.length < size) break;
    }
    return out;
  }
  function getAll(store, force) {
    const c = cache[store];
    if (!force && c && Date.now() - c.t < CACHE_MS) return c.p;
    const p = fetchAllRows(store);
    cache[store] = { t: Date.now(), p };
    p.catch(() => { if (cache[store] && cache[store].p === p) delete cache[store]; });
    return p;
  }
  const invalidate = store => { delete cache[store]; };

  // ── 필드명 변환 (DB ↔ 화면) ────────────────────────────────────────────────
  function toUI(r) {
    const o = { ...r };
    o['D.C%'] = r.D_C;
    o['M/G'] = r.M_G;
    o['M/G율\n(할인가)'] = r.M_G율_할인가;
    o['M/G율\n(정상가)'] = r.M_G율_정상가;
    o['출고 방법'] = r.출고_방법;
    return o;
  }
  const RENAME_IN = { '출고방법': '출고_방법', '출고 방법': '출고_방법', 'MG': 'M_G', 'M/G': 'M_G', 'D.C%': 'D_C' };
  function mapIn(body) {
    const o = {};
    Object.entries(body || {}).forEach(([k, v]) => { o[RENAME_IN[k] || k] = v; });
    return o;
  }
  function clean(store, o) {
    const out = {};
    Object.entries(o).forEach(([k, v]) => {
      if (!COLS[store].has(k)) return;
      if (v === '' || v === undefined || v === null) { out[k] = null; return; }
      if (NUM.has(k)) {
        const n = Number(String(v).replace(/,/g, ''));
        out[k] = isFinite(n) ? n : null;
      } else out[k] = String(v);
    });
    return out;
  }
  function fixDelivery(row) {
    if (typeof row.배송일 === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(row.배송일)) row.배송일 += ' 00:00:00';
  }

  // ── 파생 컬럼 계산 (기존 DB 데이터의 규칙과 동일) ───────────────────────────
  function derive(store, r, isCreate) {
    const d = {};
    const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(r.판매일 || '');
    if (m) {
      const y = +m[1], mo = +m[2], da = +m[3];
      const dt = Date.UTC(y, mo - 1, da);
      const jan = Date.UTC(y, 0, 1);
      d.요일 = '일월화수목금토'[new Date(dt).getUTCDay()];
      d.YEAR = y; d.MONTH = mo; d.DAYS = da;
      d.년간_주차 = Math.ceil(((dt - jan) / 86400000 + new Date(jan).getUTCDay() + 1) / 7);
      if (store === 'ACE') {
        const dm = /^(\d{4})-(\d{2})-(\d{2})/.exec(r.배송일 || '');
        if (dm) {
          d.D_MONTH = +dm[2];
          d.딜리버리_텀 = Math.round((Date.UTC(+dm[1], +dm[2] - 1, +dm[3]) - dt) / 86400000);
        }
      }
    }
    if (r.정상가 && r.할인가 != null) d.D_C = (r.할인가 - r.정상가) / r.정상가;

    if (store === 'ACE') {
      let gift = num(r.사은품비), fee = num(r.카드수수료);
      if (isCreate) {
        gift = GIFTS.reduce((t, g) => t + num(r[g]), 0);
        fee = Math.round(num(r.카드) * 0.02);   // 기존 데이터: 카드수수료 = 카드결제액 × 2%
        d.사은품비 = gift; d.합계 = gift; d.카드수수료 = fee;
      }
      if (r.할인가 != null && r.출고가 != null) {
        const mg = num(r.할인가) - num(r.출고가) - num(r.배송비) - fee - gift;
        d.M_G = mg;
        if (r.정상가) d.M_G율_정상가 = mg / r.정상가;
        if (r.할인가) d.M_G율_할인가 = mg / r.할인가;
      }
    } else if (isCreate && r.사은품비 == null) {
      d.사은품비 = 0;
    }
    return d;
  }

  // 같은 고객 + 같은 판매일 → 고객CT / 건수(=1/고객CT) 재계산
  async function regroup(store, name, date) {
    if (!name || !date) return;
    const t = enc(TABLE[store]);
    const filter = `${enc('고객명')}=eq.${enc(name)}&${enc('판매일')}=eq.${enc(date)}`;
    const rows = await rest(`${t}?select=NO&${filter}`);
    if (!rows || !rows.length) return;
    await rest(`${t}?${filter}`, {
      method: 'PATCH',
      headers: { Prefer: 'return=minimal' },
      body: JSON.stringify({ 고객CT: rows.length, 건수: 1 / rows.length })
    });
  }

  // ── 필터 / 정렬 ───────────────────────────────────────────────────────────
  function filt(rows, p) {
    return rows.filter(r => {
      if (p.year && Number(r.YEAR) !== Number(p.year)) return false;
      if (p.month && Number(r.MONTH) !== Number(p.month)) return false;
      if (p.seller && r.판매자 !== p.seller) return false;
      if (p.purpose && r.구매용도 !== p.purpose) return false;
      return true;
    });
  }
  const sortDesc = rows => [...rows].sort((a, b) => (b.판매일 || '').localeCompare(a.판매일 || '') || noNum(b) - noNum(a));

  // ── 엔드포인트 구현 ───────────────────────────────────────────────────────
  async function apiList(store, q) {
    let rows = filt(await getAll(store), q);
    if (q.search) {
      const s = q.search.trim().toLowerCase();
      rows = rows.filter(r => ['고객명', '상품명', '판매자'].some(k => String(r[k] || '').toLowerCase().includes(s)));
    }
    rows = sortDesc(rows);
    const size = Number(q.size) || 50, page = Number(q.page) || 1;
    return {
      total: rows.length,
      data: rows.slice((page - 1) * size, page * size).map(toUI),
      stats: { cnt: rows.length, total_sale: sum(rows, '할인가'), total_mg: sum(rows, 'M_G') }
    };
  }

  async function apiCreate(store, body) {
    const all = await getAll(store, true);
    const max = all.reduce((m, r) => Math.max(m, noNum(r)), 0);
    const NO = PREFIX[store] + (max + 1);
    const row = clean(store, mapIn(body));
    row.NO = NO;
    if (!row.판매일) row.판매일 = todayKST();
    fixDelivery(row);
    Object.assign(row, derive(store, row, true));
    row.고객CT = 1; row.건수 = 1;
    await rest(enc(TABLE[store]), { method: 'POST', headers: { Prefer: 'return=minimal' }, body: JSON.stringify(row) });
    await regroup(store, row.고객명, row.판매일);
    invalidate(store);
    return { ok: true, NO };
  }

  async function apiGet(store, no) {
    const rows = await rest(`${enc(TABLE[store])}?NO=eq.${enc(no)}`);
    return rows && rows[0] ? toUI(rows[0]) : {};
  }

  async function apiUpdate(store, no, body) {
    const t = enc(TABLE[store]);
    const cur = ((await rest(`${t}?NO=eq.${enc(no)}`)) || [])[0];
    if (!cur) throw new Error('레코드를 찾을 수 없습니다: ' + no);
    const patch = clean(store, mapIn(body));
    delete patch.NO;
    fixDelivery(patch);
    const merged = { ...cur, ...patch };
    Object.assign(patch, derive(store, merged, false));
    await rest(`${t}?NO=eq.${enc(no)}`, { method: 'PATCH', headers: { Prefer: 'return=minimal' }, body: JSON.stringify(patch) });
    if (cur.고객명 !== merged.고객명 || cur.판매일 !== merged.판매일) await regroup(store, cur.고객명, cur.판매일);
    await regroup(store, merged.고객명, merged.판매일);
    invalidate(store);
    return { ok: true };
  }

  async function apiDelete(store, no) {
    const t = enc(TABLE[store]);
    const cur = ((await rest(`${t}?NO=eq.${enc(no)}`)) || [])[0];
    await rest(`${t}?NO=eq.${enc(no)}`, { method: 'DELETE', headers: { Prefer: 'return=minimal' } });
    if (cur) await regroup(store, cur.고객명, cur.판매일);
    invalidate(store);
    return { ok: true };
  }

  async function apiCalendar(store, q) {
    const rows = filt(await getAll(store), { year: q.year, month: q.month, seller: q.seller });
    return rows.map(r => ({ NO: r.NO, 판매일: r.판매일, 판매자: r.판매자, 고객명: r.고객명, 상품명: r.상품명, 할인가: r.할인가 }));
  }

  // 리포트
  function sets(all, q) {
    const base = { month: q.month, seller: q.seller, purpose: q.purpose };
    const year = q.year ? Number(q.year) : null;
    const prevYear = year ? (Number(q.prev_year) || year - 1) : null;
    return {
      cur: filt(all, { ...base, year }),
      prev: year ? filt(all, { ...base, year: prevYear }) : []
    };
  }
  const pct = (c, p) => (p > 0 ? Math.round((c - p) / p * 1000) / 10 : 0);

  async function apiReportStats(store, q) {
    const { cur, prev } = sets(await getAll(store), q);
    const calc = rows => {
      const sales = sum(rows, '할인가');
      const orders = sum(rows, '건수');
      const months = new Set(rows.map(r => r.MONTH)).size || 1;
      return { sales, monthly_avg: sales / months, orders, qty: sum(rows, '수량'), avg: orders ? sales / orders : 0 };
    };
    const c = calc(cur), p = calc(prev);
    const changes = {};
    Object.keys(c).forEach(k => { changes[k] = pct(c[k], p[k]); });
    return { current: c, prev: p, changes };
  }

  async function apiReportMonthly(store, q) {
    const { cur, prev } = sets(await getAll(store), q);
    const by = (rows, c) => {
      const a = Array(12).fill(0);
      rows.forEach(r => { const m = Number(r.MONTH); if (m >= 1 && m <= 12) a[m - 1] += num(r[c]); });
      return a.map(round2);
    };
    const col = q.agg_col || '할인가';
    const res = { months: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12], current: by(cur, col), prev: by(prev, col) };
    if (q.extra_col) { res.current2 = by(cur, q.extra_col); res.prev2 = by(prev, q.extra_col); }
    return res;
  }

  async function apiReportQuery(store, q, extra) {
    let { cur, prev } = sets(await getAll(store), q);
    if (extra && q.filter_col && q.filter_vals) {
      const vals = q.filter_vals.split(',');
      cur = cur.filter(r => vals.includes(r[q.filter_col]));
      prev = prev.filter(r => vals.includes(r[q.filter_col]));
    }
    const g = q.group_col, c = q.agg_col || '할인가';
    const agg = rows => {
      const m = new Map();
      rows.forEach(r => {
        const k = String(r[g] == null ? '' : r[g]).trim();
        if (k) m.set(k, (m.get(k) || 0) + num(r[c]));
      });
      return m;
    };
    const cm = agg(cur), pm = agg(prev);
    const labels = [...cm.entries()].sort((a, b) => b[1] - a[1]).slice(0, Number(q.limit) || 15).map(e => e[0]);
    return { labels, current: labels.map(l => round2(cm.get(l))), prev: labels.map(l => round2(pm.get(l) || 0)) };
  }

  async function apiCustomers(store, q) {
    let rows = filt(await getAll(store), { year: q.year, month: q.month });
    if (q.name) { const s = q.name.trim().toLowerCase(); rows = rows.filter(r => String(r.고객명 || '').toLowerCase().includes(s)); }
    if (q.region) rows = rows.filter(r => r.지역2 === q.region);
    rows = sortDesc(rows);
    const size = Number(q.size) || 50, page = Number(q.page) || 1;
    return { total: rows.length, rows: rows.slice((page - 1) * size, page * size).map(toUI) };
  }

  // 엑셀 내보내기 → CSV (UTF-8 BOM, 엑셀에서 바로 열림)
  async function exportCsv(url) {
    const [pathPart, qs = ''] = url.split('?');
    const store = pathPart.replace(/^\/api\//, '').split('/')[0];
    const q = Object.fromEntries(new URLSearchParams(qs));
    const rows = sortDesc(filt(await getAll(store, true), q));
    if (!rows.length) { alert('내보낼 데이터가 없습니다'); return; }
    const keys = Object.keys(rows[0]);
    const esc = v => { const s = v == null ? '' : String(v); return /[",\r\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; };
    const csv = '\ufeff' + [keys.join(',')].concat(rows.map(r => keys.map(k => esc(r[k])).join(','))).join('\r\n');
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }));
    a.download = `${store}_매출_${q.year || '전체'}${q.month ? '_' + q.month + '월' : ''}.csv`;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
  }

  // ── 라우터 ────────────────────────────────────────────────────────────────
  async function route(url, init) {
    const [pathPart, qs = ''] = url.split('?');
    const q = Object.fromEntries(new URLSearchParams(qs));
    const seg = pathPart.replace(/^\/api\//, '').split('/').map(decodeURIComponent);
    if (seg[0] === 'shutdown') return { ok: true };
    const store = seg[0];
    if (!TABLE[store]) throw new Error('알 수 없는 매장: ' + store);
    const method = ((init && init.method) || 'GET').toUpperCase();
    const body = init && init.body ? JSON.parse(init.body) : null;

    switch (seg[1]) {
      case 'list': return apiList(store, q);
      case 'create': return apiCreate(store, body);
      case 'record':
        if (method === 'PUT') return apiUpdate(store, seg[2], body);
        if (method === 'DELETE') return apiDelete(store, seg[2]);
        return apiGet(store, seg[2]);
      case 'sellers-list': return uniq(await getAll(store), '판매자');
      case 'years': return [...new Set((await getAll(store)).map(r => Number(r.YEAR)).filter(Boolean))].sort((a, b) => b - a);
      case 'purposes': return uniq(await getAll(store), '구매용도');
      case 'customer-filters': { const all = await getAll(store); return { names: uniq(all, '고객명'), regions: uniq(all, '지역2') }; }
      case 'customers': return apiCustomers(store, q);
      case 'calendar': return apiCalendar(store, q);
      case 'report-stats': return apiReportStats(store, q);
      case 'report-monthly': return apiReportMonthly(store, q);
      case 'report-query': return apiReportQuery(store, q, false);
      case 'report-query-extra': return apiReportQuery(store, q, true);
      default: throw new Error('지원하지 않는 API: ' + url);
    }
  }

  // ── fetch / open / sendBeacon 가로채기 ─────────────────────────────────────
  const json = (data, status) => new Response(JSON.stringify(data), { status, headers: { 'Content-Type': 'application/json' } });

  window.fetch = async function (input, init) {
    const url = typeof input === 'string' ? input : (input && input.url) || '';
    if (!url.startsWith('/api/')) return _fetch(input, init);
    try {
      return json(await route(url, init), 200);
    } catch (e) {
      console.error('[supabase-api]', url, e);
      return json({ ok: false, detail: String(e.message || e) }, 500);
    }
  };

  const _open = window.open.bind(window);
  window.open = function (url, ...rest_) {
    if (typeof url === 'string' && url.startsWith('/api/') && url.includes('/export')) {
      exportCsv(url).catch(e => alert('내보내기 실패: ' + e.message));
      return null;
    }
    return _open(url, ...rest_);
  };

  // 서버 종료 신호(/api/shutdown)는 더 이상 필요 없음
  const _beacon = navigator.sendBeacon ? navigator.sendBeacon.bind(navigator) : null;
  navigator.sendBeacon = function (url, data) {
    if (String(url).startsWith('/api/')) return true;
    return _beacon ? _beacon(url, data) : false;
  };

  console.info('[supabase-api] Supabase 연결 모드 (' + SB_URL + ')');
})();

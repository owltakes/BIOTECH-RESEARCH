const state = {
  dossiers: [],
  activeIdx: 0,
};

const AGENTS = [
  "Screener",
  "Balance Sheet",
  "Clinical Trials",
  "Deep Intel",
  "If/Then Hypothesis",
  "Skeptic",
  "Independent Audit",
  "Valuation / rNPV",
  "Writer",
];

const runForm = document.getElementById("run-form");
const tickerInput = document.getElementById("ticker-input");
const modeSelect = document.getElementById("mode-select");
const runBtn = document.getElementById("run-btn");
const agentStrip = document.getElementById("agent-strip");
const tickerStrip = document.getElementById("ticker-strip");
const container = document.getElementById("dossier-container");
const providerBadge = document.getElementById("provider-badge");
const savedBtn = document.getElementById("saved-btn");

/* ---------------- helpers ---------------- */
function escapeHtml(s) {
  return String(s ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function money(v, digits = 1) {
  return v == null ? "n/a" : `$${Number(v).toFixed(digits)}M`;
}

function usd(v, digits = 2) {
  return v == null ? "n/a" : `$${Number(v).toFixed(digits)}`;
}

function num(v, digits = 0) {
  return v == null ? "n/a" : Number(v).toLocaleString(undefined, { maximumFractionDigits: digits });
}

function ratingClass(r) {
  const s = String(r || "").toLowerCase();
  if (s.includes("strong")) return "rating-strong";
  if (s.includes("asym")) return "rating-asym";
  if (s.includes("moderate")) return "rating-moderate";
  if (s.includes("weak")) return "rating-weak";
  return "rating-data";
}

function scoreTone(score) {
  if (score >= 70) return "";
  if (score >= 40) return " mid";
  return " low";
}

function ringSVG(score) {
  const r = 52;
  const c = 2 * Math.PI * r;
  const pct = Math.max(0, Math.min(100, score)) / 100;
  const offset = c * (1 - pct);
  const tone = score >= 70 ? "" : score >= 40 ? " mid" : " low";
  return `
    <svg width="118" height="118" viewBox="0 0 118 118" aria-hidden="true">
      <circle class="track" cx="59" cy="59" r="${r}" fill="none" stroke-width="10" />
      <circle class="fill${tone}" cx="59" cy="59" r="${r}" fill="none" stroke-width="10"
        stroke-dasharray="${c.toFixed(1)}" stroke-dashoffset="${offset.toFixed(1)}" />
    </svg>`;
}

function statTile(k, v, n, tone = "") {
  return `<div class="stat"><div class="k">${escapeHtml(k)}</div>
    <div class="v ${tone}">${v}</div>${n ? `<div class="n">${n}</div>` : ""}</div>`;
}

function mini(title, sub, ...body) {
  return `<div class="mini"><div class="top"><span class="title">${title}</span>${sub || ""}</div>${body.join("")}</div>`;
}

/* ---------------- agent ribbon ---------------- */
function buildRibbon() {
  agentStrip.innerHTML = AGENTS.map((a) => `<span class="pill">${escapeHtml(a)}</span>`).join("");
}
function setRibbon(stage) {
  const pills = Array.from(agentStrip.querySelectorAll(".pill"));
  pills.forEach((p, i) => {
    p.classList.remove("active", "done");
    if (stage === "done" || i < stage) p.classList.add("done");
    else if (i === stage) p.classList.add("active");
  });
}

/* ---------------- ticker chips ---------------- */
function renderTickerStrip() {
  if (state.dossiers.length <= 1) {
    tickerStrip.classList.add("hidden");
    tickerStrip.innerHTML = "";
    return;
  }
  tickerStrip.classList.remove("hidden");
  tickerStrip.innerHTML = state.dossiers
    .map(
      (d, i) => `<button class="ticker-chip ${i === state.activeIdx ? "selected" : ""}" data-idx="${i}">
        ${escapeHtml(d.ticker)} · ${d.multibagger_score}
      </button>`
    )
    .join("");
  tickerStrip.querySelectorAll(".ticker-chip").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.activeIdx = Number(btn.dataset.idx);
      renderTickerStrip();
      renderDossier();
    });
  });
}

/* ---------------- saved theses ---------------- */
async function loadSavedTheses(filter = "all") {
  tickerStrip.classList.add("hidden");
  const url = filter === "all" ? "/api/theses" : `/api/theses?status=${filter}`;
  try {
    const res = await fetch(url);
    const items = await res.json();
    const filters = ["all", "accepted", "rejected"]
      .map((f) => `<button class="sec-tab ${filter === f ? "active" : ""}" data-filter="${f}">${f[0].toUpperCase() + f.slice(1)}</button>`)
      .join("");

    container.innerHTML = `
      <section class="section">
        <div class="section-head"><span class="section-idx">§</span><h2 class="section-title">Saved Theses (${items.length})</h2></div>
        <div class="section-tabs" style="margin:0 0 8px;">${filters}</div>
        ${
          items.length
            ? items
                .map(
                  (t) => `
          <div class="thesis-row">
            <div class="left">
              <span class="tag ${t.status === "accepted" ? "low" : "high"}">${escapeHtml(t.status.toUpperCase())}</span>
              <strong>${escapeHtml(t.company_name)} (${escapeHtml(t.ticker)})</strong>
              <span style="font-size:12.5px;color:var(--ink-3);">Score: ${t.multibagger_score}/100 · ${escapeHtml(t.rr_rating)}</span>
            </div>
            <div class="right">
              <button class="btn btn-ghost" data-open="${items.indexOf(t)}">Open Dossier</button>
              <button class="btn btn-reject" data-del="${escapeHtml(t.id)}" style="padding:8px 14px;font-size:13px;">Delete</button>
            </div>
          </div>
          ${t.note ? `<p style="font-size:13px;color:var(--ink-3);margin:0 0 4px 0;">Note: ${escapeHtml(t.note)}</p>` : ""}`
                )
                .join("")
            : `<p style="color:var(--ink-3);font-size:14px;">No saved theses yet. Accept or reject a thesis from any research memo to store it here.</p>`
        }
      </section>
    `;

    container.querySelectorAll("[data-filter]").forEach((btn) =>
      btn.addEventListener("click", () => loadSavedTheses(btn.dataset.filter))
    );
    container.querySelectorAll("[data-open]").forEach((btn) =>
      btn.addEventListener("click", () => {
        const picked = items[Number(btn.dataset.open)];
        if (picked && picked.dossier) {
          state.dossiers = [picked.dossier];
          state.activeIdx = 0;
          renderTickerStrip();
          renderDossier();
        }
      })
    );
    container.querySelectorAll("[data-del]").forEach((btn) =>
      btn.addEventListener("click", async () => {
        await fetch(`/api/theses/${encodeURIComponent(btn.dataset.del)}`, { method: "DELETE" });
        loadSavedTheses(filter);
      })
    );
  } catch (err) {
    container.innerHTML = `<section class="section"><p style="color:var(--red);">Failed to load saved theses: ${escapeHtml(err.message)}</p></section>`;
  }
}

savedBtn.addEventListener("click", () => loadSavedTheses("all"));

/* ---------------- health ---------------- */
async function loadHealth() {
  try {
    const r = await fetch("/api/health");
    const data = await r.json();
    providerBadge.textContent = data.llm_provider || "heuristic";
    if ((data.llm_provider || "").toLowerCase() !== "heuristic") {
      providerBadge.classList.add("llm");
    }
  } catch (_) {}
}
loadHealth();

/* ---------------- one-pager renderer ---------------- */
function renderDossier() {
  const d = state.dossiers[state.activeIdx];
  if (!d) return;

  const val = d.valuation || {};
  const bull = val.bull_case || {};
  const base = val.base_case || {};
  const bear = val.bear_case || {};
  const sens = val.sensitivity || {};
  const runway = d.runway_vs_catalyst || {};
  const bs = d.balance_sheet || {};
  const fin = d.numeric_financials || {};

  const score = d.multibagger_score ?? 0;
  const nextCat = d.next_catalyst || "TBD";

  // stat tiles
  const runwayMonths = runway.cash_runway_months ?? fin.cash_runway_months ?? null;
  const pos = val.pos_pct ?? null;
  const dil = bs.dilution_risk || "Unknown";
  const dilTone = dil === "High" || dil === "Critical" ? "bad" : dil === "Medium" ? "warn" : dil === "Low" ? "good" : "";

  const hero = `
    <section class="hero">
      <div class="hero-top">
        <div class="hero-id">
          <p class="hero-kicker">Research memo · ${escapeHtml(d.mode || "deep_dive")}</p>
          <h2 class="hero-name">${escapeHtml(d.company_name)}<span class="hero-ticker">${escapeHtml(d.ticker)}</span></h2>
          <div class="hero-meta">
            <span>Rating: <strong>${escapeHtml(d.rr_rating)}</strong></span>
            <span>Next catalyst: <strong>${escapeHtml(nextCat)}</strong></span>
            <span>Engine: <strong>${escapeHtml(d.llm_provider)}</strong></span>
          </div>
        </div>
        <div class="hero-score">
          <div class="score-ring">
            ${ringSVG(score)}
            <div class="score-center">
              <span class="score-value">${score}</span>
              <span class="score-denom">/100</span>
            </div>
          </div>
          <div class="score-meta">
            <span class="rating-pill ${ratingClass(d.rr_rating)}">${escapeHtml(d.rr_rating)}</span>
            <span class="tag">${escapeHtml(d.mode || "deep_dive")}</span>
          </div>
        </div>
      </div>

      <div class="stat-grid">
        ${statTile("Multibagger / R/R score", `${score}/100`, "Composite conviction")}
        ${statTile("Cash runway", runwayMonths != null ? `${num(runwayMonths, 1)} mo` : "n/a", "At latest burn", runwayMonths != null && runwayMonths < 12 ? "warn" : "")}
        ${statTile("Probability of success", pos != null ? `${num(pos, 0)}%` : "n/a", "Phase base rate", "")}
        ${statTile("Dilution risk", escapeHtml(dil), "From share & burn", dilTone)}
        ${statTile("Bull fair value", usd(bull.fair_share_price), "Upside case", "good")}
        ${statTile("Base fair value", usd(base.fair_share_price), "Base case", "")}
        ${statTile("Bear fair value", usd(bear.fair_share_price), "Downside case", "bad")}
      </div>

      <div class="action-row">
        <input id="decision-note" type="text" placeholder="Optional note — why accept or reject this thesis..." />
        <button id="accept-btn" class="btn btn-accept" type="button">Accept thesis</button>
        <button id="reject-btn" class="btn btn-reject" type="button">Reject thesis</button>
        <span id="decision-status" class="decision-status"></span>
      </div>
    </section>
  `;

  /* Executive summary */
  const exec = `
    <section class="section" style="animation-delay:.05s">
      <div class="section-head"><span class="section-idx">01</span><h2 class="section-title">Executive Summary</h2></div>
      <p>${escapeHtml(d.executive_summary)}</p>
      <h4>Open questions to verify</h4>
      <ul class="clean">${(d.open_questions || []).map((q) => `<li>${escapeHtml(q)}</li>`).join("")}</ul>
      <h4>Ask a “what if” follow-up</h4>
      <p style="font-size:13px;color:var(--ink-3);margin:0 0 4px;">Example: “What if they raise $50M via ATM before the Phase 2 readout?”</p>
      <div class="followup">
        <input id="followup-input" type="text" placeholder="Ask a conditional question..." />
        <button id="followup-btn" class="btn" type="button">Ask orchestrator</button>
      </div>
      <div id="followup-output" class="followup-out"></div>
    </section>
  `;

  /* Balance sheet & runway */
  const bsSec = `
    <section class="section" style="animation-delay:.1s">
      <div class="section-head"><span class="section-idx">02</span><h2 class="section-title">Balance Sheet, Runway & Dilution</h2></div>
      <p><span class="tag ${(dil || "unknown").toLowerCase()}">Dilution risk: ${escapeHtml(dil)}</span></p>
      <p>${escapeHtml(bs.cash_runway_note || "")}</p>
      ${
        runway.note
          ? `<h4>Runway vs. next catalyst</h4><p>${escapeHtml(runway.note)}</p>`
          : ""
      }
      <div class="kv">
        <div class="box"><div class="k">Basic shares</div><div class="v">${escapeHtml(bs.basic_shares || "—")}</div></div>
        <div class="box"><div class="k">Fully diluted shares</div><div class="v">${escapeHtml(bs.fully_diluted_shares || "—")}</div></div>
        <div class="box"><div class="k">Pre-funded warrants</div><div class="v">${escapeHtml(bs.pre_funded_warrants || "—")}</div></div>
        <div class="box"><div class="k">Warrants (strike / expiry)</div><div class="v">${escapeHtml(bs.warrants_summary || "—")}</div></div>
        <div class="box"><div class="k">Free float</div><div class="v">${escapeHtml(bs.free_float || "—")}</div></div>
        <div class="box"><div class="k">Short interest</div><div class="v">${escapeHtml(bs.short_interest || "—")}</div></div>
      </div>
      <h4>Financing options availed</h4>
      <ul class="clean">${(bs.financing_options_availed || []).map((o) => `<li>${escapeHtml(o)}</li>`).join("")}</ul>
      <h4>Key observations</h4>
      <ul class="clean">${(bs.key_observations || []).map((o) => `<li>${escapeHtml(o)}</li>`).join("")}</ul>
      ${
        (bs.recent_filings || []).length
          ? `<h4>Recent SEC filings</h4><ul class="clean">${bs.recent_filings
              .map((f) => `<li><a class="ext-link" href="${escapeHtml(f.url)}" target="_blank" rel="noopener">${escapeHtml(f.label)} ↗</a></li>`)
              .join("")}</ul>`
          : ""
      }
    </section>
  `;

  /* Clinical */
  const clinSec = `
    <section class="section" style="animation-delay:.15s">
      <div class="section-head"><span class="section-idx">03</span><h2 class="section-title">Clinical & Trial Analysis</h2></div>
      <p>${escapeHtml(d.clinical?.key_takeaway || "")}</p>
      <h4>Design quality</h4>
      <ul class="clean">${(d.clinical?.design_quality_notes || []).map((n) => `<li>${escapeHtml(n)}</li>`).join("")}</ul>
      <h4>Endpoints</h4>
      <ul class="clean">${(d.clinical?.endpoint_analysis || []).map((n) => `<li>${escapeHtml(n)}</li>`).join("")}</ul>
      <h4>Trial risk analysis</h4>
      <ul class="clean">${(d.clinical?.trial_risk_analysis || []).map((n) => `<li>${escapeHtml(n)}</li>`).join("")}</ul>
      <div class="kv" style="margin-top:16px;">
        ${(d.clinical?.trials || [])
          .map(
            (t) => `
          <div class="box">
            <div class="top" style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
              <strong>${escapeHtml(t.nct_id)}</strong><span class="tag">${escapeHtml(t.phase)}</span>
            </div>
            <p style="font-size:13px;margin:6px 0 0;">${escapeHtml(t.title)}</p>
            <p class="sub" style="font-size:12px;color:var(--ink-3);margin:4px 0 0;">
              ${escapeHtml(t.status)} · Enrollment ${t.enrollment ?? "TBD"} · Est. completion ${escapeHtml(t.completion_date ?? "TBD")} · ${escapeHtml(t.study_design)}
            </p>
            ${t.url ? `<a class="ext-link" href="${escapeHtml(t.url)}" target="_blank" rel="noopener" style="margin-top:6px;display:inline-block;">Open on ClinicalTrials.gov ↗</a>` : ""}
          </div>`
          )
          .join("")}
      </div>
    </section>
  `;

  /* Commercial & market access (from deep intel commercial/payer content if present) */
  const commercialText =
    (d.commercial && (d.commercial.payer_coverage || "")) ||
    ((d.deep_intel || []).find((i) => /commercial|payer|market access/i.test(i.category || "")) || {}).full_analysis ||
    "";
  const commercialSec = commercialText
    ? `<section class="section" style="animation-delay:.18s">
        <div class="section-head"><span class="section-idx">04</span><h2 class="section-title">Commercial & Market Access</h2></div>
        <p>${escapeHtml(commercialText)}</p>
      </section>`
    : "";

  /* Competitors */
  const comps = d.competitors || [];
  const compSec = `
    <section class="section" style="animation-delay:.2s">
      <div class="section-head"><span class="section-idx">05</span><h2 class="section-title">Competitive Landscape</h2></div>
      ${
        comps.length
          ? comps
              .map(
                (c) => `
          <div class="mini">
            <div class="top"><span class="title">${escapeHtml(c.name)}</span><span class="tag">${escapeHtml(c.asset_and_phase)}</span></div>
            <p><strong>Dosing & route:</strong> ${escapeHtml(c.dosing_and_route)}</p>
            <p><strong>Key trial results:</strong> ${escapeHtml(c.key_trial_results)}</p>
            <p><strong>Upper hand vs. target:</strong> ${escapeHtml(c.upper_hand_vs_target)}</p>
            <p style="color:var(--green-2);"><strong>If/Then vs. competitor:</strong> ${escapeHtml(c.if_then_vs_target)}</p>
            ${c.source_url ? `<a class="ext-link" href="${escapeHtml(c.source_url)}" target="_blank" rel="noopener">Source ↗</a>` : ""}
          </div>`
              )
              .join("")
          : '<p style="color:var(--ink-3);">No competitors analyzed yet.</p>'
      }
    </section>
  `;

  /* Deep intel */
  const intel = d.deep_intel || [];
  const intelSec = `
    <section class="section" style="animation-delay:.24s">
      <div class="section-head"><span class="section-idx">06</span><h2 class="section-title">Deep Intel</h2></div>
      <p class="section-lede">Conference calls, medical conferences, BD/partnerships, CMC, IP/patents, management, payer/regulatory.</p>
      ${
        intel.length
          ? intel
              .map(
                (i) => `
          <div class="mini">
            <div class="top"><span class="title">${escapeHtml(i.headline)}</span><span class="tag">${escapeHtml(i.category)}</span></div>
            <p>${escapeHtml(i.full_analysis)}</p>
            <p class="wm" style="font-size:12.5px;color:var(--ink-3);margin:6px 0 0;"><strong>Why it matters:</strong> ${escapeHtml(i.why_it_matters)}</p>
            ${i.source_url ? `<a class="ext-link" href="${escapeHtml(i.source_url)}" target="_blank" rel="noopener" style="margin-top:6px;display:inline-block;">Source ↗</a>` : ""}
          </div>`
              )
              .join("")
          : '<p style="color:var(--ink-3);">No deep intel items returned.</p>'
      }
    </section>
  `;

  /* Valuation (interactive) */
  const valSec = `
    <section class="section" style="animation-delay:.28s">
      <div class="section-head"><span class="section-idx">07</span><h2 class="section-title">Valuation & rNPV</h2></div>
      <p style="font-size:13px;color:var(--ink-3);margin:0 0 14px;">${escapeHtml(val.rationale || "")}</p>

      <div class="val-grid">
        <div class="val-case bull"><div class="h">Bull case</div><div class="rnpv">${money(bull.rnpv_usd_m)} rNPV</div><div class="price">${usd(bull.fair_share_price)} /sh</div></div>
        <div class="val-case base"><div class="h">Base case</div><div class="rnpv">${money(base.rnpv_usd_m)} rNPV</div><div class="price">${usd(base.fair_share_price)} /sh</div></div>
        <div class="val-case bear"><div class="h">Bear case</div><div class="rnpv">${money(bear.rnpv_usd_m)} rNPV</div><div class="price">${usd(bear.fair_share_price)} /sh</div></div>
      </div>

      <div class="val-inputs" id="val-inputs">
        <label>TAM ($M)<input type="number" step="50" data-vkey="tam_usd_m" value="${val.tam_usd_m ?? 2000}" /></label>
        <label>Peak market share (%)<input type="number" step="1" data-vkey="market_share_pct" value="${val.market_share_pct ?? 15}" /></label>
        <label>EV / peak sales multiple (x)<input type="number" step="0.5" data-vkey="peak_sales_multiple" value="${val.peak_sales_multiple ?? 4}" /></label>
        <label>PoS (%)<input type="number" step="1" data-vkey="pos_pct" value="${val.pos_pct ?? 35}" /></label>
        <label>Discount factor<input type="number" step="0.05" min="0.05" max="1" data-vkey="discount_factor" value="${val.discount_factor ?? 0.75}" /></label>
        <label>Cash &amp; securities ($M)<input type="number" step="10" data-vkey="cash_usd_m" value="${val.cash_usd_m ?? 0}" /></label>
        <label>Total debt ($M)<input type="number" step="5" data-vkey="debt_usd_m" value="${val.debt_usd_m ?? 0}" /></label>
        <label>Fully diluted shares (M)<input type="number" step="1" min="0.1" data-vkey="fully_diluted_shares_m" value="${val.fully_diluted_shares_m ?? 50}" /></label>
      </div>

      <div id="val-outputs" class="val-outputs"></div>

      <h4>Sensitivity & residual value</h4>
      <div class="val-outputs">
        <div class="box"><div class="k">PoS range</div><div class="v">${num(sens.pos_low_pct ?? (val.pos_pct ?? 35) - 15, 0)}%–${num(sens.pos_high_pct ?? (val.pos_pct ?? 35) + 15, 0)}%</div></div>
        <div class="box"><div class="k">Multiple range</div><div class="v">${num(sens.multiple_low ?? (val.peak_sales_multiple ?? 4) - 1, 1)}x–${num(sens.multiple_high ?? (val.peak_sales_multiple ?? 4) + 1, 1)}x</div></div>
        <div class="box"><div class="k">Discount range</div><div class="v">${num(sens.discount_low ?? (val.discount_factor ?? 0.75) - 0.15, 2)}–${num(sens.discount_high ?? (val.discount_factor ?? 0.75) + 0.15, 2)}</div></div>
        <div class="box"><div class="k">Residual value on failure</div><div class="v">${money(val.residual_value_on_failure_usd_m)}</div></div>
      </div>

      <h4>Line-by-line explanation</h4>
      <ul class="clean">${(val.line_explanations || []).map((e) => `<li>${escapeHtml(e)}</li>`).join("")}</ul>
    </section>
  `;

  /* Independent audit */
  const a = d.audit;
  const auditSec = `
    <section class="section" style="animation-delay:.32s">
      <div class="section-head"><span class="section-idx">08</span><h2 class="section-title">Independent Audit</h2></div>
      ${
        a
          ? `<p><span class="tag">${escapeHtml(a.stance)}</span><span class="tag">Conviction ${a.conviction_score}/100</span></p>
             <h4>Story arc</h4><p>${escapeHtml(a.story_arc)}</p>
             <h4>Independent risk analysis</h4><p>${escapeHtml(a.independent_risk_analysis)}</p>
             <h4>Independent R/R verdict</h4><p>${escapeHtml(a.independent_rr_verdict)}</p>
             <h4>What would change my mind</h4><p style="color:var(--green-2);">${escapeHtml(a.what_would_change_my_mind)}</p>`
          : '<p style="color:var(--ink-3);">No audit output available.</p>'
      }
    </section>
  `;

  /* Skeptic risks */
  const skepticSec = `
    <section class="section" style="animation-delay:.36s">
      <div class="section-head"><span class="section-idx">09</span><h2 class="section-title">Skeptic / Red-Team Notes</h2></div>
      ${
        (d.skeptic_risks || []).length
          ? d.skeptic_risks
              .map(
                (r) => `
          <div class="risk">
            <div class="line1"><span class="tag ${r.severity.toLowerCase()}">${escapeHtml(r.severity)}</span><strong>${escapeHtml(r.title)}</strong></div>
            <p class="detail">${escapeHtml(r.detail)}</p>
            <p class="watch">Watch: ${escapeHtml(r.what_to_watch)}</p>
          </div>`
              )
              .join("")
          : '<p style="color:var(--ink-3);">No skeptic risks returned.</p>'
      }
    </section>
  `;

  /* Assumptions & if/then */
  const assumpSec = `
    <section class="section" style="animation-delay:.4s">
      <div class="section-head"><span class="section-idx">10</span><h2 class="section-title">Assumptions & If/Then</h2></div>
      <h4>Explicit assumptions ledger</h4>
      ${
        (d.assumptions || []).length
          ? d.assumptions
              .map(
                (as) => `
          <div class="assumption">
            <div class="line1"><span class="tag">${escapeHtml(as.id)}</span><span class="tag">${escapeHtml(as.category)}</span><span class="tag ${as.confidence.toLowerCase()}">${escapeHtml(as.confidence)}</span></div>
            <p class="stmt">${escapeHtml(as.statement)}</p>
            <p class="impact">If wrong: ${escapeHtml(as.impact_if_wrong)}</p>
          </div>`
              )
              .join("")
          : '<p style="color:var(--ink-3);">No assumptions recorded.</p>'
      }
      <h4>If X happens → then Y</h4>
      ${
        (d.if_then_scenarios || []).length
          ? d.if_then_scenarios
              .map(
                (s) => `
          <div class="ifthen">
            <span class="label">If</span><span class="cond">${escapeHtml(s.condition)}</span>
            <span class="label">Then</span><span class="out">${escapeHtml(s.outcome)}</span>
            <span class="meta">Prob: ${escapeHtml(s.probability)} · Action: ${escapeHtml(s.implied_action)} · R/R: ${escapeHtml(s.rr_impact)}</span>
          </div>`
              )
              .join("")
          : '<p style="color:var(--ink-3);">No If/Then scenarios returned.</p>'
      }
    </section>
  `;

  /* Jargon */
  const jargonSec = `
    <section class="section" style="animation-delay:.44s">
      <div class="section-head"><span class="section-idx">11</span><h2 class="section-title">Plain-English Jargon</h2></div>
      ${
        (d.jargon_used || []).length
          ? d.jargon_used
              .map(
                (j) => `
          <div class="jargon">
            <div class="term">${escapeHtml(j.term)}</div>
            <p class="pe">${escapeHtml(j.plain_english)}</p>
            <p class="wm">Why it matters: ${escapeHtml(j.why_it_matters)}</p>
          </div>`
              )
              .join("")
          : '<p style="color:var(--ink-3);">No specialized jargon detected in this run.</p>'
      }
    </section>
  `;

  /* Sources */
  const sourcesSec = `
    <section class="section" style="animation-delay:.48s">
      <div class="section-head"><span class="section-idx">12</span><h2 class="section-title">Sources</h2></div>
      <ul class="clean">
        ${
          (d.sources || []).length
            ? d.sources
                .map(
                  (s) =>
                    `<li><span class="tag">${escapeHtml(s.category)}</span> <a class="ext-link" href="${escapeHtml(s.url)}" target="_blank" rel="noopener">${escapeHtml(s.label)} ↗</a></li>`
                )
                .join("")
            : '<li>No external links retrieved.</li>'
        }
      </ul>
    </section>
  `;

  container.innerHTML =
    hero +
    exec +
    bsSec +
    clinSec +
    commercialSec +
    compSec +
    intelSec +
    valSec +
    auditSec +
    skepticSec +
    assumpSec +
    jargonSec +
    sourcesSec;

  /* wire accept/reject */
  async function submitDecision(status) {
    const note = (document.getElementById("decision-note")?.value || "").trim();
    const statusEl = document.getElementById("decision-status");
    try {
      const res = await fetch("/api/theses", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          company_name: d.company_name,
          ticker: d.ticker,
          status,
          note,
          dossier: d,
        }),
      });
      if (!res.ok) throw new Error("Failed to save");
      statusEl.className = "decision-status " + (status === "accepted" ? "ok" : "err");
      statusEl.textContent = `Saved as ${status.toUpperCase()}`;
    } catch (err) {
      statusEl.className = "decision-status err";
      statusEl.textContent = `Error: ${err.message}`;
    }
  }
  document.getElementById("accept-btn")?.addEventListener("click", () => submitDecision("accepted"));
  document.getElementById("reject-btn")?.addEventListener("click", () => submitDecision("rejected"));

  /* wire follow-up */
  const fuBtn = document.getElementById("followup-btn");
  if (fuBtn) {
    fuBtn.addEventListener("click", async () => {
      const q = document.getElementById("followup-input").value.trim();
      if (!q) return;
      const out = document.getElementById("followup-output");
      out.innerHTML = `<p style="color:var(--ink-3);">Running follow-up...</p>`;
      try {
        const res = await fetch("/api/followup", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ ticker: d.ticker, question: q, dossier: d }),
        });
        const data = await res.json();
        out.innerHTML = `
          <p class="ans">${escapeHtml(data.answer)}</p>
          ${(data.updated_assumptions || [])
            .map((x) => `<p class="note">• Assumption note: ${escapeHtml(x)}</p>`)
            .join("")}
        `;
      } catch (err) {
        out.innerHTML = `<p style="color:var(--red);">Error: ${escapeHtml(err.message)}</p>`;
      }
    });
  }

  /* wire live valuation recompute */
  const valInputs = document.getElementById("val-inputs");
  if (valInputs) {
    const recompute = () => {
      const v = d.valuation || (d.valuation = {});
      valInputs.querySelectorAll("input[data-vkey]").forEach((inp) => {
        v[inp.dataset.vkey] = parseFloat(inp.value) || 0;
      });
      const calc = (mult, pos, disc) => {
        const peakSales = v.tam_usd_m * (v.market_share_pct / 100);
        const unadj = peakSales * mult;
        const rnpv = unadj * (pos / 100) * disc;
        const netCash = v.cash_usd_m - v.debt_usd_m;
        const eqVal = rnpv + netCash;
        const shares = v.fully_diluted_shares_m > 0 ? v.fully_diluted_shares_m : 1;
        return { peakSales, unadj, rnpv, netCash, eqVal, sharePrice: eqVal / shares };
      };
      const bull = calc(v.peak_sales_multiple + 1, Math.min(90, v.pos_pct + 15), Math.min(1, v.discount_factor + 0.1));
      const base = calc(v.peak_sales_multiple, v.pos_pct, v.discount_factor);
      const bear = calc(Math.max(1, v.peak_sales_multiple - 1), Math.max(5, v.pos_pct - 15), Math.max(0.5, v.discount_factor - 0.1));
      const netCash = v.cash_usd_m - v.debt_usd_m;
      document.getElementById("val-outputs").innerHTML = `
        <div class="box"><div class="k">Peak sales (TAM × share)</div><div class="v">${money(base.peakSales)}</div></div>
        <div class="box"><div class="k">Unadjusted drug value</div><div class="v">${money(base.unadj)}</div></div>
        <div class="box"><div class="k">Drug rNPV (base)</div><div class="v">${money(base.rnpv)}</div></div>
        <div class="box"><div class="k">Fixed net cash</div><div class="v" style="color:${netCash >= 0 ? "var(--green-2)" : "var(--red)"}">${money(netCash)}</div></div>
        <div class="box"><div class="k">Implied equity value</div><div class="v">${money(base.eqVal)}</div></div>
        <div class="box" style="border-color:var(--green);"><div class="k">Implied fair share (base)</div><div class="v">${usd(base.sharePrice)}</div></div>
        <div class="box" style="border-left:4px solid var(--green);"><div class="k">Bull fair share</div><div class="v">${usd(bull.sharePrice)}</div></div>
        <div class="box" style="border-left:4px solid var(--red);"><div class="k">Bear fair share</div><div class="v">${usd(bear.sharePrice)}</div></div>
      `;
    };
    valInputs.querySelectorAll("input[data-vkey]").forEach((inp) => inp.addEventListener("input", recompute));
    recompute();
  }

  renderTickerStrip();
}

/* ---------------- run ---------------- */
runForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const raw = tickerInput.value.trim();
  if (!raw) return;
  const tickers = raw.split(/[\s,]+/).filter(Boolean);

  runBtn.disabled = true;
  buildRibbon();
  setRibbon(0);
  const timer = setInterval(() => {
    const active = agentStrip.querySelector(".pill.active");
    if (!active) return;
    const pills = Array.from(agentStrip.querySelectorAll(".pill"));
    const idx = pills.indexOf(active);
    if (idx < pills.length - 1) setRibbon(idx + 1);
  }, 600);

  try {
    const res = await fetch("/api/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ tickers, mode: modeSelect.value }),
    });
    const dossiers = await res.json();
    clearInterval(timer);
    setRibbon("done");
    state.dossiers = dossiers;
    state.activeIdx = 0;
    renderDossier();
    // scroll to top of memo
    window.scrollTo({ top: 0, behavior: "smooth" });
  } catch (err) {
    clearInterval(timer);
    setRibbon("done");
    container.innerHTML = `<section class="section"><p style="color:var(--red);">Failed to run pipeline: ${escapeHtml(err.message)}</p></section>`;
  } finally {
    runBtn.disabled = false;
  }
});

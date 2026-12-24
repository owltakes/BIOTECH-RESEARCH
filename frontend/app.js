const state = {
  dossiers: [],
  activeIdx: 0,
  activeSection: "overview",
};

const runForm = document.getElementById("run-form");
const tickerInput = document.getElementById("ticker-input");
const modeSelect = document.getElementById("mode-select");
const runBtn = document.getElementById("run-btn");
const agentStrip = document.getElementById("agent-strip");
const tickerTabs = document.getElementById("ticker-tabs");
const container = document.getElementById("dossier-container");
const providerBadge = document.getElementById("provider-badge");
const savedBtn = document.getElementById("saved-btn");

async function loadSavedTheses(filter = "all") {
  tickerTabs.classList.add("hidden");
  const url = filter === "all" ? "/api/theses" : `/api/theses?status=${filter}`;
  try {
    const res = await fetch(url);
    const items = await res.json();
    const filterTabs = ["all", "accepted", "rejected"]
      .map(
        (f) =>
          `<button class="sec-tab ${filter === f ? "active" : ""}" data-filter="${f}">
            ${f[0].toUpperCase() + f.slice(1)}
          </button>`
      )
      .join("");

    container.innerHTML = `
      <div class="card">
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <h2 style="margin:0;font-size:18px;">Saved Theses (${items.length})</h2>
          <div class="section-tabs" style="margin:0;border:none;padding:0;">${filterTabs}</div>
        </div>
        ${
          items.length
            ? items
                .map(
                  (t, i) => `
          <div style="border-top:1px solid var(--border);padding:12px 0;">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
              <div>
                <span class="tag ${t.status === "accepted" ? "low" : "high"}">${escapeHtml(t.status.toUpperCase())}</span>
                <strong>${escapeHtml(t.company_name)} (${escapeHtml(t.ticker)})</strong>
                <span style="font-size:12px;color:var(--muted);margin-left:8px;">Score: ${t.multibagger_score}/100 · ${escapeHtml(t.rr_rating)}</span>
              </div>
              <div style="display:flex;gap:6px;">
                <button class="sec-tab" data-open="${i}">Open Dossier</button>
                <button class="sec-tab" data-del="${escapeHtml(t.id)}" style="color:var(--red);">Delete</button>
              </div>
            </div>
            ${t.note ? `<p style="font-size:13px;color:var(--muted);margin:6px 0 0;">Note: ${escapeHtml(t.note)}</p>` : ""}
          </div>`
                )
                .join("")
            : `<p style="color:var(--muted);font-size:14px;margin-top:14px;">No saved theses yet. Accept or Reject a thesis from any research dossier to store it here.</p>`
        }
      </div>
    `;

    container.querySelectorAll("[data-filter]").forEach((btn) => {
      btn.addEventListener("click", () => loadSavedTheses(btn.dataset.filter));
    });
    container.querySelectorAll("[data-open]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const picked = items[Number(btn.dataset.open)];
        if (picked && picked.dossier) {
          state.dossiers = [picked.dossier];
          state.activeIdx = 0;
          state.activeSection = "overview";
          renderTickerTabs();
          renderDossier();
        }
      });
    });
    container.querySelectorAll("[data-del]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        await fetch(`/api/theses/${encodeURIComponent(btn.dataset.del)}`, { method: "DELETE" });
        loadSavedTheses(filter);
      });
    });
  } catch (err) {
    container.innerHTML = `<div class="card"><p style="color:var(--red);">Failed to load saved theses: ${escapeHtml(err.message)}</p></div>`;
  }
}

savedBtn.addEventListener("click", () => loadSavedTheses("all"));

async function loadHealth() {
  try {
    const r = await fetch("/api/health");
    const data = await r.json();
    providerBadge.textContent = data.llm_provider || "heuristic";
  } catch (_) {}
}
loadHealth();

function setAgentPills(stage) {
  agentStrip.classList.remove("hidden");
  const pills = Array.from(agentStrip.querySelectorAll(".pill"));
  pills.forEach((p, i) => {
    p.classList.remove("active", "done");
    if (stage === "done" || i < stage) p.classList.add("done");
    else if (i === stage) p.classList.add("active");
  });
}

function escapeHtml(s) {
  return String(s ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function renderTickerTabs() {
  if (state.dossiers.length <= 1) {
    tickerTabs.classList.add("hidden");
    return;
  }
  tickerTabs.classList.remove("hidden");
  tickerTabs.innerHTML = state.dossiers
    .map(
      (d, i) =>
        `<button class="ticker-tab ${i === state.activeIdx ? "selected" : ""}" data-idx="${i}">
          ${escapeHtml(d.ticker)} · ${d.multibagger_score}
        </button>`
    )
    .join("");
  tickerTabs.querySelectorAll(".ticker-tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.activeIdx = Number(btn.dataset.idx);
      renderTickerTabs();
      renderDossier();
    });
  });
}

function renderDossier() {
  const d = state.dossiers[state.activeIdx];
  if (!d) return;

  const sections = [
    ["overview", "Overview & R/R"],
    ["assumptions", "Assumptions & If/Then"],
    ["clinical", "Trial Design"],
    ["competitors", "Competitors"],
    ["deepintel", "Deep Intel"],
    ["bs", "Balance Sheet"],
    ["valuation", "Valuation / rNPV"],
    ["audit", "Independent Audit"],
    ["skeptic", "Skeptic Notes"],
    ["jargon", "Jargon Glossary"],
    ["sources", "Sources"],
  ];

  const tabHtml = sections
    .map(
      ([id, label]) =>
        `<button class="sec-tab ${state.activeSection === id ? "active" : ""}" data-sec="${id}">${label}</button>`
    )
    .join("");

  let bodyHtml = "";

  if (state.activeSection === "overview") {
    bodyHtml = `
      <div class="card">
        <h3>Executive Summary</h3>
        <p>${escapeHtml(d.executive_summary)}</p>
        <h4>Open Questions to Verify</h4>
        <ul class="clean">
          ${d.open_questions.map((q) => `<li>${escapeHtml(q)}</li>`).join("")}
        </ul>
      </div>
      <div class="card">
        <h3>Ask a "What If" Follow-Up</h3>
        <p style="font-size:13px;color:var(--muted);margin:0">Example: "What if they raise $50M via ATM before the Phase 2 readout?"</p>
        <div class="followup-box">
          <input id="followup-input" type="text" placeholder="Ask a conditional question..." />
          <button id="followup-btn" type="button">Ask Orchestrator</button>
        </div>
        <div id="followup-output" style="margin-top:12px;"></div>
      </div>
    `;
  } else if (state.activeSection === "assumptions") {
    bodyHtml = `
      <div class="card">
        <h3>Explicit Assumptions Ledger</h3>
        ${d.assumptions
          .map(
            (a) => `
          <div style="border-top:1px solid var(--border);padding:10px 0;">
            <span class="tag">${escapeHtml(a.id)}</span>
            <span class="tag">${escapeHtml(a.category)}</span>
            <span class="tag ${a.confidence.toLowerCase()}">Confidence: ${escapeHtml(a.confidence)}</span>
            <p style="margin:6px 0 2px;font-size:14px;">${escapeHtml(a.statement)}</p>
            <p style="margin:0;font-size:12px;color:var(--muted);">If wrong: ${escapeHtml(a.impact_if_wrong)}</p>
          </div>`
          )
          .join("")}
      </div>
      <div class="card">
        <h3>If X Happens → Then Y (Scenario Tree)</h3>
        ${d.if_then_scenarios
          .map(
            (s) => `
          <div style="border-top:1px solid var(--border);padding:10px 0;">
            <p style="margin:0 0 4px;font-size:14px;"><strong>IF:</strong> ${escapeHtml(s.condition)}</p>
            <p style="margin:0 0 4px;font-size:14px;"><strong>THEN:</strong> ${escapeHtml(s.outcome)}</p>
            <p style="margin:0;font-size:12px;color:var(--muted);">
              Prob: ${escapeHtml(s.probability)} · Action: ${escapeHtml(s.implied_action)} · R/R: ${escapeHtml(s.rr_impact)}
            </p>
          </div>`
          )
          .join("")}
      </div>
    `;
  } else if (state.activeSection === "clinical") {
    bodyHtml = `
      <div class="card">
        <h3>Clinical Trial Analysis</h3>
        <p>${escapeHtml(d.clinical.key_takeaway)}</p>
        <h4>Design Quality</h4>
        <ul class="clean">${d.clinical.design_quality_notes.map((n) => `<li>${escapeHtml(n)}</li>`).join("")}</ul>
        <h4>Endpoints</h4>
        <ul class="clean">${d.clinical.endpoint_analysis.map((n) => `<li>${escapeHtml(n)}</li>`).join("")}</ul>
        <h4>Trial Risk Analysis</h4>
        <ul class="clean">${(d.clinical.trial_risk_analysis || []).map((n) => `<li>${escapeHtml(n)}</li>`).join("")}</ul>
      </div>
      <div class="grid-2">
        ${d.clinical.trials
          .map(
            (t) => `
          <div class="card">
            <div style="display:flex;justify-content:space-between;align-items:center;">
              <strong>${escapeHtml(t.nct_id)}</strong>
              <span class="tag">${escapeHtml(t.phase)}</span>
            </div>
            <p style="font-size:13px;margin:6px 0;">${escapeHtml(t.title)}</p>
            <p style="font-size:12px;color:var(--muted);margin:4px 0;">
              Status: ${escapeHtml(t.status)} · Enrollment: ${t.enrollment ?? "TBD"} · Est. Primary Completion: ${escapeHtml(t.completion_date ?? "TBD")}
            </p>
            <p style="font-size:12px;color:var(--muted);margin:4px 0;">Design: ${escapeHtml(t.study_design)}</p>
            ${t.url ? `<a class="ext-link" href="${escapeHtml(t.url)}" target="_blank" rel="noopener">Open on ClinicalTrials.gov ↗</a>` : ""}
          </div>`
          )
          .join("")}
      </div>
    `;
  } else if (state.activeSection === "competitors") {
    const comps = d.competitors || [];
    bodyHtml = `
      <div class="card">
        <h3>Competitor Analysis (Results, Dosing, Upper Hand & If/Then)</h3>
        ${comps.length
          ? comps
              .map(
                (c) => `
              <div style="border-top:1px solid var(--border);padding:12px 0;">
                <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
                  <strong>${escapeHtml(c.name)}</strong>
                  <span class="tag">${escapeHtml(c.asset_and_phase)}</span>
                </div>
                <p style="font-size:13px;margin:6px 0;"><strong>Dosing &amp; Route:</strong> ${escapeHtml(c.dosing_and_route)}</p>
                <p style="font-size:13px;margin:6px 0;"><strong>Key Trial Results:</strong> ${escapeHtml(c.key_trial_results)}</p>
                <p style="font-size:13px;margin:6px 0;"><strong>Upper Hand vs. Target:</strong> ${escapeHtml(c.upper_hand_vs_target)}</p>
                <p style="font-size:13px;margin:6px 0;color:var(--accent);"><strong>If/Then vs. Competitor:</strong> ${escapeHtml(c.if_then_vs_competitor)}</p>
                ${c.source_url ? `<a class="ext-link" href="${escapeHtml(c.source_url)}" target="_blank" rel="noopener">Source ↗</a>` : ""}
              </div>`
              )
              .join("")
          : "<p style=\"color:var(--muted);\">No competitors analyzed yet. Configure GEMINI_API_KEY or OPENAI_API_KEY in .env for deep competitor extraction.</p>"}
      </div>
    `;
  } else if (state.activeSection === "deepintel") {
    const intel = d.deep_intel || [];
    bodyHtml = `
      <div class="card">
        <h3>Deep Intel (Everything Outside BS &amp; Clinical Trials)</h3>
        <p style="font-size:13px;color:var(--muted);margin:0 0 8px;">
          Dedicated agent covering conference calls, medical conferences/posters, BD/partnerships, IP/patents, CMC/manufacturing, management, and payer/regulatory intel.
        </p>
        ${intel.length
          ? intel
              .map(
                (i) => `
              <div style="border-top:1px solid var(--border);padding:12px 0;">
                <span class="tag">${escapeHtml(i.category)}</span>
                <strong>${escapeHtml(i.headline)}</strong>
                <p style="font-size:14px;margin:6px 0;">${escapeHtml(i.full_analysis)}</p>
                <p style="font-size:12px;color:var(--muted);margin:0;"><strong>Why it matters:</strong> ${escapeHtml(i.why_it_matters)}</p>
                ${i.source_url ? `<a class="ext-link" href="${escapeHtml(i.source_url)}" target="_blank" rel="noopener">Source ↗</a>` : ""}
              </div>`
              )
              .join("")
          : "<p style=\"color:var(--muted);\">No deep intel items returned.</p>"}
      </div>
    `;
  } else if (state.activeSection === "bs") {
    bodyHtml = `
      <div class="card">
        <h3>Balance Sheet, Share Structure & Dilution</h3>
        <p><span class="tag ${d.balance_sheet.dilution_risk.toLowerCase()}">Dilution Risk: ${escapeHtml(d.balance_sheet.dilution_risk)}</span></p>
        <p>${escapeHtml(d.balance_sheet.cash_runway_note)}</p>
        <div class="grid-2" style="margin:12px 0;">
          <div class="card" style="margin:0;background:var(--surface-2);">
            <strong style="font-size:12px;color:var(--muted);">BASIC SHARES</strong>
            <p style="margin:4px 0 0;font-size:13px;">${escapeHtml(d.balance_sheet.basic_shares)}</p>
          </div>
          <div class="card" style="margin:0;background:var(--surface-2);">
            <strong style="font-size:12px;color:var(--muted);">FULLY DILUTED SHARES</strong>
            <p style="margin:4px 0 0;font-size:13px;">${escapeHtml(d.balance_sheet.fully_diluted_shares)}</p>
          </div>
          <div class="card" style="margin:0;background:var(--surface-2);">
            <strong style="font-size:12px;color:var(--muted);">PRE-FUNDED WARRANTS</strong>
            <p style="margin:4px 0 0;font-size:13px;">${escapeHtml(d.balance_sheet.pre_funded_warrants)}</p>
          </div>
          <div class="card" style="margin:0;background:var(--surface-2);">
            <strong style="font-size:12px;color:var(--muted);">WARRANTS (STRIKE / EXPIRY)</strong>
            <p style="margin:4px 0 0;font-size:13px;">${escapeHtml(d.balance_sheet.warrants_summary)}</p>
          </div>
          <div class="card" style="margin:0;background:var(--surface-2);">
            <strong style="font-size:12px;color:var(--muted);">FREE FLOAT</strong>
            <p style="margin:4px 0 0;font-size:13px;">${escapeHtml(d.balance_sheet.free_float)}</p>
          </div>
          <div class="card" style="margin:0;background:var(--surface-2);">
            <strong style="font-size:12px;color:var(--muted);">SHORT INTEREST</strong>
            <p style="margin:4px 0 0;font-size:13px;">${escapeHtml(d.balance_sheet.short_interest)}</p>
          </div>
        </div>
        <h4>Financing Options Availed</h4>
        <ul class="clean">${(d.balance_sheet.financing_options_availed || []).map((o) => `<li>${escapeHtml(o)}</li>`).join("")}</ul>
        <h4>Key Observations</h4>
        <ul class="clean">${d.balance_sheet.key_observations.map((o) => `<li>${escapeHtml(o)}</li>`).join("")}</ul>
        <h4>Recent SEC Filings</h4>
        <ul class="clean">
          ${d.balance_sheet.recent_filings.length
            ? d.balance_sheet.recent_filings
                .map((f) => `<li><a class="ext-link" href="${escapeHtml(f.url)}" target="_blank" rel="noopener">${escapeHtml(f.label)} ↗</a></li>`)
                .join("")
            : "<li>No filings returned.</li>"}
        </ul>
      </div>
    `;
  } else if (state.activeSection === "valuation") {
    const v = d.valuation || {
      tam_usd_m: 2000,
      market_share_pct: 15,
      peak_sales_multiple: 4,
      pos_pct: 35,
      discount_factor: 0.75,
      cash_usd_m: 150,
      debt_usd_m: 25,
      fully_diluted_shares_m: 50,
      rationale: "",
      line_explanations: [],
      sensitivity: {},
      residual_value_on_failure_usd_m: 0,
      bull_case: null,
      base_case: null,
      bear_case: null,
    };
    const sens = v.sensitivity || {};
    const bull = v.bull_case || {};
    const base = v.base_case || {};
    const bear = v.bear_case || {};
    bodyHtml = `
      <div class="card">
        <h3>Interactive Valuation &amp; rNPV Calculator (Live Editable)</h3>
        <p style="font-size:13px;color:var(--muted);margin:0 0 12px;">${escapeHtml(v.rationale)}</p>

        <div style="margin-bottom:16px;">
          <h4 style="margin:0 0 8px;font-size:13px;text-transform:uppercase;letter-spacing:0.5px;">Scenario Cases (Bull / Base / Bear)</h4>
          <div class="grid-2" style="margin:8px 0;">
            <div class="card" style="margin:0;background:var(--surface-2);border-left:3px solid var(--green);">
              <div style="font-size:11px;color:var(--green);text-transform:uppercase;">Bull Case</div>
              <div style="font-size:12px;color:var(--muted);">rNPV: $${(bull.rnpv_usd_m ?? 0).toFixed(1)}M</div>
              <div style="font-size:13px;font-weight:600;">Fair Share: $${(bull.fair_share_price ?? 0).toFixed(2)}</div>
              <div style="font-size:11px;color:var(--muted);margin-top:4px;">PoS ${(bull.rnpv_usd_m ? ((bull.rnpv_usd_m / (bull.unadjusted_value_usd_m ?? 1)) / (bull.rnpv_usd_m ? 1 : 1) * 100) : 0).toFixed(0)}%</div>
            </div>
            <div class="card" style="margin:0;background:var(--surface-2);border-left:3px solid var(--accent);">
              <div style="font-size:11px;color:var(--accent);text-transform:uppercase;">Base Case</div>
              <div style="font-size:12px;color:var(--muted);">rNPV: $${(base.rnpv_usd_m ?? 0).toFixed(1)}M</div>
              <div style="font-size:13px;font-weight:600;">Fair Share: $${(base.fair_share_price ?? 0).toFixed(2)}</div>
              <div style="font-size:11px;color:var(--muted);margin-top:4px;">PoS ${v.pos_pct ?? 35}%</div>
            </div>
            <div class="card" style="margin:0;background:var(--surface-2);border-left:3px solid var(--red);">
              <div style="font-size:11px;color:var(--red);text-transform:uppercase;">Bear Case</div>
              <div style="font-size:12px;color:var(--muted);">rNPV: $${(bear.rnpv_usd_m ?? 0).toFixed(1)}M</div>
              <div style="font-size:13px;font-weight:600;">Fair Share: $${(bear.fair_share_price ?? 0).toFixed(2)}</div>
              <div style="font-size:11px;color:var(--muted);margin-top:4px;">Residual on Failure: $${(v.residual_value_on_failure_usd_m ?? 0).toFixed(1)}M</div>
            </div>
          </div>
        </div>

        <div class="grid-2" id="val-inputs">
          <label style="font-size:12px;color:var(--muted);">TAM ($M)
            <input type="number" step="50" data-vkey="tam_usd_m" value="${v.tam_usd_m}" style="width:100%;margin-top:4px;background:var(--surface-2);color:var(--text);border:1px solid var(--border);border-radius:8px;padding:7px 10px;" />
          </label>
          <label style="font-size:12px;color:var(--muted);">Peak Market Share (%)
            <input type="number" step="1" data-vkey="market_share_pct" value="${v.market_share_pct}" style="width:100%;margin-top:4px;background:var(--surface-2);color:var(--text);border:1px solid var(--border);border-radius:8px;padding:7px 10px;" />
          </label>
          <label style="font-size:12px;color:var(--muted);">EV / Peak Sales Multiple (x)
            <input type="number" step="0.5" data-vkey="peak_sales_multiple" value="${v.peak_sales_multiple}" style="width:100%;margin-top:4px;background:var(--surface-2);color:var(--text);border:1px solid var(--border);border-radius:8px;padding:7px 10px;" />
          </label>
          <label style="font-size:12px;color:var(--muted);">Probability of Success / PoS (%)
            <input type="number" step="1" data-vkey="pos_pct" value="${v.pos_pct}" style="width:100%;margin-top:4px;background:var(--surface-2);color:var(--text);border:1px solid var(--border);border-radius:8px;padding:7px 10px;" />
          </label>
          <label style="font-size:12px;color:var(--muted);">Discount Factor (0.1 – 1.0)
            <input type="number" step="0.05" min="0.05" max="1" data-vkey="discount_factor" value="${v.discount_factor}" style="width:100%;margin-top:4px;background:var(--surface-2);color:var(--text);border:1px solid var(--border);border-radius:8px;padding:7px 10px;" />
          </label>
          <label style="font-size:12px;color:var(--muted);">Cash &amp; Securities ($M)
            <input type="number" step="10" data-vkey="cash_usd_m" value="${v.cash_usd_m}" style="width:100%;margin-top:4px;background:var(--surface-2);color:var(--text);border:1px solid var(--border);border-radius:8px;padding:7px 10px;" />
          </label>
          <label style="font-size:12px;color:var(--muted);">Total Debt ($M)
            <input type="number" step="5" data-vkey="debt_usd_m" value="${v.debt_usd_m}" style="width:100%;margin-top:4px;background:var(--surface-2);color:var(--text);border:1px solid var(--border);border-radius:8px;padding:7px 10px;" />
          </label>
          <label style="font-size:12px;color:var(--muted);">Fully Diluted Shares (M)
            <input type="number" step="1" min="0.1" data-vkey="fully_diluted_shares_m" value="${v.fully_diluted_shares_m}" style="width:100%;margin-top:4px;background:var(--surface-2);color:var(--text);border:1px solid var(--border);border-radius:8px;padding:7px 10px;" />
          </label>
        </div>

        <div style="margin:16px 0;display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px;">
          <div class="card" style="margin:0;background:var(--surface-2);border-left:3px solid var(--amber);padding:10px;">
            <div style="font-size:11px;color:var(--amber);text-transform:uppercase;">Sensitivity Range</div>
            <div style="font-size:12px;margin:4px 0;">PoS: ${(sens.pos_low_pct ?? v.pos_pct ?? 35 - 15).toFixed(0)}% – ${(sens.pos_high_pct ?? v.pos_pct ?? 35 + 15).toFixed(0)}%</div>
            <div style="font-size:12px;margin:4px 0;">Multiple: ${(sens.multiple_low ?? v.peak_sales_multiple - 1).toFixed(1)}x – ${(sens.multiple_high ?? v.peak_sales_multiple + 1).toFixed(1)}x</div>
            <div style="font-size:12px;margin:4px 0;">Discount: ${(sens.discount_low ?? v.discount_factor - 0.15).toFixed(2)} – ${(sens.discount_high ?? v.discount_factor + 0.15).toFixed(2)}</div>
          </div>
          <div class="card" style="margin:0;background:var(--surface-2);border-left:3px solid var(--red);padding:10px;">
            <div style="font-size:11px;color:var(--red);text-transform:uppercase;">Residual Value on Failure</div>
            <div style="font-size:13px;font-weight:600;">$${(v.residual_value_on_failure_usd_m ?? 0).toFixed(1)}M</div>
            <div style="font-size:11px;color:var(--muted);margin-top:4px;">Net cash floor if lead trial fails</div>
          </div>
        </div>

        <div id="val-outputs" class="grid-2" style="margin-top:16px;"></div>
        <h4 style="margin-top:16px;">Line-by-Line Valuation Explanation</h4>
        <ul class="clean">${(v.line_explanations || []).map((e) => `<li>${escapeHtml(e)}</li>`).join("")}</ul>
      </div>
    `;
  } else if (state.activeSection === "audit") {
    const a = d.audit;
    bodyHtml = a
      ? `
      <div class="card">
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
          <h3 style="margin:0;">Independent Audit Agent (Neutral-to-Skeptical)</h3>
          <span class="tag">${escapeHtml(a.stance)} · Conviction: ${a.conviction_score}/100</span>
        </div>
        <h4>Story Arc</h4>
        <p style="font-size:14px;">${escapeHtml(a.story_arc)}</p>
        <h4>Independent Risk Analysis</h4>
        <p style="font-size:14px;">${escapeHtml(a.independent_risk_analysis)}</p>
        <h4>Independent R/R Verdict</h4>
        <p style="font-size:14px;">${escapeHtml(a.independent_rr_verdict)}</p>
        <h4>What Would Change My Mind</h4>
        <p style="font-size:14px;color:var(--accent);">${escapeHtml(a.what_would_change_my_mind)}</p>
      </div>`
      : `<div class="card"><p style="color:var(--muted);">No audit output available.</p></div>`;
  } else if (state.activeSection === "skeptic") {
    bodyHtml = `
      <div class="card">
        <h3>Red-Team / Skeptic Notes</h3>
        ${d.skeptic_risks
          .map(
            (r) => `
          <div style="border-top:1px solid var(--border);padding:10px 0;">
            <span class="tag ${r.severity.toLowerCase()}">${escapeHtml(r.severity)}</span>
            <strong>${escapeHtml(r.title)}</strong>
            <p style="margin:6px 0 2px;font-size:14px;">${escapeHtml(r.detail)}</p>
            <p style="margin:0;font-size:12px;color:var(--muted);">Watch: ${escapeHtml(r.what_to_watch)}</p>
          </div>`
          )
          .join("")}
      </div>
    `;
  } else if (state.activeSection === "jargon") {
    bodyHtml = `
      <div class="card">
        <h3>Plain-English Biotech Jargon Glossary</h3>
        ${d.jargon_used.length
          ? d.jargon_used
              .map(
                (j) => `
              <div style="border-top:1px solid var(--border);padding:10px 0;">
                <strong>${escapeHtml(j.term)}</strong>
                <p style="margin:4px 0;font-size:14px;">${escapeHtml(j.plain_english)}</p>
                <p style="margin:0;font-size:12px;color:var(--muted);">Why it matters: ${escapeHtml(j.why_it_matters)}</p>
              </div>`
              )
              .join("")
          : "<p>No specialized jargon detected in this run.</p>"}
      </div>
    `;
  } else if (state.activeSection === "sources") {
    bodyHtml = `
      <div class="card">
        <h3>All Source Links</h3>
        <ul class="clean">
          ${d.sources.length
            ? d.sources
                .map(
                  (s) =>
                    `<li><span class="tag">${escapeHtml(s.category)}</span> <a class="ext-link" href="${escapeHtml(s.url)}" target="_blank" rel="noopener">${escapeHtml(s.label)} ↗</a></li>`
                )
                .join("")
            : "<li>No external links retrieved.</li>"}
        </ul>
      </div>
    `;
  }

  container.innerHTML = `
    <div class="card dossier-header">
      <div>
        <h2>${escapeHtml(d.company_name)} <span style="color:var(--muted);font-weight:400;">(${escapeHtml(d.ticker)})</span></h2>
        <div class="meta-row">
          <span>Rating: <strong>${escapeHtml(d.rr_rating)}</strong></span>
          <span>· Next Catalyst: ${escapeHtml(d.next_catalyst)}</span>
          <span>· Engine: ${escapeHtml(d.llm_provider)}</span>
        </div>
      </div>
      <div class="score-box">
        <div class="score-val">${d.multibagger_score}/100</div>
        <div class="score-lbl">Multibagger / R/R Score</div>
      </div>
      <div class="decision-bar" style="width:100%;">
        <input id="decision-note" type="text" placeholder="Optional note (why accept/reject this thesis)..." />
        <button id="accept-btn" class="btn-accept" type="button">Accept Thesis</button>
        <button id="reject-btn" class="btn-reject" type="button">Reject Thesis</button>
        <span id="decision-status" class="decision-status"></span>
      </div>
    </div>
    <div class="section-tabs">${tabHtml}</div>
    ${bodyHtml}
  `;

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
      statusEl.style.color = status === "accepted" ? "var(--green)" : "var(--red)";
      statusEl.textContent = `Saved as ${status.toUpperCase()}`;
    } catch (err) {
      statusEl.style.color = "var(--red)";
      statusEl.textContent = `Error: ${err.message}`;
    }
  }
  document.getElementById("accept-btn")?.addEventListener("click", () => submitDecision("accepted"));
  document.getElementById("reject-btn")?.addEventListener("click", () => submitDecision("rejected"));

  container.querySelectorAll(".sec-tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.activeSection = btn.dataset.sec;
      renderDossier();
    });
  });

  const valInputs = document.getElementById("val-inputs");
  if (valInputs) {
    const recomputeValuation = () => {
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
        return {
          peakSales: peakSales,
          unadj: unadj,
          rnpv: rnpv,
          netCash: netCash,
          eqVal: eqVal,
          sharePrice: eqVal / shares,
        };
      };

      const bull = calc(v.peak_sales_multiple + 1, Math.min(90, v.pos_pct + 15), Math.min(1, v.discount_factor + 0.1));
      const base = calc(v.peak_sales_multiple, v.pos_pct, v.discount_factor);
      const bear = calc(Math.max(1, v.peak_sales_multiple - 1), Math.max(5, v.pos_pct - 15), Math.max(0.5, v.discount_factor - 0.1));
      const netCash = v.cash_usd_m - v.debt_usd_m;

      document.getElementById("val-outputs").innerHTML = `
        <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:10px;margin-bottom:16px;">
          <div class="card" style="margin:0;background:var(--surface-2);border-left:3px solid var(--green);">
            <div class="score-lbl">Bull Case — Fair Share</div>
            <div class="score-val" style="font-size:20px;">$${bull.sharePrice.toFixed(2)}</div>
            <div style="font-size:11px;color:var(--muted);margin-top:4px;">rNPV $${bull.rnpv.toFixed(1)}M · PoS ${Math.min(90, v.pos_pct + 15).toFixed(0)}%</div>
          </div>
          <div class="card" style="margin:0;background:var(--surface-2);border-left:3px solid var(--accent);">
            <div class="score-lbl">Base Case — Fair Share</div>
            <div class="score-val" style="font-size:20px;">$${base.sharePrice.toFixed(2)}</div>
            <div style="font-size:11px;color:var(--muted);margin-top:4px;">rNPV $${base.rnpv.toFixed(1)}M · PoS ${v.pos_pct.toFixed(0)}%</div>
          </div>
          <div class="card" style="margin:0;background:var(--surface-2);border-left:3px solid var(--red);">
            <div class="score-lbl">Bear Case — Fair Share</div>
            <div class="score-val" style="font-size:20px;">$${bear.sharePrice.toFixed(2)}</div>
            <div style="font-size:11px;color:var(--muted);margin-top:4px;">rNPV $${bear.rnpv.toFixed(1)}M · PoS ${Math.max(5, v.pos_pct - 15).toFixed(0)}%</div>
          </div>
        </div>

        <div class="grid-2">
          <div class="card" style="margin:0;background:var(--surface-2);">
            <div class="score-lbl">Peak Sales (TAM × Share)</div>
            <div class="score-val" style="font-size:18px;">$${base.peakSales.toFixed(1)}M</div>
          </div>
          <div class="card" style="margin:0;background:var(--surface-2);">
            <div class="score-lbl">Unadjusted Drug Value</div>
            <div class="score-val" style="font-size:18px;">$${base.unadj.toFixed(1)}M</div>
          </div>
          <div class="card" style="margin:0;background:var(--surface-2);">
            <div class="score-lbl">Drug rNPV (PoS × Discounted)</div>
            <div class="score-val" style="font-size:18px;">$${base.rnpv.toFixed(1)}M</div>
          </div>
          <div class="card" style="margin:0;background:var(--surface-2);">
            <div class="score-lbl">Fixed Net Cash (Cash − Debt)</div>
            <div class="score-val" style="font-size:18px;color:${netCash >= 0 ? "var(--green)" : "var(--red)"};">$${netCash.toFixed(1)}M</div>
          </div>
          <div class="card" style="margin:0;background:var(--surface-2);">
            <div class="score-lbl">Implied Equity Value</div>
            <div class="score-val" style="font-size:18px;">$${base.eqVal.toFixed(1)}M</div>
          </div>
          <div class="card" style="margin:0;background:var(--surface-2);border-color:var(--accent);">
            <div class="score-lbl">Implied Fair Share Price</div>
            <div class="score-val" style="font-size:20px;">$${base.sharePrice.toFixed(2)}</div>
          </div>
        </div>
      `;
    };
    valInputs.querySelectorAll("input[data-vkey]").forEach((inp) => {
      inp.addEventListener("input", recomputeValuation);
    });
    recomputeValuation();
  }

  const fuBtn = document.getElementById("followup-btn");
  if (fuBtn) {
    fuBtn.addEventListener("click", async () => {
      const q = document.getElementById("followup-input").value.trim();
      if (!q) return;
      const out = document.getElementById("followup-output");
      out.innerHTML = `<p style="color:var(--muted);font-size:13px;">Running orchestrator follow-up...</p>`;
      try {
        const res = await fetch("/api/followup", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ ticker: d.ticker, question: q, dossier: d }),
        });
        const data = await res.json();
        out.innerHTML = `
          <div style="border-top:1px solid var(--border);padding-top:10px;">
            <p style="font-size:14px;margin:0 0 6px;">${escapeHtml(data.answer)}</p>
            ${data.updated_assumptions
              .map((a) => `<p style="font-size:12px;color:var(--muted);margin:2px 0;">• Assumption note: ${escapeHtml(a)}</p>`)
              .join("")}
          </div>
        `;
      } catch (err) {
        out.innerHTML = `<p style="color:var(--red);font-size:13px;">Error: ${escapeHtml(err.message)}</p>`;
      }
    });
  }
}

runForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const raw = tickerInput.value.trim();
  if (!raw) return;
  const tickers = raw.split(/[\s,]+/).filter(Boolean);

  runBtn.disabled = true;
  setAgentPills(0);
  const timer = setInterval(() => {
    const active = agentStrip.querySelector(".pill.active");
    if (!active) return;
    const pills = Array.from(agentStrip.querySelectorAll(".pill"));
    const idx = pills.indexOf(active);
    if (idx < pills.length - 1) setAgentPills(idx + 1);
  }, 550);

  try {
    const res = await fetch("/api/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ tickers, mode: modeSelect.value }),
    });
    const dossiers = await res.json();
    clearInterval(timer);
    setAgentPills("done");
    state.dossiers = dossiers;
    state.activeIdx = 0;
    state.activeSection = "overview";
    renderTickerTabs();
    renderDossier();
  } catch (err) {
    clearInterval(timer);
    container.innerHTML = `<div class="card"><p style="color:var(--red);">Failed to run pipeline: ${escapeHtml(err.message)}</p></div>`;
  } finally {
    runBtn.disabled = false;
  }
});

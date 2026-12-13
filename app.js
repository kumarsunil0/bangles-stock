(function () {
  "use strict";

  const DATA = window.STOCK_DATA;
  if (!DATA) return;

  const COLOUR_MAP = new Map(DATA.colours.map((c) => [c.id, c]));

  const QUICK_CHIPS = [
    { label: "Red / लाल", query: "lal", swatch: "#DC2626" },
    { label: "Maroon", query: "maroon", swatch: "#7F1D1D" },
    { label: "Pink", query: "pink", swatch: "#EC4899" },
    { label: "Rani", query: "rani", swatch: "#DB2777" },
    { label: "Green / हरा", query: "hara", swatch: "#16A34A" },
    { label: "Yellow / पीला", query: "peela", swatch: "#EAB308" },
    { label: "Haldi", query: "haldi", swatch: "#FACC15" },
    { label: "Blue / नीला", query: "blue", swatch: "#2563EB" },
    { label: "White / सफेद", query: "safed", swatch: "#F9FAFB" },
    { label: "Gold", query: "gold", swatch: "#D4AF37" },
    { label: "Multi", query: "multi", swatch: "linear-gradient(135deg,#EF4444,#F59E0B,#10B981,#3B82F6)" },
    { label: "Pyaji", query: "pyaji", swatch: "#D946EF" },
    { label: "Wine", query: "wine", swatch: "#6B214A" }
  ];

  const state = {
    query: "",
    sizeFilter: "all", // "all" | "s24" | "s26" | "s28"
    browseView: "articles", // "articles" | "colours"
    expandedArticles: new Set(),
    expandedColours: new Set(),
    expandAllArticles: false
  };

  const els = {
    searchInput: document.getElementById("searchInput"),
    clearBtn: document.getElementById("clearBtn"),
    summaryText: document.getElementById("summaryText"),
    offlineBadge: document.getElementById("offlineBadge"),
    viewToggle: document.getElementById("viewToggle"),
    quickChips: document.getElementById("quickChips"),
    resultBar: document.getElementById("resultBar"),
    content: document.getElementById("content"),
    updateBanner: document.getElementById("updateBanner"),
    reloadBtn: document.getElementById("reloadBtn"),
    backToTopBtn: document.getElementById("backToTopBtn")
  };

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function makeSwatch(swatchCss) {
    const dot = el("span", "swatch");
    dot.style.background = swatchCss || "#9CA3AF";
    return dot;
  }

  function sizeMatches(item) {
    if (state.sizeFilter === "all") return true;
    return (item[state.sizeFilter] || 0) > 0;
  }

  function normalizeText(str) {
    return str.toLowerCase().replace(/\s+/g, " ").trim();
  }

  /**
   * Score how well a colour matches the query.
   * Returns:
   *  3 = exact primary alias match
   *  2 = prefix of full primary alias
   *  1 = word-prefix inside primary alias (e.g. "pink" in "baby pink", "multi" in "d-multi")
   *  0.5 = related alias match (shown in "Related shades" below)
   *  0 = no match
   */
  function scoreColour(colour, q) {
    let best = 0;
    for (const alias of colour.primaryAliases) {
      const a = alias.toLowerCase();
      if (a === q) return 3;
      if (a.startsWith(q)) {
        best = Math.max(best, 2);
      } else {
        const words = a.split(/[\s/\-()]+/).filter(Boolean);
        if (words.some((w) => w.startsWith(q))) {
          best = Math.max(best, 1);
        }
      }
    }
    if (best > 0) return best;

    for (const alias of colour.relatedAliases) {
      const a = alias.toLowerCase();
      if (a === q || a.startsWith(q)) return 0.5;
      const words = a.split(/[\s/\-()]+/).filter(Boolean);
      if (words.some((w) => w.startsWith(q))) return 0.5;
    }
    return 0;
  }

  function makeTableHeader() {
    const thead = document.createElement("thead");
    const tr = document.createElement("tr");
    const cols = [
      { label: "Colour", key: "colour" },
      { label: "2.4", key: "s24" },
      { label: "2.6", key: "s26" },
      { label: "2.8", key: "s28" },
      { label: "Total", key: "total" }
    ];
    for (const col of cols) {
      const th = el("th", state.sizeFilter === col.key ? "col-active" : "", col.label);
      tr.appendChild(th);
    }
    thead.appendChild(tr);
    return thead;
  }

  function makeQtyCell(value, key, isTotal) {
    const cls = [
      isTotal ? "qty-total" : "qty",
      !isTotal && value === 0 ? "zero" : "",
      state.sizeFilter === key ? "col-active" : ""
    ]
      .filter(Boolean)
      .join(" ");
    return el("td", cls, value);
  }

  function buildArticleTable(rows) {
    const table = el("table", "stock-table");
    table.appendChild(makeTableHeader());

    const tbody = document.createElement("tbody");
    let sum24 = 0;
    let sum26 = 0;
    let sum28 = 0;
    let sumTotal = 0;

    for (const row of rows) {
      const tr = document.createElement("tr");
      const tdName = document.createElement("td");
      const wrap = el("div", "colour-cell");
      const cMeta = COLOUR_MAP.get(row.colourId);
      wrap.appendChild(makeSwatch(cMeta ? cMeta.swatch : "#9CA3AF"));
      wrap.appendChild(el("span", "", row.colour));
      tdName.appendChild(wrap);
      tr.appendChild(tdName);

      tr.appendChild(makeQtyCell(row.s24, "s24", false));
      tr.appendChild(makeQtyCell(row.s26, "s26", false));
      tr.appendChild(makeQtyCell(row.s28, "s28", false));
      tr.appendChild(makeQtyCell(row.total, "total", true));
      tbody.appendChild(tr);

      sum24 += row.s24;
      sum26 += row.s26;
      sum28 += row.s28;
      sumTotal += row.total;
    }
    table.appendChild(tbody);

    if (rows.length > 1) {
      const tfoot = document.createElement("tfoot");
      const tr = document.createElement("tr");
      tr.appendChild(el("td", "", "Total"));
      tr.appendChild(el("td", state.sizeFilter === "s24" ? "col-active" : "", sum24));
      tr.appendChild(el("td", state.sizeFilter === "s26" ? "col-active" : "", sum26));
      tr.appendChild(el("td", state.sizeFilter === "s28" ? "col-active" : "", sum28));
      tr.appendChild(el("td", "", sumTotal));
      tfoot.appendChild(tr);
      table.appendChild(tfoot);
    }

    return table;
  }

  function makeArticleCard(article, rows, options) {
    const opts = options || {};
    const card = el("article", "card");
    card.id = "art-" + article.id;

    const isExpanded = !opts.collapsible || state.expandAllArticles || state.expandedArticles.has(article.id);
    if (!isExpanded) card.classList.add("collapsed");

    const header = el("div", opts.collapsible ? "card-header collapsible" : "card-header");
    const titleWrap = el("div", "card-title-wrap");
    titleWrap.appendChild(el("h2", "card-title", article.name));

    let s24 = 0,
      s26 = 0,
      s28 = 0,
      rowSum = 0;
    for (const r of rows) {
      s24 += r.s24;
      s26 += r.s26;
      s28 += r.s28;
      rowSum += r.total;
    }

    const meta = el("div", "card-meta");
    if (opts.collapsible) {
      meta.appendChild(el("span", "size-mini", `${s24}·${s26}·${s28}`));
    }
    meta.appendChild(el("span", "total-badge", `${rowSum} box${rowSum === 1 ? "" : "es"}`));

    let tableEl = null;
    if (isExpanded) {
      tableEl = buildArticleTable(rows);
    }

    if (opts.collapsible) {
      meta.appendChild(el("span", "chevron", "▼"));
      header.addEventListener("click", () => {
        const nowCollapsed = card.classList.toggle("collapsed");
        if (nowCollapsed) {
          state.expandedArticles.delete(article.id);
        } else {
          state.expandedArticles.add(article.id);
          if (!tableEl) {
            tableEl = buildArticleTable(rows);
            card.appendChild(tableEl);
          }
        }
      });
    }

    header.appendChild(titleWrap);
    header.appendChild(meta);
    card.appendChild(header);
    if (tableEl) card.appendChild(tableEl);
    return card;
  }

  function buildColourTable(entries) {
    const table = el("table", "stock-table");
    const thead = document.createElement("thead");
    const htr = document.createElement("tr");
    for (const col of [
      { label: "Article", key: "article" },
      { label: "2.4", key: "s24" },
      { label: "2.6", key: "s26" },
      { label: "2.8", key: "s28" },
      { label: "Total", key: "total" }
    ]) {
      htr.appendChild(el("th", state.sizeFilter === col.key ? "col-active" : "", col.label));
    }
    thead.appendChild(htr);
    table.appendChild(thead);

    const tbody = document.createElement("tbody");
    let s24 = 0;
    let s26 = 0;
    let s28 = 0;
    let st = 0;

    for (const { article, row } of entries) {
      const tr = document.createElement("tr");
      tr.appendChild(el("td", "colour-cell", article.name));
      tr.appendChild(makeQtyCell(row.s24, "s24", false));
      tr.appendChild(makeQtyCell(row.s26, "s26", false));
      tr.appendChild(makeQtyCell(row.s28, "s28", false));
      tr.appendChild(makeQtyCell(row.total, "total", true));
      tbody.appendChild(tr);

      s24 += row.s24;
      s26 += row.s26;
      s28 += row.s28;
      st += row.total;
    }
    table.appendChild(tbody);

    if (entries.length > 1) {
      const tfoot = document.createElement("tfoot");
      const ftr = document.createElement("tr");
      ftr.appendChild(el("td", "", "Total"));
      ftr.appendChild(el("td", state.sizeFilter === "s24" ? "col-active" : "", s24));
      ftr.appendChild(el("td", state.sizeFilter === "s26" ? "col-active" : "", s26));
      ftr.appendChild(el("td", state.sizeFilter === "s28" ? "col-active" : "", s28));
      ftr.appendChild(el("td", "", st));
      tfoot.appendChild(ftr);
      table.appendChild(tfoot);
    }

    return table;
  }

  function makeColourGroupCard(colour, entries) {
    const card = el("article", "card");
    const isExpanded = state.expandedColours.has(colour.id);
    if (!isExpanded) card.classList.add("collapsed");

    const header = el("div", "card-header collapsible");
    const titleWrap = el("div", "card-title-wrap");
    titleWrap.appendChild(makeSwatch(colour.swatch));
    titleWrap.appendChild(el("h2", "card-title", colour.display));

    const sumTotal = entries.reduce((acc, e) => acc + e.row.total, 0);
    const meta = el("div", "card-meta");
    meta.appendChild(
      el(
        "span",
        "total-badge",
        `${entries.length} · ${sumTotal} box${sumTotal === 1 ? "" : "es"}`
      )
    );
    meta.appendChild(el("span", "chevron", "▼"));

    let tableEl = isExpanded ? buildColourTable(entries) : null;
    header.addEventListener("click", () => {
      const nowCollapsed = card.classList.toggle("collapsed");
      if (nowCollapsed) {
        state.expandedColours.delete(colour.id);
      } else {
        state.expandedColours.add(colour.id);
        if (!tableEl) {
          tableEl = buildColourTable(entries);
          card.appendChild(tableEl);
        }
      }
    });

    header.appendChild(titleWrap);
    header.appendChild(meta);
    card.appendChild(header);
    if (tableEl) card.appendChild(tableEl);
    return card;
  }

  function renderResultBar(textLeft, counts, actionBtn) {
    els.resultBar.innerHTML = "";
    els.resultBar.appendChild(el("span", "", textLeft));

    if (counts) {
      els.resultBar.appendChild(
        el("span", "", `2.4: ${counts.s24} | 2.6: ${counts.s26} | 2.8: ${counts.s28} | Total: ${counts.total}`)
      );
    }
    if (actionBtn) {
      els.resultBar.appendChild(actionBtn);
    }
    els.resultBar.hidden = false;
  }

  function renderSearch() {
    const q = normalizeText(state.query);
    els.viewToggle.hidden = true;

    const primaryArticles = [];
    const relatedArticles = [];
    const tokens = q.split(" ").filter(Boolean);

    for (const article of DATA.articles) {
      const artLower = article.name.toLowerCase();
      const fullArticleMatch = artLower.includes(q);

      if (fullArticleMatch) {
        const rows = article.rows.filter(sizeMatches);
        if (rows.length > 0) {
          primaryArticles.push({ article, rows, score: 3 });
        }
        continue;
      }

      // Check combined article + colour tokens (e.g., "kgf red") or pure colour search
      const primaryRows = [];
      const relatedRows = [];

      for (const row of article.rows) {
        if (!sizeMatches(row)) continue;
        const cMeta = COLOUR_MAP.get(row.colourId);
        if (!cMeta) continue;

        let score = scoreColour(cMeta, q);
        if (score === 0 && tokens.length > 1) {
          const allTokensMatch = tokens.every(
            (tok) => artLower.includes(tok) || scoreColour(cMeta, tok) >= 1
          );
          if (allTokensMatch) score = 1.5;
        }

        if (score >= 1) primaryRows.push({ row, score });
        else if (score > 0) relatedRows.push({ row, score });
      }

      if (primaryRows.length > 0) {
        primaryRows.sort((a, b) => b.score - a.score);
        primaryArticles.push({
          article,
          rows: primaryRows.map((x) => x.row),
          score: primaryRows[0].score
        });
      }
      if (relatedRows.length > 0) {
        relatedArticles.push({
          article,
          rows: relatedRows.map((x) => x.row),
          score: 0.5
        });
      }
    }

    primaryArticles.sort((a, b) => b.score - a.score);

    const frag = document.createDocumentFragment();
    let p24 = 0,
      p26 = 0,
      p28 = 0,
      pt = 0;

    for (const item of primaryArticles) {
      for (const r of item.rows) {
        p24 += r.s24;
        p26 += r.s26;
        p28 += r.s28;
        pt += r.total;
      }
      frag.appendChild(makeArticleCard(item.article, item.rows, { collapsible: false }));
    }

    if (relatedArticles.length > 0) {
      const relatedSection = el("section", "related-section");
      relatedSection.setAttribute("aria-label", "Related shades");
      relatedSection.appendChild(el("div", "section-divider", "Related shades"));
      for (const item of relatedArticles) {
        relatedSection.appendChild(makeArticleCard(item.article, item.rows, { collapsible: false }));
      }
      frag.appendChild(relatedSection);
    }

    if (primaryArticles.length === 0 && relatedArticles.length === 0) {
      els.resultBar.hidden = true;
      const empty = el("div", "empty-state");
      empty.appendChild(el("h2", "", `No stock found for "${state.query}"`));
      empty.appendChild(
        el(
          "p",
          "",
          state.sizeFilter === "all"
            ? "Try another colour name (e.g. lal, haldi, pink, green) or article name."
            : "Try switching back to All Sizes or searching another colour."
        )
      );
      const btn = el("button", "", "Reset search");
      btn.type = "button";
      btn.addEventListener("click", () => {
        state.query = "";
        state.sizeFilter = "all";
        els.searchInput.value = "";
        syncUI();
      });
      empty.appendChild(btn);
      frag.appendChild(empty);
    } else {
      const countText =
        primaryArticles.length > 0
          ? `${primaryArticles.length} article${primaryArticles.length === 1 ? "" : "s"} matched`
          : `${relatedArticles.length} related article${relatedArticles.length === 1 ? "" : "s"}`;
      renderResultBar(
        countText,
        primaryArticles.length > 0 ? { s24: p24, s26: p26, s28: p28, total: pt } : null
      );
    }

    els.content.innerHTML = "";
    els.content.appendChild(frag);
  }

  function renderBrowse() {
    els.viewToggle.hidden = false;
    const frag = document.createDocumentFragment();

    if (state.browseView === "articles") {
      const visibleArticles = [];
      let t24 = 0,
        t26 = 0,
        t28 = 0,
        tt = 0;

      for (const article of DATA.articles) {
        const rows = article.rows.filter(sizeMatches);
        if (rows.length > 0) {
          visibleArticles.push({ article, rows });
          for (const r of rows) {
            t24 += r.s24;
            t26 += r.s26;
            t28 += r.s28;
            tt += r.total;
          }
        }
      }

      const toggleBtn = el("button", "expand-btn", state.expandAllArticles ? "Collapse all" : "Expand all");
      toggleBtn.type = "button";
      toggleBtn.addEventListener("click", () => {
        state.expandAllArticles = !state.expandAllArticles;
        if (!state.expandAllArticles) state.expandedArticles.clear();
        renderBrowse();
      });

      renderResultBar(
        `${visibleArticles.length} articles`,
        { s24: t24, s26: t26, s28: t28, total: tt },
        toggleBtn
      );

      for (const { article, rows } of visibleArticles) {
        frag.appendChild(makeArticleCard(article, rows, { collapsible: true }));
      }
    } else {
      // Browse by colour
      const entriesByColour = new Map();
      for (const article of DATA.articles) {
        for (const row of article.rows) {
          if (!sizeMatches(row)) continue;
          if (!entriesByColour.has(row.colourId)) entriesByColour.set(row.colourId, []);
          entriesByColour.get(row.colourId).push({ article, row });
        }
      }

      let totalColoursShown = 0;
      let t24 = 0,
        t26 = 0,
        t28 = 0,
        tt = 0;

      for (const colour of DATA.colours) {
        const entries = entriesByColour.get(colour.id);
        if (!entries || entries.length === 0) continue;
        totalColoursShown += 1;
        for (const e of entries) {
          t24 += e.row.s24;
          t26 += e.row.s26;
          t28 += e.row.s28;
          tt += e.row.total;
        }
        frag.appendChild(makeColourGroupCard(colour, entries));
      }

      renderResultBar(`${totalColoursShown} colours`, {
        s24: t24,
        s26: t26,
        s28: t28,
        total: tt
      });
    }

    els.content.innerHTML = "";
    els.content.appendChild(frag);
  }

  function initQuickChips() {
    const frag = document.createDocumentFragment();
    for (const chip of QUICK_CHIPS) {
      const btn = el("button", "chip");
      btn.type = "button";
      btn.dataset.query = chip.query;
      btn.appendChild(makeSwatch(chip.swatch));
      btn.appendChild(el("span", "", chip.label));
      btn.addEventListener("click", () => {
        if (normalizeText(state.query) === chip.query) {
          state.query = "";
          els.searchInput.value = "";
        } else {
          state.query = chip.query;
          els.searchInput.value = chip.query;
        }
        syncUI();
      });
      frag.appendChild(btn);
    }
    els.quickChips.innerHTML = "";
    els.quickChips.appendChild(frag);
  }

  function updateQuickChipsActive() {
    const activeQ = normalizeText(state.query);
    els.quickChips.querySelectorAll(".chip").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.query === activeQ);
    });
  }

  function syncUI() {
    const hasQuery = normalizeText(state.query).length > 0;
    els.clearBtn.hidden = !hasQuery;

    document.querySelectorAll(".pill[data-size]").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.size === state.sizeFilter);
    });

    document.querySelectorAll(".tab[data-view]").forEach((btn) => {
      const active = btn.dataset.view === state.browseView;
      btn.classList.toggle("active", active);
      btn.setAttribute("aria-selected", active ? "true" : "false");
    });

    updateQuickChipsActive();

    if (hasQuery) renderSearch();
    else renderBrowse();
  }

  function updateOfflineBadge(cachedReady) {
    if (!navigator.onLine) {
      els.offlineBadge.textContent = "Offline mode";
      els.offlineBadge.className = "status-badge offline";
      return;
    }
    if (cachedReady) {
      els.offlineBadge.textContent = "Offline ready";
      els.offlineBadge.className = "status-badge ready";
      return;
    }
    els.offlineBadge.textContent = "Online";
    els.offlineBadge.className = "status-badge";
  }

  function initServiceWorker() {
    if (!("serviceWorker" in navigator)) {
      updateOfflineBadge(false);
      return;
    }

    navigator.serviceWorker
      .register("./sw.js", { updateViaCache: "none" })
      .then((reg) => {
        updateOfflineBadge(Boolean(navigator.serviceWorker.controller || reg.active));

        reg.addEventListener("updatefound", () => {
          const worker = reg.installing;
          if (!worker) return;
          worker.addEventListener("statechange", () => {
            if (worker.state === "installed") {
              updateOfflineBadge(true);
              if (navigator.serviceWorker.controller) {
                els.updateBanner.hidden = false;
              }
            }
          });
        });

        reg.update().catch(() => {});
      })
      .catch(() => {
        updateOfflineBadge(false);
      });

    navigator.serviceWorker.addEventListener("controllerchange", () => {
      updateOfflineBadge(true);
    });
  }

  function init() {
    const t = DATA.totals;
    els.summaryText.textContent = `${t.articles} articles · ${t.total} boxes`;

    els.searchInput.addEventListener("input", (e) => {
      state.query = e.target.value;
      syncUI();
    });

    els.clearBtn.addEventListener("click", () => {
      state.query = "";
      els.searchInput.value = "";
      els.searchInput.focus();
      syncUI();
    });

    document.querySelectorAll(".pill[data-size]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.sizeFilter = btn.dataset.size;
        syncUI();
      });
    });

    document.querySelectorAll(".tab[data-view]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.browseView = btn.dataset.view;
        syncUI();
      });
    });

    els.reloadBtn.addEventListener("click", () => {
      window.location.reload();
    });

    if (els.backToTopBtn) {
      const updateBackToTop = () => {
        els.backToTopBtn.hidden = window.scrollY < 220;
      };
      window.addEventListener("scroll", updateBackToTop, { passive: true });
      els.backToTopBtn.addEventListener("click", () => {
        window.scrollTo({ top: 0, behavior: "smooth" });
      });
      updateBackToTop();
    }

    window.addEventListener("online", () => updateOfflineBadge(Boolean(navigator.serviceWorker && navigator.serviceWorker.controller)));
    window.addEventListener("offline", () => updateOfflineBadge(true));

    initQuickChips();
    syncUI();
    initServiceWorker();
  }

  init();
})();

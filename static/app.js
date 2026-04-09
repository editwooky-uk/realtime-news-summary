(() => {
  const $ = (id) => document.getElementById(id);

  const queryInput = $("query");
  const btnSearch = $("btnSearch");
  const loading = $("loading");
  const results = $("results");
  const errorMsg = $("errorMsg");
  const presetHint = $("presetHint");
  const themeToggle = $("themeToggle");

  let currentPreset = "none";

  const presetLabels = {
    none: "날짜 필터 없음 · 최신순 최대 100건",
    today: "오늘(한국 시간 0시 이후) 게재 기사만",
    week: "최근 7일 이내 게재 기사만",
  };

  function setPreset(preset) {
    currentPreset = preset;
    document.querySelectorAll(".presets .btn[data-preset]").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.preset === preset);
    });
    presetHint.textContent = `현재: ${presetLabels[preset] || presetLabels.none}`;
  }

  function setTheme(next) {
    document.documentElement.setAttribute("data-theme", next);
    localStorage.setItem("theme", next);
    themeToggle.textContent = next === "light" ? "◑" : "◐";
  }

  themeToggle.addEventListener("click", () => {
    const t = document.documentElement.getAttribute("data-theme") === "light" ? "dark" : "light";
    setTheme(t);
  });

  const saved = localStorage.getItem("theme");
  if (saved === "light" || saved === "dark") {
    setTheme(saved);
  } else if (window.matchMedia("(prefers-color-scheme: light)").matches) {
    setTheme("light");
  } else {
    setTheme("dark");
  }

  document.querySelectorAll(".presets .btn[data-preset]").forEach((btn) => {
    btn.addEventListener("click", () => setPreset(btn.dataset.preset));
  });

  function syncQuickKeywordActive() {
    const v = queryInput.value.trim();
    document.querySelectorAll(".quick-keywords .btn[data-quick-keyword]").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.quickKeyword === v);
    });
  }

  document.querySelectorAll(".quick-keywords .btn[data-quick-keyword]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const kw = btn.dataset.quickKeyword || "";
      queryInput.value = kw;
      syncQuickKeywordActive();
      fetchNews();
    });
  });

  queryInput.addEventListener("input", syncQuickKeywordActive);

  setPreset("none");

  function showError(text) {
    errorMsg.textContent = text;
    errorMsg.hidden = !text;
  }

  function sentimentLabelKo(label) {
    const m = { positive: "긍정", negative: "부정", neutral: "중립" };
    return m[label] || label || "—";
  }

  function updateGauge(score) {
    const fill = $("gaugeFill");
    const gauge = $("sentGauge");
    const s = Math.max(-1, Math.min(1, Number(score) || 0));
    const pct = ((s + 1) / 2) * 100;
    fill.style.width = `${pct}%`;
    gauge.setAttribute("aria-valuenow", String(s));
  }

  function renderAnalysis(analysis, meta) {
    $("summaryText").textContent = analysis.summary || meta?.message || "요약을 생성하지 못했습니다.";

    const sent = analysis.sentiment || {};
    $("sentLabel").textContent = sentimentLabelKo(sent.label);
    $("sentScore").textContent =
      sent.score !== undefined && sent.score !== null ? `점수 ${Number(sent.score).toFixed(2)}` : "";
    $("sentRationale").textContent = sent.rationale || "";
    updateGauge(sent.score);

    const kwList = $("keywordList");
    kwList.innerHTML = "";
    (analysis.keywords || []).forEach((k) => {
      const li = document.createElement("li");
      const name = typeof k === "object" ? k.keyword : k;
      const imp = typeof k === "object" && k.importance != null ? k.importance : "";
      const reason = typeof k === "object" && k.reason ? k.reason : "";
      li.innerHTML = `<span class="kw-name"></span><span class="kw-meta"></span>`;
      li.querySelector(".kw-name").textContent = name || "";
      const metaParts = [];
      if (imp !== "") metaParts.push(`중요도 ${imp}`);
      if (reason) metaParts.push(reason);
      li.querySelector(".kw-meta").textContent = metaParts.join(" · ");
      kwList.appendChild(li);
    });

    const catList = $("categoryList");
    catList.innerHTML = "";
    (analysis.categories || []).forEach((c) => {
      const name = typeof c === "object" ? c.name : c;
      const w = typeof c === "object" && c.weight != null ? Number(c.weight) : 0;
      const ev = typeof c === "object" && c.evidence ? c.evidence : "";
      const li = document.createElement("li");
      const pct = Math.round(Math.min(1, Math.max(0, w)) * 100);
      li.innerHTML = `
        <div><strong></strong> <span class="article-meta"></span></div>
        <div class="cat-bar"><span style="width: ${pct}%"></span></div>
      `;
      li.querySelector("strong").textContent = name || "";
      li.querySelector(".article-meta").textContent = ev;
      catList.appendChild(li);
    });

    const trendList = $("trendList");
    trendList.innerHTML = "";
    (analysis.trend_insights || []).forEach((t) => {
      const li = document.createElement("li");
      li.textContent = typeof t === "string" ? t : JSON.stringify(t);
      trendList.appendChild(li);
    });
  }

  function renderArticles(articles, meta) {
    const list = $("articleList");
    list.innerHTML = "";
    $("articleCount").textContent =
      meta?.count != null ? `(${meta.count}건)` : articles.length ? `(${articles.length}건)` : "";

    articles.forEach((a) => {
      const li = document.createElement("li");
      const link = document.createElement("a");
      link.href = a.link;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      link.innerHTML = `
        <div class="article-title"></div>
        <div class="article-meta"></div>
        <div class="article-desc"></div>
      `;
      link.querySelector(".article-title").textContent = a.title || "";
      link.querySelector(".article-meta").textContent = a.pubDate || "";
      link.querySelector(".article-desc").textContent = a.description || "";
      li.appendChild(link);
      list.appendChild(li);
    });
  }

  async function fetchNews() {
    showError("");
    loading.hidden = false;
    results.hidden = true;

    try {
      const res = await fetch("/api/news", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          query: queryInput.value.trim(),
          preset: currentPreset,
        }),
      });

      const data = await res.json().catch(() => ({}));

      if (!res.ok) {
        throw new Error(data.detail || res.statusText || "요청 실패");
      }

      renderAnalysis(data.analysis || {}, data.meta || {});
      renderArticles(data.articles || [], data.meta || {});

      if (data.meta?.message && (!data.articles || !data.articles.length)) {
        showError(data.meta.message);
      }

      results.hidden = false;
    } catch (e) {
      showError(e.message || String(e));
    } finally {
      loading.hidden = true;
    }
  }

  btnSearch.addEventListener("click", fetchNews);

  queryInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter") fetchNews();
  });
})();

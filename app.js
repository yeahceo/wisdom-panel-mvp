const form = document.querySelector("#debateForm");
const result = document.querySelector("#result");
const statusBox = document.querySelector("#status");
const rebuildBtn = document.querySelector("#rebuildBtn");

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || response.statusText);
  }
  return response.json();
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function list(items, className = "list") {
  return `<ul class="${className}">${items.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul>`;
}

function renderStatus(data) {
  const skipped = data.skipped?.length ? `<br>건너뜀 ${data.skipped.length}개: ${escapeHtml(data.skipped[0])}` : "";
  const persona = data.personaStats;
  const personaText = persona
    ? `<br>NVIDIA 페르소나 ${Number(persona.cached || 0).toLocaleString()}명 캐시 / 전체 ${Number(persona.totalRows || 0).toLocaleString()}명`
    : "";
  const personaError = persona?.lastError ? `<br>페르소나 오류: ${escapeHtml(persona.lastError)}` : "";
  statusBox.innerHTML = `문서 ${data.docs}개, 지식 조각 ${data.chunks}개<br>마지막 반영 ${escapeHtml(data.updatedAt || "없음")}${personaText}${personaError}${skipped}`;
}

async function loadStatus() {
  try {
    const data = await api("/api/status");
    renderStatus(data);
  } catch (error) {
    statusBox.textContent = `상태 확인 실패: ${error.message}`;
  }
}

function formPayload() {
  const data = new FormData(form);
  return {
    idea: data.get("idea"),
    audience: data.get("audience"),
    price: data.get("price"),
    channel: data.get("channel"),
    goal: data.get("goal"),
    personaCount: Number(data.get("personaCount") || 6),
  };
}

function renderReport(data) {
  const scoreReasons = data.score.reasons || [];
  const debateCards = data.debate
    .map(
      (row) => `
        <article class="debate-card">
          <header>
            <div>
              <strong>${escapeHtml(row.persona.name)} · ${escapeHtml(row.persona.segment)}</strong>
              <span class="muted small">${escapeHtml(row.persona.profile)}</span>
              ${row.persona.source ? `<span class="muted small">출처: ${escapeHtml(row.persona.source)}</span>` : ""}
            </div>
            <span class="stance">${escapeHtml(row.stance)}</span>
          </header>
          <p>${escapeHtml(row.round1)}</p>
          <p class="muted">${escapeHtml(row.pushback)}</p>
          <p><strong>제안</strong><br>${escapeHtml(row.suggestion)}</p>
          <p class="small muted">근거: ${escapeHtml(row.wisdom.source)} · ${escapeHtml(row.wisdom.category)}</p>
        </article>
      `,
    )
    .join("");

  const experiments = data.experiments
    .map((item) => `<li><strong>${escapeHtml(item.name)}</strong><br>${escapeHtml(item.action)}<br><span class="muted">지표: ${escapeHtml(item.metric)}</span></li>`)
    .join("");

  const knowledge = data.knowledge
    .map(
      (item) => `
        <div class="knowledge-item">
          <strong>${escapeHtml(item.title)}</strong>
          <span class="badge">${escapeHtml(item.source)}</span>
          <p class="muted">${escapeHtml(item.excerpt)}</p>
        </div>
      `,
    )
    .join("");

  result.innerHTML = `
    <div class="report">
      <header class="report-header">
        <div>
          <p class="eyebrow">${escapeHtml(data.createdAt)} · ${escapeHtml(data.engine)}</p>
          <h2>${escapeHtml(data.copy.headline)}</h2>
          <p class="muted">${escapeHtml(data.copy.subhead)}</p>
          <div class="badge-row">
            <span class="badge">${escapeHtml(data.input.audience || "타깃 미입력")}</span>
            <span class="badge">${escapeHtml(data.input.price || "가격 미입력")}</span>
            <span class="badge">${escapeHtml(data.input.channel || "채널 미입력")}</span>
            <span class="badge">페르소나 ${Number(data.personaStats?.cached || 0).toLocaleString()} / ${Number(data.personaStats?.totalRows || 0).toLocaleString()}</span>
          </div>
        </div>
        <div class="score-box">
          <span class="score">${escapeHtml(data.score.score)}</span>
          <strong>${escapeHtml(data.score.label)}</strong>
        </div>
      </header>

      <section class="section">
        <h3>판정 근거</h3>
        ${list(scoreReasons)}
      </section>

      <section class="section">
        <h3>패널 토론</h3>
        <div class="debate-grid">${debateCards}</div>
      </section>

      <section class="section">
        <h3>팔리는 문장 방향</h3>
        <div class="copy-box">
          <strong>${escapeHtml(data.copy.wisdom_anchor)}</strong>
        </div>
        ${list(data.copy.angles)}
      </section>

      <section class="section">
        <h3>리스크</h3>
        ${list(data.risks, "list risk")}
      </section>

      <section class="section">
        <h3>이번 주 실험</h3>
        <ol class="list">${experiments}</ol>
      </section>

      <section class="section">
        <h3>고객 인터뷰 질문</h3>
        ${list(data.interviewQuestions)}
      </section>

      <section class="section">
        <h3>참조한 지식</h3>
        ${knowledge}
      </section>
    </div>
  `;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  result.classList.add("loading");
  result.innerHTML = `<div class="empty-state"><h2>토론 중</h2><p>지식 조각을 찾고 패널 의견을 정리하고 있습니다.</p></div>`;
  try {
    const data = await api("/api/debate", {
      method: "POST",
      body: JSON.stringify(formPayload()),
    });
    renderReport(data);
  } catch (error) {
    result.innerHTML = `<div class="empty-state"><h2>실패</h2><p>${escapeHtml(error.message)}</p></div>`;
  } finally {
    result.classList.remove("loading");
  }
});

rebuildBtn.addEventListener("click", async () => {
  rebuildBtn.disabled = true;
  statusBox.textContent = "지식 새로 읽는 중";
  try {
    const data = await api("/api/rebuild", { method: "POST", body: "{}" });
    renderStatus(data);
  } catch (error) {
    statusBox.textContent = `새로 읽기 실패: ${error.message}`;
  } finally {
    rebuildBtn.disabled = false;
  }
});

loadStatus();

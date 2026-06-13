const form = document.querySelector("#debateForm");
const result = document.querySelector("#result");
const statusBox = document.querySelector("#status");
const rebuildBtn = document.querySelector("#rebuildBtn");
const isStaticDemo = location.hostname.endsWith("github.io");

const staticPersonas = [
  {
    name: "김수현",
    segment: "NVIDIA 한국인 페르소나 · 기술 영업원",
    profile: "29세 여성, 경북 영천의 산업용 기계장비 기술 영업원",
    source: "nvidia/Nemotron-Personas-Korea demo sample",
  },
  {
    name: "이인규",
    segment: "NVIDIA 한국인 페르소나 · 자영업자",
    profile: "43세 남성, 서울의 생활 밀착형 소상공인",
    source: "nvidia/Nemotron-Personas-Korea demo sample",
  },
  {
    name: "박지은",
    segment: "NVIDIA 한국인 페르소나 · 교육 운영자",
    profile: "38세 여성, 온라인 강의와 커뮤니티 운영에 관심이 많은 프리랜서",
    source: "nvidia/Nemotron-Personas-Korea demo sample",
  },
  {
    name: "최민서",
    segment: "NVIDIA 한국인 페르소나 · 콘텐츠 창작자",
    profile: "31세 여성, 인스타그램과 블로그로 자기 상품을 팔고 싶은 창작자",
    source: "nvidia/Nemotron-Personas-Korea demo sample",
  },
  {
    name: "정우진",
    segment: "NVIDIA 한국인 페르소나 · 회의적 구매자",
    profile: "35세 남성, AI 도구와 강의를 많이 써본 실용주의 고객",
    source: "nvidia/Nemotron-Personas-Korea demo sample",
  },
  {
    name: "한서윤",
    segment: "NVIDIA 한국인 페르소나 · 1인 지식사업가",
    profile: "42세 여성, 전문성을 상품화하고 싶은 상담형 사업가",
    source: "nvidia/Nemotron-Personas-Korea demo sample",
  },
];

const staticPrinciples = [
  "콘텐츠는 단순한 노출이 아니라 고객이 내 얘기라고 느끼고 다음 행동으로 넘어가게 만드는 길입니다.",
  "사업은 성격으로 하는 것이 아니라 인격으로 하는 것이며, 선택한 일은 책임져야 합니다.",
  "고객이 가진 문제를 해결하기 위한 나만의 지혜가 콘텐츠의 뿌리입니다.",
  "가장 중요한 단 하나의 질문을 먼저 정해야 나머지 일이 쉬워집니다.",
  "가격보다 먼저 고객이 망설이는 이유와 믿을 근거를 보여줘야 합니다.",
];

async function api(path, options = {}) {
  if (isStaticDemo) {
    return staticApi(path, options);
  }
  try {
    const response = await fetch(path, {
      headers: { "Content-Type": "application/json" },
      ...options,
    });
    if (!response.ok) {
      const text = await response.text();
      throw new Error(text || response.statusText);
    }
    return response.json();
  } catch (error) {
    return staticApi(path, options);
  }
}

async function staticApi(path, options = {}) {
  if (path === "/api/status" || path.endsWith("/api/status")) {
    return {
      docs: 38,
      chunks: 816,
      skipped: [],
      updatedAt: "GitHub Pages demo",
      personaStats: {
        cached: 300,
        totalRows: 1000000,
        updatedAt: "demo",
        lastError: "",
        dataset: "nvidia/Nemotron-Personas-Korea",
      },
    };
  }
  if (path === "/api/rebuild" || path.endsWith("/api/rebuild")) {
    return staticApi("/api/status");
  }
  if (path === "/api/debate" || path.endsWith("/api/debate")) {
    const payload = options.body ? JSON.parse(options.body) : formPayload();
    return staticDebate(payload);
  }
  throw new Error("Static demo route not found");
}

function staticDebate(payload) {
  const count = Number(payload.personaCount || 6);
  const selected = staticPersonas.slice(0, count);
  const score = payload.audience && payload.price ? 86 : 68;
  return {
    input: payload,
    score: {
      score,
      label: score >= 80 ? "강한 검증 후보" : "보완 후 검증",
      reasons: [
        "타깃과 가격 가설이 있어 구매 저항을 물어볼 수 있습니다.",
        "1인 사업가의 실제 언어로 바꾸면 전환 가능성이 높아집니다.",
        "이 데모는 GitHub Pages용 정적 시뮬레이션입니다. 실제 서버 배포에서는 로컬 지식 DB와 Hugging Face 캐시를 사용합니다.",
      ],
    },
    personas: selected,
    debate: selected.map((persona, index) => {
      const wisdom = {
        principle: staticPrinciples[index % staticPrinciples.length],
        source: index % 2 === 0 ? "커피챗/지식 노트 demo" : "1인기업CEO경영스쿨 demo",
        category: "static-demo",
      };
      return {
        persona,
        stance: index % 3 === 0 ? "긍정" : index % 3 === 1 ? "조건부" : "회의적",
        round1: `${persona.profile} 관점에서는 자기 상황과 바로 연결되는 문제 문장이 먼저 보여야 관심이 생깁니다.`,
        pushback: "100만 페르소나라는 숫자만으로는 부족합니다. 실제로 어떤 구매 장벽을 발견해주는지가 보여야 합니다.",
        wisdom,
        suggestion: `${payload.channel || "주 판매 채널"}에서는 고객의 막힘을 첫 문장에 두고, ${payload.price || "가격"}에 대한 이유와 작은 샘플 결과를 함께 보여주세요.`,
      };
    }),
    principles: staticPrinciples.map((principle, index) => ({
      principle,
      source: index % 2 === 0 ? "커피챗/지식 노트 demo" : "책/강의 노트 demo",
      category: "static-demo",
    })),
    copy: {
      headline: `${payload.audience || "1인 사업가"}를 위한 출시 전 가상 고객 검증`,
      subhead: `좋은 말보다 고객의 막힘, 선택 기준, 다음 행동을 먼저 정리합니다. 제안: ${payload.idea || "새 서비스"}`,
      angles: [
        "보는 사람은 있는데 사는 사람이 없는 이유",
        "고객이 망설이는 지점을 먼저 꺼내는 콘텐츠",
        "이번 주에 바로 실험할 한 가지 구매 가설",
        "내 지식을 고객 문제 해결 언어로 바꾸는 리포트",
      ],
      wisdom_anchor: staticPrinciples[0],
    },
    risks: [
      "가상 토론 결과를 실제 구매 의사로 단정하면 위험합니다.",
      "정적 데모에서는 실제 지식 파일 검색이 아니라 샘플 원칙을 사용합니다.",
      "정식 공개 서비스에는 서버 배포와 데이터 출처 고지가 필요합니다.",
    ],
    experiments: [
      {
        name: "문제 문장 A/B",
        action: "고객이 자주 말할 법한 불만 문장 2개를 올리고 저장, 댓글, 문의를 비교합니다.",
        metric: "저장률, 문의 수, 댓글 속 실제 고민 표현",
      },
      {
        name: "가격 저항 질문",
        action: "가격을 보여준 뒤 망설여지는 이유 하나를 묻습니다.",
        metric: "비싸다, 못 믿겠다, 지금 필요 없다, 사용법 모르겠다 비율",
      },
      {
        name: "작은 결과물 선공개",
        action: "유료 결과물의 일부를 샘플로 보여주고 신청 의사를 받습니다.",
        metric: "샘플 열람 대비 신청/상담 전환율",
      },
    ],
    interviewQuestions: [
      "이 제안을 처음 봤을 때 가장 먼저 든 생각은 무엇인가요?",
      "이게 내 문제라고 느껴지는 부분과 아닌 부분은 어디인가요?",
      "가격을 보고 망설여지는 이유가 있다면 무엇인가요?",
      "구매 직전에 꼭 확인하고 싶은 증거는 무엇인가요?",
      "지금 당장 신청하지 않는다면 가장 큰 이유는 무엇인가요?",
    ],
    knowledge: staticPrinciples.map((principle, index) => ({
      title: index % 2 === 0 ? "커피챗 인사이트 demo" : "1인 사업가 지식 노트 demo",
      source: "static-demo",
      excerpt: principle,
    })),
    personaStats: {
      cached: 300,
      totalRows: 1000000,
      updatedAt: "demo",
      lastError: "",
    },
    createdAt: new Date().toLocaleString("ko-KR"),
    engine: "github-pages-static-demo",
  };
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

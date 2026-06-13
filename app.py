from __future__ import annotations

import argparse
import json
import mimetypes
import os
import random
import re
import sqlite3
import sys
import time
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from socketserver import ThreadingMixIn
from typing import Any
from urllib.parse import parse_qs, urlparse
from urllib.parse import urlencode
from urllib.request import urlopen


APP_DIR = Path(__file__).resolve().parent
PUBLIC_DIR = APP_DIR / "public"
DATA_DIR = APP_DIR / "data"
DB_PATH = DATA_DIR / "wisdom.db"
PERSONA_DB_PATH = DATA_DIR / "personas.db"

HF_PERSONA_DATASET = "nvidia/Nemotron-Personas-Korea"
HF_ROWS_ENDPOINT = "https://datasets-server.huggingface.co/rows"
HF_SIZE_ENDPOINT = "https://datasets-server.huggingface.co/size"
HF_CONFIG = "default"
HF_SPLIT = "train"
HF_TOTAL_ROWS_FALLBACK = 1_000_000
PERSONA_CACHE_MIN = int(os.environ.get("WISDOM_PANEL_PERSONA_CACHE_MIN", "300"))
PERSONA_FETCH_BATCH = 100

DEFAULT_SOURCE_DIRS = [
    Path(r"C:\Users\yejib\OneDrive\2026-1\04 new brain\김형환 교수님"),
    Path(r"C:\Users\yejib\OneDrive\2026-1\04 new brain\다른 사람의 지식"),
    Path(r"C:\Users\yejib\OneDrive\2026-1\04 new brain\책"),
    Path(r"C:\Users\yejib\OneDrive\2026-1\04 new brain\넥씨오 클럽\01 고객인터뷰"),
]

TEXT_EXTENSIONS = {".txt", ".md", ".markdown"}
PDF_EXTENSIONS = {".pdf"}
MAX_CHUNK_CHARS = 1200
CHUNK_OVERLAP_CHARS = 160


BUSINESS_KEYWORDS = [
    "고객",
    "문제",
    "구매",
    "매출",
    "콘텐츠",
    "비전",
    "사명",
    "질문",
    "선택",
    "집중",
    "실행",
    "가격",
    "신뢰",
    "행동",
    "피드백",
    "사업",
    "1인",
    "브랜드",
    "전환",
    "제안",
    "시장",
]


PERSONAS = [
    {
        "name": "서윤",
        "segment": "콘텐츠형 1인 사업가",
        "profile": "30대 여성, 인스타그램과 블로그로 강의와 상담을 판매하려는 초기 사업가",
        "lens": "콘텐츠는 꾸준히 만들지만 문의와 매출 전환이 약한 상황",
        "trigger": "고객이 자기 이야기라고 느끼는 문장과 다음 행동이 분명할 때",
        "objection": "좋은 말만 많고 구매까지 이어지는 이유가 없으면 바로 넘긴다",
    },
    {
        "name": "민준",
        "segment": "가격 민감 고객",
        "profile": "40대 남성, 부업을 찾지만 비용 대비 효과를 꼼꼼히 따지는 직장인",
        "lens": "가격, 시간, 결과 보장을 먼저 본다",
        "trigger": "작게 시작해도 손해를 줄일 수 있는 실험 구조가 보일 때",
        "objection": "추상적인 비전보다 이번 주에 무엇이 달라지는지 없으면 망설인다",
    },
    {
        "name": "하린",
        "segment": "실행 지연형 창업자",
        "profile": "20대 후반 여성, 아이디어는 많지만 하나를 고르지 못해 실행이 늦다",
        "lens": "선택과 집중, 첫 행동, 체크리스트를 중시한다",
        "trigger": "해야 할 단 하나와 마감 시간이 분명할 때",
        "objection": "옵션이 너무 많거나 단계가 길면 시작하지 않는다",
    },
    {
        "name": "영호",
        "segment": "현장형 자영업자",
        "profile": "50대 남성, 오프라인 경험은 많지만 온라인 마케팅 언어가 낯선 사업자",
        "lens": "고객과의 신뢰, 소개, 재구매, 지역 기반 관계를 본다",
        "trigger": "이미 가진 강점과 고객 언어가 연결될 때",
        "objection": "AI스럽고 번지르르한 말보다 실제 손님 반응을 원한다",
    },
    {
        "name": "지우",
        "segment": "학습형 전문가",
        "profile": "40대 여성, 전문성은 있지만 상품화와 제안서 작성이 어려운 강사",
        "lens": "지식이 고객 문제 해결로 번역되는지 본다",
        "trigger": "내 전문성이 어떤 고객의 어떤 문제를 해결하는지 보일 때",
        "objection": "지식 나열은 많지만 돈을 내야 하는 이유가 약하면 구매하지 않는다",
    },
    {
        "name": "태오",
        "segment": "회의적인 구매자",
        "profile": "30대 남성, AI 도구와 온라인 강의를 많이 사봤고 과장 광고에 예민하다",
        "lens": "근거, 사례, 한계 고지, 실제 검증 방식을 본다",
        "trigger": "과장하지 않고 작게 검증한 증거를 보여줄 때",
        "objection": "100만 페르소나 같은 큰 숫자만 내세우면 오히려 의심한다",
    },
    {
        "name": "다은",
        "segment": "브랜드 감각형 창작자",
        "profile": "30대 여성, 디자인과 말맛에 민감하고 자기다움을 잃기 싫은 창작자",
        "lens": "톤, 세계관, 자기 언어, 팬과의 정서적 연결을 본다",
        "trigger": "팔기 위한 말이 자기다움과 충돌하지 않을 때",
        "objection": "고객 설득만 있고 창작자의 결이 사라지면 끌리지 않는다",
    },
    {
        "name": "상미",
        "segment": "바쁜 운영자",
        "profile": "40대 여성, 교육과 커뮤니티를 운영하며 시간이 늘 부족한 1인 대표",
        "lens": "반복 운영, 템플릿, 자동화, 의사결정 피로 감소를 본다",
        "trigger": "반복되는 고민을 빠르게 정리하고 바로 붙여넣을 결과가 나올 때",
        "objection": "리포트가 길기만 하고 실행 순서가 없으면 다시 열지 않는다",
    },
]


@dataclass
class IndexStats:
    docs: int
    chunks: int
    skipped: list[str]
    updated_at: float | None


@dataclass
class PersonaStats:
    count: int
    total_rows: int
    updated_at: float | None
    last_error: str | None = None


def now_iso(ts: float | None = None) -> str:
    ts = ts or time.time()
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ts))


def read_text_file(path: Path) -> str:
    for encoding in ("utf-8-sig", "utf-8", "cp949", "euc-kr"):
        try:
            return path.read_text(encoding=encoding)
        except UnicodeDecodeError:
            continue
    return path.read_text(encoding="utf-8", errors="replace")


def read_pdf_file(path: Path) -> str:
    try:
        from pypdf import PdfReader  # type: ignore
    except Exception:
        return ""

    try:
        reader = PdfReader(str(path))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n".join(pages)
    except Exception:
        return ""


def normalize_text(text: str) -> str:
    text = text.replace("\ufeff", "")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def chunk_text(text: str) -> list[str]:
    text = normalize_text(text)
    if not text:
        return []

    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks: list[str] = []
    current = ""

    for paragraph in paragraphs:
        if len(paragraph) > MAX_CHUNK_CHARS:
            if current:
                chunks.append(current.strip())
                current = ""
            start = 0
            while start < len(paragraph):
                end = start + MAX_CHUNK_CHARS
                chunks.append(paragraph[start:end].strip())
                start = max(end - CHUNK_OVERLAP_CHARS, end)
            continue

        candidate = f"{current}\n\n{paragraph}".strip() if current else paragraph
        if len(candidate) <= MAX_CHUNK_CHARS:
            current = candidate
        else:
            if current:
                chunks.append(current.strip())
            current = paragraph

    if current:
        chunks.append(current.strip())

    return [c for c in chunks if len(c) >= 80]


def iter_source_files(source_dirs: list[Path]) -> list[Path]:
    files: list[Path] = []
    for source_dir in source_dirs:
        if not source_dir.exists():
            continue
        for path in source_dir.rglob("*"):
            if path.is_file() and path.suffix.lower() in TEXT_EXTENSIONS | PDF_EXTENSIONS:
                files.append(path)
    return sorted(files, key=lambda p: str(p).lower())


def source_label(path: Path, source_dirs: list[Path]) -> str:
    for root in source_dirs:
        try:
            path.relative_to(root)
            return root.name
        except ValueError:
            continue
    return path.parent.name


def connect_db() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def create_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        DROP TABLE IF EXISTS chunks;
        DROP TABLE IF EXISTS docs;
        DROP TABLE IF EXISTS meta;

        CREATE TABLE docs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            path TEXT NOT NULL,
            title TEXT NOT NULL,
            source TEXT NOT NULL,
            extension TEXT NOT NULL,
            size INTEGER NOT NULL,
            modified REAL NOT NULL
        );

        CREATE TABLE chunks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            doc_id INTEGER NOT NULL,
            chunk_index INTEGER NOT NULL,
            title TEXT NOT NULL,
            source TEXT NOT NULL,
            path TEXT NOT NULL,
            text TEXT NOT NULL,
            FOREIGN KEY(doc_id) REFERENCES docs(id)
        );

        CREATE TABLE meta (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );

        CREATE INDEX idx_chunks_doc_id ON chunks(doc_id);
        CREATE INDEX idx_chunks_source ON chunks(source);
        """
    )


def build_index(source_dirs: list[Path] | None = None) -> IndexStats:
    source_dirs = source_dirs or DEFAULT_SOURCE_DIRS
    conn = connect_db()
    create_schema(conn)
    skipped: list[str] = []

    for path in iter_source_files(source_dirs):
        ext = path.suffix.lower()
        if ext in TEXT_EXTENSIONS:
            text = read_text_file(path)
        elif ext in PDF_EXTENSIONS:
            text = read_pdf_file(path)
            if not text:
                skipped.append(f"{path.name}: PDF text extractor unavailable")
                continue
        else:
            continue

        text = normalize_text(text)
        chunks = chunk_text(text)
        if not chunks:
            skipped.append(f"{path.name}: no readable text")
            continue

        stat = path.stat()
        title = path.stem
        source = source_label(path, source_dirs)
        cur = conn.execute(
            """
            INSERT INTO docs(path, title, source, extension, size, modified)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (str(path), title, source, ext, stat.st_size, stat.st_mtime),
        )
        doc_id = cur.lastrowid
        conn.executemany(
            """
            INSERT INTO chunks(doc_id, chunk_index, title, source, path, text)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            [
                (doc_id, index, title, source, str(path), chunk)
                for index, chunk in enumerate(chunks)
            ],
        )

    conn.execute("INSERT INTO meta(key, value) VALUES ('updated_at', ?)", (str(time.time()),))
    conn.execute("INSERT INTO meta(key, value) VALUES ('skipped', ?)", (json.dumps(skipped, ensure_ascii=False),))
    conn.commit()
    stats = get_stats(conn)
    conn.close()
    return stats


def get_stats(conn: sqlite3.Connection | None = None) -> IndexStats:
    should_close = conn is None
    conn = conn or connect_db()
    try:
        docs = conn.execute("SELECT COUNT(*) FROM docs").fetchone()[0]
        chunks = conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
        meta_rows = {
            row["key"]: row["value"]
            for row in conn.execute("SELECT key, value FROM meta").fetchall()
        }
        skipped = json.loads(meta_rows.get("skipped", "[]"))
        updated_at = float(meta_rows["updated_at"]) if "updated_at" in meta_rows else None
        return IndexStats(docs=docs, chunks=chunks, skipped=skipped, updated_at=updated_at)
    except sqlite3.Error:
        return IndexStats(docs=0, chunks=0, skipped=[], updated_at=None)
    finally:
        if should_close:
            conn.close()


def ensure_index() -> IndexStats:
    if not DB_PATH.exists():
        return build_index()
    conn = connect_db()
    stats = get_stats(conn)
    conn.close()
    if stats.docs == 0:
        return build_index()
    return stats


def connect_persona_db() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(PERSONA_DB_PATH)
    conn.row_factory = sqlite3.Row
    create_persona_schema(conn)
    return conn


def create_persona_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS personas (
            uuid TEXT PRIMARY KEY,
            row_idx INTEGER NOT NULL,
            name TEXT NOT NULL,
            age INTEGER,
            sex TEXT,
            occupation TEXT,
            district TEXT,
            province TEXT,
            persona TEXT,
            professional_persona TEXT,
            skills_and_expertise TEXT,
            hobbies_and_interests TEXT,
            career_goals_and_ambitions TEXT,
            raw_json TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS persona_meta (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_personas_age ON personas(age);
        CREATE INDEX IF NOT EXISTS idx_personas_sex ON personas(sex);
        CREATE INDEX IF NOT EXISTS idx_personas_occupation ON personas(occupation);
        CREATE INDEX IF NOT EXISTS idx_personas_province ON personas(province);
        """
    )


def get_persona_stats(conn: sqlite3.Connection | None = None) -> PersonaStats:
    should_close = conn is None
    conn = conn or connect_persona_db()
    try:
        count = conn.execute("SELECT COUNT(*) FROM personas").fetchone()[0]
        meta_rows = {
            row["key"]: row["value"]
            for row in conn.execute("SELECT key, value FROM persona_meta").fetchall()
        }
        total_rows = int(meta_rows.get("total_rows", str(HF_TOTAL_ROWS_FALLBACK)))
        updated_at = float(meta_rows["updated_at"]) if "updated_at" in meta_rows else None
        last_error = meta_rows.get("last_error")
        return PersonaStats(count=count, total_rows=total_rows, updated_at=updated_at, last_error=last_error)
    except sqlite3.Error as exc:
        return PersonaStats(count=0, total_rows=HF_TOTAL_ROWS_FALLBACK, updated_at=None, last_error=str(exc))
    finally:
        if should_close:
            conn.close()


def set_persona_meta(conn: sqlite3.Connection, key: str, value: str) -> None:
    conn.execute(
        """
        INSERT INTO persona_meta(key, value) VALUES(?, ?)
        ON CONFLICT(key) DO UPDATE SET value = excluded.value
        """,
        (key, value),
    )


def fetch_hf_json(endpoint: str, params: dict[str, str | int]) -> dict[str, Any]:
    url = f"{endpoint}?{urlencode(params)}"
    with urlopen(url, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def fetch_hf_total_rows() -> int:
    data = fetch_hf_json(HF_SIZE_ENDPOINT, {"dataset": HF_PERSONA_DATASET})
    return int(data.get("size", {}).get("dataset", {}).get("num_rows") or HF_TOTAL_ROWS_FALLBACK)


def fetch_hf_persona_rows(offset: int, length: int) -> list[dict[str, Any]]:
    data = fetch_hf_json(
        HF_ROWS_ENDPOINT,
        {
            "dataset": HF_PERSONA_DATASET,
            "config": HF_CONFIG,
            "split": HF_SPLIT,
            "offset": offset,
            "length": length,
        },
    )
    rows = data.get("rows") or []
    return [{"row_idx": item.get("row_idx"), **(item.get("row") or {})} for item in rows]


def extract_korean_name(text: str, fallback: str) -> str:
    match = re.search(r"([가-힣]{2,4})\s*씨", text or "")
    if match:
        return match.group(1)
    match = re.search(r"^([가-힣]{2,4})", text or "")
    if match:
        return match.group(1)
    return fallback


def normalize_persona_row(row: dict[str, Any]) -> dict[str, Any]:
    persona_text = str(row.get("persona") or row.get("professional_persona") or "")
    uuid = str(row.get("uuid") or f"row-{row.get('row_idx')}")
    return {
        "uuid": uuid,
        "row_idx": int(row.get("row_idx") or 0),
        "name": extract_korean_name(persona_text, f"페르소나 {str(uuid)[:6]}"),
        "age": int(row["age"]) if row.get("age") is not None else None,
        "sex": row.get("sex"),
        "occupation": row.get("occupation"),
        "district": row.get("district"),
        "province": row.get("province"),
        "persona": row.get("persona"),
        "professional_persona": row.get("professional_persona"),
        "skills_and_expertise": row.get("skills_and_expertise"),
        "hobbies_and_interests": row.get("hobbies_and_interests"),
        "career_goals_and_ambitions": row.get("career_goals_and_ambitions"),
        "raw_json": json.dumps(row, ensure_ascii=False),
    }


def insert_persona_rows(conn: sqlite3.Connection, rows: list[dict[str, Any]]) -> int:
    normalized = [normalize_persona_row(row) for row in rows if row.get("uuid")]
    before = conn.total_changes
    conn.executemany(
        """
        INSERT OR IGNORE INTO personas(
            uuid, row_idx, name, age, sex, occupation, district, province,
            persona, professional_persona, skills_and_expertise,
            hobbies_and_interests, career_goals_and_ambitions, raw_json
        )
        VALUES(
            :uuid, :row_idx, :name, :age, :sex, :occupation, :district, :province,
            :persona, :professional_persona, :skills_and_expertise,
            :hobbies_and_interests, :career_goals_and_ambitions, :raw_json
        )
        """,
        normalized,
    )
    return conn.total_changes - before


def ensure_persona_cache(min_count: int = PERSONA_CACHE_MIN, force: bool = False) -> PersonaStats:
    conn = connect_persona_db()
    try:
        if force:
            conn.execute("DELETE FROM personas")
            conn.execute("DELETE FROM persona_meta")
            conn.commit()

        stats = get_persona_stats(conn)
        if stats.count >= min_count and not force:
            return stats

        try:
            total_rows = fetch_hf_total_rows()
            set_persona_meta(conn, "total_rows", str(total_rows))
        except Exception:
            total_rows = stats.total_rows or HF_TOTAL_ROWS_FALLBACK

        rng = random.Random(20260612 + stats.count)
        attempts = 0
        while get_persona_stats(conn).count < min_count and attempts < 24:
            attempts += 1
            max_offset = max(0, total_rows - PERSONA_FETCH_BATCH)
            offset = rng.randint(0, max_offset)
            rows = fetch_hf_persona_rows(offset, PERSONA_FETCH_BATCH)
            insert_persona_rows(conn, rows)
            set_persona_meta(conn, "updated_at", str(time.time()))
            set_persona_meta(conn, "last_error", "")
            conn.commit()

        return get_persona_stats(conn)
    except Exception as exc:
        set_persona_meta(conn, "last_error", str(exc))
        conn.commit()
        return get_persona_stats(conn)
    finally:
        conn.close()


def terms_from_text(text: str) -> list[str]:
    raw = re.findall(r"[A-Za-z0-9가-힣]{2,}", text.lower())
    stop = {
        "그리고",
        "하지만",
        "있는",
        "없는",
        "위한",
        "합니다",
        "서비스",
        "상품",
        "고객",
        "사업",
    }
    terms: list[str] = []
    for term in raw:
        if term in stop:
            continue
        if term not in terms:
            terms.append(term)
    for keyword in BUSINESS_KEYWORDS:
        if keyword in text and keyword not in terms:
            terms.append(keyword)
    return terms[:24]


def score_chunk(row: sqlite3.Row, terms: list[str]) -> float:
    text = f"{row['title']} {row['source']} {row['text']}".lower()
    score = 0.0
    for term in terms:
        t = term.lower()
        if not t:
            continue
        count = text.count(t)
        if count:
            score += 2.2 * count
        if t in row["title"].lower():
            score += 4
        if t in row["source"].lower():
            score += 1.5
    for keyword in BUSINESS_KEYWORDS:
        if keyword in row["text"]:
            score += 0.35
    return score


def search_knowledge(query: str, limit: int = 10) -> list[dict[str, Any]]:
    ensure_index()
    terms = terms_from_text(query)
    conn = connect_db()
    rows = conn.execute(
        """
        SELECT id, title, source, path, text
        FROM chunks
        """
    ).fetchall()
    conn.close()

    ranked = []
    for row in rows:
        score = score_chunk(row, terms)
        if score > 0 or not terms:
            ranked.append((score, row))

    ranked.sort(key=lambda item: item[0], reverse=True)
    if not ranked:
        ranked = [(0.0, row) for row in rows[:limit]]

    results = []
    for score, row in ranked[:limit]:
        results.append(
            {
                "id": row["id"],
                "title": row["title"],
                "source": row["source"],
                "path": row["path"],
                "score": round(score, 2),
                "excerpt": make_excerpt(row["text"], terms),
            }
        )
    return results


def split_sentences(text: str) -> list[str]:
    cleaned = re.sub(r"\s+", " ", text).strip()
    parts = re.split(r"(?<=[.!?。！？]|[다요죠까])\s+", cleaned)
    return [p.strip() for p in parts if 25 <= len(p.strip()) <= 180]


def make_excerpt(text: str, terms: list[str]) -> str:
    sentences = split_sentences(text)
    if not sentences:
        return text[:260].strip()
    if terms:
        for sentence in sentences:
            if any(term.lower() in sentence.lower() for term in terms):
                return sentence[:260]
    return sentences[0][:260]


def extract_principles(chunks: list[dict[str, Any]], max_items: int = 8) -> list[dict[str, str]]:
    scored: list[tuple[float, dict[str, str]]] = []
    for chunk in chunks:
        for sentence in split_sentences(chunk["excerpt"]):
            score = sum(1 for keyword in BUSINESS_KEYWORDS if keyword in sentence)
            score += 1 if "?" in sentence or "무엇" in sentence or "왜" in sentence else 0
            if score:
                scored.append(
                    (
                        score,
                        {
                            "principle": sentence,
                            "source": chunk["title"],
                            "category": chunk["source"],
                        },
                    )
                )
    if not scored:
        return [
            {
                "principle": chunk["excerpt"][:160],
                "source": chunk["title"],
                "category": chunk["source"],
            }
            for chunk in chunks[:max_items]
        ]
    scored.sort(key=lambda item: item[0], reverse=True)
    seen = set()
    principles: list[dict[str, str]] = []
    for _, item in scored:
        key = item["principle"][:40]
        if key in seen:
            continue
        seen.add(key)
        principles.append(item)
        if len(principles) >= max_items:
            break
    return principles


def choose_personas(payload: dict[str, Any], count: int) -> list[dict[str, str]]:
    nvidia_personas = choose_nvidia_personas(payload, count)
    if nvidia_personas:
        return nvidia_personas

    text = " ".join(str(payload.get(key, "")) for key in ("idea", "audience", "channel", "goal")).lower()
    scored = []
    for persona in PERSONAS:
        blob = f"{persona['segment']} {persona['profile']} {persona['lens']}".lower()
        score = 0
        for term in terms_from_text(text):
            if term in blob:
                score += 2
        if "콘텐츠" in text and "콘텐츠" in blob:
            score += 4
        if "가격" in text and "가격" in blob:
            score += 3
        if "강의" in text and ("강의" in blob or "교육" in blob):
            score += 3
        scored.append((score, persona))
    scored.sort(key=lambda item: item[0], reverse=True)
    selected = [persona for _, persona in scored[: max(3, min(count, len(PERSONAS)))]]
    return selected


def score_nvidia_persona(row: sqlite3.Row, terms: list[str], payload_text: str) -> float:
    searchable = " ".join(
        str(row[key] or "")
        for key in (
            "name",
            "age",
            "sex",
            "occupation",
            "district",
            "province",
            "persona",
            "professional_persona",
            "skills_and_expertise",
            "hobbies_and_interests",
            "career_goals_and_ambitions",
        )
    ).lower()

    score = 0.0
    for term in terms:
        count = searchable.count(term.lower())
        if count:
            score += count * 1.8
            if term.lower() in str(row["occupation"] or "").lower():
                score += 4
            if term.lower() in str(row["province"] or "").lower():
                score += 2

    age = int(row["age"] or 0)
    for decade in re.findall(r"(\d{2})대", payload_text):
        base = int(decade)
        if base <= age <= base + 9:
            score += 9

    sex = str(row["sex"] or "")
    if ("여성" in payload_text or "여자" in payload_text) and sex == "여자":
        score += 5
    if ("남성" in payload_text or "남자" in payload_text) and sex == "남자":
        score += 5

    if "1인" in payload_text and any(word in searchable for word in ("자영", "강사", "대표", "프리랜서", "디자이너", "작가", "교사")):
        score += 5
    if "콘텐츠" in payload_text and any(word in searchable for word in ("디자인", "교육", "언론", "문화", "예술", "강사", "작가")):
        score += 4
    if "가격" in payload_text or "구매" in payload_text:
        score += 0.5

    return score


def choose_nvidia_personas(payload: dict[str, Any], count: int) -> list[dict[str, str]]:
    stats = ensure_persona_cache()
    if stats.count == 0:
        return []

    payload_text = " ".join(str(payload.get(key, "")) for key in ("idea", "audience", "channel", "goal", "price")).lower()
    terms = terms_from_text(payload_text)
    conn = connect_persona_db()
    rows = conn.execute(
        """
        SELECT uuid, row_idx, name, age, sex, occupation, district, province,
               persona, professional_persona, skills_and_expertise,
               hobbies_and_interests, career_goals_and_ambitions
        FROM personas
        """
    ).fetchall()
    conn.close()

    ranked = [(score_nvidia_persona(row, terms, payload_text), row) for row in rows]
    ranked.sort(key=lambda item: item[0], reverse=True)

    selected_rows = [row for score, row in ranked if score > 0][:count]
    if len(selected_rows) < count:
        seen = {row["uuid"] for row in selected_rows}
        fallback = [row for _, row in ranked if row["uuid"] not in seen]
        selected_rows.extend(fallback[: count - len(selected_rows)])

    return [nvidia_row_to_panel_persona(row) for row in selected_rows[:count]]


def nvidia_row_to_panel_persona(row: sqlite3.Row) -> dict[str, str]:
    age = f"{row['age']}세 " if row["age"] else ""
    location = row["district"] or row["province"] or "한국"
    occupation = row["occupation"] or "생활자"
    summary = row["persona"] or row["professional_persona"] or ""
    goals = row["career_goals_and_ambitions"] or ""
    skills = row["skills_and_expertise"] or ""
    profile = f"{age}{row['sex'] or ''}, {location}의 {occupation}".strip(", ")
    lens = goals or skills or summary[:180]
    return {
        "name": row["name"],
        "segment": f"NVIDIA 한국인 페르소나 · {occupation}",
        "profile": profile,
        "lens": lens[:220],
        "trigger": "자기 상황과 연결되는 구체적인 문제, 가격 이유, 다음 행동이 보일 때",
        "objection": "나와 무관한 일반론처럼 보이거나 실제 근거가 부족하면 구매를 미룹니다",
        "source": "nvidia/Nemotron-Personas-Korea",
        "uuid": row["uuid"],
        "persona": summary[:260],
    }


def compact_payload(payload: dict[str, Any]) -> dict[str, str]:
    return {
        "idea": str(payload.get("idea", "")).strip(),
        "audience": str(payload.get("audience", "")).strip(),
        "price": str(payload.get("price", "")).strip(),
        "channel": str(payload.get("channel", "")).strip(),
        "goal": str(payload.get("goal", "")).strip(),
    }


def market_score(payload: dict[str, str], wisdom_count: int) -> dict[str, Any]:
    score = 44
    reasons = []
    if len(payload["idea"]) >= 35:
        score += 12
        reasons.append("아이디어 설명이 비교적 구체적입니다.")
    if payload["audience"]:
        score += 12
        reasons.append("타깃 고객이 분리되어 있습니다.")
    if re.search(r"\d", payload["price"]):
        score += 8
        reasons.append("가격 가설이 있어 검증 질문을 만들 수 있습니다.")
    if payload["channel"]:
        score += 6
        reasons.append("판매 채널 가설이 있습니다.")
    if payload["goal"]:
        score += 6
        reasons.append("검증 목표가 있습니다.")
    if wisdom_count >= 5:
        score += 8
        reasons.append("내 지식 자료에서 연결할 원칙을 충분히 찾았습니다.")
    score = max(1, min(score, 92))
    label = "강한 검증 후보" if score >= 75 else "보완 후 검증" if score >= 58 else "가설 재정의 필요"
    return {"score": score, "label": label, "reasons": reasons}


def generate_copy(payload: dict[str, str], principles: list[dict[str, str]]) -> dict[str, Any]:
    audience = payload["audience"] or "1인 사업가"
    idea = payload["idea"] or "새 서비스"
    principle = principles[0]["principle"] if principles else "고객의 다음 행동을 만드는 제안이 필요합니다."
    audience_label = audience[:28] + ("..." if len(audience) > 28 else "")
    return {
        "headline": f"{audience_label}를 위한 출시 전 가상 고객 검증",
        "subhead": f"좋은 말보다 고객의 막힘, 선택 기준, 다음 행동을 먼저 정리합니다. 제안: {idea[:70]}",
        "angles": [
            "보는 사람은 있는데 사는 사람이 없는 이유",
            "고객이 망설이는 지점을 먼저 꺼내는 콘텐츠",
            "이번 주에 바로 실험할 한 가지 구매 가설",
            "내 지식을 고객 문제 해결 언어로 바꾸는 리포트",
        ],
        "wisdom_anchor": principle,
    }


def generate_debate(payload: dict[str, Any]) -> dict[str, Any]:
    compact = compact_payload(payload)
    persona_count = int(payload.get("personaCount") or 6)
    query = " ".join(compact.values())
    chunks = search_knowledge(query, limit=10)
    principles = extract_principles(chunks)
    personas = choose_personas(compact, persona_count)
    persona_stats = get_persona_stats()
    score = market_score(compact, len(chunks))

    debate_rows = []
    for index, persona in enumerate(personas):
        principle = principles[index % len(principles)] if principles else {
            "principle": "고객 문제와 다음 행동을 분명히 해야 합니다.",
            "source": "기본 원칙",
            "category": "system",
        }
        stance = "긍정" if index % 3 == 0 else "조건부" if index % 3 == 1 else "회의적"
        debate_rows.append(
            {
                "persona": persona,
                "stance": stance,
                "round1": f"{persona['trigger']} 이 제안은 움직일 수 있습니다. 다만 {persona['lens']} 관점에서 먼저 확인해야 합니다.",
                "pushback": f"{persona['objection']}. 그래서 첫 화면이나 첫 문장에 구매 이유와 검증 근거가 보여야 합니다.",
                "wisdom": principle,
                "suggestion": build_persona_suggestion(persona, compact, principle["principle"]),
            }
        )

    risks = build_risks(compact)
    experiments = build_experiments(compact)
    interview_questions = build_interview_questions(compact)
    return {
        "input": compact,
        "score": score,
        "personas": personas,
        "debate": debate_rows,
        "principles": principles,
        "copy": generate_copy(compact, principles),
        "risks": risks,
        "experiments": experiments,
        "interviewQuestions": interview_questions,
        "knowledge": chunks,
        "personaStats": {
            "cached": persona_stats.count,
            "totalRows": persona_stats.total_rows,
            "updatedAt": now_iso(persona_stats.updated_at) if persona_stats.updated_at else None,
            "lastError": persona_stats.last_error,
        },
        "createdAt": now_iso(),
        "engine": "local-rule-v1",
    }


def build_persona_suggestion(persona: dict[str, str], payload: dict[str, str], principle: str) -> str:
    channel = payload["channel"] or "첫 판매 채널"
    price = payload["price"] or "가격"
    return (
        f"{channel}에서는 '{persona['segment']}'가 실제로 쓰는 표현으로 문제를 먼저 말하세요. "
        f"{price}에 대한 저항은 결과물 예시, 작은 체험, 환불/범위 조건으로 낮추고, "
        f"원칙은 이 문장에 가깝습니다: {principle[:90]}"
    )


def build_risks(payload: dict[str, str]) -> list[str]:
    risks = [
        "100만 페르소나라는 규모보다 실제 구매 장벽을 얼마나 잘 묻는지가 더 중요합니다.",
        "가상 토론 결과를 실제 고객 반응으로 단정하면 위험합니다.",
        "리포트가 길어질수록 1인 사업가가 실행하지 못할 가능성이 커집니다.",
    ]
    if not payload["audience"]:
        risks.insert(0, "타깃 고객이 넓어서 토론 결과가 흐려질 수 있습니다.")
    if not re.search(r"\d", payload["price"]):
        risks.insert(0, "가격 가설이 없어 구매 저항을 정확히 검증하기 어렵습니다.")
    return risks[:5]


def build_experiments(payload: dict[str, str]) -> list[dict[str, str]]:
    audience = payload["audience"] or "타깃 고객"
    channel = payload["channel"] or "주 판매 채널"
    return [
        {
            "name": "문제 문장 A/B",
            "action": f"{audience}가 자주 말할 법한 불만 문장 2개를 {channel}에 올리고 저장, 댓글, 문의를 비교합니다.",
            "metric": "저장률, 문의 수, 댓글 속 실제 고민 표현",
        },
        {
            "name": "가격 저항 질문",
            "action": "가격을 보여준 뒤 '망설여지는 이유 하나만 고른다면?'을 묻고 선택지를 수집합니다.",
            "metric": "비싸다, 못 믿겠다, 지금 필요 없다, 사용법 모르겠다 비율",
        },
        {
            "name": "작은 결과물 선공개",
            "action": "유료 결과물의 10퍼센트만 샘플로 보여주고 신청 의사를 받습니다.",
            "metric": "샘플 열람 대비 신청/상담 전환율",
        },
    ]


def build_interview_questions(payload: dict[str, str]) -> list[str]:
    idea = payload["idea"] or "이 제안"
    price = payload["price"] or "이 가격"
    return [
        f"{idea}를 처음 봤을 때 가장 먼저 든 생각은 무엇인가요?",
        "이게 내 문제라고 느껴지는 부분과 아닌 부분은 어디인가요?",
        f"{price}를 보고 망설여지는 이유가 있다면 무엇인가요?",
        "비슷한 문제를 해결하려고 최근에 돈이나 시간을 쓴 적이 있나요?",
        "구매 직전에 꼭 확인하고 싶은 증거는 무엇인가요?",
        "이 제안을 한 문장으로 친구에게 설명한다면 어떻게 말할 것 같나요?",
        "지금 당장 신청하지 않는다면 가장 큰 이유는 무엇인가요?",
    ]


def json_response(handler: BaseHTTPRequestHandler, payload: Any, status: int = 200) -> None:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


class WisdomHandler(BaseHTTPRequestHandler):
    server_version = "WisdomPanel/0.1"

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/status":
            stats = ensure_index()
            persona_stats = ensure_persona_cache()
            json_response(
                self,
                {
                    "docs": stats.docs,
                    "chunks": stats.chunks,
                    "skipped": stats.skipped,
                    "updatedAt": now_iso(stats.updated_at) if stats.updated_at else None,
                    "sources": [str(path) for path in DEFAULT_SOURCE_DIRS],
                    "dbPath": str(DB_PATH),
                    "personaStats": {
                        "cached": persona_stats.count,
                        "totalRows": persona_stats.total_rows,
                        "updatedAt": now_iso(persona_stats.updated_at) if persona_stats.updated_at else None,
                        "lastError": persona_stats.last_error,
                        "dataset": HF_PERSONA_DATASET,
                    },
                },
            )
            return
        self.serve_static(parsed.path)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/rebuild":
            stats = build_index()
            persona_stats = ensure_persona_cache()
            json_response(
                self,
                {
                    "docs": stats.docs,
                    "chunks": stats.chunks,
                    "skipped": stats.skipped,
                    "updatedAt": now_iso(stats.updated_at) if stats.updated_at else None,
                    "personaStats": {
                        "cached": persona_stats.count,
                        "totalRows": persona_stats.total_rows,
                        "updatedAt": now_iso(persona_stats.updated_at) if persona_stats.updated_at else None,
                        "lastError": persona_stats.last_error,
                        "dataset": HF_PERSONA_DATASET,
                    },
                },
            )
            return
        if parsed.path == "/api/personas/rebuild":
            payload = self.read_json()
            target = int(payload.get("target") or PERSONA_CACHE_MIN)
            persona_stats = ensure_persona_cache(min_count=target, force=True)
            json_response(
                self,
                {
                    "cached": persona_stats.count,
                    "totalRows": persona_stats.total_rows,
                    "updatedAt": now_iso(persona_stats.updated_at) if persona_stats.updated_at else None,
                    "lastError": persona_stats.last_error,
                    "dataset": HF_PERSONA_DATASET,
                },
            )
            return
        if parsed.path == "/api/debate":
            try:
                payload = self.read_json()
                result = generate_debate(payload)
                json_response(self, result)
            except Exception as exc:
                json_response(self, {"error": str(exc)}, status=500)
            return
        json_response(self, {"error": "Not found"}, status=404)

    def read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        data = self.rfile.read(length)
        if not data:
            return {}
        return json.loads(data.decode("utf-8"))

    def serve_static(self, path: str) -> None:
        if path in ("", "/"):
            file_path = PUBLIC_DIR / "index.html"
        else:
            safe = path.lstrip("/").replace("/", os.sep)
            file_path = (PUBLIC_DIR / safe).resolve()
            if PUBLIC_DIR.resolve() not in file_path.parents and file_path != PUBLIC_DIR.resolve():
                self.send_error(403)
                return
        if not file_path.exists() or not file_path.is_file():
            self.send_error(404)
            return
        content_type = mimetypes.guess_type(str(file_path))[0] or "application/octet-stream"
        body = file_path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: Any) -> None:
        sys.stderr.write("[%s] %s\n" % (now_iso(), format % args))


class ReusableThreadingHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def run_server(host: str, start_port: int) -> tuple[ReusableThreadingHTTPServer, int]:
    ensure_index()
    ensure_persona_cache()
    for port in range(start_port, start_port + 20):
        try:
            server = ReusableThreadingHTTPServer((host, port), WisdomHandler)
            return server, port
        except OSError:
            continue
    raise RuntimeError(f"No available port from {start_port} to {start_port + 19}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Local wisdom panel MVP")
    parser.add_argument("--host", default=os.environ.get("HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8765")))
    parser.add_argument("--rebuild", action="store_true", help="Rebuild the local knowledge index and exit")
    args = parser.parse_args()

    if args.rebuild:
        stats = build_index()
        print(json.dumps(stats.__dict__, ensure_ascii=False, indent=2))
        return

    server, port = run_server(args.host, args.port)
    print(f"Wisdom Panel running at http://{args.host}:{port}")
    print(f"Knowledge DB: {DB_PATH}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Wisdom Panel")
    finally:
        server.server_close()


if __name__ == "__main__":
    random.seed(7)
    main()

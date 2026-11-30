#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Jude Lee OS — 캡틴의 인문학 북카페 library.json 자동 빌드 스크립트 (확장판)
사용법:
    python build_library.py
    python build_library.py --src ./research --out ./library.json
"""

import os
import re
import json
import argparse
from datetime import datetime
from pathlib import Path

CATEGORY_MAP = [
    ("PHILOSOPHER",     {"key": "philosophy",   "label": "세계 철학자",     "prefix": "PHILOSOPHER"}),
    ("LITERATURE",      {"key": "literature",   "label": "세계 문학 고전",   "prefix": "LITERATURE"}),
    ("AESTHETICS",      {"key": "aesthetics",   "label": "미학 · 예술사",   "prefix": "AESTHETICS"}),
    ("ARCHITECTURE",    {"key": "architecture", "label": "세계 건축 · 공간", "prefix": "ARCHITECTURE"}),
    ("IDEAS",           {"key": "ideas",        "label": "위대한 사상",     "prefix": "IDEAS"}),
    ("PSYCHOLOGY",      {"key": "psychology",   "label": "인간 심리학",     "prefix": "PSYCHOLOGY"}),
    ("SCIENCE",         {"key": "science",      "label": "과학적 발견",     "prefix": "SCIENCE"}),
    ("GREAT_BOOKS",     {"key": "great_books",  "label": "고전 원전",       "prefix": "GREAT-BOOKS"}),
    ("CIVILIZATION",    {"key": "civilization", "label": "세계 문명사",     "prefix": "CIVILIZATION"}),
    ("MYTHOLOGY",       {"key": "mythology",    "label": "신화 · 상징",     "prefix": "MYTHOLOGY"}),
    ("GREAT_QUESTIONS", {"key": "questions",    "label": "위대한 질문",     "prefix": "GREAT-QUESTIONS"}),
    ("CHRONOLOGY",      {"key": "bible",        "label": "성경 · 연대기",   "prefix": "CHRONOLOGY"}),
    ("DAILY_LIFE",      {"key": "bible",        "label": "성경 · 생활문화", "prefix": "DAILY_LIFE"}),
    ("ATLAS_CITY",      {"key": "bible",        "label": "성경 · 고대도시", "prefix": "ATLAS-CITY"}),
    ("ATLAS",           {"key": "bible",        "label": "성경 아틀라스",   "prefix": "ATLAS"}),
    ("ARCHAEOLOGY",     {"key": "bible",        "label": "성경 고고학",     "prefix": "ARCHAEOLOGY"}),
    ("ANCIENT_TEXT",    {"key": "bible",        "label": "고대 근동 원전",  "prefix": "ANCIENT-TEXT"}),
]


def detect_category(filename: str, content: str):
    upper = filename.upper()
    for token, info in CATEGORY_MAP:
        if upper.startswith(token) or f"{token}_" in upper or f"{token}-" in upper:
            return info
    for token, info in CATEGORY_MAP:
        if re.search(rf"\b{token}[-_]\d+", content):
            return info
    return {"key": "etc", "label": "기타 연구", "prefix": "NOTE"}


def extract_meta_field(content: str, keys):
    for key in keys:
        pattern = rf"^\s*[-*]\s*\*\*{re.escape(key)}\s*:?\*\*\s*:?\s*(.+)$"
        m = re.search(pattern, content, flags=re.MULTILINE)
        if m:
            return m.group(1).strip().strip("`")
    return ""


def extract_title(filename: str, content: str):
    # YAML/헤더 스타일 (city: 실로 (Shiloh))
    m_city = re.search(r"\bcity:\s*([^\n]+)", content)
    if m_city:
        return f"고대 도시: {m_city.group(1).strip()}"

    meta_title = extract_meta_field(
        content,
        [
            "인물명", "작품명", "사조명", "건축물 명칭", "사상 명칭",
            "이론·개념 명칭", "발견 또는 이론의 명칭", "원전 제목",
            "문명 및 문화권 명칭", "신화 또는 상징 명칭", "question_title",
            "연구 주제", "사건의 명칭", "유물·유적 명칭", "원전 명칭", "연구 제목",
        ],
    )
    if meta_title:
        return re.sub(r"\s*\([^)]*원어[^)]*\)", "", meta_title).strip()

    m = re.search(r"^#\s+(.+)$", content, flags=re.MULTILINE)
    if m:
        h1 = m.group(1).strip()
        if not re.match(r"^[A-Z_]+_(?:\d+_)?", h1):
            return h1

    stem = Path(filename).stem
    parts = stem.split("_")
    if len(parts) >= 3 and re.match(r"^\d{8}$", parts[-1]):
        if parts[0].upper() == "ATLAS" and parts[1].upper() == "CITY":
            return " ".join(parts[2:-1])
        return " ".join(parts[2:-1]) if re.match(r"^\d+$", parts[1]) else " ".join(parts[1:-1])
    return stem.replace("_", " ")


def extract_summary(content: str):
    for key in ["핵심 요약", "핵심 주장", "핵심 원리", "주요 인문학적 주제", "선정 사유"]:
        val = extract_meta_field(content, [key])
        if val:
            return val[:240] + ("..." if len(val) > 240 else "")

    m = re.search(r"^##\s+.*5분.*\n+([^\n#]+)", content, flags=re.MULTILINE)
    if m:
        text = re.sub(r"\*\*|\*", "", m.group(1).strip())
        return text[:220] + ("..." if len(text) > 220 else "")

    for line in content.splitlines():
        s = line.strip()
        if s and not s.startswith(("#", "*", "-", "|", ">", "title:")):
            clean = re.sub(r"\*\*|\*", "", s)
            return clean[:220] + ("..." if len(clean) > 220 else "")
    return "인문학 · 성경 연구 보고서"


def extract_questions(content: str):
    m = re.search(
        r"^#{2,3}\s+.*(?:사유|생각할 질문|나를 이해하는 질문|작품을 읽는 세 가지 질문|과학적 사고를 배우는 질문|나의 감상 질문|나의 문명 탐험 질문).*?\n([\s\S]*?)(?=\n#{2,3}\s+|\Z)",
        content,
        flags=re.MULTILINE,
    )
    if not m:
        return []
    block = m.group(1)
    qs = re.findall(r"^\s*\d+\.\s+(.+)$", block, flags=re.MULTILINE)
    return [re.sub(r"\*\*|\*", "", q).strip() for q in qs[:3]]


def extract_cross_refs(content: str, own_id: str):
    refs = sorted(set(re.findall(
        r"\b(?:PHILOSOPHER|LITERATURE|AESTHETICS|ARCHITECTURE|IDEAS|PSYCHOLOGY|SCIENCE|GREAT-BOOKS|CIVILIZATION|MYTHOLOGY|GREAT-QUESTIONS|CHRON|ATLAS-CITY|ARCHAEOLOGY|ANCIENT-TEXT)-\d{3}\b",
        content,
    )))
    return [r for r in refs if r != own_id]


def extract_date(filename: str):
    m = re.search(r"(20\d{2})(\d{2})(\d{2})", filename)
    if m:
        return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
    return datetime.now().strftime("%Y-%m-%d")


def extract_id(filename: str, content: str, cat_info: dict, idx: int):
    meta_id = extract_meta_field(content, ["자료 ID", "연구 ID", "research_id", "event_id"])
    if meta_id:
        return meta_id
    m = re.search(r"_(\d{3})_", filename)
    if m:
        return f"{cat_info['prefix']}-{m.group(1)}"
    return f"{cat_info['prefix']}-{idx:03d}"


def build_library(src_dir: str, out_file: str):
    src_path = Path(src_dir)
    if not src_path.exists():
        src_path.mkdir(parents=True, exist_ok=True)

    md_files = sorted(src_path.rglob("*.md"))
    items = []
    seen_ids = set()

    for idx, fp in enumerate(md_files, start=1):
        try:
            content = fp.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            content = fp.read_text(encoding="utf-8-sig", errors="replace")

        cat = detect_category(fp.name, content)
        item_id = extract_id(fp.name, content, cat, idx)
        if item_id in seen_ids:
            item_id = f"{item_id}-{idx}"
        seen_ids.add(item_id)

        title = extract_title(fp.name, content)
        period = extract_meta_field(
            content,
            ["시대", "생몰 연대", "형성 시기", "발견 시기", "집필 및 상연 시기", "전승 시기", "해당 시대와 지역", "발표 시기", "제작 연대"],
        ) or "인문학 아카이브"
        subtitle = extract_meta_field(
            content,
            ["국가 및 지역", "지역 및 문화권", "문화권과 지역", "관련 과학 분야", "연구 분야", "작가", "저자", "출토지 및 소장처"],
        ) or cat["label"]

        items.append({
            "id": item_id,
            "filename": fp.name,
            "category": cat["key"],
            "categoryLabel": cat["label"],
            "title": title,
            "subtitle": subtitle,
            "period": period,
            "date": extract_date(fp.name),
            "summary": extract_summary(content),
            "questions": extract_questions(content),
            "crossRefs": extract_cross_refs(content, item_id),
            "content": content,
        })

    items.sort(key=lambda x: (x["date"], x["id"]), reverse=True)

    payload = {
        "libraryName": "Jude Lee OS — 캡틴의 인문학 북카페",
        "updatedAt": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "totalCount": len(items),
        "items": items,
    }

    out_path = Path(out_file)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[완료] 총 {len(items)}편의 연구를 '{out_path}'로 빌드했습니다.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Jude Lee OS 인문학 북카페 library.json 빌더")
    parser.add_argument("--src", default="./research", help="마크다운 연구 파일 폴더 경로 (기본: ./research)")
    parser.add_argument("--out", default="./library.json", help="출력 JSON 파일 경로 (기본: ./library.json)")
    args = parser.parse_args()
    build_library(args.src, args.out)

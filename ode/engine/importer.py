"""Archive and normalize imported source data (read-only on originals)."""

from __future__ import annotations

import json
import os
import re
import shutil
from typing import Any

from . import config as cfg
from .util import (
    canonical_url,
    detect_prompt_injection,
    extract_xhs_note_id,
    normalize_text,
    sanitize_external_text,
    sha256_bytes,
    sha256_file,
    sha256_text,
    text_hash,
    utcnow,
    iso,
)


DATE_RE = re.compile(r"(\d{4}-\d{2}-\d{2})|(\d{1,2}-\d{2})")


def _load_json(path: str) -> Any:
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def archive_sources(run_path: str, sources_cfg: dict[str, Any]) -> dict[str, Any]:
    """Copy source files into workspace/raw (read-only) and record SHA-256.

    Missing files are recorded as missing; nothing is fabricated.
    """
    raw_dir = os.path.join(run_path, "raw")
    os.makedirs(raw_dir, exist_ok=True)
    archived = []
    for source in sources_cfg.get("sources", []):
        source_id = source["id"]
        original = os.path.abspath(os.path.expanduser(source["path"]))
        entry: dict[str, Any] = {
            "id": source_id,
            "kind": source.get("kind"),
            "original_path": original,
            "required": bool(source.get("required", False)),
            "captured_at": source.get("captured_at"),
            "collection_method": source.get("collection_method"),
            "access_scope": source.get("access_scope"),
            "archived_at": iso(),
        }
        if not os.path.isfile(original):
            entry.update({"status": "missing", "sha256": None, "size_bytes": None, "archived_path": None})
            archived.append(entry)
            continue
        with open(original, "rb") as handle:
            raw_bytes = handle.read()
        digest = sha256_bytes(raw_bytes)
        ext = os.path.splitext(original)[1] or ".json"
        archived_name = f"{source_id}{ext}"
        archived_path = os.path.join(raw_dir, archived_name)
        if not os.path.exists(archived_path):
            with open(archived_path, "wb") as handle:
                handle.write(raw_bytes)
            os.chmod(archived_path, 0o444)
        entry.update({
            "status": "archived",
            "sha256": digest,
            "size_bytes": len(raw_bytes),
            "archived_path": archived_path,
            "archived_rel": f"raw/{archived_name}",
        })
        archived.append(entry)
    return {"sources": archived, "archived_at": iso()}


def archive_reports(run_path: str, sources_cfg: dict[str, Any]) -> dict[str, Any]:
    """Record report archives and r3 artifacts by hash without modifying originals."""
    raw_dir = os.path.join(run_path, "raw")
    os.makedirs(raw_dir, exist_ok=True)
    entries = []
    for report in sources_cfg.get("report_archives", []):
        path = os.path.abspath(os.path.expanduser(report["path"]))
        item: dict[str, Any] = {
            "id": report["id"],
            "original_path": path,
            "captured_at": report.get("captured_at"),
            "access": report.get("access", "read_only_archive"),
        }
        if not os.path.isfile(path):
            item["status"] = "missing"
            entries.append(item)
            continue
        with open(path, "rb") as handle:
            data = handle.read()
        item.update({
            "status": "available",
            "sha256": sha256_bytes(data),
            "size_bytes": len(data),
            "independently_verified": False,
            "limitations": ["secondary_report_archive_not_independently_verified"],
        })
        entries.append(item)

    r3 = sources_cfg.get("r3_artifacts") or {}
    r3_files = []
    root = r3.get("root")
    if root and os.path.isdir(root):
        for rel in [r3.get("final_report"), r3.get("index"), r3.get("state")]:
            if not rel:
                continue
            path = os.path.join(root, rel)
            item = {"path": path, "rel": rel, "status": "missing"}
            if os.path.isfile(path):
                with open(path, "rb") as handle:
                    data = handle.read()
                item.update({"status": "available", "sha256": sha256_bytes(data), "size_bytes": len(data)})
            r3_files.append(item)
        for slice_id in r3.get("slices", []):
            packet = os.path.join(root, "slices", slice_id, "evidence-packet.yaml")
            item = {"slice": slice_id, "path": packet, "status": "missing"}
            if os.path.isfile(packet):
                with open(packet, "rb") as handle:
                    data = handle.read()
                item.update({"status": "available", "sha256": sha256_bytes(data), "size_bytes": len(data)})
            r3_files.append(item)
    else:
        r3_files.append({"path": root, "status": "missing"})
    return {"reports": entries, "r3_artifacts": r3_files}


def _xhs_published_hint(raw_date: str | None) -> str | None:
    if not raw_date:
        return None
    match = DATE_RE.search(raw_date)
    if not match:
        return None
    return match.group(0)


def _record(
    *,
    platform: str,
    source_type: str,
    source_id: str,
    source_url: str,
    author: str,
    title: str,
    text: str,
    keyword: str,
    round_label: str,
    captured_at: str,
    collection_method: str,
    access_scope: str,
    independence_group: str,
    raw_ref: str,
    published_at: str | None = None,
    mock: bool = False,
) -> dict[str, Any]:
    normalized_text = sanitize_external_text(text, max_len=1200)
    combined = normalize_text(f"{title} {normalized_text}")
    content_hash = sha256_text(combined)
    injections = detect_prompt_injection(text)
    return {
        "record_id": f"{platform}:{source_type}:{source_id}",
        "platform": platform,
        "source_type": source_type,
        "source_id": source_id,
        "source_url": source_url,
        "author": sanitize_external_text(author, max_len=120) if author else "",
        "title": sanitize_external_text(title, max_len=300),
        "text": normalized_text,
        "keyword": keyword,
        "round": round_label,
        "captured_at": captured_at,
        "published_at": published_at,
        "collection_method": collection_method,
        "access_scope": access_scope,
        "independence_group": independence_group,
        "raw_ref": raw_ref,
        "content_hash": content_hash,
        "text_hash": text_hash(f"{title} {normalized_text}"),
        "mock": mock,
        "prompt_injection_markers": injections,
    }


def _dedup_key_for_record(rec: dict[str, Any]) -> str:
    source_type = rec["source_type"]
    if source_type == "xiaohongshu_note":
        note_id = extract_xhs_note_id(rec["source_url"]) or rec["source_id"]
        return f"xhs_note:{note_id}"
    if source_type == "xiaohongshu_comment":
        return f"xhs_comment:{rec['source_id']}"
    if source_type == "bilibili_video":
        return f"bili_video:{rec['source_id']}"
    if source_type == "bilibili_comment":
        return f"bili_comment:{rec['source_id']}"
    return f"{source_type}:{rec['content_hash']}"


def normalize_archived(run_path: str, archived_manifest: dict[str, Any], sources_cfg: dict[str, Any]) -> dict[str, Any]:
    """Parse archived raw files into normalized records with cross-round dedup."""
    by_id = {s["id"]: s for s in archived_manifest.get("sources", [])}
    cfg_by_id = {s["id"]: s for s in sources_cfg.get("sources", [])}

    records: list[dict[str, Any]] = []
    seen_keys: dict[str, str] = {}
    duplicates: list[dict[str, Any]] = []
    stats: dict[str, Any] = {}
    missing: list[dict[str, Any]] = []

    def add_record(rec: dict[str, Any]) -> None:
        key = _dedup_key_for_record(rec)
        rec["dedup_key"] = key
        if key in seen_keys:
            duplicates.append({"dedup_key": key, "kept_record_id": seen_keys[key], "dropped_record_id": rec["record_id"], "keyword": rec["keyword"]})
            return
        seen_keys[key] = rec["record_id"]
        records.append(rec)

    for source_id, src in by_id.items():
        cfg_src = cfg_by_id.get(source_id, {})
        kind = cfg_src.get("kind", "")
        if src.get("status") != "archived":
            missing.append({"id": source_id, "path": src.get("original_path"), "reason": "file_missing"})
            stats[source_id] = {"status": "missing", "path": src.get("original_path")}
            continue
        raw_path = src["archived_path"]
        raw_ref = src["archived_rel"]
        try:
            data = _load_json(raw_path)
        except (OSError, json.JSONDecodeError) as exc:
            missing.append({"id": source_id, "path": src.get("original_path"), "reason": f"parse_error: {exc}"})
            stats[source_id] = {"status": "parse_error", "error": str(exc)}
            continue

        captured_at = cfg_src.get("captured_at") or iso()
        method = cfg_src.get("collection_method") or "unknown"
        scope = cfg_src.get("access_scope") or "unknown"
        src_stats: dict[str, Any] = {
            "status": "normalized",
            "sha256": src["sha256"],
            "size_bytes": src["size_bytes"],
            "captured_at": captured_at,
        }

        if kind == "xiaohongshu_search" and isinstance(data, dict):
            keywords = list(data.keys())
            cards = 0
            note_ids: set[str] = set()
            authors: set[str] = set()
            per_kw = {}
            for keyword, items in data.items():
                items = items or []
                per_kw[keyword] = len(items)
                for item in items:
                    cards += 1
                    href = str(item.get("href") or "")
                    note_id = extract_xhs_note_id(href) or sha256_text(normalize_text((item.get("title") or "") + str(item.get("author") or "")))[:24]
                    note_ids.add(note_id)
                    author = normalize_text(item.get("author") or "")
                    if author:
                        authors.add(author)
                    url = canonical_url(href, platform="xiaohongshu") or f"https://www.xiaohongshu.com/explore/{note_id}"
                    add_record(_record(
                        platform="xiaohongshu",
                        source_type="xiaohongshu_note",
                        source_id=note_id,
                        source_url=url,
                        author=author,
                        title=item.get("title") or "",
                        text=item.get("title") or "",
                        keyword=keyword,
                        round_label=source_id,
                        captured_at=captured_at,
                        collection_method=method,
                        access_scope=scope,
                        independence_group="xiaohongshu",
                        raw_ref=raw_ref,
                    ))
            src_stats.update({
                "keywords": len(keywords),
                "keyword_list": keywords,
                "cards": cards,
                "unique_note_ids": len(note_ids),
                "unique_authors": len(authors),
                "cards_per_keyword": per_kw,
                "missing_fields": ["published_at"],
            })

        elif kind == "xiaohongshu_comments" and isinstance(data, list):
            entries = len(data)
            with_comments = 0
            total_comments = 0
            unique_comments: set[str] = set()
            for entry in data:
                title = entry.get("title") or entry.get("note") or ""
                note_author = entry.get("author") or ""
                kw = entry.get("kw") or ""
                href = entry.get("url") or entry.get("href") or ""
                note_id = extract_xhs_note_id(href) or sha256_text(normalize_text(title + note_author))[:24]
                cmts = entry.get("cmts") or []
                if cmts:
                    with_comments += 1
                for index, cmt in enumerate(cmts):
                    text = cmt.get("text") if isinstance(cmt, dict) else str(cmt)
                    if not text:
                        continue
                    total_comments += 1
                    c_hash = sha256_text(f"{note_id}|{text_hash(text)}")[:24]
                    unique_comments.add(c_hash)
                    add_record(_record(
                        platform="xiaohongshu",
                        source_type="xiaohongshu_comment",
                        source_id=c_hash,
                        source_url=f"https://www.xiaohongshu.com/explore/{note_id}#comment-{index}" if len(note_id) >= 16 else f"xhs-note:{note_id}#comment-{index}",
                        author="",
                        title=title,
                        text=text,
                        keyword=kw,
                        round_label=source_id,
                        captured_at=captured_at,
                        collection_method=method,
                        access_scope=scope,
                        independence_group="xiaohongshu",
                        raw_ref=raw_ref,
                    ))
            src_stats.update({
                "note_entries": entries,
                "entries_with_comments": with_comments,
                "entries_without_comments": entries - with_comments,
                "comments_total": total_comments,
                "unique_comments": len(unique_comments),
                "missing_fields": ["published_at", "comment_author"],
            })

        elif kind == "bilibili_videos" and isinstance(data, dict):
            videos = data.get("videos") or []
            authors: set[str] = set()
            keywords: set[str] = set()
            for vid in videos:
                bvid = str(vid.get("bvid") or "")
                if not bvid:
                    continue
                author = normalize_text(vid.get("author") or "")
                if author:
                    authors.add(author)
                if vid.get("kw"):
                    keywords.add(str(vid["kw"]))
                add_record(_record(
                    platform="bilibili",
                    source_type="bilibili_video",
                    source_id=bvid,
                    source_url=f"https://www.bilibili.com/video/{bvid}",
                    author=author,
                    title=vid.get("title") or "",
                    text=vid.get("title") or "",
                    keyword=str(vid.get("kw") or ""),
                    round_label=source_id,
                    captured_at=captured_at,
                    collection_method=method,
                    access_scope=scope,
                    independence_group="bilibili",
                    raw_ref=raw_ref,
                ))
            src_stats.update({
                "videos": len(videos),
                "unique_bvids": len({v.get("bvid") for v in videos if v.get("bvid")}),
                "keywords": sorted(keywords),
                "unique_authors": len(authors),
                "missing_fields": ["published_at_iso"],
            })

        elif kind == "bilibili_comments" and isinstance(data, list):
            bvids: set[str] = set()
            texts: set[str] = set()
            for cmt in data:
                bvid = str(cmt.get("bvid") or "")
                text = cmt.get("text") or ""
                if not text:
                    continue
                bvids.add(bvid)
                c_hash = sha256_text(f"{bvid}|{text_hash(text)}")[:24]
                texts.add(c_hash)
                add_record(_record(
                    platform="bilibili",
                    source_type="bilibili_comment",
                    source_id=c_hash,
                    source_url=f"https://www.bilibili.com/video/{bvid}#comment-{c_hash[:10]}",
                    author="",
                    title=f"B站视频 {bvid} 评论",
                    text=text,
                    keyword="",
                    round_label=source_id,
                    captured_at=captured_at,
                    collection_method=method,
                    access_scope=scope,
                    independence_group="bilibili",
                    raw_ref=raw_ref,
                ))
            src_stats.update({
                "comments_total": len(data),
                "unique_comments": len(texts),
                "videos_covered": len(bvids),
                "missing_fields": ["published_at", "comment_author", "keyword"],
            })
        else:
            src_stats["status"] = "unrecognized_shape"
            src_stats["top_level_type"] = type(data).__name__
        stats[source_id] = src_stats

    normalized_dir = os.path.join(run_path, "normalized")
    os.makedirs(normalized_dir, exist_ok=True)
    with open(os.path.join(normalized_dir, "records.jsonl"), "w", encoding="utf-8") as handle:
        for rec in records:
            handle.write(json.dumps(rec, ensure_ascii=False) + "\n")
    with open(os.path.join(normalized_dir, "dedup_report.json"), "w", encoding="utf-8") as handle:
        json.dump({"total_input_records": len(records) + len(duplicates), "unique_records": len(records), "duplicates": len(duplicates), "duplicate_samples": duplicates[:50]}, handle, ensure_ascii=False, indent=2)

    platforms: dict[str, int] = {}
    source_types: dict[str, int] = {}
    injection_flagged = 0
    for rec in records:
        platforms[rec["platform"]] = platforms.get(rec["platform"], 0) + 1
        source_types[rec["source_type"]] = source_types.get(rec["source_type"], 0) + 1
        if rec["prompt_injection_markers"]:
            injection_flagged += 1

    summary = {
        "generated_at": iso(),
        "unique_records": len(records),
        "duplicate_records_dropped": len(duplicates),
        "by_platform": platforms,
        "by_source_type": source_types,
        "prompt_injection_flagged_records": injection_flagged,
        "sources": stats,
        "missing_sources": missing,
        "limitations": [
            "imported snapshots only; no live platform request was made",
            "published_at often missing or only month-day in raw snapshots",
            "comment authors unavailable; independent author counts are lower bounds",
            "raw search JSON carries xsec_token in original bytes; tokens are never copied into normalized records, evidence or logs",
        ],
    }
    with open(os.path.join(normalized_dir, "summary.json"), "w", encoding="utf-8") as handle:
        json.dump(summary, handle, ensure_ascii=False, indent=2)
    return summary


def load_normalized_records(run_path: str) -> list[dict[str, Any]]:
    path = os.path.join(run_path, "normalized", "records.jsonl")
    if not os.path.exists(path):
        return []
    out = []
    with open(path, "r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def load_normalized_summary(run_path: str) -> dict[str, Any]:
    path = os.path.join(run_path, "normalized", "summary.json")
    if not os.path.exists(path):
        return {}
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


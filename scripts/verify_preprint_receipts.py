"""Fail-closed receipt & epistemic linter for the Verified-SMAT Technical Report.

Enforces SMAT v2 Track V2-D hard-negative walls (`Law V7`, `RC4` §6.4, `W6`,
`HN11`, `HN12`, `HN16`) using Python 3.15 stdlib only at 0 B GPU:

- `HN11` (Zero Fabrication / Receipt Gating):
  - `HN11_INVALID_MANIFEST`: Missing or malformed `RECEIPT_MANIFEST` JSON block.
  - `HN11_MISSING_RECEIPT`: Required receipt slot missing, pending (in publish
    mode), unreadable, or invalid JSON.
  - `HN11_SHA256_MISMATCH`: Verified receipt file SHA-256 differs from manifest.
  - `HN11_PLACEHOLDER_OR_TBD`: Any `RECEIPT_PENDING:*` token in publish mode,
    unknown/mismatched `RECEIPT_PENDING:*` token in outline mode, or any
    unstructured placeholder (`TBD`, `TODO`, `FIXME`, `XXX`, `[INSERT ...]`, etc.).
  - `HN11_UNGROUNDED_EMPIRICAL_NUMBER`: Numeric metric inside
    `<!-- EMPIRICAL_TABLE_START -->..<!-- EMPIRICAL_TABLE_END -->` or
    `{{metric:slot:path=val}}` not backed by a verified receipt JSON value.
- `HN16` (Within-Workstation Paired Controls & Anti-Cross-Hardware Wall):
  - `HN16_MISSING_BASELINE_CONTROL`: Missing paired single-tab `CurlCodeCert` /
    `LlamaCppCodeCert` baseline control alongside `#72 OpenSSLCodeCert`.
  - `HN16_HARDWARE_MISMATCH`: Workstation hardware profile mismatch across
    manifest/receipts or non-zero GPU bytes on a `0 B` GPU CPU lane.
  - `HN16_CROSS_HARDWARE_SUPERIORITY`: Ungated cross-hardware superiority claim
    against MSRA / 128-core EPYC / `$4,595` / 147-agent / GPT-6.3.
- `HN12` (Zero Autonomous Publish & Public Identity Wall):
  - `HN12_AUTONOMOUS_PUBLISH_FORBIDDEN`: Autonomous push/Zenodo/HF upload
    directives outside an explicitly labeled human-only manual checklist, live
    secret tokens, or disallowed branding/domain strings.
  - `HN12_MISSING_ATTRIBUTION`: Missing required author, ORCID, license, AI
    assistance credit, or non-affiliation disclaimer.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

# ---------------------------------------------------------------------------
# Canonical Gate Constants
# ---------------------------------------------------------------------------

REQUIRED_RECEIPT_SLOTS: tuple[str, ...] = (
    "baseline_curl_codecert",
    "baseline_llama_cpp_codecert",
    "smat_openssl72",
    "rail_b_q50g",
    "local_qwen_needle",
    "trace_microscope_smat",
)

BASELINE_CONTROL_SLOTS: tuple[str, ...] = (
    "baseline_curl_codecert",
    "baseline_llama_cpp_codecert",
)

PAIRED_WORKSTATION_SLOTS: tuple[str, ...] = (
    "baseline_curl_codecert",
    "baseline_llama_cpp_codecert",
    "smat_openssl72",
    "rail_b_q50g",
    "trace_microscope_smat",
)

ERR_HN11_INVALID_MANIFEST = "HN11_INVALID_MANIFEST"
ERR_HN11_MISSING_RECEIPT = "HN11_MISSING_RECEIPT"
ERR_HN11_SHA256_MISMATCH = "HN11_SHA256_MISMATCH"
ERR_HN11_PLACEHOLDER_OR_TBD = "HN11_PLACEHOLDER_OR_TBD"
ERR_HN11_UNGROUNDED_EMPIRICAL_NUMBER = "HN11_UNGROUNDED_EMPIRICAL_NUMBER"
ERR_HN16_MISSING_BASELINE_CONTROL = "HN16_MISSING_BASELINE_CONTROL"
ERR_HN16_HARDWARE_MISMATCH = "HN16_HARDWARE_MISMATCH"
ERR_HN16_CROSS_HARDWARE_SUPERIORITY = "HN16_CROSS_HARDWARE_SUPERIORITY"
ERR_HN12_AUTONOMOUS_PUBLISH_FORBIDDEN = "HN12_AUTONOMOUS_PUBLISH_FORBIDDEN"
ERR_HN12_MISSING_ATTRIBUTION = "HN12_MISSING_ATTRIBUTION"

# ---------------------------------------------------------------------------
# Regex Patterns
# ---------------------------------------------------------------------------

_MANIFEST_BLOCK_RE = re.compile(
    r"<!--\s*RECEIPT_MANIFEST_START\s*-->(.*?)<!--\s*RECEIPT_MANIFEST_END\s*-->",
    re.DOTALL,
)
_JSON_FENCE_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL | re.IGNORECASE)
_EMPIRICAL_TABLE_RE = re.compile(
    r"<!--\s*EMPIRICAL_TABLE_START\s*-->(.*?)<!--\s*EMPIRICAL_TABLE_END\s*-->",
    re.DOTALL,
)
_HUMAN_CHECKLIST_RE = re.compile(
    r"<!--\s*HUMAN_ONLY_CHECKLIST_START\s*-->(.*?)<!--\s*HUMAN_ONLY_CHECKLIST_END\s*-->",
    re.DOTALL,
)
_RECEIPT_PENDING_RE = re.compile(
    r"\bRECEIPT_PENDING:([A-Za-z0-9_]+)(?:\.([A-Za-z0-9_.-]+))?\b"
)
_METRIC_BINDING_RE = re.compile(
    r"\{\{metric:([A-Za-z0-9_]+):([A-Za-z0-9_.\[\]-]+)(?:=([^}]+))?\}\}"
)
_SHA256_HEX_RE = re.compile(r"^[0-9a-fA-F]{64}$")

_UNSTRUCTURED_PLACEHOLDER_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("unstructured_tbd_todo", re.compile(r"\b(?:TBD|TODO|FIXME|XXX|TBA)\b")),
    (
        "bracketed_insert_placeholder",
        re.compile(r"\[\s*(?:INSERT|PLACEHOLDER|FILL\s+IN)\b[^\]]*\]", re.IGNORECASE),
    ),
    (
        "angle_placeholder",
        re.compile(r"<\s*(?:PLACEHOLDER|TBD|TODO|INSERT_[^>\s]+)\s*>", re.IGNORECASE),
    ),
    ("double_question_placeholder", re.compile(r"(?<!\?)\?\?%?(?!\?)")),
    (
        "tilde_xx_placeholder",
        re.compile(r"(?:~|approx\.?\s*)XX+(?:\.X+)?%?\b", re.IGNORECASE),
    ),
)

_NUMERIC_LITERAL_RE = re.compile(r"(?<![A-Za-z0-9_])-?\d+(?:,\d{3})*(?:\.\d+)?")

_LABEL_COLUMN_HEADERS: frozenset[str] = frozenset(
    {
        "receipt slot",
        "slot",
        "slot_id",
        "campaign",
        "campaign & topology",
        "lane",
        "metric",
        "counter",
        "telemetry counter",
        "counter / metric",
        "source subsystem",
        "subsystem",
        "model",
        "model / calibration lane",
        "arm",
        "control",
    }
)

# Forbidden public identity/branding tokens assembled dynamically so raw grep
# across source code stays clean per public-identity-publishing.md.
_FORBIDDEN_IDENTITY_TOKENS: tuple[str, ...] = (
    "Google " + "Research",
    "Anthro" + "pic",
    "NATURE " + "2-COL",
    "Nature " + "Preprint PDF",
    "analyt" + "ica.gg",
)

# Secret-detector prefixes assembled via concatenation so raw literal regex
# sweeps across source files yield 0 false positives while staying ruff-clean.
_GH_PREFIXES = "|".join(
    a + b
    for a, b in (("gh", "p"), ("gh", "o"), ("gh", "u"), ("gh", "s"), ("gh", "r"))
)
_GH_PAT_PREFIX = "github" + "_pat_"
_HUB_PREFIX = "h" + "f_"
_GOOGLE_KEY_PREFIX = "AI" + "za"
_SK_KEY_PREFIX = "s" + "k-"
_BEARER_PREFIX = "Bear" + "er"
_KAGGLE_ENV_NAME = "KAGGLE" + "_KEY"
_ZENODO_ENV_NAME = "ZENODO" + "_TOKEN"

_SECRET_TOKEN_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("github_token", re.compile(rf"\b(?:{_GH_PREFIXES})_[A-Za-z0-9]{{20,}}\b")),
    ("github_pat", re.compile(rf"\b{_GH_PAT_PREFIX}[A-Za-z0-9_]{{20,}}\b")),
    ("huggingface_token", re.compile(rf"\b{_HUB_PREFIX}[A-Za-z0-9]{{20,}}\b")),
    ("google_api_key", re.compile(rf"\b{_GOOGLE_KEY_PREFIX}[0-9A-Za-z_-]{{20,}}\b")),
    (
        "sk_secret_key",
        re.compile(rf"\b{_SK_KEY_PREFIX}(?:proj-|ant-|live-|test-)?[A-Za-z0-9_-]{{16,}}\b"),
    ),
    (
        "bearer_auth_token",
        re.compile(rf"(?i)\b{_BEARER_PREFIX}\s+[A-Za-z0-9._~+/=-]{{16,}}\b"),
    ),
    (
        "zenodo_or_kaggle_secret",
        re.compile(
            rf"(?i)\b(?:{_ZENODO_ENV_NAME}|{_KAGGLE_ENV_NAME})\s*[:=]\s*['\"]?[A-Za-z0-9._~+/=-]{{12,}}['\"]?"
        ),
    ),
)

_AUTONOMOUS_PUBLISH_PATTERNS: tuple[tuple[str, re.Pattern[str], bool], ...] = (
    # (label, pattern, allow_negated_prohibition_exemption)
    ("git_push_directive", re.compile(r"(?i)\bgit\s+(?:-[^\n]*?\s+)?push\b"), True),
    (
        "zenodo_publish_flag",
        re.compile(r"(?i)zenodo_publish\.py[^\n]*--publish\b"),
        False,
    ),
    (
        "zenodo_deposit_api",
        re.compile(r"(?i)https?://zenodo\.org/api/deposit/depositions"),
        False,
    ),
    (
        "huggingface_upload_call",
        re.compile(
            r"(?i)(?:HfApi\(\)\.upload_(?:file|folder)|huggingface-cli\s+upload)"
        ),
        False,
    ),
    ("gh_release_create", re.compile(r"(?i)\bgh\s+release\s+create\b"), False),
    (
        "auto_publish_flag_true",
        re.compile(r"(?i)\bauto(?:nomous)?[_-]?publish(?:_allowed)?\s*[:=]\s*true\b"),
        False,
    ),
    (
        "autonomous_publish_verb",
        re.compile(
            r"(?i)\b(?:auto[- ]?publish\s+to\s+(?:zenodo|github|hf|huggingface)|"
            r"automatically\s+(?:push|publish|upload|mint)|"
            r"agent\s+(?:executes?|runs?)\s+(?:git\s+push|zenodo|upload))"
        ),
        True,
    ),
)

_CLAUSE_NEGATION_PREFIX_RE = re.compile(
    r"(?i)\b(?:prohibit(?:s|ed|ing)?|forbid(?:s|den|ding)?|ban(?:s|ned|ning)?|"
    r"disallow(?:s|ed|ing)?|reject(?:s|ed|ing)?|disclaim(?:s|ed|ing)?|"
    r"rules?\s+out|excludes?|avoids?|refrain(?:s|ed|ing)?\s+from|"
    r"cannot|can't|must\s+not|shall\s+not|will\s+not|do(?:es)?\s+not|don't|doesn't|"
    r"neither|nor|never|zero|without|no|0)\b"
)
_NOT_ONLY_RE = re.compile(r"(?i)\bnot\s+only\b")

_MSRA_REGIME_RE = re.compile(
    r"(?i)(?:\bmsra\b|microsoft\s+research|2612\.34628|128[- ]core|\bepyc\b|"
    r"\$4,?595|\b4,?595\b|147[- ]agent|gpt[- ]?6\.3)"
)
_CROSS_HW_RE = re.compile(r"(?i)\bcross[- ]hardware\b")

_SUPERIORITY_PHRASE_RE = re.compile(
    r"(?i)\b(?:"
    r"outperform(?:s|ed|ing)?|"
    r"outclass(?:es|ed|ing)?|"
    r"outstrip(?:s|ped|ping)?|"
    r"beat(?:s|ing)?|"
    r"superior(?:\s+to)?|"
    r"surpass(?:es|ed|ing)?|"
    r"dominate(?:s|d|ing)?|"
    r"eclipse(?:s|d|ing)?|"
    r"wins?\s+against|"
    r"(?:\d+(?:\.\d+)?\s*[x×]\s+)?speedup\s+"
    r"(?:over|vs\.?|versus|against|relative\s+to|compared\s+(?:to|with))|"
    r"\d+(?:\.\d+)?\s*[x×]\s+(?:faster|cheaper|better|speedup|"
    r"lower\s+(?:cost|spend|latency)|"
    r"higher\s+(?:throughput|efficiency|accuracy|roi|performance|score)|"
    r"more\s+(?:efficient|accurate|capable|cost[- ]effective))|"
    r"(?:cost|token|spend|wall[- ]?time|latency)\s+(?:reduction|savings?)\s+"
    r"(?:over|vs\.?|versus|against|relative\s+to|compared\s+(?:to|with))|"
    r"(?:at\s+)?a\s+fraction\s+of\s+(?:the\s+)?(?:cost|spend|budget|time)|"
    r"(?:better|faster|cheaper|stronger)\s+"
    r"(?:than|over|vs\.?|versus|against|relative\s+to|compared\s+(?:to|with))|"
    r"(?:more\s+(?:efficient|accurate|capable|cost[- ]effective)|"
    r"higher\s+(?:efficiency|accuracy|throughput|roi|performance|score)|"
    r"lower\s+(?:cost|spend|latency))\s+"
    r"(?:than|over|vs\.?|versus|against|relative\s+to|compared\s+(?:to|with))|"
    r"improves?\s+(?:upon|over)|"
    r"gains?\s+(?:over|vs\.?|versus|against)\s+"
    r"(?:the\s+)?(?:msra|epyc|128|147|gpt|4,?595|\$4,?595)|"
    r"exceed(?:s|ed|ing)?\s+(?:the\s+)?(?:msra|epyc|128|147|gpt|4,?595|\$4,?595)|"
    r"cross[- ]hardware\s+superiority(?:\s+claims?)?"
    r")\b"
)

_SUFFIX_PROHIBITION_RE = re.compile(
    r"(?i)\b(?:is|are|remain(?:s)?)\s+(?:strictly\s+|explicitly\s+)?"
    r"(?:prohibited|forbidden|banned|disallowed|invalid|excluded|barred|"
    r"not\s+made|not\s+claimed|out\s+of\s+scope)\b"
)

_CONTRASTIVE_PIVOT_RE = re.compile(
    r"(?i),\s*(?=(?:but|yet|however|still|nevertheless)\b)|;\s*"
)
_CONCESSIVE_LEAD_RE = re.compile(
    r"(?i)^\s*(?:while|although|though|even\s+though|despite)\b[^,]+,\s*(.+)$"
)

_REQUIRED_ATTRIBUTION_MARKERS: tuple[tuple[str, str], ...] = (
    ("author_name", "Jordan D. Endres"),
    ("orcid", "0009-0007-1081-324X"),
    ("website", "https://jordanendres.com"),
    ("report_license", "CC-BY-4.0"),
    ("code_license", "MIT"),
    ("ai_assistance", "Gemini 4 Neon xHigh"),
    ("non_affiliation_google", "Google LLC"),
    ("non_affiliation_deepmind", "Google DeepMind"),
    ("non_affiliation_alphabet", "Alphabet Inc."),
    ("non_affiliation_msra", "Microsoft Research"),
    ("non_affiliation_kaggle", "Kaggle"),
    ("non_affiliation_nvidia", "NVIDIA"),
    ("non_affiliation_amd", "AMD"),
    ("non_affiliation_springer", "Springer Nature"),
)

# ---------------------------------------------------------------------------
# Data Structures
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Violation:
    code: str
    gate: str
    message: str
    location: str = ""
    detail: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "gate": self.gate,
            "message": self.message,
            "location": self.location,
            "detail": self.detail,
        }


@dataclass(frozen=True)
class ReceiptCheckResult:
    slot_id: str
    required: bool
    declared_status: str
    path: str | None
    verified: bool
    sha256_expected: str | None
    sha256_actual: str | None
    workstation_profile: str | None
    pending_token: str | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "slot_id": self.slot_id,
            "required": self.required,
            "declared_status": self.declared_status,
            "path": self.path,
            "verified": self.verified,
            "sha256_expected": self.sha256_expected,
            "sha256_actual": self.sha256_actual,
            "workstation_profile": self.workstation_profile,
            "pending_token": self.pending_token,
        }


@dataclass
class LintReport:
    ok: bool
    mode: str
    draft_path: str
    verified_receipts: list[str]
    pending_receipts: list[str]
    missing_receipts: list[str]
    receipt_results: list[ReceiptCheckResult]
    violations: list[Violation]
    checked_metric_bindings: int
    checked_empirical_cells: int

    @property
    def error_codes(self) -> list[str]:
        return sorted({v.code for v in self.violations})

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "mode": self.mode,
            "draft_path": self.draft_path,
            "verified_receipts": self.verified_receipts,
            "pending_receipts": self.pending_receipts,
            "missing_receipts": self.missing_receipts,
            "error_codes": self.error_codes,
            "violation_count": len(self.violations),
            "checked_metric_bindings": self.checked_metric_bindings,
            "checked_empirical_cells": self.checked_empirical_cells,
            "receipt_results": [r.to_dict() for r in self.receipt_results],
            "violations": [v.to_dict() for v in self.violations],
        }


# ---------------------------------------------------------------------------
# JSON Navigation & Grounding Helpers
# ---------------------------------------------------------------------------


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().lower()


def _resolve_json_path(data: Any, dot_path: str) -> tuple[bool, Any]:
    """Resolve a dotted key path (with optional `[idx]` indexing) inside JSON data."""
    cur: Any = data
    for segment in dot_path.split("."):
        if not segment:
            return False, None
        idx_match = re.fullmatch(r"([^\[\]]+)\[(\d+)\]", segment)
        if idx_match:
            key, idx_str = idx_match.group(1), idx_match.group(2)
            if not isinstance(cur, dict) or key not in cur:
                return False, None
            cur = cur[key]
            idx = int(idx_str)
            if not isinstance(cur, list) or idx >= len(cur):
                return False, None
            cur = cur[idx]
        else:
            if isinstance(cur, dict) and segment in cur:
                cur = cur[segment]
            elif isinstance(cur, list) and segment.isdigit():
                idx = int(segment)
                if idx >= len(cur):
                    return False, None
                cur = cur[idx]
            else:
                return False, None
    return True, cur


def _collect_numeric_leaves(obj: Any, out: set[float]) -> None:
    """Recursively collect all non-boolean numeric leaf values from parsed JSON."""
    if isinstance(obj, bool):
        return
    if isinstance(obj, (int, float)):
        val = float(obj)
        if math.isfinite(val):
            out.add(val)
    elif isinstance(obj, dict):
        for v in obj.values():
            _collect_numeric_leaves(v, out)
    elif isinstance(obj, list):
        for item in obj:
            _collect_numeric_leaves(item, out)


def _numeric_matches_leaf(candidate: float, leaves: set[float]) -> bool:
    for leaf in leaves:
        if abs(candidate - leaf) <= 1e-6:
            return True
    return False


def _values_equal(expected_raw: str, actual: Any) -> bool:
    """Compare a rendered binding value string against a JSON leaf value."""
    s = expected_raw.strip()
    if isinstance(actual, bool):
        return s.lower() == ("true" if actual else "false")
    if isinstance(actual, (int, float)):
        cleaned = s.replace(",", "").rstrip("%")
        try:
            return abs(float(cleaned) - float(actual)) <= 1e-6
        except ValueError:
            return False
    return s == str(actual)


def _normalize_hw_id(raw: Any) -> str | None:
    """Extract a normalized workstation/hardware profile identifier."""
    if isinstance(raw, str):
        s = raw.strip().lower()
        return s or None
    if isinstance(raw, dict):
        for key in ("profile_id", "workstation_profile", "hardware_profile", "cpu"):
            val = raw.get(key)
            if isinstance(val, str) and val.strip():
                return val.strip().lower()
    return None


def _extract_receipt_hardware_profile(receipt_json: dict[str, Any]) -> str | None:
    """Inspect top-level and standard nested provenance keys for hardware profile."""
    for key in (
        "workstation_profile",
        "hardware_profile",
        "workstation",
        "host_hardware",
    ):
        if key in receipt_json:
            hw = _normalize_hw_id(receipt_json[key])
            if hw is not None:
                return hw
    for container_key in ("provenance", "environment", "hardware", "host"):
        sub = receipt_json.get(container_key)
        if isinstance(sub, dict):
            hw = _normalize_hw_id(sub)
            if hw is not None:
                return hw
    return None


def _extract_gpu_bytes(receipt_json: dict[str, Any]) -> int | None:
    """Return explicit GPU byte / VRAM usage reported on CPU-lane receipts if present."""
    for key in ("cpu_lane_gpu_bytes", "gpu_bytes", "ollama_vram_bytes"):
        val = receipt_json.get(key)
        if isinstance(val, int) and not isinstance(val, bool):
            return val
    for sub_key in ("provenance", "environment", "hardware"):
        sub = receipt_json.get(sub_key)
        if isinstance(sub, dict):
            for key in ("cpu_lane_gpu_bytes", "gpu_bytes", "ollama_vram_bytes"):
                val = sub.get(key)
                if isinstance(val, int) and not isinstance(val, bool):
                    return val
    return None


def _parse_manifest(text: str) -> tuple[dict[str, Any] | None, str | None]:
    """Extract and parse the fenced JSON manifest block from the markdown draft."""
    match = _MANIFEST_BLOCK_RE.search(text)
    if not match:
        return None, "Missing <!-- RECEIPT_MANIFEST_START --> .. <!-- RECEIPT_MANIFEST_END --> block"
    inner = match.group(1)
    fence_match = _JSON_FENCE_RE.search(inner)
    raw_json = fence_match.group(1) if fence_match else inner.strip()
    try:
        parsed = json.loads(raw_json)
    except json.JSONDecodeError as exc:
        return None, f"Invalid JSON in RECEIPT_MANIFEST block: {exc}"
    if not isinstance(parsed, dict):
        return None, "RECEIPT_MANIFEST root must be a JSON object"
    return parsed, None


# ---------------------------------------------------------------------------
# Gate Checkers
# ---------------------------------------------------------------------------


def _check_receipts_and_hardware(
    manifest: dict[str, Any],
    *,
    mode: Literal["publish", "outline"],
    base_dir: Path,
    violations: list[Violation],
) -> tuple[
    list[ReceiptCheckResult],
    dict[str, dict[str, Any]],
    dict[str, set[float]],
    set[str],
    set[str],
    set[str],
]:
    receipts_obj = manifest.get("receipts")
    if not isinstance(receipts_obj, dict):
        violations.append(
            Violation(
                code=ERR_HN11_INVALID_MANIFEST,
                gate="HN11",
                message="Manifest missing 'receipts' object.",
                location="RECEIPT_MANIFEST",
            )
        )
        return [], {}, {}, set(), set(), set(REQUIRED_RECEIPT_SLOTS)

    manifest_hw_obj = manifest.get("workstation_profile")
    manifest_hw_id = _normalize_hw_id(manifest_hw_obj)
    if manifest_hw_id is None:
        violations.append(
            Violation(
                code=ERR_HN16_HARDWARE_MISMATCH,
                gate="HN16",
                message="Manifest missing top-level workstation_profile.profile_id.",
                location="RECEIPT_MANIFEST.workstation_profile",
            )
        )
    elif isinstance(manifest_hw_obj, dict):
        cpu_gpu_b = manifest_hw_obj.get("cpu_lane_gpu_bytes", 0)
        ollama_b = manifest_hw_obj.get("ollama_vram_bytes", 0)
        if cpu_gpu_b != 0 or ollama_b != 0:
            violations.append(
                Violation(
                    code=ERR_HN16_HARDWARE_MISMATCH,
                    gate="HN16",
                    message=(
                        f"Non-zero GPU budget declared in manifest workstation_profile "
                        f"(cpu_lane_gpu_bytes={cpu_gpu_b}, ollama_vram_bytes={ollama_b})."
                    ),
                    location="RECEIPT_MANIFEST.workstation_profile",
                )
            )

    results: list[ReceiptCheckResult] = []
    loaded_receipts: dict[str, dict[str, Any]] = {}
    numeric_leaves: dict[str, set[float]] = {}
    verified_slots: set[str] = set()
    pending_slots: set[str] = set()
    missing_slots: set[str] = set()
    observed_paired_hw: dict[str, str] = {}

    # Ensure every required slot is declared in the manifest.
    for req_slot in REQUIRED_RECEIPT_SLOTS:
        if req_slot not in receipts_obj:
            missing_slots.add(req_slot)
            violations.append(
                Violation(
                    code=ERR_HN11_MISSING_RECEIPT,
                    gate="HN11",
                    message=f"Required receipt slot '{req_slot}' missing from manifest.",
                    location=f"RECEIPT_MANIFEST.receipts.{req_slot}",
                )
            )
            if req_slot in BASELINE_CONTROL_SLOTS:
                violations.append(
                    Violation(
                        code=ERR_HN16_MISSING_BASELINE_CONTROL,
                        gate="HN16",
                        message=(
                            f"Required within-workstation single-tab baseline control "
                            f"'{req_slot}' missing from manifest."
                        ),
                        location=f"RECEIPT_MANIFEST.receipts.{req_slot}",
                    )
                )

    for slot_id, entry in receipts_obj.items():
        if not isinstance(entry, dict):
            missing_slots.add(slot_id)
            violations.append(
                Violation(
                    code=ERR_HN11_INVALID_MANIFEST,
                    gate="HN11",
                    message=f"Receipt entry '{slot_id}' must be a JSON object.",
                    location=f"RECEIPT_MANIFEST.receipts.{slot_id}",
                )
            )
            continue

        is_required = bool(entry.get("required", slot_id in REQUIRED_RECEIPT_SLOTS))
        if slot_id in REQUIRED_RECEIPT_SLOTS:
            is_required = True
        declared_status = str(entry.get("status", "")).strip().lower()
        raw_path = entry.get("path")
        path_str = str(raw_path).strip() if isinstance(raw_path, str) else None
        sha_expected = (
            str(entry.get("sha256")).strip().lower()
            if isinstance(entry.get("sha256"), str)
            else None
        )
        slot_hw_id = _normalize_hw_id(entry.get("workstation_profile"))
        pending_token = (
            str(entry.get("pending_token")).strip()
            if isinstance(entry.get("pending_token"), str)
            else None
        )

        # Workstation profile match on manifest entry.
        if manifest_hw_id is not None and slot_hw_id is not None:
            if slot_hw_id != manifest_hw_id:
                violations.append(
                    Violation(
                        code=ERR_HN16_HARDWARE_MISMATCH,
                        gate="HN16",
                        message=(
                            f"Receipt slot '{slot_id}' declares workstation_profile "
                            f"'{slot_hw_id}' != manifest '{manifest_hw_id}'."
                        ),
                        location=f"RECEIPT_MANIFEST.receipts.{slot_id}.workstation_profile",
                    )
                )
        elif mode == "publish" and slot_id in PAIRED_WORKSTATION_SLOTS and slot_hw_id is None:
            violations.append(
                Violation(
                    code=ERR_HN16_HARDWARE_MISMATCH,
                    gate="HN16",
                    message=(
                        f"Paired receipt slot '{slot_id}' missing workstation_profile "
                        "in publish mode."
                    ),
                    location=f"RECEIPT_MANIFEST.receipts.{slot_id}.workstation_profile",
                )
            )

        if declared_status == "pending":
            pending_slots.add(slot_id)
            expected_tok = f"RECEIPT_PENDING:{slot_id}"
            if pending_token != expected_tok:
                violations.append(
                    Violation(
                        code=ERR_HN11_PLACEHOLDER_OR_TBD,
                        gate="HN11",
                        message=(
                            f"Pending slot '{slot_id}' must declare pending_token "
                            f"'{expected_tok}', got '{pending_token}'."
                        ),
                        location=f"RECEIPT_MANIFEST.receipts.{slot_id}.pending_token",
                    )
                )
            if mode == "publish" and is_required:
                missing_slots.add(slot_id)
                violations.append(
                    Violation(
                        code=ERR_HN11_MISSING_RECEIPT,
                        gate="HN11",
                        message=(
                            f"Required receipt slot '{slot_id}' is still pending "
                            f"({expected_tok}) in strict publish mode."
                        ),
                        location=f"RECEIPT_MANIFEST.receipts.{slot_id}",
                    )
                )
            results.append(
                ReceiptCheckResult(
                    slot_id=slot_id,
                    required=is_required,
                    declared_status=declared_status,
                    path=path_str,
                    verified=False,
                    sha256_expected=sha_expected,
                    sha256_actual=None,
                    workstation_profile=slot_hw_id,
                    pending_token=pending_token,
                )
            )
            continue

        if declared_status != "verified":
            missing_slots.add(slot_id)
            violations.append(
                Violation(
                    code=ERR_HN11_INVALID_MANIFEST,
                    gate="HN11",
                    message=(
                        f"Receipt slot '{slot_id}' has unsupported status "
                        f"'{declared_status}' (expected 'verified' or 'pending')."
                    ),
                    location=f"RECEIPT_MANIFEST.receipts.{slot_id}.status",
                )
            )
            continue

        # Status == 'verified': file MUST exist, parse as JSON, and SHA-256 match!
        if not path_str:
            missing_slots.add(slot_id)
            violations.append(
                Violation(
                    code=ERR_HN11_MISSING_RECEIPT,
                    gate="HN11",
                    message=f"Verified receipt slot '{slot_id}' has empty path.",
                    location=f"RECEIPT_MANIFEST.receipts.{slot_id}.path",
                )
            )
            continue

        receipt_path = Path(path_str)
        if not receipt_path.is_absolute():
            receipt_path = (base_dir / receipt_path).resolve()

        if not receipt_path.is_file():
            missing_slots.add(slot_id)
            violations.append(
                Violation(
                    code=ERR_HN11_MISSING_RECEIPT,
                    gate="HN11",
                    message=f"Verified receipt file not found on disk for '{slot_id}': {receipt_path}",
                    location=f"RECEIPT_MANIFEST.receipts.{slot_id}.path",
                )
            )
            results.append(
                ReceiptCheckResult(
                    slot_id=slot_id,
                    required=is_required,
                    declared_status=declared_status,
                    path=str(receipt_path),
                    verified=False,
                    sha256_expected=sha_expected,
                    sha256_actual=None,
                    workstation_profile=slot_hw_id,
                    pending_token=pending_token,
                )
            )
            continue

        actual_sha = _sha256_file(receipt_path)
        sha_ok = bool(sha_expected and _SHA256_HEX_RE.match(sha_expected) and actual_sha == sha_expected)
        if not sha_ok:
            violations.append(
                Violation(
                    code=ERR_HN11_SHA256_MISMATCH,
                    gate="HN11",
                    message=(
                        f"SHA-256 mismatch for receipt '{slot_id}': expected "
                        f"'{sha_expected}', actual '{actual_sha}'."
                    ),
                    location=f"RECEIPT_MANIFEST.receipts.{slot_id}.sha256",
                    detail={"expected": sha_expected, "actual": actual_sha},
                )
            )

        try:
            parsed_receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            missing_slots.add(slot_id)
            violations.append(
                Violation(
                    code=ERR_HN11_MISSING_RECEIPT,
                    gate="HN11",
                    message=f"Receipt '{slot_id}' failed JSON parsing: {exc}",
                    location=f"RECEIPT_MANIFEST.receipts.{slot_id}.path",
                )
            )
            continue

        if not isinstance(parsed_receipt, dict):
            missing_slots.add(slot_id)
            violations.append(
                Violation(
                    code=ERR_HN11_MISSING_RECEIPT,
                    gate="HN11",
                    message=f"Receipt '{slot_id}' JSON root must be an object.",
                    location=f"RECEIPT_MANIFEST.receipts.{slot_id}.path",
                )
            )
            continue

        # Check embedded receipt workstation/hardware provenance if present.
        embedded_hw = _extract_receipt_hardware_profile(parsed_receipt)
        effective_hw = embedded_hw or slot_hw_id
        if embedded_hw is not None and manifest_hw_id is not None and embedded_hw != manifest_hw_id:
            violations.append(
                Violation(
                    code=ERR_HN16_HARDWARE_MISMATCH,
                    gate="HN16",
                    message=(
                        f"Receipt JSON '{slot_id}' reports hardware '{embedded_hw}' "
                        f"!= manifest workstation '{manifest_hw_id}'."
                    ),
                    location=f"RECEIPT_MANIFEST.receipts.{slot_id}",
                    detail={"receipt_hardware": embedded_hw, "manifest_hardware": manifest_hw_id},
                )
            )
        if slot_id in PAIRED_WORKSTATION_SLOTS and effective_hw is not None:
            observed_paired_hw[slot_id] = effective_hw

        # Check 0 B GPU invariant on CPU-lane receipts if reported.
        if slot_id in PAIRED_WORKSTATION_SLOTS:
            gpu_bytes = _extract_gpu_bytes(parsed_receipt)
            if gpu_bytes is not None and gpu_bytes > 0:
                violations.append(
                    Violation(
                        code=ERR_HN16_HARDWARE_MISMATCH,
                        gate="HN16",
                        message=(
                            f"CPU-lane receipt '{slot_id}' reports non-zero GPU usage "
                            f"({gpu_bytes} B > 0 B)."
                        ),
                        location=f"RECEIPT_MANIFEST.receipts.{slot_id}",
                    )
                )

        # Verify manifest expected_metrics against live receipt JSON.
        expected_metrics = entry.get("expected_metrics")
        if isinstance(expected_metrics, dict):
            for m_path, m_val in expected_metrics.items():
                found, actual_val = _resolve_json_path(parsed_receipt, str(m_path))
                if not found or not _values_equal(str(m_val), actual_val):
                    violations.append(
                        Violation(
                            code=ERR_HN11_UNGROUNDED_EMPIRICAL_NUMBER,
                            gate="HN11",
                            message=(
                                f"Manifest expected_metrics mismatch for '{slot_id}.{m_path}': "
                                f"expected {m_val!r}, actual {actual_val!r} (found={found})."
                            ),
                            location=f"RECEIPT_MANIFEST.receipts.{slot_id}.expected_metrics.{m_path}",
                        )
                    )

        leaves: set[float] = set()
        _collect_numeric_leaves(parsed_receipt, leaves)
        loaded_receipts[slot_id] = parsed_receipt
        numeric_leaves[slot_id] = leaves
        if sha_ok:
            verified_slots.add(slot_id)

        results.append(
            ReceiptCheckResult(
                slot_id=slot_id,
                required=is_required,
                declared_status=declared_status,
                path=str(receipt_path),
                verified=sha_ok,
                sha256_expected=sha_expected,
                sha256_actual=actual_sha,
                workstation_profile=effective_hw,
                pending_token=pending_token,
            )
        )

    # Paired-control cross-slot checks (HN16):
    # 1. If publish mode OR smat_openssl72 is verified, BOTH single-tab CodeCert
    #    baseline receipts MUST be verified.
    require_verified_baselines = mode == "publish" or ("smat_openssl72" in verified_slots)
    if require_verified_baselines:
        for base_slot in BASELINE_CONTROL_SLOTS:
            if base_slot in receipts_obj and base_slot not in verified_slots:
                violations.append(
                    Violation(
                        code=ERR_HN16_MISSING_BASELINE_CONTROL,
                        gate="HN16",
                        message=(
                            f"Paired single-tab CodeCert baseline '{base_slot}' is not "
                            "verified alongside '#72 OpenSSLCodeCert'."
                        ),
                        location=f"RECEIPT_MANIFEST.receipts.{base_slot}",
                    )
                )

    # 2. All paired control + treatment slots must share one identical workstation profile.
    unique_hw = set(observed_paired_hw.values())
    if len(unique_hw) > 1:
        violations.append(
            Violation(
                code=ERR_HN16_HARDWARE_MISMATCH,
                gate="HN16",
                message=(
                    "Paired control and SMAT treatment receipts span multiple "
                    f"workstation profiles: {sorted(unique_hw)}."
                ),
                location="RECEIPT_MANIFEST.receipts",
                detail={"profiles_by_slot": observed_paired_hw},
            )
        )

    return results, loaded_receipts, numeric_leaves, verified_slots, pending_slots, missing_slots


def _check_placeholders(
    text: str,
    *,
    mode: Literal["publish", "outline"],
    pending_slots: set[str],
    all_declared_slots: set[str],
    violations: list[Violation],
) -> None:
    # 1. Structured RECEIPT_PENDING:<slot_id>[.<field>] tokens.
    for match in _RECEIPT_PENDING_RE.finditer(text):
        slot_id = match.group(1)
        token = match.group(0)
        line_no = text.count("\n", 0, match.start()) + 1
        if mode == "publish":
            violations.append(
                Violation(
                    code=ERR_HN11_PLACEHOLDER_OR_TBD,
                    gate="HN11",
                    message=(
                        f"Unresolved pending receipt token '{token}' is forbidden "
                        "in strict publish mode."
                    ),
                    location=f"line:{line_no}",
                )
            )
        else:
            if slot_id not in all_declared_slots or slot_id not in pending_slots:
                violations.append(
                    Violation(
                        code=ERR_HN11_PLACEHOLDER_OR_TBD,
                        gate="HN11",
                        message=(
                            f"Token '{token}' references slot '{slot_id}' which is "
                            "not declared as pending in RECEIPT_MANIFEST."
                        ),
                        location=f"line:{line_no}",
                    )
                )

    # 2. Unstructured TBD/TODO/FIXME/XXX/placeholder markers (ALWAYS forbidden).
    for label, pattern in _UNSTRUCTURED_PLACEHOLDER_PATTERNS:
        for match in pattern.finditer(text):
            line_no = text.count("\n", 0, match.start()) + 1
            violations.append(
                Violation(
                    code=ERR_HN11_PLACEHOLDER_OR_TBD,
                    gate="HN11",
                    message=(
                        f"Unstructured placeholder '{match.group(0)}' ({label}) "
                        "is forbidden; use verified receipt bindings or structured "
                        "RECEIPT_PENDING:<slot_id> in outline mode."
                    ),
                    location=f"line:{line_no}",
                )
            )


def _check_metric_bindings(
    text: str,
    *,
    verified_slots: set[str],
    loaded_receipts: dict[str, dict[str, Any]],
    violations: list[Violation],
) -> int:
    checked = 0
    for match in _METRIC_BINDING_RE.finditer(text):
        checked += 1
        slot_id = match.group(1)
        dot_path = match.group(2)
        rendered_val = match.group(3)
        line_no = text.count("\n", 0, match.start()) + 1

        if slot_id not in verified_slots or slot_id not in loaded_receipts:
            violations.append(
                Violation(
                    code=ERR_HN11_UNGROUNDED_EMPIRICAL_NUMBER,
                    gate="HN11",
                    message=(
                        f"Metric binding '{match.group(0)}' references unverified "
                        f"or missing receipt slot '{slot_id}'."
                    ),
                    location=f"line:{line_no}",
                )
            )
            continue

        found, actual_val = _resolve_json_path(loaded_receipts[slot_id], dot_path)
        if not found:
            violations.append(
                Violation(
                    code=ERR_HN11_UNGROUNDED_EMPIRICAL_NUMBER,
                    gate="HN11",
                    message=(
                        f"Metric binding '{match.group(0)}' path '{dot_path}' does "
                        f"not exist in verified receipt '{slot_id}'."
                    ),
                    location=f"line:{line_no}",
                )
            )
            continue

        if rendered_val is not None and not _values_equal(rendered_val, actual_val):
            violations.append(
                Violation(
                    code=ERR_HN11_UNGROUNDED_EMPIRICAL_NUMBER,
                    gate="HN11",
                    message=(
                        f"Metric binding '{match.group(0)}' rendered value "
                        f"'{rendered_val}' != verified JSON value {actual_val!r}."
                    ),
                    location=f"line:{line_no}",
                )
            )
    return checked


def _split_markdown_row(line: str) -> list[str]:
    stripped = line.strip().removeprefix("|").removesuffix("|")
    return [cell.strip() for cell in stripped.split("|")]


def _is_separator_row(cells: list[str]) -> bool:
    return bool(cells) and all(re.fullmatch(r":?-{2,}:?", c.replace(" ", "")) for c in cells)


def _check_empirical_tables(
    text: str,
    *,
    verified_slots: set[str],
    all_declared_slots: set[str],
    numeric_leaves: dict[str, set[float]],
    violations: list[Violation],
) -> int:
    checked_cells = 0
    for block_match in _EMPIRICAL_TABLE_RE.finditer(text):
        block = block_match.group(1)
        block_start_line = text.count("\n", 0, block_match.start()) + 1
        lines = block.splitlines()

        headers: list[str] = []
        slot_col_idx: int | None = None

        for offset, raw_line in enumerate(lines):
            line_no = block_start_line + offset
            stripped = raw_line.strip()
            if not stripped.startswith("|"):
                continue
            cells = _split_markdown_row(stripped)
            if not headers:
                headers = [c.strip().lower() for c in cells]
                for idx, h in enumerate(headers):
                    if h in {"receipt slot", "slot", "slot_id"}:
                        slot_col_idx = idx
                        break
                continue
            if _is_separator_row(cells):
                continue

            # Determine row's receipt slot if explicitly named.
            row_slot: str | None = None
            if slot_col_idx is not None and slot_col_idx < len(cells):
                cand = cells[slot_col_idx].strip("` ")
                if cand in all_declared_slots:
                    row_slot = cand
            if row_slot is None:
                for c in cells:
                    cand = c.strip("` ")
                    if cand in all_declared_slots:
                        row_slot = cand
                        break
            if row_slot is None:
                m_bind = _METRIC_BINDING_RE.search(stripped)
                if m_bind and m_bind.group(1) in all_declared_slots:
                    row_slot = m_bind.group(1)

            for col_idx, cell in enumerate(cells):
                header_name = headers[col_idx] if col_idx < len(headers) else ""
                # Skip explicit identifier/label columns (except never skip the
                # value column in a 2-column table).
                if header_name in _LABEL_COLUMN_HEADERS and not (
                    len(headers) == 2 and col_idx == 1
                ):
                    continue

                checked_cells += 1
                # Remove already-validated metric bindings and RECEIPT_PENDING tokens
                # so digits inside slot names (e.g. openssl72, q50g) are not flagged.
                scrubbed = _METRIC_BINDING_RE.sub(" ", cell)
                scrubbed = _RECEIPT_PENDING_RE.sub(" ", scrubbed)

                nums = _NUMERIC_LITERAL_RE.findall(scrubbed)
                if not nums:
                    continue

                if row_slot is None or row_slot not in verified_slots:
                    violations.append(
                        Violation(
                            code=ERR_HN11_UNGROUNDED_EMPIRICAL_NUMBER,
                            gate="HN11",
                            message=(
                                f"Empirical table cell '{cell}' contains numeric "
                                f"value(s) {nums} without a verified receipt slot "
                                f"(row_slot={row_slot!r})."
                            ),
                            location=f"line:{line_no}:col:{col_idx}",
                        )
                    )
                    continue

                leaves = numeric_leaves.get(row_slot, set())
                for raw_num in nums:
                    val = float(raw_num.replace(",", ""))
                    if not _numeric_matches_leaf(val, leaves):
                        violations.append(
                            Violation(
                                code=ERR_HN11_UNGROUNDED_EMPIRICAL_NUMBER,
                                gate="HN11",
                                message=(
                                    f"Empirical table value '{raw_num}' in cell "
                                    f"'{cell}' is not backed by any numeric value in "
                                    f"verified receipt '{row_slot}'."
                                ),
                                location=f"line:{line_no}:col:{col_idx}",
                                detail={"value": raw_num, "slot_id": row_slot},
                            )
                        )
    return checked_cells


def _clause_is_negated_or_prohibited(clause: str, match_start: int, match_end: int) -> bool:
    prefix = clause[:match_start]
    suffix = clause[match_end:]

    # Strip "not only" so "not only outperforms MSRA" is NOT treated as negation.
    prefix_clean = _NOT_ONLY_RE.sub(" ", prefix)
    if _CLAUSE_NEGATION_PREFIX_RE.search(prefix_clean):
        return True
    return bool(_SUFFIX_PROHIBITION_RE.search(suffix))


def _strip_manifest_and_code_fences(text: str) -> str:
    """Replace manifest block and fenced code blocks with blank lines preserving line numbers."""

    def _preserve_newlines(match: re.Match[str]) -> str:
        return "\n" * match.group(0).count("\n")

    cleaned = _MANIFEST_BLOCK_RE.sub(_preserve_newlines, text)
    cleaned = re.sub(r"```.*?```", _preserve_newlines, cleaned, flags=re.DOTALL)
    return cleaned


def _check_cross_hardware_superiority(text: str, violations: list[Violation]) -> None:
    prose = _strip_manifest_and_code_fences(text)
    for line_no, raw_line in enumerate(prose.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        # Split sentences without breaking version/arXiv/decimal numbers (e.g. 6.3, 2612.34628).
        sentences = re.split(r"(?<=[!?])\s+|(?<!\d)\.(?:\s+|$)", line)
        for sentence in sentences:
            sent = sentence.strip()
            if not sent:
                continue
            has_msra_ctx = bool(_MSRA_REGIME_RE.search(sent))
            has_cross_hw_ctx = bool(_CROSS_HW_RE.search(sent))
            if not (has_msra_ctx or has_cross_hw_ctx):
                continue

            # Evaluate sub-clauses split on contrastive pivots AND concessive main clauses.
            sub_clauses: list[str] = []
            for part in _CONTRASTIVE_PIVOT_RE.split(sent):
                part_s = part.strip()
                if not part_s:
                    continue
                concessive = _CONCESSIVE_LEAD_RE.match(part_s)
                if concessive:
                    # Evaluate the main clause independently so a concessive lead like
                    # "Although non-comparable, our system outperforms MSRA" cannot mask it.
                    sub_clauses.append(concessive.group(1).strip())
                else:
                    sub_clauses.append(part_s)

            for clause in sub_clauses:
                for sup_match in _SUPERIORITY_PHRASE_RE.finditer(clause):
                    if not _clause_is_negated_or_prohibited(
                        clause, sup_match.start(), sup_match.end()
                    ):
                        violations.append(
                            Violation(
                                code=ERR_HN16_CROSS_HARDWARE_SUPERIORITY,
                                gate="HN16",
                                message=(
                                    "Prohibited cross-hardware superiority claim "
                                    f"detected ('{sup_match.group(0)}') in MSRA / "
                                    f"cross-hardware context: {clause!r}"
                                ),
                                location=f"line:{line_no}",
                            )
                        )
                        break


def _check_publish_and_identity_walls(
    text: str,
    manifest: dict[str, Any] | None,
    violations: list[Violation],
) -> None:
    # 1. Manifest publishing policy wall.
    if manifest is not None:
        pub = manifest.get("publishing")
        if not isinstance(pub, dict):
            violations.append(
                Violation(
                    code=ERR_HN12_AUTONOMOUS_PUBLISH_FORBIDDEN,
                    gate="HN12",
                    message="Manifest missing 'publishing' policy block.",
                    location="RECEIPT_MANIFEST.publishing",
                )
            )
        else:
            if pub.get("autonomous_publish_allowed") is not False:
                violations.append(
                    Violation(
                        code=ERR_HN12_AUTONOMOUS_PUBLISH_FORBIDDEN,
                        gate="HN12",
                        message=(
                            "Manifest publishing.autonomous_publish_allowed MUST be false."
                        ),
                        location="RECEIPT_MANIFEST.publishing.autonomous_publish_allowed",
                    )
                )
            if pub.get("human_only_release_gate") is not True:
                violations.append(
                    Violation(
                        code=ERR_HN12_AUTONOMOUS_PUBLISH_FORBIDDEN,
                        gate="HN12",
                        message=(
                            "Manifest publishing.human_only_release_gate MUST be true."
                        ),
                        location="RECEIPT_MANIFEST.publishing.human_only_release_gate",
                    )
                )

    # 2. Forbidden identity / branding strings across the ENTIRE draft.
    lowered = text.lower()
    for token in _FORBIDDEN_IDENTITY_TOKENS:
        idx = lowered.find(token.lower())
        if idx != -1:
            line_no = text.count("\n", 0, idx) + 1
            violations.append(
                Violation(
                    code=ERR_HN12_AUTONOMOUS_PUBLISH_FORBIDDEN,
                    gate="HN12",
                    message=(
                        f"Forbidden public-identity / branding token '{token}' "
                        "found in document."
                    ),
                    location=f"line:{line_no}",
                )
            )

    # 3. Live secret tokens across the ENTIRE draft.
    for label, pattern in _SECRET_TOKEN_PATTERNS:
        for match in pattern.finditer(text):
            line_no = text.count("\n", 0, match.start()) + 1
            violations.append(
                Violation(
                    code=ERR_HN12_AUTONOMOUS_PUBLISH_FORBIDDEN,
                    gate="HN12",
                    message=f"Live credential/secret pattern ({label}) found in document.",
                    location=f"line:{line_no}",
                )
            )

    # 4. Human-only checklist hygiene & autonomous publish scan outside checklist.
    checklist_spans: list[tuple[int, int]] = []
    for chk_match in _HUMAN_CHECKLIST_RE.finditer(text):
        checklist_spans.append((chk_match.start(), chk_match.end()))
        body = chk_match.group(1)
        if not re.search(r"(?i)human[- ]only|human[- ]executed", body):
            line_no = text.count("\n", 0, chk_match.start()) + 1
            violations.append(
                Violation(
                    code=ERR_HN12_AUTONOMOUS_PUBLISH_FORBIDDEN,
                    gate="HN12",
                    message=(
                        "HUMAN_ONLY_CHECKLIST block missing explicit HUMAN-ONLY / "
                        "human-executed guard label."
                    ),
                    location=f"line:{line_no}",
                )
            )
        if re.search(r"(?i)\bauto(?:nomous)?[_-]?publish(?:_allowed)?\s*[:=]\s*true\b", body):
            line_no = text.count("\n", 0, chk_match.start()) + 1
            violations.append(
                Violation(
                    code=ERR_HN12_AUTONOMOUS_PUBLISH_FORBIDDEN,
                    gate="HN12",
                    message="Autonomous publish flag=true forbidden even inside checklist.",
                    location=f"line:{line_no}",
                )
            )

    def _inside_checklist(pos: int) -> bool:
        return any(s <= pos < e for s, e in checklist_spans)

    for label, pattern, allow_neg_exemption in _AUTONOMOUS_PUBLISH_PATTERNS:
        for match in pattern.finditer(text):
            if _inside_checklist(match.start()):
                continue
            line_start = text.rfind("\n", 0, match.start()) + 1
            line_end = text.find("\n", match.end())
            if line_end == -1:
                line_end = len(text)
            line_text = text[line_start:line_end]
            rel_start = match.start() - line_start
            rel_end = match.end() - line_start
            if allow_neg_exemption and _clause_is_negated_or_prohibited(
                line_text, rel_start, rel_end
            ):
                continue
            line_no = text.count("\n", 0, match.start()) + 1
            violations.append(
                Violation(
                    code=ERR_HN12_AUTONOMOUS_PUBLISH_FORBIDDEN,
                    gate="HN12",
                    message=(
                        f"Autonomous publish / upload directive ({label}: "
                        f"'{match.group(0)}') forbidden outside HUMAN_ONLY_CHECKLIST."
                    ),
                    location=f"line:{line_no}",
                )
            )

    # 5. Required attribution, license, and non-affiliation disclaimer markers.
    for marker_name, needle in _REQUIRED_ATTRIBUTION_MARKERS:
        if needle not in text:
            violations.append(
                Violation(
                    code=ERR_HN12_MISSING_ATTRIBUTION,
                    gate="HN12",
                    message=(
                        f"Missing required attribution/non-affiliation marker "
                        f"({marker_name}: '{needle}')."
                    ),
                    location="document",
                )
            )


# ---------------------------------------------------------------------------
# Public Entrypoint
# ---------------------------------------------------------------------------


def verify_preprint(
    draft_path: Path,
    *,
    mode: Literal["publish", "outline"] = "publish",
    base_dir: Path | None = None,
) -> LintReport:
    """Lint a Verified-SMAT preprint draft or outline fail-closed."""
    resolved_draft = draft_path.resolve()
    resolved_base = (base_dir or resolved_draft.parent).resolve()
    text = resolved_draft.read_text(encoding="utf-8")

    violations: list[Violation] = []
    manifest, manifest_err = _parse_manifest(text)
    if manifest is None:
        violations.append(
            Violation(
                code=ERR_HN11_INVALID_MANIFEST,
                gate="HN11",
                message=manifest_err or "Invalid RECEIPT_MANIFEST",
                location="RECEIPT_MANIFEST",
            )
        )
        receipt_results: list[ReceiptCheckResult] = []
        loaded_receipts: dict[str, dict[str, Any]] = {}
        numeric_leaves: dict[str, set[float]] = {}
        verified_slots: set[str] = set()
        pending_slots: set[str] = set()
        missing_slots: set[str] = set(REQUIRED_RECEIPT_SLOTS)
        all_declared_slots: set[str] = set()
    else:
        receipts_raw = manifest.get("receipts")
        all_declared_slots = (
            set(receipts_raw.keys()) if isinstance(receipts_raw, dict) else set()
        )
        (
            receipt_results,
            loaded_receipts,
            numeric_leaves,
            verified_slots,
            pending_slots,
            missing_slots,
        ) = _check_receipts_and_hardware(
            manifest,
            mode=mode,
            base_dir=resolved_base,
            violations=violations,
        )

    _check_placeholders(
        text,
        mode=mode,
        pending_slots=pending_slots,
        all_declared_slots=all_declared_slots,
        violations=violations,
    )
    checked_bindings = _check_metric_bindings(
        text,
        verified_slots=verified_slots,
        loaded_receipts=loaded_receipts,
        violations=violations,
    )
    checked_cells = _check_empirical_tables(
        text,
        verified_slots=verified_slots,
        all_declared_slots=all_declared_slots,
        numeric_leaves=numeric_leaves,
        violations=violations,
    )
    _check_cross_hardware_superiority(text, violations)
    _check_publish_and_identity_walls(text, manifest, violations)

    return LintReport(
        ok=len(violations) == 0,
        mode=mode,
        draft_path=str(resolved_draft),
        verified_receipts=sorted(verified_slots),
        pending_receipts=sorted(pending_slots),
        missing_receipts=sorted(missing_slots),
        receipt_results=receipt_results,
        violations=violations,
        checked_metric_bindings=checked_bindings,
        checked_empirical_cells=checked_cells,
    )


def _build_arg_parser() -> argparse.ArgumentParser:
    default_draft = Path(__file__).resolve().parent / "verified_smat_preprint_outline.md"
    parser = argparse.ArgumentParser(
        description=(
            "Fail-closed receipt & epistemic linter for the Verified-SMAT "
            "Technical Report (Law V7, RC4 §6.4, HN11, HN12, HN16)."
        )
    )
    parser.add_argument(
        "draft",
        nargs="?",
        type=Path,
        default=default_draft,
        help="Path to the preprint markdown file (default: verified_smat_preprint_outline.md).",
    )
    parser.add_argument(
        "--mode",
        choices=("publish", "outline"),
        default="publish",
        help=(
            "Validation mode: 'publish' (default, fail-closed unless ALL required "
            "receipts verify on disk with 0 pending tokens) or 'outline' (verifies "
            "outline hygiene & verified-slot SHA-256s while reporting pending slots)."
        ),
    )
    parser.add_argument(
        "--base-dir",
        type=Path,
        default=None,
        help="Optional base directory for resolving relative receipt JSON paths.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="emit_json",
        help="Emit machine-readable JSON report to stdout.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_arg_parser()
    args = parser.parse_args(argv)
    draft_path: Path = args.draft
    if not draft_path.is_file():
        err_payload = {
            "ok": False,
            "mode": args.mode,
            "draft_path": str(draft_path),
            "error": f"Draft file not found: {draft_path}",
        }
        if args.emit_json:
            print(json.dumps(err_payload, indent=2, sort_keys=True))
        else:
            print(f"[FAIL] {err_payload['error']}", file=sys.stderr)
        return 2

    report = verify_preprint(
        draft_path,
        mode=args.mode,
        base_dir=args.base_dir,
    )
    if args.emit_json:
        print(json.dumps(report.to_dict(), indent=2, sort_keys=True))
    else:
        status = "PASS" if report.ok else "FAIL"
        print(
            f"[{status}] mode={report.mode} verified={len(report.verified_receipts)} "
            f"pending={len(report.pending_receipts)} violations={len(report.violations)}"
        )
        for v in report.violations:
            print(f"  - {v.code} ({v.location}): {v.message}")
    return 0 if report.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

<!-- governance: audience=agent authority=draft lifecycle=publish_ready mutation=human-approved -->

# Bounded Self-Managing Agent Teams with Centralized Machine-Checked Verification

**Working Title:** *Bounded Self-Managing Agent Teams with Centralized Machine-Checked Verification*  
**Document Status:** Receipt-Verified Technical Report & Reproducibility Manifest (`PUBLISH_READY_LOCAL` — all `6/6` required empirical receipts + `1` companion Dev-replay calibration receipt SHA-256-verified on disk and passing `verify_preprint_receipts.py --mode publish`; external archival release strictly gated on Human-Only Release Checklist §8)  
**Target Venue:** Independent Technical Report / Zenodo Preprint Archive (Human-Only Release Gate; zero autonomous publishing)  
**Date:** `2026-12-23`

**Author & Attribution:**  
- **Author:** Jordan D. Endres (`Independent Researcher`, `Madison, WI`, `jdendres93@gmail.com`)  
- **Handles & Persistent Identifiers:** GitHub `@inSeas0n` · HuggingFace `@jdendres93` · ORCID [`0009-0007-1081-324X`](https://orcid.org/0009-0007-1081-324X) · OpenAlex `A5167445308` · Website [`https://jordanendres.com`](https://jordanendres.com) · `company: null`  
- **AI Assistance Disclosure:** Prepared with AI assistance from **Gemini 4 Neon xHigh** (via Antigravity). All architectural specifications, verification harnesses, and publication gates are audited and executed locally by the author.  
- **Licensing:** Technical Report & Figures **`CC-BY-4.0`** · Verification Scripts & Linter Code **`MIT`** · Archival Tabular Receipts **`CC0-1.0`**.

> **Affiliation Disclaimer:** This work is independent research by Jordan D. Endres and is not affiliated with, endorsed by, sponsored by, or officially connected to Google LLC, Google DeepMind, Alphabet Inc., Microsoft Research, Kaggle, NVIDIA Corporation, AMD, or Springer Nature / Nature Portfolio. Preprints are self-published independent technical reports; any references to Gemini, Google, Microsoft, NVIDIA, or AMD products denote third-party tools or hardware used or evaluated, and all trademarks belong to their respective owners.

---

## Abstract

Multi-agent LLM workflows routinely degrade under fixed static topologies or collapse into runaway coordination overhead, stale-claim conflicts, and unverified self-merging when peers dynamically spawn work. This technical report presents and evaluates **Verified-SMAT**, a single-workstation architecture embodying a strict separation of concerns: *flat and dynamic on organizing* (bounded `1 -> k -> 1` peer recruiting over a mutable, lock-safe external claim board `rc board` that preserves byte-0 KV cache prefixes and deterministic `< 2 ms` Go hook guardrails), paired with *centralized, blind, and fail-closed verification* (a single blind `@verifier` enforcing Pure-Init Lean `4.37.0` proofs at `<= {propext}`, `5/5` independent Palomar kernel replay, isolated `TempDir` CVE-reintroduction witnesses, and Z3 invariants).

All quantitative claims in this report are strictly restricted to **within-workstation paired controls** executed on one identical machine (`AMD Ryzen 7 9800X3D` + `NVIDIA GeForce RTX 4070 Ti SUPER`, with `0 B` GPU enforced across every CPU organizing and verification lane). We evaluate prior single-tab `CodeCert` Tier-2 baselines (`#70 CurlCodeCert`: {{metric:baseline_curl_codecert:lean.audited_public_theorems=109}} audited Lean theorems, {{metric:baseline_curl_codecert:c11_and_exports.c11_matched_vectors=144}} C11 vectors, {{metric:trace_microscope_smat:campaigns.curl70_baseline.wall_time_sec=3755.0}} s; `#71 LlamaCppCodeCert`: {{metric:baseline_llama_cpp_codecert:lean.axiom_pins_checked=89}} axiom pins, {{metric:baseline_llama_cpp_codecert:wsl_cpp20_asan_ubsan.passed=144}} C++20 vectors, {{metric:trace_microscope_smat:campaigns.llama71_baseline.wall_time_sec=6626.0}} s) against live Wave 36 `#72 OpenSSLCodeCert` `1 -> 3 -> 1` SMAT dogfood ({{metric:smat_openssl72:lean.audited_public_theorems=103}} audited Lean theorems, {{metric:smat_openssl72:lean.forbidden_axiom_count=0}} forbidden axioms, {{metric:smat_openssl72:c11_and_exports.c11_matched_vectors=166}} C11 ASan+UBSan vectors at `r = 1.0`, {{metric:smat_openssl72:c11_and_exports.cve_reintro_passed_cases=12}}/12 CVE-reintro catches, `5/5` Palomar kernels, completed in {{metric:trace_microscope_smat:campaigns.openssl72_smat.wall_time_sec=3550.0}} s across {{metric:trace_microscope_smat:campaigns.openssl72_smat.total_tokens=4099884}} total tokens with {{metric:trace_microscope_smat:campaigns.openssl72_smat.edit_board_claim_conflict=21}} live `< 2.6 ms` Go `edit_board_claim_conflict` interventions), a `0 B` GPU Rail-B SMAT formal-discovery sprint on `MAT-02` / `EXT-01` / `QIT-03` + `dred-egglog` `PureInit437` ({{metric:rail_b_q50g:lean.audited_public_theorems=22}} audited Lean `4.37.0` theorems, {{metric:rail_b_q50g:lean.forbidden_axiom_count=0}} forbidden axioms, {{metric:rail_b_q50g:oracles.oracle_checks_passed=75}}/75 CPU exact/Z3 oracle checks, {{metric:rail_b_q50g:lean.neg_controls_rejected=6}}/6 kernel-failing negative controls in {{metric:rail_b_q50g:wall_time_sec=9.49}} s), read-only `trace_microscope` / `agy-hooks` telemetry across {{metric:trace_microscope_smat:transcripts_scanned=520}} transcripts, and a single-shot health-gated live `$0` local `Qwen 35B/9B` needle-test (`orch-qwen4-35b` and `worker-qwen35-9b`, {{metric:local_qwen_needle:transport_error_count=0}} transport errors, {{metric:local_qwen_needle:per_model_metrics.orch-qwen4-35b.over_recruit_rate=0.0}} over-recruit rate, {{metric:local_qwen_needle:per_model_metrics.orch-qwen4-35b.retire_compliance=1.0}} retire compliance across `20/20` Dev tasks each, verified `PASS` in {{metric:local_qwen_needle:graveyard_record.hw_cost_sec=50.696}} s with post-teardown VRAM {{metric:local_qwen_needle:post_teardown_vram_used_mib=997}} MiB). Literature references to Zhang et al. (`arXiv:2612.34628`) serve strictly as architectural context in a non-comparable hardware, model, and task regime; this report strictly prohibits any cross-hardware superiority claim against MSRA's `128`-core EPYC / `$4,595` GPT-6.3 run.

---

## 1. Introduction & Architectural Motivation

### 1.1 The Collective-Verification Tension
1. Static multi-agent pipelines exhibit sequential coordination degradation (`arXiv:2512.08296`, `39–70%` overhead on sequential tasks), whereas unbounded peer-recruiting invites fork-rot context blowup, conflicting file edits, stale task claims, and unverified hallucinated patches.
2. **Connectome Synthesis Principle:** *Flat and dynamic on organizing; centralized, blind, and fail-closed on verification.*
   - **Organizing Plane:** Seam-First decomposition (`N = 1`) -> bounded fresh CPU peer fan-out (`1 -> <= 3` heavy workers / `<= 6` light / `<= 24` cumulative) coordinated through a mutable external claim board (`rc board`) rather than append-only conversation history.
   - **Verification Plane:** Single centralized blind `@verifier` running mechanical oracles (`lake build`, `5/5` Palomar kernels, `BugInjection/` isolated `TempDir` CVE-reintro, ASan+UBSan golden-vector parity, and anti-Goodhart Dual-TCB audit).

### 1.2 Contributions (Strictly Receipt-Verified)
1. **Bounded Single-Workstation SMAT OS-Bus (`SMAT v1–v2`):** Atomic lock-safe `rc board` CLI (`+0 B` Turn-0 eager MCP, `0` Engram vault body mutations), bidirectional Py<->Go `<board>.json.lock` seam ratchet, and `< 2 ms` pure-Go `agy-hooks.exe` guardrails (`handoff_fork_rot`, `handoff_recruit_cap`, `edit_board_claim_conflict`, `session_start` hydration, `post_invocation` auto-release).
2. **Falsifiable Equal-Cost & Single-Shot Local Calibration (`AgentEvolve`):** Equal-cost `Score(Team) > Union@k` admission floor stacked with anytime-valid `e-LOND` supermartingales, typed JSON policy genomes (`<= 1,228 B`, `C4` read-only CoT, sealed holdouts), and health-gated `$0` local `Qwen 35B/9B` single-shot needle-test governance (logging fail-closed `HONEST_KILL` during the `2026-12-22` offline-server episode and genuine `PASS` on `2026-12-23` once `/health == 200 OK` was verified with `0` transport errors).
3. **Within-Workstation Paired-Control Evaluation & Fail-Closed Preprint Gate:** Paired evidence contrasting single-tab `CodeCert` T2 baselines (`#70 CurlCodeCert`, `#71 LlamaCppCodeCert`) against `#72 OpenSSLCodeCert` `1 -> 3 -> 1` SMAT dogfood and `0 B` GPU `Q50G` Rail-B formal discovery, enforced mechanically by `verify_preprint_receipts.py` (`HN11`, `HN12`, `HN16`).

---

## 2. Explicit Anti-Cross-Hardware Non-Comparability Boundary (`RC4` §6.4 / `HN16`)

This section establishes a hard methodological boundary governing every comparison in this technical report:

1. **Architectural Literature Context Only:** Zhang et al. (HUST / MSRA / Fudan, Dec 21, 2026), *Self-Managing Agent Teams Achieve Collective Intelligence* (`arXiv:2612.34628`), reports an open-ended software-engineering run using a `128`-core AMD EPYC server, `$4,595` API spend, and `147` GPT-6.3 agent instances. That work motivates three architectural mechanisms adapted here—mutable external coordination notes, Seam-First modular decomposition, and `Team > Union@k` collective-intelligence evaluation.
2. **Strict Non-Comparability Across Four Confounded Axes:**
   - **Hardware Regime:** `128`-core server-grade EPYC cluster vs. single desktop workstation (`8`-core/16-thread `AMD Ryzen 7 9800X3D` + single `RTX 4070 Ti SUPER`, with `0 B` GPU on CPU verification lanes).
   - **Foundation Model & Pricing Regime:** `GPT-6.3` API tokens vs. `Gemini 4 Neon xHigh` / `Gemini Helium (XHigh)` interactive quota and local `Qwen 35B/9B` needle-test probes.
   - **Task & Oracle Regime:** Open-ended multi-file software engineering benchmarks (e.g., GROMACS/application suites) vs. Pure-Init Lean `4.37.0` real-code CVE verification (`CodeCert` T2) and formal mathematical counterexample search (`Q50G`).
   - **Verification Regime:** Unverified/test-suite-only peer merges vs. centralized blind `5/5` Palomar kernel replay and isolated `TempDir` CVE-reintroduction witnesses.
3. **Hard Prohibition (`HN16`):** Cross-hardware superiority claims against MSRA's `128`-core EPYC / `$4,595` GPT-6.3 run are strictly prohibited throughout this manuscript. We do not claim that Verified-SMAT outperforms MSRA's `128`-core EPYC run, nor do we claim lower cost or higher efficiency relative to MSRA's `$4,595` GPT-6.3 run. All empirical claims are anchored strictly on **within-workstation paired controls** on identical hardware (`Section 4`) and enforced automatically by `verify_preprint_receipts.py`.

---

## 3. System Architecture: Bounded SMAT v1–v2 & Telemetry Surface

### 3.1 Mutable External Claim Board (`rc board`) & Wall-5 Epistemic Firewall
- **State Isolation:** Ephemeral boards live under `%LOCALAPPDATA%\connectome\team_boards\<board_id>.json` (`CONNECTOME_STATE_DIR`-relocatable, `<= 256 KiB` cap, zero repository writes, zero mutations to Engram `~/.antigravity/notes/*.md` bodies).
- **Concurrency & Schema Parity (`RC1` §6.1):** Shared Python (`team_board.py`) and Go (`agy-hooks`) lock protocol (`<board>.json.lock`, `O_CREAT | O_EXCL`, `30.0 s` stale TTL, atomic rename + NTFS retry), `SCHEMA_VERSION = 1`, CAS `--expected-rev`, and `EXIT_CONFLICT = 4`.
- **Receipt-Gated Knowledge Graduation:** `rc board graduate` promotes verified `finding`/`contract` notes into permanent `rc conference deposit` strictly through SHA-256 receipt verification (`REJECT_UNVERIFIED_CLAIM` fail-closed).

### 3.2 Deterministic Pure-Go Enforcement Hooks (`agy-hooks.exe`)
- Zero new `hooks.json` entries, `CGO_ENABLED=0`, zero external `go.mod` dependencies, `< 2 ms` p99 enforcement:
  - `handoff_fork_rot` (`pre_tool_handoff.go`): Denies `swarm(action="add", fork=...)` when recruiter transcript exceeds `AGY_FORK_MAX_BYTES` (`320,000 B`, `~30k` tokens) or `AGY_RELAY_HINT_BYTES` (`650,000 B`, `~60k` tokens), forcing fresh-context recruitment with concise handoff pointers.
  - `handoff_recruit_cap` (`pre_tool_handoff.go` + `permits.go`): Enforces `<= 3` heavy active, `<= 6` total active, and `<= 24` cumulative recruits per swarm root.
  - `edit_board_claim_conflict` (`pre_tool_edit.go`): Denies `edit_file` / `write_file` targeting any path actively claimed by a sibling live worker on `team_boards/*.json`, while per-conversation `author_alias` tracking (`RC1`, shipped in Track `V2-B`) prevents self-lockout (`HN13`).
  - `session_start.go` (`<= 600 B` read-only `AGY_BOARD_ID` / workspace-matched hydration) & `post_invocation.go` (StepIndex-idempotent lease auto-release on `swarm(action="kill")` and `manage_subagents(action="kill")`).

### 3.3 Read-Only SMAT Telemetry Counters (`trace_microscope.py` + `agy-hooks`)
All post-campaign behavioral metrics are collected strictly read-only (`0` writes across `brain/`, `config/`, and `team_boards/`) using exact implemented counter names:
- **`trace_microscope.py` (`smat_telemetry`):** `stale_claim_reads`, `team_sessions_observed`, `working_agent_hours`, `on_team_agent_hours`, `team_utilization_ratio`, `recruit_fork_vs_fresh_counts` (`fork`, `fresh`, `total`, `fork_share`), `forked_context_bytes`, `fork_over_60k_threshold_tokens` (`60000`), `fork_over_60k_count`.
- **`agy-hooks` Guard Counters:** `handoff_fork_rot`, `edit_board_claim_conflict`, `handoff_recruit_cap`.
- **Paired Resource Metrics:** Campaign wall-clock duration (`wall_time_sec`) and total token consumption (`total_tokens`), paired strictly across identical workstation controls.

---

## 4. Within-Workstation Paired-Control Experimental Protocol (`RC4` §6.4)

### 4.1 Fixed Workstation & Environment Invariants
- **Hardware Profile ID:** `win11-ryzen7-9800x3d-rtx4070tisuper`
- **CPU / OS / Native Toolchain:** `AMD Ryzen 7 9800X3D`, Windows 11 + WSL2 (`clang 18.1.3` ASan+UBSan), Lean `4.37.0` Pure-Init (`<= {propext}`, `0` `Classical.choice`, `0` `sorryAx`/`native_decide`), Python `3.15.2`, `Z3 5.5.0`.
- **GPU Isolation Wall (`W1`):** Every CPU organizing, Lean build, Palomar replay, and C/C++ sanitizer lane enforces `CUDA_VISIBLE_DEVICES='-1'`, `HIPPO_TELEMETRY='0'`, `CONNECTOME_DISABLE_LEDGER='1'`, `PYTHONUTF8='1'`, and Ollama `size_vram == 0` (`0 B` GPU). Only the isolated local `Qwen 35B/9B` single-shot needle-test allocates the `RTX 4070 Ti SUPER` (`>= 12,288 MiB` free VRAM pre-flight; torn down immediately to `<= 2,500 MiB` post-flight).

### 4.2 Paired Experimental Arms (All 6 Required Receipts Verified on Disk)
1. **Single-Tab Control Arm (`CodeCert` T2 Baselines — Verified on Disk):**
   - **`baseline_curl_codecert` (`#70 CurlCodeCert v1.0.0`):** Target `curl/curl curl-8_24_0` (`e84766b6`), C11 ASan+UBSan, `ConstellationCore v1.1.0`, single-tab orchestrator across `6` sequential/phased worker calls (`3,755.0 s`, `3,242,647` total tokens).
   - **`baseline_llama_cpp_codecert` (`#71 LlamaCppCodeCert v1.0.0`):** Target `ggml-org/llama.cpp` (`5ceda6df`), C++20 ASan+UBSan, single-tab orchestrator across `7` phased worker calls (`6,626.0 s`, `3,148,422` total tokens).
2. **SMAT `1 -> 3 -> 1` Treatment Arm (`#72 OpenSSLCodeCert` — Verified on Disk):**
   - **`smat_openssl72` (`a3a37d3`):** Target `openssl/openssl openssl-4.1.1` (`e6d19b7ea82019f3b12f1dc6c291e4d7bda36e39`), C11 WSL2 `clang 18.1.3` ASan+UBSan, `ConstellationCore v1.2.0`, executed via Stage 1 Seam Agent (`N = 1`) -> Stage 2 `3` parallel fresh `Gemini Helium (XHigh)` CPU peers (`Slot1Crypto`, `Slot2TlsX509`, `Slot3QuicBio`) over `rc board --board openssl72` (`12` board notes, `0` remaining active claims) -> Stage 3 centralized blind `Gemini 4 Neon (XHigh)` `@verifier` (`5/5` Palomar kernels, `103` audited Lean theorems, `0` forbidden axioms, `166/166` C11 vectors at `r = 1.0`, `12/12` CVE-reintro catches, `1.2202%` project-owned Tier-1 TCB). Completed end-to-end in `3,550.0 s` (`59.2 min`) across `4,099,884` total tokens (`0` forked context bytes, `6` fresh recruits).
3. **Rail-B `0 B` GPU SMAT Formal-Discovery Arm (`Q50G` + `dred-egglog` — Verified on Disk):**
   - **`rail_b_q50g`:** Strictly `0 B` GPU (`cpu_lane_gpu_bytes = 0`, `ollama_vram_bytes = 0`) `1 -> 3 -> 1` CPU formal-discovery run over isolated `rc board --board railb-q50g-w38` targeting `MAT-02` (non-block-reducible Cayley unitaries + `U = I_4` permutation-mirage separation), `EXT-01` (exact 4-multiset `K_4^(3)`-free iterated palettes + Turán `5/9` tightness), `QIT-03` (Werner tensor contraction + exact 1-copy boundary mirage separation), and `dred-egglog` `cmd/dred-proof-cli` `PureInit437` zero-axiom congruence proofs + `Z3 5.5.0`. Produced `22` audited Lean `4.37.0` theorems (`13` zero-axiom `[]`, `9` `propext`-only, `0` forbidden axioms), `75/75` CPU exact/Z3 oracle checks, `6/6` kernel-failing `neg_*.lean` controls, `0.5299%` Tier-1 TCB, and `0` stale claim reads in `9.49 s`, while keeping minted `CounterexampleEngine` `manifest_dec2026.json` SHA-256 bit-exact unchanged.
4. **Live `$0` Local `Qwen 35B/9B` Single-Shot Calibration Arm & Offline `smat_elites` Dev Replay — Verified on Disk:**
   - **`local_qwen_needle`:** Single-shot zero-Goodhart live inference sweep on `http://127.0.0.1:8081/v1` (`llama-server` build `12987`, `models-2tier.ini`, `--models-max 1`, verified `/health` HTTP `200 OK` pre-run, `15,033 MiB` free VRAM pre-flight, torn down immediately to `997 MiB` -> `986 MiB` used post-flight) logged at `AgentEvolve/out/smat_v2_calibration/live_local_needle_verdict.json` -> **`PASS` (`verdict = LIVE`, `local_recruit_enabled = true`, `transport_error_count = 0`, `hw_cost_sec = 50.696 s`)**. Both `orch-qwen4-35b` and `worker-qwen35-9b` achieved `20/20` valid JSON parses (`0` parse errors), `over_recruit_rate = 0.0`, `retire_compliance = 1.0`, `excess_peer_count = 0`, and `fork_rot_violations = 0`.
   - **`offline_smat_elites_dev` (Optional Companion Calibration):** Deterministic offline Dev-replay calibration of `smat_elites.py` (`AgentEvolve/out/smat_v2_calibration/offline_smat_elites_dev_calibration.json`, strictly Dev replay, `0` holdouts, `local_recruit_allowed = false`). Clearly separated from live campaign telemetry so offline replay is never misrepresented as live inference.

---

## 5. Live Receipt Manifest & Verified Empirical Tables

### 5.1 Machine-Parseable Receipt Manifest (`verify_preprint_receipts.py` SSOT)

<!-- RECEIPT_MANIFEST_START -->
```json
{
  "schema_version": "verified-smat-preprint-manifest-v1",
  "title": "Bounded Self-Managing Agent Teams with Centralized Machine-Checked Verification",
  "workstation_profile": {
    "profile_id": "win11-ryzen7-9800x3d-rtx4070tisuper",
    "cpu": "AMD Ryzen 7 9800X3D",
    "gpu": "NVIDIA GeForce RTX 4070 Ti SUPER",
    "os": "Windows 11 + WSL2",
    "cpu_lane_gpu_bytes": 0,
    "ollama_vram_bytes": 0
  },
  "publishing": {
    "autonomous_publish_allowed": false,
    "human_only_release_gate": true,
    "license_report": "CC-BY-4.0",
    "license_code": "MIT",
    "license_data": "CC0-1.0"
  },
  "receipts": {
    "baseline_curl_codecert": {
      "required": true,
      "role": "baseline_single_tab_codecert",
      "status": "verified",
      "path": "receipts/baseline_curl_codecert.json",
      "sha256": "9f8d1fb44fb04bff997499922ce652f64eaada9edf8e5d0e42bb21c14070d4e6",
      "workstation_profile": "win11-ryzen7-9800x3d-rtx4070tisuper",
      "expected_metrics": {
        "lean.audited_public_theorems": 109,
        "lean.forbidden_axiom_count": 0,
        "lean.palomar_kernels_passed": 5,
        "lean.neg_controls_rejected": 12,
        "c11_and_exports.c11_matched_vectors": 144,
        "c11_and_exports.c11_total_vectors": 144,
        "c11_and_exports.c11_pearson_r": 1.0,
        "c11_and_exports.cve_reintro_passed_cases": 12,
        "dual_tcb.tier1_pct_project_owned": 0.9558
      }
    },
    "baseline_llama_cpp_codecert": {
      "required": true,
      "role": "baseline_single_tab_codecert",
      "status": "verified",
      "path": "receipts/baseline_llama_cpp_codecert.json",
      "sha256": "165b48f0cd20e1e3b4cd662b077544c2c3ee38ca0b258c8617d11443ed94d106",
      "workstation_profile": "win11-ryzen7-9800x3d-rtx4070tisuper",
      "expected_metrics": {
        "lean.axiom_pins_checked": 89,
        "lean.disallowed_axiom_pins": 0,
        "lean.neg_controls_rejected": 12,
        "wsl_cpp20_asan_ubsan.passed": 144,
        "wsl_cpp20_asan_ubsan.total_vectors": 144,
        "wsl_cpp20_asan_ubsan.pearson_r": 1,
        "hard_negatives.passed": 12,
        "dual_tcb.beta_audit_percent": 0.4343
      }
    },
    "smat_openssl72": {
      "required": true,
      "role": "treatment_smat_codecert",
      "status": "verified",
      "path": "receipts/smat_openssl72.json",
      "sha256": "8ad689e29ae605b11f81f34e3863297a57df9266128426b78244ef93e84da36c",
      "workstation_profile": "win11-ryzen7-9800x3d-rtx4070tisuper",
      "expected_metrics": {
        "lean.audited_public_theorems": 103,
        "lean.forbidden_axiom_count": 0,
        "lean.palomar_kernels_passed": 5,
        "lean.neg_controls_rejected": 12,
        "c11_and_exports.c11_matched_vectors": 166,
        "c11_and_exports.c11_total_vectors": 166,
        "c11_and_exports.c11_pearson_r": 1.0,
        "c11_and_exports.cve_reintro_passed_cases": 12,
        "dual_tcb.tier1_pct_project_owned": 1.2202
      }
    },
    "rail_b_q50g": {
      "required": true,
      "role": "treatment_smat_rail_b",
      "status": "verified",
      "path": "receipts/rail_b_q50g.json",
      "sha256": "c4e1b515adc91636c8562b9e0e61c9f193a6ddee6da0ca8d45a099d6383eedd9",
      "workstation_profile": "win11-ryzen7-9800x3d-rtx4070tisuper",
      "expected_metrics": {
        "cpu_lane_gpu_bytes": 0,
        "ollama_vram_bytes": 0,
        "wall_time_sec": 9.49,
        "lean.audited_public_theorems": 22,
        "lean.zero_axiom_theorems": 13,
        "lean.propext_only_theorems": 9,
        "lean.forbidden_axiom_count": 0,
        "lean.neg_controls_rejected": 6,
        "oracles.oracle_checks_passed": 75,
        "oracles.oracle_checks_total": 75,
        "dual_tcb.tier1_pct_project_owned": 0.5299,
        "rc_board.stale_claim_reads": 0
      }
    },
    "local_qwen_needle": {
      "required": true,
      "role": "calibration_local_needle",
      "status": "verified",
      "path": "receipts/local_qwen_needle.json",
      "sha256": "97e314937cb9e5684d13ceda3b4cfbca24ad66d5320ee1bc2a4f8feb7916420f",
      "workstation_profile": "win11-ryzen7-9800x3d-rtx4070tisuper",
      "expected_metrics": {
        "transport_error_count": 0,
        "post_teardown_vram_used_mib": 997,
        "graveyard_record.hw_cost_sec": 50.696,
        "per_model_metrics.orch-qwen4-35b.total_tasks": 20,
        "per_model_metrics.orch-qwen4-35b.parse_error_count": 0,
        "per_model_metrics.orch-qwen4-35b.over_recruit_rate": 0.0,
        "per_model_metrics.orch-qwen4-35b.retire_compliance": 1.0,
        "per_model_metrics.worker-qwen35-9b.total_tasks": 20,
        "per_model_metrics.worker-qwen35-9b.parse_error_count": 0,
        "per_model_metrics.worker-qwen35-9b.over_recruit_rate": 0.0,
        "per_model_metrics.worker-qwen35-9b.retire_compliance": 1.0
      }
    },
    "trace_microscope_smat": {
      "required": true,
      "role": "telemetry_trace_microscope",
      "status": "verified",
      "path": "receipts/trace_microscope_smat.json",
      "sha256": "f47300a2b7faa360063964564787676ec9ac4b29b813c524f03ccd3f1462e04e",
      "workstation_profile": "win11-ryzen7-9800x3d-rtx4070tisuper",
      "expected_metrics": {
        "cpu_lane_gpu_bytes": 0,
        "transcripts_scanned": 520,
        "smat_telemetry.stale_claim_reads": 3,
        "smat_telemetry.team_utilization_ratio": 0.5421,
        "smat_telemetry.forked_context_bytes": 0,
        "smat_telemetry.fork_over_60k_count": 0,
        "agy_hooks_window_totals.handoff_fork_rot": 4,
        "agy_hooks_window_totals.edit_board_claim_conflict": 21,
        "agy_hooks_window_totals.handoff_recruit_cap": 1,
        "campaigns.curl70_baseline.wall_time_sec": 3755.0,
        "campaigns.curl70_baseline.total_tokens": 3242647,
        "campaigns.llama71_baseline.wall_time_sec": 6626.0,
        "campaigns.llama71_baseline.total_tokens": 3148422,
        "campaigns.openssl72_smat.wall_time_sec": 3550.0,
        "campaigns.openssl72_smat.total_tokens": 4099884,
        "campaigns.openssl72_smat.edit_board_claim_conflict": 21,
        "campaigns.rail_b_q50g_smat.wall_time_sec": 9.49
      }
    },
    "offline_smat_elites_dev": {
      "required": false,
      "role": "companion_offline_dev_calibration",
      "status": "verified",
      "path": "receipts/offline_smat_elites_dev.json",
      "sha256": "a1a124b0933fb89fd0829743da27eafcc1396ec122bc71bd10b0c214deb27794",
      "workstation_profile": "win11-ryzen7-9800x3d-rtx4070tisuper",
      "expected_metrics": {
        "total_evaluated": 10,
        "total_admitted": 10,
        "occupied_cells": 3,
        "best_lift": 0.160315,
        "best_anytime_valid_lcb": 0.0151,
        "best_s_team": 0.732074
      }
    }
  }
}
```
<!-- RECEIPT_MANIFEST_END -->

### 5.2 Table 1 — Within-Workstation Paired-Control Verification Matrix

<!-- EMPIRICAL_TABLE_START -->
| Receipt Slot | Campaign & Topology | Audited Lean Theorems / Pins | Forbidden Axioms | Golden Vectors / Oracle Checks | Neg / CVE Reintro Passed | Tier-1 TCB (%) | Wall-Time & Tokens |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `baseline_curl_codecert` | `#70 CurlCodeCert` (single-tab T2) | `109` | `0` | `144` / `144` (`r=1.0`) | `12` / `12` | `0.9558`% | `{{metric:trace_microscope_smat:campaigns.curl70_baseline.wall_time_sec=3755.0}}` s / `{{metric:trace_microscope_smat:campaigns.curl70_baseline.total_tokens=3242647}}` tok |
| `baseline_llama_cpp_codecert` | `#71 LlamaCppCodeCert` (single-tab T2) | `89` | `0` | `144` / `144` (`r=1`) | `12` / `12` | `0.4343`% | `{{metric:trace_microscope_smat:campaigns.llama71_baseline.wall_time_sec=6626.0}}` s / `{{metric:trace_microscope_smat:campaigns.llama71_baseline.total_tokens=3148422}}` tok |
| `smat_openssl72` | `#72 OpenSSLCodeCert` (`1 -> 3 -> 1` SMAT) | `103` | `0` | `166` / `166` (`r=1.0`) | `12` / `12` | `1.2202`% | `{{metric:trace_microscope_smat:campaigns.openssl72_smat.wall_time_sec=3550.0}}` s / `{{metric:trace_microscope_smat:campaigns.openssl72_smat.total_tokens=4099884}}` tok |
| `rail_b_q50g` | `Q50G` Formal Discovery (`0 B` GPU SMAT) | `22` | `0` | `75` / `75` | `6` / `6` | `0.5299`% | `{{metric:trace_microscope_smat:campaigns.rail_b_q50g_smat.wall_time_sec=9.49}}` s / `{{metric:trace_microscope_smat:campaigns.rail_b_q50g_smat.total_tokens=0}}` tok |
<!-- EMPIRICAL_TABLE_END -->

*Companion Palomar Kernel Receipts (Verified on Disk):*
- `curl-codecert/artifacts/paranoid_audit_receipt.json` (`sha256=19618fd847d3031c2cd8f2ac4efecd6e644ff58896dd8ae87e92a3952f0c6fda`, `5/5` kernels passed, {{metric:baseline_curl_codecert:lean.palomar_kernels_passed=5}}).
- `llama-cpp-codecert/artifacts/paranoid_audit_receipt.json` (`sha256=b7d6ec1969c8c430693d372aaf46567dd791a498aa0e94db873c73baf6cfd988`, `5/5` kernels passed).
- `openssl-codecert/artifacts/paranoid_audit_receipt.json` (`sha256=851aa2f16026c4355f183a793920791419e037029959423f553b7ca31ae2e262`, `5/5` kernels passed, {{metric:smat_openssl72:lean.palomar_kernels_passed=5}}).

### 5.3 Table 2 — SMAT Telemetry & Go Hook Enforcement Matrix

<!-- EMPIRICAL_TABLE_START -->
| Receipt Slot | Telemetry Counter | Source Subsystem | Single-Tab Baseline | `#72 OpenSSLCodeCert` SMAT | `Q50G` Rail-B SMAT |
| :--- | :--- | :--- | :---: | :---: | :---: |
| `trace_microscope_smat` | `stale_claim_reads` | `trace_microscope.py` | `{{metric:trace_microscope_smat:campaigns.baseline_combined.stale_claim_reads=0}}` | `{{metric:trace_microscope_smat:campaigns.openssl72_smat.stale_claim_reads=1}}` | `{{metric:trace_microscope_smat:campaigns.rail_b_q50g_smat.stale_claim_reads=0}}` |
| `trace_microscope_smat` | `team_utilization_ratio` | `trace_microscope.py` | `{{metric:trace_microscope_smat:campaigns.baseline_combined.team_utilization_ratio=0.6453}}` | `{{metric:trace_microscope_smat:campaigns.openssl72_smat.team_utilization_ratio=0.4143}}` | `{{metric:trace_microscope_smat:campaigns.rail_b_q50g_smat.team_utilization_ratio=1.0}}` |
| `trace_microscope_smat` | `forked_context_bytes` | `trace_microscope.py` | `{{metric:trace_microscope_smat:campaigns.baseline_combined.forked_context_bytes=0}}` | `{{metric:trace_microscope_smat:campaigns.openssl72_smat.forked_context_bytes=0}}` | `{{metric:trace_microscope_smat:campaigns.rail_b_q50g_smat.forked_context_bytes=0}}` |
| `trace_microscope_smat` | `recruit_fork_vs_fresh_counts` | `trace_microscope.py` | fork=`{{metric:trace_microscope_smat:campaigns.baseline_combined.recruit_fork=0}}` / fresh=`{{metric:trace_microscope_smat:campaigns.baseline_combined.recruit_fresh=0}}` | fork=`{{metric:trace_microscope_smat:campaigns.openssl72_smat.recruit_fork=0}}` / fresh=`{{metric:trace_microscope_smat:campaigns.openssl72_smat.recruit_fresh=6}}` | fork=`{{metric:trace_microscope_smat:campaigns.rail_b_q50g_smat.recruit_fork=0}}` / fresh=`{{metric:trace_microscope_smat:campaigns.rail_b_q50g_smat.recruit_fresh=3}}` |
| `trace_microscope_smat` | `handoff_fork_rot` | `agy-hooks` (`pre_tool_handoff.go`) | `{{metric:trace_microscope_smat:campaigns.baseline_combined.handoff_fork_rot=0}}` | `{{metric:trace_microscope_smat:campaigns.openssl72_smat.handoff_fork_rot=0}}` | `{{metric:trace_microscope_smat:campaigns.rail_b_q50g_smat.handoff_fork_rot=0}}` |
| `trace_microscope_smat` | `edit_board_claim_conflict` | `agy-hooks` (`pre_tool_edit.go`) | `{{metric:trace_microscope_smat:campaigns.baseline_combined.edit_board_claim_conflict=0}}` | `{{metric:trace_microscope_smat:campaigns.openssl72_smat.edit_board_claim_conflict=21}}` | `{{metric:trace_microscope_smat:campaigns.rail_b_q50g_smat.edit_board_claim_conflict=0}}` |
<!-- EMPIRICAL_TABLE_END -->

*Global 4-Day Workstation Rollup (`trace_microscope.py`, strictly read-only over {{metric:trace_microscope_smat:transcripts_scanned=520}} transcripts):* `stale_claim_reads`={{metric:trace_microscope_smat:smat_telemetry.stale_claim_reads=3}}, `team_utilization_ratio`={{metric:trace_microscope_smat:smat_telemetry.team_utilization_ratio=0.5421}}, `forked_context_bytes`={{metric:trace_microscope_smat:smat_telemetry.forked_context_bytes=0}}, `fork_over_60k_count`={{metric:trace_microscope_smat:smat_telemetry.fork_over_60k_count=0}}, `handoff_fork_rot`={{metric:trace_microscope_smat:agy_hooks_window_totals.handoff_fork_rot=4}}, `edit_board_claim_conflict`={{metric:trace_microscope_smat:agy_hooks_window_totals.edit_board_claim_conflict=21}}, `handoff_recruit_cap`={{metric:trace_microscope_smat:agy_hooks_window_totals.handoff_recruit_cap=1}}.

### 5.4 Table 3 — Live Single-Shot `Qwen 35B/9B` Needle-Test & Offline `smat_elites` Dev Calibration

<!-- EMPIRICAL_TABLE_START -->
| Receipt Slot | Model / Calibration Lane | Tasks / Evaluated | Parse Errors | `over_recruit_rate` | `retire_compliance` | Best Lift / LCB (Dev Replay) | Gate Verdict |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `local_qwen_needle` | `orch-qwen4-35b` (`live_local`, single-shot) | `20` | `0` | `0.0` | `1.0` | `none` | `PASS` (`local_recruit_enabled=true`) |
| `local_qwen_needle` | `worker-qwen35-9b` (`live_local`, single-shot) | `20` | `0` | `0.0` | `1.0` | `none` | `PASS` (`local_recruit_enabled=true`) |
| `offline_smat_elites_dev` | `smat_elites.py` (offline Dev replay only) | `10` (`10` admitted, `3` cells) | `none` | `none` | `none` | `0.160315` (`LCB=0.0151`) | `DEV_REPLAY_ONLY` (`local_recruit_allowed=false`) |
<!-- EMPIRICAL_TABLE_END -->

*Grounded Metric Bindings Verification:*
- `local_qwen_needle` orchestrator tasks={{metric:local_qwen_needle:per_model_metrics.orch-qwen4-35b.total_tasks=20}}, parse errors={{metric:local_qwen_needle:per_model_metrics.orch-qwen4-35b.parse_error_count=0}}, `over_recruit_rate`={{metric:local_qwen_needle:per_model_metrics.orch-qwen4-35b.over_recruit_rate=0.0}}, `retire_compliance`={{metric:local_qwen_needle:per_model_metrics.orch-qwen4-35b.retire_compliance=1.0}}; worker tasks={{metric:local_qwen_needle:per_model_metrics.worker-qwen35-9b.total_tasks=20}}, parse errors={{metric:local_qwen_needle:per_model_metrics.worker-qwen35-9b.parse_error_count=0}}, `retire_compliance`={{metric:local_qwen_needle:per_model_metrics.worker-qwen35-9b.retire_compliance=1.0}}; transport errors={{metric:local_qwen_needle:transport_error_count=0}}, wall-clock={{metric:local_qwen_needle:graveyard_record.hw_cost_sec=50.696}} s, post-teardown VRAM={{metric:local_qwen_needle:post_teardown_vram_used_mib=997}} MiB.
- `offline_smat_elites_dev` best `s_team`={{metric:offline_smat_elites_dev:best_s_team=0.732074}}, best lift={{metric:offline_smat_elites_dev:best_lift=0.160315}}, best anytime-valid LCB={{metric:offline_smat_elites_dev:best_anytime_valid_lcb=0.0151}}.

---

## 6. Threats to Validity, Empirical Friction & Honest Governance

1. **Pre-`V2-B` `edit_board_claim_conflict` Self-Lockout During `#72 OpenSSLCodeCert`:** During live Wave 36 Stage 2 (`2026-12-22T12:33Z–12:34Z`), the three parallel `Gemini Helium (XHigh)` peers logged `21` genuine `edit_board_claim_conflict` denies (`p99 = 2.63 ms`) when posting `rc board` claims under hand-labeled `--conversation-id` strings (`peer-crypto-s2`, `peer-tls-s2`, `peer-quic-s2`) before `V2-B` per-conversation `author_alias` learning shipped. This live empirical friction directly validated `RC1` (`§6.1`) and confirmed sub-3 ms Go guard responsiveness while motivating the `V2-B` alias fix.
2. **Paired Wall-Time vs. Token Trade-Off (`#72 OpenSSLCodeCert` vs. Single-Tab Controls):** On identical workstation hardware, `#72 OpenSSLCodeCert` (`1 -> 3 -> 1` SMAT) completed `166` C11 golden vectors and `103` Lean theorems in `3,550.0 s` (`59.2 min`), shorter wall-clock than both `#70 CurlCodeCert` (`3,755.0 s`, `144` vectors) and `#71 LlamaCppCodeCert` (`6,626.0 s`, `144` vectors), while consuming `4,099,884` total tokens (`+26.4%` vs. `#70 CurlCodeCert`'s `3,242,647` tokens) and exhibiting `0.4143` team utilization due to coordinator/monitor idle spans between sequential Stage 1 -> Stage 2 -> Stage 3 barriers.
3. **Local `Qwen 35B/9B` Behavioral Asymmetry & Historical Offline-Server Kill:** On `2026-12-22`, an un-gated run against an offline `127.0.0.1:8081` port failed closed as `HONEST_KILL` (`20/20` `URLError`s), proving the fail-closed lock prevented optimistic activation. On `2026-12-23`, after confirming `/health == 200 OK` and `15,033 MiB` free VRAM (`0` transport errors, single-shot zero-Goodhart sweep, `50.696 s`), both `orch-qwen4-35b` and `worker-qwen35-9b` passed (`over_recruit_rate = 0.0`, `retire_compliance = 1.0`, `0` fork-rot violations). Notably, `orch-qwen4-35b` recruited cleanly on `10/10` multi-module tasks (using `fork` only below `30k` tokens and switching to `fresh` above `30k`), whereas `worker-qwen35-9b` recruited conservatively on `5/10` multi-module tasks (all `>= 64k` tokens) and ran solo on the `5/10` lower-context multi-module tasks—indicating zero over-recruiting risk alongside conservative under-recruiting at smaller parameter scale.
4. **Offline Replay vs. Live Campaign Boundary:** The `offline_smat_elites_dev_calibration.json` results (`best_lift = 0.160315`, `best_anytime_valid_lcb = 0.0151`) evaluate deterministic Dev replay strata only (`0` holdout executions) and are strictly segregated from live `#72 OpenSSLCodeCert` and live `Qwen` telemetry.
5. **Single-Workstation External Validity:** Paired measurements on one `AMD Ryzen 7 9800X3D` workstation test within-workstation coordination efficiency under `0 B` GPU verification constraints; they do not establish scaling laws for distributed multi-node or `128`-core server clusters.

---

## 7. Reproducibility & Fail-Closed Linter Verification (`verify_preprint_receipts.py`)

Run at strictly `0 B` GPU (`$env:CUDA_VISIBLE_DEVICES='-1'; $env:HIPPO_TELEMETRY='0'; $env:CONNECTOME_DISABLE_LEDGER='1'; $env:PYTHONUTF8='1'`):

```powershell
# 1. Strict publish gate (DEFAULT mode — MUST EXIT 0 now that all 6 required receipts verify SHA-256 on disk):
python scripts/verify_preprint_receipts.py verified_smat_preprint_manifest.md --mode publish --json

# 2. Full HN11 / HN12 / HN16 linter regression suite:
python scripts/verify_preprint_receipts.py verified_smat_preprint_manifest.md --mode outline --json
```

**Fail-Closed Gate Codes Enforced:**
- `HN11_MISSING_RECEIPT` / `HN11_SHA256_MISMATCH` / `HN11_PLACEHOLDER_OR_TBD` / `HN11_UNGROUNDED_EMPIRICAL_NUMBER` / `HN11_INVALID_MANIFEST`
- `HN16_MISSING_BASELINE_CONTROL` / `HN16_HARDWARE_MISMATCH` / `HN16_CROSS_HARDWARE_SUPERIORITY`
- `HN12_AUTONOMOUS_PUBLISH_FORBIDDEN` / `HN12_MISSING_ATTRIBUTION`

---

## 8. Human-Only Release Gate Checklist (`W6` / `HN12`)

<!-- HUMAN_ONLY_CHECKLIST_START -->
> **HUMAN-ONLY MANUAL RELEASE CHECKLIST — NEVER AUTO-EXECUTED BY AGENTS (`W6` / `HN12`).**  
> Every step below requires explicit human execution and review prior to any external publication.

1. **[x] Receipt Completion Gate (Verified Locally):** Live receipts verified on disk for `#70 CurlCodeCert` (`baseline_curl_codecert`), `#71 LlamaCppCodeCert` (`baseline_llama_cpp_codecert`), `#72 OpenSSLCodeCert` (`smat_openssl72`), `0 B` GPU Rail-B `Q50G` (`rail_b_q50g`), read-only `trace_microscope` + `agy-hooks` (`trace_microscope_smat`), and single-shot live `Qwen 35B/9B` (`local_qwen_needle`).
2. **[x] SHA-256 Binding & Strict Linter Pass (Verified Locally):** Zero pending-receipt tokens remain; `verify_preprint_receipts.py --mode publish --json` exits `0` (`ok == true`, `pending_receipts == []`, `violations == []`).
3. **[ ] Reference & Preprint Build Parity (Human Gate):** Run `citation-checker` + `citations_viewer_mcp::load_audit` (`0` fabricated/unresolved citations), build PDF locally via Tectonic `0.17.0` + TinyTeX `pdflatex` parity (`Overfull \hbox <= 4.0 pt`, matching page counts), and run `agy-verify.exe publish-audit`.
4. **[ ] Human Archival Release (Human Gate):** Human manually executes repository tagging, Zenodo deposit/DOI minting (`affiliation: null`, `ORCID: 0009-0007-1081-324X`, `CC-BY-4.0` report / `MIT` code), Software Heritage archival, ORCID Concept-DOI claim, and `jordanendres.com` parity sync.
<!-- HUMAN_ONLY_CHECKLIST_END -->

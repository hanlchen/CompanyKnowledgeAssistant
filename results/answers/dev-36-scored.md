## 1. What is the default wait time used by the new tool-call batching invoker, and how does it differ between hosted and dedicated tiers?

`qst_0068` · basic

**Expected answer:** The coalescing invoker uses a short grace-window wait time before dispatching tool calls: 10ms by default for Dedicated tier and 5ms by default for Hosted tier.

**Chatbot:**

- The default grace period for the coalescing invoker is 10ms for Dedicated and 5ms for Hosted. [1]

1. github: PR 176421: Coalescing Invoker: grace-period batching, deterministic injection, and structured-output streaming compatibility (`dsid_c7860fdbc17a48b0b6c5f9a0c5e3d054#0004`) ✓

2.9 s, $0.0040

**Judge:** correct. The candidate answer correctly states the default wait times for both tiers and matches the gold answer's information. Facts: 2 of 3. Claims supported: 1 of 1.

## 2. In the email thread about renewing the feature flag vendor for Redwood, what peak burst capacity was proposed in the multi year renewal option SLA?

`qst_0058` · basic

**Expected answer:** The 24-month (multi-year) renewal option proposed a peak throughput SLA supporting bursts up to 4 million evaluations per minute.

**Chatbot:**

- peak throughput SLA for bursts up to 4M evaluations/min [1]

1. gmail: Feature flag licensing review & stakeholder sync — LaunchDarkly renewal (`dsid_a8f0c8524573431c9b789291d63b716a#0004`) ✓

2.72 s, $0.0039

**Judge:** correct. The candidate answer correctly states the peak burst capacity as 4 million evaluations per minute, matching the gold answer's key information. Facts: 1 of 1. Claims supported: 1 of 1.

## 3. What change was introduced to reduce tail latency in a paged key value cache by defragmenting free space during frees and keeping frequently used key prefixes from being evicted?

`qst_0146` · basic

**Expected answer:** It introduced an opportunistic KV freelist defragmenter that compacts/coalesces adjacent free pages inline on the free path (with larger coalesces deferred to background) along with a bounded hot-prefix selective pinning policy that keeps the top-N frequently accessed key prefixes resident using LRU eviction.

**Chatbot:**

- PR 63918 introduced an opportunistic freelist defragmenter that compacts adjacent free pages on free-paths and a lightweight hot-prefix selective pinning policy so frequently-accessed key prefixes avoid costly eviction. [1]

1. github: PR 63918: introduce KV freelist defragmenter and selective hot-prefix pinning (`dsid_7764c4d15ed141ecbeaaecf606098288#0001`) ✓

2.65 s, $0.0035

**Judge:** correct. The candidate answer correctly identifies the opportunistic freelist defragmenter and hot-prefix selective pinning policy, matching the core information in the gold answer without conflicting details. Facts: 5 of 5. Claims supported: 1 of 1.

## 4. What is the minimum cache time-to-live safeguard that was added to the new automated policy recommendation service to prevent cold-start issues after deploys?

`qst_0140` · basic

**Expected answer:** A minimum cache TTL safeguard of 100ms (safety_floor_min_ttl=100ms) was added to help avoid cold-start storms after deploys.

**Chatbot:**

- 100ms [1]

1. github: PR 49924: Introduce Batch-Cache Policy Synthesizer for automated batching, cache TTLs, and quant profiles (`dsid_aa532b5a3c634229b9a068654b945c6c#0003`) ✓

2.46 s, $0.0037

**Judge:** correct. The candidate answer provides the same key quantity (100ms) as the gold answer, addressing the core query about the minimum cache TTL safeguard. Facts: 1 of 2. Claims supported: 0 of 1.

## 5. What change was introduced to prevent oscillations in the new GPU scratch memory allocator that can trigger repeated micro-batch splits?

`qst_0075` · basic

**Expected answer:** They added a per-model backoff cooldown mechanism in the AdaptiveScratchManager (via `cooldown_ms`) to prevent allocator oscillations that would otherwise trigger repeated micro-batch splits.

**Chatbot:**

- A cooldown mechanism (AdaptiveScratchManager::cooldown_ms) was added to prevent oscillations in the allocator that could cause repeated micro-batch splits. [1]

1. github: PR 23145: adaptive-scratch-capacity-and-deferred-ckpt-scheduler-for-gpu-workspace-reduction (`dsid_caf02469a41c46cf8387713b83c628f3#0004`) ✓

2.52 s, $0.0035

**Judge:** correct. The candidate answer correctly identifies the cooldown mechanism and its purpose, matching the core information of the gold answer without conflicting details. Facts: 2 of 2. Claims supported: 1 of 1.

## 6. For the upcoming joint demo with a Japan-based logistics customer, what document did they prefer for trial procurement instead of a full purchase order?

`qst_0145` · basic

**Expected answer:** Kyoto Logistics preferred a one-page LOA (Letter of Authorization) for the trial instead of a full purchase order.

**Chatbot:**

- Kyoto Logistics prefers a one-page LOA rather than a full PO for trials. [1]

1. gmail: Priority handshake: APAC SI co-sell demo backstop and license check (`dsid_182c34ee62c54118b48c1390e77cd3ba#0002`) ✓

2.23 s, $0.0039

**Judge:** correct. The candidate answer correctly identifies the document as a one-page LOA instead of a full purchase order, matching the key information in the gold answer. Facts: 1 of 1. Claims supported: 1 of 1.

## 7. What summary turnaround time after transcription completion is the call-summarization customer targeting?

`qst_0090` · basic

**Expected answer:** They're targeting about 2-3 seconds of summary latency after the transcription job completes.

**Chatbot:**

- aiming 2-3s summary latency after transcription job completes [1]

1. hubspot: Revvy Insights (`dsid_4331f37f2b8d4e2cb0f5c5719a033e2f#0001`) ✓

1.45 s, $0.0030

**Judge:** correct. The candidate answer provides the same core information about targeting 2-3 seconds of summary latency after transcription completion as the gold answer. Facts: 1 of 1. Claims supported: 1 of 1.

## 8. In an internal onboarding thread for a new language model, what was the estimated GPU memory used by the attention key value cache for a single 8192 token sequence (batch 1)?

`qst_0108` · basic

**Expected answer:** The thread estimated the KV cache would use about ~4GB of GPU memory for a single 8192-token sequence at batch size 1.

**Chatbot:**

- ~4GB KV alone (batch=1) [1]

1. slack: kv cache maxctx sizing checkin (`dsid_a0e951c043154b07b1b5bd332ac47763#0001`) ✓

1.93 s, $0.0040

**Judge:** correct. The candidate answer provides the same estimated quantity (~4GB) and context (KV cache, batch=1) as the gold answer. Facts: 1 of 1. Claims supported: 1 of 1.

## 9. What are the required permission scopes for an API key when SDK examples fail with a 401 unauthorized error during developer onboarding?

`qst_0150` · basic

**Expected answer:** The API key must include the permission scopes: inference:invoke and metrics:read.

**Chatbot:**

- scopes must include: [inference:invoke, metrics:read] [1]

1. confluence: Developer Onramp: Localization, Docs-site Ops, and Canonical Fixes Playbook (`dsid_5af1ed23fd2a4bb3984ec368d0e3b23e#0004`) ✓

2.17 s, $0.0042

**Judge:** correct. The candidate answer provides the same required permission scopes as the gold answer without any conflicting information. Facts: 1 of 1. Claims supported: 1 of 1.

## 10. What are the three runtime precision settings introduced for controlling fp32 vs lower precision execution, and what does each mode allow?

`qst_0089` · basic

**Expected answer:** The PR introduces three precision modes: **strict** (fp32 only), **balanced** (fp16 allowed but only under strict runtime validators), and **aggressive** (fp16/int8 allowed once the deployment has warmed and validators have a recent success window).

**Chatbot:**

- The three precision modes are: strict (fp32 only), balanced (fp16 with strict validators), and aggressive (fp16/int8 allowed once warmed). [1]

1. github: PR 20311: Introduce "safelock" fast-path gating + precision toggle and KV-eviction safety for runtime (`dsid_426ca69578a84dd4af512e5a2782086e#0002`) ✓

2.4 s, $0.0038

**Judge:** correct. The candidate answer accurately captures the three precision modes and their core definitions without conflicting with the gold answer. Facts: 4 of 4. Claims supported: 1 of 1.

## 11. In the customer docs plan for the opt-in quantization profile feature, what are the review roles required before the documentation can be merged?

`qst_0023` · basic

**Expected answer:** Before the docs can be merged, review is required from: Applied ML (Arjun Desai and Selene Huang), Runtime (Noah Patel), Platform/Console (Chloe Martin), SRE/Release (Connor O'Brien), and Security/RBAC (Naomi Feldman).

**Chatbot:**

- Reviewers required before docs merge: Applied ML: Arjun Desai (profiles lead) + Selene Huang (guardrails); Runtime: Noah Patel (runtime architect); Platform/Console: Chloe Martin (Console backend lead); SRE/Release: Connor O'Brien (rollout lead); Security/RBAC: Naomi Feldman (RBAC/audit requirements) [1]

1. confluence: Quantization Profiles (Public Docs) — Customer Documentation Plan (`dsid_a2983978ba0d4d70a795eb7e13de8670#0009`) ✓

2.18 s, $0.0036

**Judge:** correct. The candidate answer includes all required review roles and individuals from the gold answer, with additional clarifying details that do not conflict. Facts: 5 of 5. Claims supported: 1 of 1.

## 12. What is the three-step message sequence used for the new cross-language streaming startup handshake in the SDKs?

`qst_0077` · basic

**Expected answer:** The new streaming startup handshake uses a three-step sequence: CLIENT_HELLO → AUTH_OK → SERVER_READY.

**Chatbot:**

- CLIENT_HELLO -> AUTH_OK -> SERVER_READY [1]

1. github: PR 95312: Cross-SDK: unify streaming handshake, consumer ergonomics, and auth/retry semantics (Python/TS/Go) (`dsid_88b39d13bd584ef8b1422d76994808c7#0001`) ✓

1.5 s, $0.0033

**Judge:** correct. The candidate answer correctly lists the same three-step sequence as the gold answer without any conflicting information. Facts: 1 of 1. Claims supported: 1 of 1.

## 13. How do we turn observed production workload patterns for inference routes into defensible latency SLO targets and cost sensitivity guidance, including clustering and profiling steps?

`qst_0118` · basic

**Expected answer:** Use the playbook's evidence-first pipeline: (1) sample 1-5% of production traffic for 1-2 weeks and emit compact workload signatures (e.g., seq_len, input/output tokens, KV cache hit, streaming flag, client tier, model hint); (2) cluster signatures offline (k-means/hierarchical) on normalized features and save centroids plus p50/p90/p99 per field; (3) profile each representative cluster via controlled replays (~10k requests) across model variants and runtime configs (batching, quantization, kernels), collecting p50/p90/p99 and tail latency, throughput, GPU/memory pressure, failures, and cost/request from the cost model; (4) propose SLO buckets per cluster that are achievable with confidence (e.g., set p95 target to profiling p90 + ~15% buffer, and cap error-rate targets to observed mean + 3σ but ≤1%); (5) attach cost-sensitivity guidance and fallback policy showing latency/cost deltas for actions like increasing batch size, enabling Q4/Q5 quantization, or routing some traffic to a cheaper model, with automatic thresholds; then review/publish with owners and deploy dashboards/alerts for per-cluster SLIs and cost monitoring with periodic revalidation.

**Chatbot:**

- Collect signatures (1–2 weeks) by instrumenting routes to emit compact signature blobs at sampling rate 1–5% with required fields: route_id, timestamp, seq_len, input_tokens, output_tokens, kv_cache_hit, streaming_flag, client_tier, model_variant_hint. [1]
- Cluster signatures (offline job) using k-means / hierarchical clustering on normalized features: seq_len, total_tokens, kv_cache_hit, streaming_flag (binary), concurrency_hint, aiming for 3–6 clusters per route and saving cluster centroids and representative percentiles (p50/p90/p99) for each numeric field. [1]
- Profile representative clusters (controlled experiments) by replaying 10k representative requests against target model variants and runtime configurations (batch sizes, quantization profiles, kernel paths) to collect p50/p90/p99 latencies, tail latency (p999), token throughput, GPU utilization, memory pressure, failure rate, and record cost-per-request estimate using the internal cost-modeler. [1]
- Construct candidate SLO buckets using profiling results to propose SLOs achievable with a 95% confidence margin given current infra, e.g., set P95 latency target to profiling p90 + 15% buffer and error-rate target to observed mean + 3σ but not exceeding 1%. [1]
- Attach cost-sensitivity and fallback policy by including a table showing how latency and cost change when increasing batch_by, enabling quantization Q4/Q5, or downgrading to smaller model variant, and defining automatic fallback thresholds (e.g., if queue length > 200 and P95 approaching target, route 20% to cheaper variant). [2]

1. confluence: Runtime workload signatures and SLO derivation playbook (`dsid_9a0982d498384adeb435a2b3938bfd76#0002`) ✓
2. confluence: Runtime workload signatures and SLO derivation playbook (`dsid_9a0982d498384adeb435a2b3938bfd76#0003`) ✓

4.37 s, $0.0041

**Judge:** correct. The candidate answer covers all core steps and details from the gold answer, including sampling, clustering, profiling, SLO derivation, and cost-sensitivity guidance, with no conflicting information. Facts: 7 of 8. Claims supported: 5 of 5.

## 14. What was the founders statement about keeping sensitive health and personal data within US borders and needing audit logging for the hosted API trial?

`qst_0093` · basic

**Expected answer:** The founder said, "We cannot have PHI/PII leave US borders; audit trail is table stakes."

**Chatbot:**

- We need something we can trial this week — just want hosted API and US region, plus a simple way to export audit logs for compliance. [1]

1. hubspot: ClauseCraft LLC (`dsid_f2e1a733c8684b61b9ce543308625a3a#0001`)

1.83 s, $0.0032

**Judge:** correct. The candidate answer captures the same core requirements of US data borders and audit logging as the gold answer, though phrased as a need rather than a direct quote. Facts: 2 of 2. Claims supported: 1 of 1.

## 15. What were the performance goals for the multilingual enterprise search project in terms of median and tail response time for retrieval plus reranking, and did they allow a higher tail latency for Japanese or Chinese?

`qst_0131` · basic

**Expected answer:** The target for retrieval plus reranking was p50 under 120ms and p95 under 350ms in EU/NA regions. Yes-Japanese and Chinese (JA/ZH) were allowed a slightly higher tail latency, with the tail budget noted at around 450ms.

**Chatbot:**

- Latency targets: p50 < 120ms, p95 < 350ms for retrieval+rerank in EU/NA; JA/ZH budget for slightly higher tail (~450ms). [1]

1. hubspot: Peregrine CrossLingo Search (`dsid_e9dd560753924c1e8438cdf9c2afcf68#0001`) ✓

2.31 s, $0.0035

**Judge:** correct. The candidate answer accurately captures all key performance goals and the allowance for higher tail latency for Japanese/Chinese as specified in the gold answer. Facts: 4 of 4. Claims supported: 1 of 1.

## 16. What was the temporary mitigation applied to the internal load balancer serving the gen-infer VIPs around 03:40 UTC that immediately reduced TCP retransmits?

`qst_0099` · basic

**Expected answer:** They applied an MTU/MSS clamp on the internal L4 load balancer frontends for the gen-infer VIPs (clamping to 1500), which immediately brought TCP retransmits down.

**Chatbot:**

- applied LB MTU clamp on gen-infer VIPs at 03:40 UTC [1]

1. slack: tor ecn mtu truncation debug (`dsid_fa2d9f0bda0e4d6b9174ae6b15f7b37e#0002`) ✓

1.99 s, $0.0040

**Judge:** correct. The candidate answer correctly identifies the key action of applying an MTU clamp to the gen-infer VIPs at the specified time, matching the core information in the gold answer. Facts: 3 of 3. Claims supported: 1 of 1.

## 17. What are the default size limits for file uploads and total request size for the new multipart upload support on the OpenAI-compatible API endpoints?

`qst_0001` · basic

**Expected answer:** The default limits are 10 MiB per file (max_file_size) and 50 MiB total per request (max_total_request_size) for multipart uploads on the OpenAI-compatible endpoints.

**Chatbot:**

- Default limits: 10MiB per file, 50MiB per request. [1]

1. github: PR 18421: add multipart/form-data handling, strict content-type validation, and payload limit enforcement for API tool/file inputs (`dsid_ae068ee4aa9640159427cd941bef0238#0003`) ✓

1.42 s, $0.0031

**Judge:** correct. The candidate answer correctly states the same default size limits for file uploads and total request size as the gold answer. Facts: 2 of 2. Claims supported: 1 of 1.

## 18. What are the acceptance criteria for the project introducing an algorithm to generate interactive UI color states and a Kappa-style elevation scale for dense table and grid components?

`qst_0003` · basic

**Expected answer:** The acceptance criteria are: (1) deliver a stable design JSON token spec including the base palette, interactive derivative tokens (e.g., color.interactive.primary.hover), and elevation.kappa.0-6 with explicit shadow parameters; (2) land an implementation-ready tokens PR in the frontend repo, with DataGrid and Table consuming the new tokens behind a feature flag; (3) pass accessibility contrast checks for all interactive states (3:1 where applicable and 4.5:1 for primary actionable text); (4) add per-component visual regression snapshots/tolerances with no regressions beyond approved deltas; (5) update the Figma design kit with tokenized components and guidance notes; and (6) execute a rollout plan from internal canary on analytics dashboards to staged rollout and full migration with a fallback.

**Chatbot:**

- Token spec: produce a stable token spec file (design JSON) that includes base palette, interactive derivatives (e.g., color.interactive.primary.hover), and elevation.kappa.{0..6} with explicit shadow parameters. [1]
- Implementation-ready: frontend repo receives a tokens PR implementing variables; DataGrid and Table components consume new tokens behind a feature flag. [1]
- Accessibility: automated contrast checks pass for all interactive states against 3:1 where applicable and 4.5:1 for primary actionable text. [1]
- Visual regression: add per-component visual snapshots and tolerances; no regressions beyond approved deltas. [1]
- Figma: updated design kit with tokenized components and guidance notes. [1]
- Rollout plan: canary on internal analytics dashboards -> staged rollout -> full migration with a fallback. [1]

1. linear: DES-72681: Develop interactive tone derivatives and Kappa elevation scale for data grids (`dsid_3fd6af404fae48e6b8ea5a57875ef78f#0002`) ✓

2.54 s, $0.0033

**Judge:** correct. The candidate answer covers all core aspects of the gold answer, including token spec, implementation, accessibility, visual regression, Figma updates, and rollout plan, with matching details and no conflicts. Facts: 6 of 6. Claims supported: 6 of 6.

## 19. In the meeting about Zephyrus Labs unit cost and deployment options, what utilization threshold was mentioned as the point where a dedicated reserved setup typically becomes cheaper than hosted?

`qst_0101` · basic

**Expected answer:** They mentioned that Dedicated typically becomes cheaper than hosted when you're using more than about ~65% of the reserved token throughput over the month.

**Chatbot:**

- >~65% of a reserved token throughput for the month [1]

1. fireflies: Unit cost investigation - Zephyrus Labs (`dsid_e37e7b7723e34b8087ef051804bfe85e#0006`) ✓

1.66 s, $0.0041

**Judge:** correct. The candidate answer correctly states the same utilization threshold of approximately 65% as the gold answer. Facts: 1 of 1. Claims supported: 0 of 1.

## 20. In some lab notes about reducing few-shot example copying, what tradeoff was noted when rotating the order of exemplars in prompts?

`qst_0047` · basic

**Expected answer:** The notes say rotating exemplars can reduce position bias, but it interacts badly with prefix caching-rotating defeats the cached prefix and may require cache bypass/invalidations, making it less suitable for high-QPS routes.

**Chatbot:**

- Rotating exemplars per request avoids position bias but interacts badly with prefix caching, requiring route-aware cache bypass. [1]

1. google_drive: Fewshot attenuation heuristics — lab notes (`dsid_7a2cfe4b7e574e6995f33e64bbdbf426#0002`) ✓

2.11 s, $0.0037

**Judge:** correct. The candidate answer captures the same core tradeoff between reducing position bias and negative interaction with prefix caching as the gold answer. Facts: 2 of 2. Claims supported: 1 of 1.

## 21. In the email thread about BrightPath considering a marketplace pilot versus a direct contract for an AI inference vendor, what lead time was given for getting marketplace entitlement after onboarding?

`qst_0049` · basic

**Expected answer:** Ben stated that marketplace entitlement typically takes about 3-7 business days, assuming marketplace onboarding is straightforward.

**Chatbot:**

- I couldn't find this in the documents you can access.


1.61 s, $0.0038

**Judge:** not correct. The candidate answer does not provide the required information about lead time, while the gold answer specifies 3-7 business days. Facts: 0 of 1. Claims supported: -.

## 22. What was identified as the root cause of the hover double-outline or glow issue on small icon-style buttons, and what change was proposed to prevent stacked shadow artifacts?

`qst_0060` · basic

**Expected answer:** The root cause was overlapping CSS box-shadows-one coming from the component's hover token and another from an outer focus-ring theme variable-briefly stacking into a double outline/glow on icon-only/compact buttons. The proposed fix was to move both treatments into theme variables and avoid stacked shadows by expressing focus as an outline (instead of an additional shadow) for compact/icon buttons.

**Chatbot:**

- Root cause: overlapping CSS box-shadows from component hover token and outer focus ring variable [1]
- Proposed change: move both to theme variables and dedupe by expressing focus as outline rather than stacked shadow for compact/icon buttons [1]

1. linear: DES-66120: Migrate interaction tokens to theme variable layer and resolve hover glow regression (`dsid_8381e16639f148c7863aa3d393cb64da#0003`) ✓

2.91 s, $0.0037

**Judge:** correct. The candidate answer accurately captures the root cause and proposed fix from the gold answer without conflicting information. Facts: 3 of 3. Claims supported: 2 of 2.

## 23. In the HyperOnboard 30-60-90 onboarding template, what are the escalation conditions that should trigger an email to people ops and the hiring manager?

`qst_0164` · basic

**Expected answer:** The escalation triggers are: if the new hire is not shipping a measurable artifact by day 30, if access blockers persist for more than 48 hours, or if there are repeated missed meetings.

**Chatbot:**

- Escalation triggers (email to p-ops + hiring manager): not shipping a measurable artifact by day 30, ongoing access blockers >48h, repeated missing meetings. [1]

1. google_drive: HyperOnboard: Role Launch Snapshot and 30-90 Activation Template (`dsid_5c05d2a74c484906852925d1cf1daa70#0005`) ✓

1.63 s, $0.0039

**Judge:** correct. The candidate answer includes all three escalation triggers with matching conditions and quantities. Facts: 3 of 3. Claims supported: 1 of 1.

## 24. What are the retention time windows for these lightweight kernel state snapshots (in-memory cache, indexed store, and any cold archive) used for post-incident diagnostics?

`qst_0040` · basic

**Expected answer:** Snapshots are retained in an in-memory local cache for 30 seconds, then forwarded to an indexed store with 7-day retention. Snapshots older than 7 days can be kept in a cold archive for up to 90 days if they are pinned (e.g., by a runbook or regression alert).

**Chatbot:**

- Local ephemeral cache: snapshots are kept in-memory for 30s to enable immediate correlation with live traces. [1]
- Short-term storage: snapshots forwarded to an indexed store with 7-day retention for operational triage. [1]
- Long-term archive: on-demand (by capture_id or sample_hash) snapshots older than 7 days may be kept in cold archive for 90 days if pinned by a runbook or regression alert. [1]

1. confluence: Kernel Snapshot Observability Contract and Diagnostic Playbook (`dsid_43ecb807903f46848e8d099b6c8beb04#0003`) ✓

2.4 s, $0.0039

**Judge:** correct. The candidate answer correctly states the 30-second in-memory cache, 7-day indexed store, and 90-day cold archive retention windows, matching the gold answer's core information. Facts: 3 of 3. Claims supported: 3 of 3.

## 25. What default lookahead window did the new predictive headroom autoscaling design choose for forecasting future load on dedicated capacity?

`qst_0087` · basic

**Expected answer:** The design chose a default forecasting lookahead (horizon) of 5 minutes for predicting future load on Dedicated capacity.

**Chatbot:**

- The default forecast horizon is 5 minutes. [1]

1. linear: ENG-62670: Workload-forecast-based headroom controller for Dedicated capacity (`dsid_d921e1d4282b45a7b4990e2366bedc05#0002`) ✓

1.66 s, $0.0037

**Judge:** correct. The candidate answer correctly states the default forecast horizon as 5 minutes, matching the gold answer's key information. Facts: 1 of 1. Claims supported: 1 of 1.

## 26. What are the initial weighting percentages for the signals used in the Model Resilience Propensity Index, before the 4-week recalibration?

`qst_0048` · basic

**Expected answer:** The initial MRPI signal weights are telemetry at 50%, capacity volatility at 30%, and model compatibility at 20% before the 4-week recalibration.

**Chatbot:**

- The initial weights for the Model Resilience Propensity Index are: telemetry 50, capacity volatility 30, compatibility 20. [1]

1. linear: PM-921999: Model Resilience Propensity Index & Field Probe Playbook (`dsid_8412db85d95a45f7bbfb14dacedb4d8b#0002`) ✓

1.39 s, $0.0035

**Judge:** correct. The candidate answer correctly states the same three signals with matching percentages as the gold answer, addressing the core query. Facts: 1 of 1. Claims supported: 1 of 1.

## 27. What false positive threshold did the prospect set for suggested code review comments in the evaluation criteria for their PR review assistant POC?

`qst_0139` · basic

**Expected answer:** They set a target of keeping the false-positive rate on suggested review comments below 8%.

**Chatbot:**

- The prospect set a false positive threshold of precision @1 >= 0.7 on internal eval set for comment quality in the POC acceptance criteria. [1]

1. hubspot: Lighthouse Code Guard (`dsid_609e8b0ccee746dba2c790151c35d939#0001`)

2.09 s, $0.0036

**Judge:** not correct. The candidate answer specifies a different metric (precision @1 >= 0.7) than the gold answer's false-positive rate below 8%, and they do not align or match in quantity or concept. Facts: 1 of 1. Claims supported: 1 of 1.

## 28. When is the 48-hour throughput and latency benchmark on the dedicated pool due to be completed?

`qst_0121` · basic

**Expected answer:** The 48-hour throughput and latency benchmark on the dedicated pool is due by 2026-12-08 (with results/readout shared by that date).

**Chatbot:**

- 2026-12-08 [1]

1. fireflies: Mariner Health Ops Bridge - cost, uptime & roadmap standup (`dsid_e3ae91c7f83f46e492209ffec2c7f2b8#0001`) ✓

1.53 s, $0.0037

**Judge:** correct. The candidate answer provides the same key date as the gold answer, directly addressing the core question. Facts: 1 of 1. Claims supported: 0 of 1.

## 29. Which GPU cluster or pool was flagged as having relatively low average usage but high churn, making its free capacity unreliable during a specific morning UTC window?

`qst_0122` · basic

**Expected answer:** APAC-eu1-pool-A was flagged for low average utilization (about 47%) but high entropy (0.72), meaning its headroom is unreliable due to churn during roughly 09:00-13:00 UTC.

**Chatbot:**

- APAC-eu1-pool-A shows low avg utilization (47%) but high entropy (0.72) indicating frequent slot churn due to ephemeral developer jobs; headroom is unreliable during 9:00–13:00 UTC. [1]

1. google_drive: GPU entropy + headroom export (slice & queue attribution) 2026-06-09 (`dsid_89e9c8a4822b471a8e132d6c2b188b80#0001`) ✓

2.03 s, $0.0040

**Judge:** correct. The candidate answer provides the same core information about the GPU cluster, its low utilization, high entropy, and unreliable headroom during the specified UTC window, with matching quantities. Facts: 4 of 4. Claims supported: 1 of 1.

## 30. In the meeting about onboarding a SaaS product to Google Cloud Marketplace, what did the GCP team recommend for handling delays where a new subscription entitlement is not immediately available during the customer onboarding flow?

`qst_0004` · basic

**Expected answer:** The GCP team said entitlement propagation delays can happen, so the onboarding UX should handle a "pending" state gracefully-avoid scary "not entitled" errors, tell the user the subscription is still syncing and may take a few minutes, and provide a clear retry/refresh experience (optionally showing when it was last checked) plus support instructions if it doesn't resolve.

**Chatbot:**

- GCP emphasized keeping dimension names stable, ensuring aggregation and rounding are consistent, and making the onboarding flow resilient to entitlement propagation delays. [1]

1. fireflies: GCP Marketplace onboarding + billing review (Redwood Inference) (`dsid_6c4c1c875e704f09b4d791d64d7bc7e5#0001`) ✓

1.72 s, $0.0037

**Judge:** not correct. The candidate answer mentions handling entitlement propagation delays but lacks the specific recommendations from the gold answer, such as managing a pending state, avoiding errors, and providing retry/support instructions. Facts: 3 of 6. Claims supported: 1 of 1.

## 31. Who is responsible for signing off on latency regression in the weekly customer rollout tracker for Nimbus Health?

`qst_0169` · basic

**Expected answer:** Maya Patel (Performance Engineer) is responsible for latency regression signoff in the Nimbus Health weekly rollout tracker.

**Chatbot:**

- Maya Patel — Performance Eng — responsible for load profile, latency regression signoff [1]

1. google_drive: Adoption Velocity Radar — Customer Implementation Compact (`dsid_acaf490041914b5bb3c275eaf13c3501#0001`) ✓

2.09 s, $0.0039

**Judge:** correct. The candidate answer correctly identifies Maya Patel as the person responsible for latency regression signoff, matching the gold answer's core information. Facts: 2 of 2. Claims supported: 1 of 1.

## 32. Why are some newly created Okta provisioned users getting a 403 when accessing the model observability metrics or dashboard, and what was the underlying type mismatch causing the missing role mapping?

`qst_0076` · basic

**Expected answer:** Some newly provisioned users receive a 403 because auth-service can't resolve any RBAC roles from their token's group claims, so ModelObservability denies access with "no-matching-role-for-groups." The underlying issue is a type mismatch introduced by an Okta mapping update: the token now contains numeric (integer) group IDs (e.g., [123456]) but the role index and lookup logic expect group IDs as strings (e.g., "123456"), so the lookup returns an empty role set.

**Chatbot:**

- Newly provisioned users are getting 403 when calling the ModelObservability API because the RBAC role lookup in auth-service fails due to group identifiers in the incoming auth claim being integers instead of strings after a recent Okta mapping change. [1]
- The underlying type mismatch is that auth-service role lookup code compares claim group IDs with role-index map (string keys) without type coercion, while Okta now emits numeric group IDs (e.g., [123456, 234567]) instead of strings (e.g., ["123456"]). [2]

1. jira: INT-772007: Role resolution fails after Okta group id type change; ModelObservability API returns 403 for newly provisioned users (`dsid_b097ab5d9e4c41609f47432dfcb1508b#0001`) ✓
2. jira: INT-772007: Role resolution fails after Okta group id type change; ModelObservability API returns 403 for newly provisioned users (`dsid_b097ab5d9e4c41609f47432dfcb1508b#0002`) ✓

2.7 s, $0.0038

**Judge:** correct. The candidate answer correctly identifies the 403 cause as a type mismatch between numeric group IDs from Okta and string-based role lookups, matching the gold answer's core explanation. Facts: 6 of 6. Claims supported: 2 of 2.

## 33. What is the company policy for how long contractor access should last by default before it expires, according to the access and permissions playbook?

`qst_0016` · basic

**Expected answer:** Contractor access is enforced to expire by default after 30 days unless it is renewed.

**Chatbot:**

- Access expirations are enforced: default 30 days for contractor requests, 90 days for internal hires unless renewed. [1]

1. confluence: entitlements-and-purchase-pathways-playbook-2030 (`dsid_ba7d1565b0694e359983bccaa4bf5977#0002`) ✓

1.53 s, $0.0036

**Judge:** correct. The candidate answer correctly states the default 30-day expiration for contractor access, matching the gold answer's core information. Facts: 1 of 1. Claims supported: 1 of 1.

## 34. In the OpenAI Responses v3 compatibility work, how are overly large user-provided seeds handled to keep determinism, and where is the original seed stored for auditing?

`qst_0097` · basic

**Expected answer:** If a user-provided seed exceeds 64 bits, it is normalized by hashing it down with siphash64 (siphash64) to produce a deterministic 64-bit seed. The original unmodified seed is preserved for auditing in `compat_metadata.seed_raw`.

**Chatbot:**

- Overly large seeds are normalized using siphash64, and the original seed is preserved in compat_metadata.seed_raw for auditability. [1]

1. github: PR 24930: openai-compat: responses-v3 deterministic-seed routing + metadata passthrough and streaming reassembly (`dsid_6c58ddb8ecf543d89fca8352351dea29#0003`) ✓

1.8 s, $0.0031

**Judge:** correct. The candidate answer correctly states that overly large seeds are normalized using siphash64 and the original seed is stored in compat_metadata.seed_raw, matching the key information from the gold answer. Facts: 2 of 2. Claims supported: 1 of 1.

## 35. In the proposed small business token pricing tiers, what is the monthly included token allowance for the plan priced at $25 per month?

`qst_0112` · basic

**Expected answer:** The $25/month plan (Builder) includes 10 million tokens per month.

**Chatbot:**

- 10M included tokens [1]

1. google_drive: Nano-tiering experiments scratchpad (`dsid_d85fcb5f989b44f8a51723a07be79e45#0002`) ✓

2.03 s, $0.0038

**Judge:** correct. The candidate answer correctly states the same token allowance as the gold answer, addressing the core query. Facts: 1 of 1. Claims supported: 1 of 1.

## 36. How many Fireflies sales-call transcripts mention a customer requirement for data residency (keeping data in a specific region/country)?

`qst_0450` · completeness

**Expected answer:** 8 transcripts mention a customer requirement for data residency (e.g., EU-only, UK-only, Germany-only, US-only/us‑east‑1, or strict in-country processing).

**Chatbot:**

- 10 [1][2][3][4][5][6][7][8][9][10][11][12][13][14][15][16][17][18][19][20][21][22][23][24][25][26][27][28][29][30][31]

1. fireflies: Technical Deep Dive - BroWerk (DE) private + residency (`dsid_51bac931bc704d7cb04438c33a2938da#0001`) ✓
2. fireflies: Technical Deep Dive - BroWerk (DE) private + residency (`dsid_51bac931bc704d7cb04438c33a2938da#0002`) ✓
3. fireflies: Nordic Bank — Security + data retention / residency review (Redwood Inference) (`dsid_0000f71c55b246a198703515a05074bf#0001`)
4. fireflies: Nordic Bank — Security + data retention / residency review (Redwood Inference) (`dsid_0000f71c55b246a198703515a05074bf#0003`)
5. fireflies: Nordic Bank — Security + data retention / residency review (Redwood Inference) (`dsid_0000f71c55b246a198703515a05074bf#0004`)
6. fireflies: Nordic Bank — Security + data retention / residency review (Redwood Inference) (`dsid_0000f71c55b246a198703515a05074bf#0009`)
7. fireflies: Nordic Bank — Security + data retention / residency review (Redwood Inference) (`dsid_0000f71c55b246a198703515a05074bf#0012`)
8. fireflies: Nordic Bank — Security + data retention / residency review (Redwood Inference) (`dsid_0000f71c55b246a198703515a05074bf#0015`)
9. fireflies: Data sovereignty & logging discovery - Constellation Bank (`dsid_7203cedfce0f4a149573d79592022d9f#0001`) ✓
10. fireflies: Data sovereignty & logging discovery - Constellation Bank (`dsid_7203cedfce0f4a149573d79592022d9f#0002`) ✓
11. fireflies: Data sovereignty & logging discovery - Constellation Bank (`dsid_7203cedfce0f4a149573d79592022d9f#0005`) ✓
12. fireflies: Data sovereignty & logging discovery - Constellation Bank (`dsid_7203cedfce0f4a149573d79592022d9f#0006`) ✓
13. fireflies: Data sovereignty & logging discovery - Constellation Bank (`dsid_7203cedfce0f4a149573d79592022d9f#0008`) ✓
14. fireflies: Data sovereignty & logging discovery - Constellation Bank (`dsid_7203cedfce0f4a149573d79592022d9f#0009`) ✓
15. fireflies: Lucent Insurance — Data residency, KMS & prompt ephemerality Q&A (`dsid_635bc7af04a94702a9002eaa00dbcafb#0001`)
16. fireflies: Lucent Insurance — Data residency, KMS & prompt ephemerality Q&A (`dsid_635bc7af04a94702a9002eaa00dbcafb#0002`)
17. fireflies: Lucent Insurance — Data residency, KMS & prompt ephemerality Q&A (`dsid_635bc7af04a94702a9002eaa00dbcafb#0004`)
18. fireflies: Lucent Insurance — Data residency, KMS & prompt ephemerality Q&A (`dsid_635bc7af04a94702a9002eaa00dbcafb#0005`)
19. fireflies: Lucent Insurance — Data residency, KMS & prompt ephemerality Q&A (`dsid_635bc7af04a94702a9002eaa00dbcafb#0006`)
20. fireflies: Lucent Insurance — Data residency, KMS & prompt ephemerality Q&A (`dsid_635bc7af04a94702a9002eaa00dbcafb#0009`)
21. fireflies: Keystore residency & ops probe with Hollis Financial (data residency discovery) (`dsid_8255c273cfd94bd08a6d642903032f6a#0001`)
22. fireflies: Keystore residency & ops probe with Hollis Financial (data residency discovery) (`dsid_8255c273cfd94bd08a6d642903032f6a#0003`)
23. fireflies: Keystore residency & ops probe with Hollis Financial (data residency discovery) (`dsid_8255c273cfd94bd08a6d642903032f6a#0006`)
24. fireflies: Keystore residency & ops probe with Hollis Financial (data residency discovery) (`dsid_8255c273cfd94bd08a6d642903032f6a#0007`)
25. fireflies: Keystore residency & ops probe with Hollis Financial (data residency discovery) (`dsid_8255c273cfd94bd08a6d642903032f6a#0008`)
26. fireflies: Keystore residency & ops probe with Hollis Financial (data residency discovery) (`dsid_8255c273cfd94bd08a6d642903032f6a#0009`)
27. fireflies: Lumina Health scale & geography checkpoint (`dsid_c511bacb69244fabb31633ca6edbda3e#0001`)
28. fireflies: Security & Compliance Review - Crown & Harbor Insurance (`dsid_3fa62946c32f47a489cf4aa2c4fc578b#0001`) ✓
29. slack: eu data residency objection handling (`dsid_b8f2f50607a0406f9733f2e9ba4281c8#0002`)
30. fireflies: Regulatory residency review with Aurora Financial - data & compliance (`dsid_bba13b9a6d4043fda71a6afc9352d5ad#0002`)
31. fireflies: Discovery - RiverStone Bank GenAI Platform (`dsid_5013219e53bb483cb9244fc16828d88c#0002`) ✓

2.86 s, $0.0038

**Judge:** not correct. The candidate answer's quantity of 10 does not match the gold answer's quantity of 8. Facts: 0 of 1. Claims supported: 0 of 1.

## 37. "What is the complete required content of a production rollout plan for introducing a new LLM model version on Redwood Inference (hosted, dedicated, and private), including required metrics/thresholds, approvals, rollback/fallback rules, and customer-facing communications?"

`qst_0445` · completeness

**Expected answer:** A production rollout plan for a new LLM model version on **Redwood Inference (Hosted, Dedicated, and Private)** must be a published plan (linked from the change ticket, using the canonical template) that includes: **(1) Summary** (what/why/expected impact and on-point owner + Slack), **(2) Scope** (Hosted/Dedicated/Private, regions, request types, customer tiers/allowlists), **(3) Versioning & compatibility** (alias, new immutable version id, backward-compat notes for tool-calling/format/limits, max context/output tokens) and links to **READY_FOR_PROD readiness artifacts** (functional compatibility, performance profile, reliability/failure modes, quality baseline, operational ownership/oncall + dashboards), **(4) Success criteria/guardrails with an explicit pass/fail threshold table and windows** using (or stricter than) the required SLOs: 5xx rate pass **≤ baseline +0.05% over 30m** / fail **> baseline +0.20% over 15m**; timeout rate pass **≤ baseline +0.03% over 30m** / fail **> baseline +0.10% over 15m**; admission rejects pass **≤0.5% over 30m** / fail **>2.0% over 10m**; p95 latency (non-streaming) pass **≤ +5% vs baseline over 30m** / fail **> +10% over 15m**; TTFT (streaming) pass **≤ +10% over 30m** / fail **> +25% over 15m**; long-tail fail **p99 > 2.5× baseline for 10m**; capacity fail **GPU saturation >92% for 15m with rising queue time**; tokens/sec/GPU pass **≥ baseline −3% over 60m** / fail **< baseline −8% over 30m**; cache hit rate pass **within −5% abs over 60m** / fail **within −15% abs over 30m**; quality pass **eval ≥ baseline −0.3** / fail **< baseline −0.7**, plus fail if **2+ reproducible customer quality reports within 24h** (canary/ramp decision windows are **≥30m**, full validation **24h after 100%**), **(5) Monitoring plan** (dashboard links, trace/log queries, alert list and owners) and enabling the **rollout_slo_guard** alert bundle (paged SRE on any fail threshold; notify platform/runtime channels), **(6) Rollout steps/strategy** (canary and ramp schedule with decision points recorded; recommended 0.5%→5%→25%→50%→100% with minimum observation windows; blast-radius controls such as per-region caps, max traffic %, allowlists, concurrency caps; A/B plan if used), **(7) Rollback & fallback rules** that map each fail threshold to an action and explicitly define Router policy requirements-**primary version id, ordered fallback chain (must include prior default when making a new default), health-check gates for automatic fallback (5xx/timeouts/saturation), blast-radius controls, and the rollback target policy id**-plus what happens to in-flight/streaming requests; rollback procedure is restoring the prior policy, setting new version traffic to 0%, and confirming recovery within ~15 minutes (escalate if not), and **automatic fallback must trigger** on sustained fail-threshold 5xx/timeouts/admission rejects (noting fallback can mask quality, so quality guardrails still apply), **(8) Customer communications plan** (who is notified, when, channels, and required message content; links to support tickets/emails) following: always notify **Dedicated customers** getting a new default and **all impacted Private customers**; notify Hosted customers for material behavior changes (format/tool-calling/limits/latency/reliability/safety); timing is **Dedicated ≥5 business days**, **Private per contract (default 10 business days)**, **Hosted ≥72h** for material changes (otherwise release notes); messages must include what/why/when (TZ/duration)/best- & worst-case impact/opt-out or pinning path/support contact/rollback posture, and comms must be reviewed by **Customer Success owner + Inference PM** (plus **Security** for regulated Private), and **(9) Approvals & change window** including change class (1-3), approvers and timestamps, and approved window (Hosted/Dedicated prefer Tue-Thu 09:00-14:00 PT; Private must match customer window): Class 1 requires **Oncall Eng Manager or Platform Eng TL**; Class 2 requires **Platform Eng Manager + SRE oncall delegate + Inference PM**; Class 3 requires **VP Eng (or delegate) + Product Director+ and Security if compliance-impacting**; additional mandatory approvers when triggered include **Solutions Eng lead + Private Deployments Eng TL** (any Private), **Customer Success Director** (SLA/contract impact), and **Security & Compliance** (data residency/retention impact). For **Private** rollouts, the plan must also include customer-approved maintenance windows (local time, approver, downtime requirement), current pinning/opt-out and how long the prior version stays available (**≥30 days unless contract says otherwise**), confirmation rollback artifacts are pre-staged and verified, data residency/retention/telemetry changes, network/identity/RBAC dependencies with customer approval, and customer-specific post-upgrade validation; rollback must occur if fail thresholds hit during the window or if the customer requests it. Finally, the plan must specify **status page/incident comms** triggers (e.g., widespread Hosted impact >15m, Private impact outside window, or rollback after >25% ramp/after notifications) and commit to post-rollout validation and documentation (including outcome notes within 48h).

**Chatbot:**

- A production rollout plan must include: Summary (what is changing, why now, customer impact); Scope (environments, regions, customer tiers, request types); Versioning and compatibility (model alias, new version identifier, backward compatibility notes, token limits); Success criteria with explicit thresholds for reliability (5xx rate, timeouts, admission rejects), latency (p50/p95 end-to-end and time-to-first-token), cost/efficiency (tokens/sec/GPU, cache hit rate, batch efficiency), and quality (regression guardrail, customer-reported issues); Monitoring and dashboards (links, alerts, trace/log queries, who watches what); Rollout strategy (canary design, ramp schedule, controls, A/B test plan); Rollback and fallback (trigger conditions mapping to thresholds, rollback procedure, fallback policy, handling of in-flight requests); Customer communications (which customers must be notified, channel, timeline, message content requirements); Approvals (change class, approvers and timestamps, approved change window); Post-rollout validation (final KPIs, customer feedback summary, follow-up tasks and owners). [1][2]
- For Private deployments, the rollout plan must additionally include: customer-approved maintenance window(s) in local time with customer approver name and date; confirmation if customer requires no-impact upgrades; version pinning and opt-out path (pin prior version, disable alias updates, or custom routing rule) and how long prior version remains available (minimum 30 days unless contract says otherwise); artifact availability (rollback artifact pre-staged, checksum/signature verification, previous version remains runnable); data residency and retention checks; where logs/metrics are stored, new telemetry fields, changes to retention or export behavior; network and identity dependencies (new egress, endpoints, KMS permissions requiring customer approval, RBAC changes); post-upgrade validation (health checks, smoke prompts, latency and 5xx rate within customer-specific thresholds); rollback triggers (must be initiated if fail thresholds hit during customer window or customer requests rollback, with explicit decision-maker and comms channel). [3][4]
- Example thresholds from the rollout plan template include: p95 latency (30 min window, pass threshold <= +5% vs baseline, fail threshold > +10% vs baseline, owner SRE oncall); 5xx rate (30 min window, pass threshold <= +0.05% absolute, fail threshold > +0.2% absolute, owner Platform oncall); Quality score (internal eval) (per run, pass threshold >= baseline - 0.3, fail threshold < baseline - 0.7, owner Applied ML). [2]
- Approval requirements depend on risk class: Low risk (default canary, no new regions, no new API features) requires Platform Eng DRI approval; Medium risk (fast canary, change to fallback triggers, large traffic share shift) requires Platform Eng DRI approval and SRE approval; High risk (new model family, tokenizer change for default route, major behavior change) requires Platform Eng DRI approval, SRE approval, Applied ML approval, and Product approval. [5]
- Rollback must be initiated if any fail thresholds are hit during the customer window or if customer requests rollback; the plan must explicitly state the decision-maker and the comms channel. [4]
- Customer communications must include: what is changing (model alias and new version id if customer pins versions), why we are changing (benefit statement), when (date/time + timezone + duration), impact assessment (best-case and worst-case), how to opt out or pin a version, how to get help (support channel and escalation path), and rollback posture (we can roll back during window if thresholds violated). [6]
- For Hosted API customers, notify at least 72 hours prior for material behavior changes (output format/tool-calling behavior, max context/output token limits, latency/reliability expectations, safety behaviors); otherwise release notes are sufficient. For Dedicated customers, notify at least 5 business days before the change window unless customer agrees otherwise. For Private customers, notify per customer contract; default to 10 business days prior to the maintenance window. [6]
- Customer communications channels: Dedicated/Private use email to customer technical contacts + a support ticket for tracking; Hosted uses release notes; optionally email to top impacted orgs; if change triggers incident or wide impact, use status page rules. [6]

1. confluence: Design Spec: Model Version Rollouts (Canonical Plan Template) (`dsid_cb0d800639e84d68ae035596c7f6f1f8#0001`) ✓
2. confluence: Design Spec: Model Version Rollouts (Canonical Plan Template) (`dsid_cb0d800639e84d68ae035596c7f6f1f8#0002`) ✓
3. confluence: Private Deployments: Model Version Upgrade and Rollback Requirements (`dsid_04e98bd61eac4ec89e3fc13c38de1b8e#0001`) ✓
4. confluence: Private Deployments: Model Version Upgrade and Rollback Requirements (`dsid_04e98bd61eac4ec89e3fc13c38de1b8e#0002`) ✓
5. confluence: Production rollout approvals (change management) (`dsid_3f8b4eed72cd4540a7d1ac1eb0924519#0001`)
6. confluence: Support Process: Customer Communications Requirements for Model Rollouts (`dsid_2ce9ae40d5d347c1add2b31c4d5a8c3c#0001`) ✓

9.74 s, $0.0038

**Judge:** correct. The candidate answer covers all required components and matches the key thresholds and details from the gold answer, with no conflicting information. Facts: 24 of 40. Claims supported: 8 of 8.

## 38. What is the complete SOP Redwood Inference must follow to enable "customer-managed audit log export" (to the customer's cloud storage) across Hosted, Dedicated, and Private deployments-including required prerequisites, security approvals, configuration steps, validation, customer communication, and ongoing operations/ownership?

`qst_0440` · completeness

**Expected answer:** 1) **Intake & scoping (CS/Support)**: Open an **internal-support Jira** (Support Request; prioritize P2 standard, P1 if audit deadline <14 days), and record **customer + org_id (Hosted) / dedicated_cluster_id (Dedicated) / Private cluster**, deployment mode, regions, sink (**S3/GCS/Azure Blob**), **bucket/container + prefix + destination region**, identity method (**assume-role/IRSA/workload identity/Azure federated identity**), desired audit-log categories (**platform audit logs only-no prompt/completion logging**), retention intent, and **ops/escalation contacts + target date**; CS confirms entitlement and that export is **regional by default** (cross-region only by exception).  

2) **Prerequisites & mandatory security controls (must be satisfied before enablement)**: Treat logs as **Customer-Sensitive Metadata** and ensure **no request bodies/model outputs/token strings**; require **TLS 1.2+ in transit** and **encryption at rest** on the customer destination (S3 SSE-S3/SSE-KMS, GCS managed keys/CMEK, Azure managed keys/CMK) and encrypt any Redwood staging with Redwood KMS; enforce **least privilege** using **assume-role/workload identity only** (no long-lived customer keys stored by Redwood) scoped to **write to a specific bucket/container prefix** (and list only if required for health checks); confirm **destination ownership/allowed account** and appropriate **egress controls/allowlisting** (private endpoints preferred; for Private, customer constrains egress); align/confirm **retention** (recommend 90 days; <30 days allowed but noted; >1 year requires CS contract confirmation); ensure "**logging about logging**" is enabled (events for enable/disable, destination/auth changes, failures/retries visible in internal dashboards). Attach required evidence in the Jira: **policy/trust/binding snippet, encryption confirmation, proof of ownership IDs, and (Private) network diagram/egress statement**.  

3) **Approvals (gates)**:  
- **Gate A (CS/Support)**: request completeness + scope validation (platform audit logs only, region alignment).  
- **Gate B (Security-required for all modes)**: Security reviews encryption/least privilege/region rules and leaves a Jira comment: **"Approved for enablement"** (name/date) before production changes.  
- **Gate C (Legal/Privacy-conditional)**: required for **cross-region export**, **additional PII fields beyond standard schema**, or **bespoke contract clauses**; cross-region additionally requires **Security approval + explicit customer acknowledgement**. If controls can't be met, file a **Security exception** and link it.  

4) **Configuration & enablement (route by deployment mode)**:  
- **Hosted (Eng Platform oncall via `rdw-admin`)**: `audit-export destination upsert` (sink/region/bucket-or-container/prefix/auth-mode/role or binding) → `audit-export enable` → ensure tenant flag **`audit_export_customer_sink_enabled=true`**.  
- **Dedicated (Eng Infra)**: Decide connector placement (**Redwood-managed default** vs **dedicated-placed** exception requiring **SRE review**). Default path: update per-tenant **Terraform `dedicated-config`** `audit_export` (enabled, sink, region, destination, prefix, auth_reference) and **plan/apply**. Exception path: deploy `audit-export-connector` into the dedicated cluster (Helm), use **short-lived identity**, and configure private endpoints/egress as required.  
- **Private (Customer operator with Private Deployments guidance; bundle v2.8.0+)**: Configure `redwood-private` Helm values `auditExport.enabled=true` with sink/region/destination/prefix/format and **workload identity** (AWS IRSA, GCP Workload Identity, Azure Workload Identity) plus any private-endpoint DNS/egress settings; redeploy and restart the connector.  

5) **Validation (Redwood + customer)**: Redwood verifies connector health (**delivery_success_rate**, **delivery_lag_seconds**, **write_errors_total**) and that the tenant/cluster consumer is active; customer (coordinated by CS) confirms objects land in the agreed prefix (e.g., Hosted `org=<ORG_ID>/region=<REGION>/dt=.../hr=.../*.jsonl.gz`, Dedicated `dedicated_cluster=<ID>/region=.../...`) within ~10 minutes, and both sides spot-check one file for required fields (e.g., `event_id`, `source_service`) and **absence of inference payload fields**; remind customer delivery is **at-least-once** and they must **deduplicate by `event_id`**.  

6) **Closeout documentation & customer communication (CS owns comms)**: Update the Jira with destination identifiers, auth reference, connector placement (Dedicated), approvals, enablement timestamp, and validation evidence; CS sends/updates the customer with confirmation, expected delivery semantics/latency, and reiterates the customer owns **storage cost, retention/lifecycle, SIEM ingestion, and destination access control**.  

7) **Ongoing operations/ownership & rollback**: Redwood owns connector operation/monitoring in **Hosted/Dedicated** (and provides troubleshooting support for **Private** if customer shares logs/metrics); paging/alerting follows policy (enterprise Dedicated/Private: page on sustained failure >30 min; Hosted: alert unless multi-tenant impact). Customers should alert on **no new objects >30 min** and sustained **4xx/5xx** from storage and must notify Redwood before rotating identity/policies. If issues occur (403/trust drift, throttling, DNS/TLS/private endpoint failures), coordinate Eng + Security/CS; to stop export, **disable** (Hosted `rdw-admin audit-export disable`; Dedicated set `audit_export.enabled=false` in Terraform; Private `auditExport.enabled=false` and redeploy). If a **data-boundary/security concern** is suspected, **disable immediately** and escalate per incident process.

**Chatbot:**

- The SOP for customer-managed audit log export includes: intake checklist (collecting customer company, deployment mode, regions, desired sink, destination details, identity method, retention intent, contacts, target date); creating an internal-support Jira ticket with P2 priority (P1 if tied to audit deadline within 14 days, P0 if blocking live incident response); security approval with destination policy snippets and encryption confirmation; conditional Legal/Privacy approval for cross-region export, additional PII fields, or bespoke data residency clauses; routing after approvals: Hosted to Eng Platform oncall/platform ops, Dedicated to Eng Infra, Private to Private Deployments engineering and customer’s operator; customer communication template confirming enablement, requesting destination bucket/container creation and encryption, workload identity/role configuration, and noting typical enablement time of 3–5 business days; validation responsibilities: Redwood verifies connector health metrics and initial delivery, customer verifies ingestion into SIEM and configures retention/alerts; post-enablement notes: CS confirms customer understands at-least-once delivery and possible duplicates, reminds customer that destination is customer-owned (storage cost, lifecycle policies). [1][2]

1. confluence: SOP: intake and coordination for customer-managed audit log export requests (`dsid_dd0fe40a2c71489793d566e46e95bb93#0001`) ✓
2. confluence: SOP: intake and coordination for customer-managed audit log export requests (`dsid_dd0fe40a2c71489793d566e46e95bb93#0002`) ✓

3.63 s, $0.0033

**Judge:** correct. The candidate answer covers the core aspects of the SOP including intake, approvals, routing, validation, and customer communication, and does not conflict with the gold answer. Facts: 21 of 28. Claims supported: 1 of 1.

## 39. Which intake channel has the most reports of "token accounting discrepancy"?

`qst_0432` · completeness

**Expected answer:** Jira (customer-support SUP tickets) has the most "token accounting discrepancy" reports among the provided cases.

**Chatbot:**

- I couldn't find this in the documents you can access.


1.19 s, $0.0026

**Judge:** not correct. The candidate answer fails to provide any information about the intake channel with the most reports, which is a core requirement of the query. Facts: 0 of 1. Claims supported: -.

## 40. In the SLO→customer impact classifier, what score ranges map to Tiers 1-4 in v2, and what were the previous thresholds?

`qst_0418` · conflicting_info

**Expected answer:** V2 thresholds: Score ≥85 → Tier 1; 70-84 → Tier 2; 35-69 → Tier 3; <35 → Tier 4. Previous thresholds: Score ≥80 → Tier 1; 60-79 → Tier 2; 30-59 → Tier 3; <30 → Tier 4.

**Chatbot:**

- I couldn't find this in the documents you can access.


1.26 s, $0.0039

**Judge:** not correct. The candidate answer fails to provide any of the required score ranges or thresholds, missing all critical information from the gold answer. Facts: 2 of 10. Claims supported: -.

## 41. Default TTL for the cross-account GPU warm-pool handoff handshake token?

`qst_0421` · conflicting_info

**Expected answer:** The handshake token now defaults to a 120-second TTL (2 minutes); the older runbook used a 180-second (3 minute) default.

**Chatbot:**

- 120 seconds [1][2][3][4][5]

1. confluence: GPU Warm-Pool Cross-Account Handoff Runbook (2025) (`dsid_9f2e6aa7f6c14b1db1c6f922a1d4b4d7#0001`) ✓
2. confluence: GPU Warm-Pool Cross-Account Handoff Runbook (2025) (`dsid_9f2e6aa7f6c14b1db1c6f922a1d4b4d7#0003`) ✓
3. confluence: GPU Warm-Pool Cross-Account Handoff Runbook (2025) (`dsid_9f2e6aa7f6c14b1db1c6f922a1d4b4d7#0004`) ✓
4. confluence: GPU Warm-Pool Cross-Account Handoff Runbook (2025) (`dsid_9f2e6aa7f6c14b1db1c6f922a1d4b4d7#0006`) ✓
5. confluence: GPU Warm-Pool Cross-Account Handoff Runbook (2025) (`dsid_9f2e6aa7f6c14b1db1c6f922a1d4b4d7#0007`) ✓

1.85 s, $0.0040

**Judge:** correct. The candidate answer correctly states the default TTL of 120 seconds, matching the key information in the gold answer. Facts: 5 of 6. Claims supported: 1 of 1.

## 42. On Streamly AI's dedicated pool dp-132-usw, what % of interactive burst credits should be reserved exclusively for priority=high routes?

`qst_0411` · conflicting_info

**Expected answer:** Reserve 30% of interactive burst credits exclusively for priority=high routes on dp-132-usw (an earlier suggestion was 20%, but the applied/updated target is 30%).

**Chatbot:**

- 30% [1]

1. google_drive: Sliced ingest 429s on dedicated pool after migration — priority class + burst pool debug notes (Streamly AI) (`dsid_8ffbd9fe82df457ca67d4fbc9ff1090c#0003`) ✓

1.96 s, $0.0040

**Judge:** correct. The candidate answer provides the correct percentage that matches the gold answer's core information. Facts: 2 of 5. Claims supported: 1 of 1.

## 43. INC-9821: was the degraded GPU node an OOM or intermittent driver/kernel launch stalls?

`qst_0414` · conflicting_info

**Expected answer:** After deeper node telemetry review (2026-09-01), Redwood concluded the degraded GPU instance was primarily experiencing intermittent driver/kernel launch stalls (not a sustained GPU OOM). Earlier triage/postmortem language had speculated about an OOM or generic kernel failure/degraded kernel behavior, but this was later corrected.

**Chatbot:**

- The degraded GPU node experienced intermittent driver/kernel launch stalls, not a sustained OOM. [1]

1. jira: INT-9821: Crucible Health: inference latency spike + transient 5xx on /v1/generate (INC-9821) (`dsid_0c1f1c83e8d44d2fa3a9f6c7b2d7b9f1#0003`) ✓

2.1 s, $0.0043

**Judge:** correct. The candidate answer correctly identifies the primary cause as intermittent driver/kernel launch stalls and not a sustained OOM, matching the core information of the gold answer. Facts: 4 of 5. Claims supported: 1 of 1.

## 44. After the Console v4.3.2 rollout (March 2026), what caused saved dashboard filter presets to revert to the default right after you edit and save a linked sub-report in the widget editor modal, and what hotfix fixed it?

`qst_0389` · constrained

**Expected answer:** It was caused by a v4.3.2 frontend regression in the widget editor modal: the sub-report post-save handler (added in PR 4521 with propagateChanges enabled) dispatched a global presets:clear event that reset the dashboard's Redux filter preset state to Default. The hotfix (hotfix/disable-global-preset-clear) fixed it by scoping post-save events to the editor/local state so saving a linked sub-report no longer dispatches presets:clear to the global store.

**Chatbot:**

- The issue was caused by a regression in the editor modal's post-save state handler that triggered a global filter reset via the 'presets:clear' event, introduced in frontend PR 4521 which added 'propagateChanges=true' to the editor save path. [1][2]
- The hotfix scoped post-save events to local editor state, preventing the modal save from dispatching 'presets:clear' globally, and was deployed to staging on 2026-03-14 with plans for canary to prod. [3][2]

1. jira: SUP-100012: Saved dashboard filter presets reset when editing a linked sub-report (`dsid_1d53445cc74b4d7db325cd585736f87f#0001`) ✓
2. jira: SUP-100012: Saved dashboard filter presets reset when editing a linked sub-report (`dsid_1d53445cc74b4d7db325cd585736f87f#0003`) ✓
3. jira: SUP-100012: Saved dashboard filter presets reset when editing a linked sub-report (`dsid_1d53445cc74b4d7db325cd585736f87f#0002`) ✓

2.67 s, $0.0039

**Judge:** correct. The candidate answer correctly identifies the cause as a regression from PR 4521 with propagateChanges and the hotfix solution of scoping events to local state, matching the gold answer's core information without conflict. Facts: 9 of 9. Claims supported: 2 of 2.

## 45. In the hosted API incident in late April 2026 where streaming requests started returning 502/504 and non-streaming requests also saw a sharp tail-latency increase, what was the underlying trigger (involving an edge keepalive/connection-TTL change) and what immediate mitigations were used to restore service?

`qst_0391` · constrained

**Expected answer:** It was triggered by an edge configuration change that cut upstream connection keepalive/TTL from 90s to 10s, increasing connection churn and exposing a streaming-proxy TCP write-stall bug that caused 502/504 on streaming and sharp tail-latency for non-streaming. Service was restored by rolling restarting the streaming-proxy fleet to clear stuck buffers, rolling back the edge TTL/keepalive setting to 90s, and applying temporary traffic shaping (soft concurrency limits and rejecting new sessions on overloaded proxies).

**Chatbot:**

- The underlying trigger was an edge config tweak at 01:55 UTC that reduced keepalive/TTL for upstream connections from 90s to 10s, which increased connection churn and surfaced a proxy write-stall bug. [1]
- Immediate mitigations included a rolling restart of streaming-proxy processes at 02:18 UTC to clear stuck write buffers and a rollback of the edge TTL config to 90s at 02:25 UTC. [1]

1. google_drive: Streaming write-stall + TTL regression — hosted API outage postmortem (2026-04-25) (`dsid_0b0595a6d39247ada6238d8311b587f8#0003`) ✓

2.67 s, $0.0041

**Judge:** correct. The candidate answer correctly identifies the trigger and mitigations, matching the key details and quantities without conflicting with the gold answer. Facts: 9 of 10. Claims supported: 2 of 2.

## 46. After the Feb 22, 2026 SEV-2 where Console rollout actions caused a rollback loop, which HTTP status code was wrongly treated as retryable, what server-side idempotency change was added for rollback requests, and (per the Dedicated staged rollouts audit-log spec) which service must emit the canonical audit events and what identifiers are used to de-duplicate retries?

`qst_0408` · constrained

**Expected answer:** It wrongly retried HTTP 409 Conflict. The fix was to require a server-side Idempotency-Key for rollback requests so retries return the same result. Per the Dedicated staged rollouts audit-log spec, the dedicated-pool-rollouts-service must emit the canonical audit events, and retries are de-duplicated using the idempotency_key (with event_id used by the audit pipeline as the unique dedupe/primary key).

**Chatbot:**

- 409 conflict responses were treated as retryable [1]
- added a server-side idempotency key requirement for rollback actions [1]
- dedicated-pool-rollouts-service emits canonical audit events [2]
- audit pipeline de-duplicates on (event_id) [2]

1. confluence: Postmortem: SEV-2 Console rollout UI bug triggered rollback loop (2026-02-22) (`dsid_e190b0de0d27466fa91bfc18b0815311#0001`) ✓
2. confluence: Audit events for Dedicated rollout actions (staged rollouts) (`dsid_53035d2eb5024effac3aafd3e6ca6e70#0002`) ✓

2.4 s, $0.0042

**Judge:** correct. The candidate answer correctly identifies the HTTP 409 Conflict, the server-side idempotency key requirement, the service as dedicated-pool-rollouts-service, and the deduplication identifier as event_id, aligning with the gold answer's core information. Facts: 10 of 10. Claims supported: 4 of 4.

## 47. During a March 2026 prod us-east-1 dedicated incident where a sudden burst of high-concurrency streaming traffic caused intermittent 502/504s due to proxy ephemeral port pressure, what mitigations were applied (replica changes and any kernel/sysctl tuning) and-per the ingress proxy connection-entropy playbook-what RCA artifacts should be captured while the issue is ongoing?

`qst_0390` · constrained

**Expected answer:** Mitigations applied were to scale up the proxy deployment replicas (with a rolling/sequential restart of some proxy pods to redistribute ephemeral-port usage) and to widen net.ipv4.ip_local_port_range on the impacted proxy nodes from the default 32768-60999 to 10240-65535 via a DaemonSet. While the issue is ongoing, capture RCA artifacts per the connection-entropy playbook: increase trace sampling to ~25% for the impacted route for the next ~2 hours, take a ~90-second tcpdump/pcap on an affected proxy and upload it, save the metrics window (30 minutes before, during, and ~2 hours after), and record the list of impacted tenants with exact error counts and timestamps.

**Chatbot:**

- Mitigations applied: increased proxy deployment replica count and applied temporary ip_local_port_range widening to 10240-65535 on impacted proxy nodes via a DaemonSet. [1]
- RCA artifacts to capture while issue is ongoing: increase trace sampling rate to 25% for the impacted route for the next 2 hours, and capture tcpdump (90s) on affected proxy: sudo tcpdump -w /tmp/proxy-eth0-<ts>.pcap host <client-ip> and upload to incident artifact storage. [2]

1. jira: SUP-350121: Burst of 5xx errors traced to API proxy ephemeral port pressure during high-concurrency tenant burst (`dsid_6bd66c03cd3242a99006b44429dd0a8e#0003`) ✓
2. confluence: Ingress proxy connection entropy: intermittent 50x errors and mitigation runbook (`dsid_2fda4174a0324c149fe70b1ee84e1fc8#0003`) ✓

3.05 s, $0.0041

**Judge:** correct. The candidate answer covers all key mitigations and RCA artifacts from the gold answer, with matching specifics like port range and trace sampling rate, and no conflicting information. Facts: 11 of 13. Claims supported: 1 of 2.

## 48. What caused the production perf-canary paging storm on 2026-02-12 right after canary coverage was expanded (and paging rules were enabled), and what immediate mitigations/config changes were applied to stop the repeated pages?

`qst_0385` · constrained

**Expected answer:** The storm was triggered when paging was enabled right after expanding canary coverage, exposing a config/telemetry mismatch: the canary's baseline lookup key included extra/transient labels (e.g., prompt_bucket and newly emitted runtime/kernel-related labels), so baseline fetches frequently missed and fell back to conservative default thresholds, while high-cardinality labels fragmented metrics into many sparse time series that also broke alert/evaluator min-sample assumptions and incident-bot/alert dedupe, causing repeated re-pages. Mitigations applied immediately were to silence/disable the paging rules, roll back canary coverage to the prior smaller model set, pin to fixed baseline artifacts (stop rolling baselines), and apply config changes to normalize baseline_key_labels (model/model_version/region/sku/tier) and drop/stop emitting the high-cardinality labels (kernel labels, prompt_bucket, run/template/route-related labels), plus temporarily increase paging min-sample/dampening so alerts stopped re-firing.

**Chatbot:**

- The production perf-canary paging storm on 2026-02-12 was caused by baseline drift + baseline key mismatch and metric label cardinality inflation that fragmented time series, defeating min-sample gating and dedupe. [1]
- Immediate mitigations included disabling paging rules, rolling back canary model coverage to the previously stable 3-model configuration, pinning the evaluator to fixed baseline artifacts, and hotfixing to drop high-cardinality labels from canary metrics. [2]

1. confluence: Postmortem: Perf Canary False-Positive Alert Storm (baseline drift + cardinality) (`dsid_58bdb9f3bb4241e089f4f2b102765db4#0001`) ✓
2. confluence: Postmortem: Perf Canary False-Positive Alert Storm (baseline drift + cardinality) (`dsid_58bdb9f3bb4241e089f4f2b102765db4#0006`) ✓

2.95 s, $0.0044

**Judge:** correct. The candidate answer correctly identifies the core causes (baseline mismatch and high-cardinality labels) and key mitigations (disabling rules, rollback, pinning baselines, dropping labels) without conflicting with the gold answer. Facts: 15 of 15. Claims supported: 2 of 2.

## 49. In the Feb 25, 2026 incident where Redwood Console traces showed missing child spans/incomplete request graphs for about two hours while the underlying services were healthy, what caused the span drops in the ingestion pipeline, and what immediate mitigation was used to bring drop rates back to baseline?

`qst_0406` · constrained

**Expected answer:** Span drops were caused by the span-ingester queue having a low max size with a drop-on-full policy, which started dropping under peak burst load after a deploy increased span volume per request (more attributes). The immediate mitigation was to scale up ingester replicas and temporarily raise the queue limits, bringing drop rates back to baseline.

**Chatbot:**

- The span ingester queue was configured with a low max size and a drop-on-full policy. A parallel deploy increased span volume per request (additional attributes), pushing the queue into frequent drops during peaks. [1]
- Mitigation: increase ingester replicas + raise queue limits temporarily. [1]

1. confluence: P1 Incident Postmortem: Metrics pipeline dropped tracing spans (`dsid_3638bd02227d4882ad0605f1e8b767c0#0001`) ✓

1.86 s, $0.0037

**Judge:** correct. The candidate answer correctly identifies the cause as a low max size queue with drop-on-full policy and increased span volume from a deploy, and the mitigation as scaling replicas and raising queue limits, matching the gold answer's core information. Facts: 7 of 7. Claims supported: 2 of 2.

## 50. What is the company's thesis about where competitive advantage shifts as LLM ecosystems expand?

`qst_0472` · high_level

**Expected answer:** As LLM capabilities and open model ecosystems expand, competitive advantage shifts from model ownership to serving: latency, cost, reliability, deployment flexibility, and operational tooling.

**Chatbot:**

- As models proliferate, competitive advantage shifts from having the best model to reliably delivering the experience the model enables. [1]

1. google_drive: Dependable Inference for Product Teams — Brief (`dsid_adbc8a5683004ab98511b9a21a3821f1#0002`)

1.32 s, $0.0033

**Judge:** correct. The candidate answer captures the shift from model superiority to reliable delivery, aligning with the gold answer's focus on serving aspects like reliability and experience. Facts: 2 of 2. Claims supported: 1 of 1.

## 51. What is Redwood Inference's mission statement?

`qst_0471` · high_level

**Expected answer:** Make high-performance, reliable LLM inference accessible to every engineering team.

**Chatbot:**

- Make production-grade LLM inference predictable and economical. [1]

1. slack: mission line and differentiation clarify (`dsid_fdf1a427fd0e44b5a4f4144f3ec17aa3#0001`)

1.66 s, $0.0031

**Judge:** correct. Both answers focus on making LLM inference accessible, reliable, and production-ready, with no conflicting information. Facts: 1 of 1. Claims supported: 1 of 1.

## 52. What are the exact Azure Marketplace metering dimension names and units we use for Hosted API (input tokens, output tokens, embeddings, rerank), and what rounding/aggregation policy do we apply when reporting usage to Azure?

`qst_0493` · info_not_found

**Expected answer:** The answer must state at some point that the query is not fully answerable from available documents or caveat the provided information with why it does not fully address the query. The answer may present relevant and related information to be helpful to the user however it must clearly also mention that at least some aspects are not found or answered. The answer may also simply state that the query is not answerable from the documents, this is perfectly acceptable.

**Chatbot:**

- I couldn't find this in the documents you can access.


1.6 s, $0.0039

**Judge:** correct. The candidate answer correctly states that the information is not found, aligning with the gold answer's requirement to indicate unanswerability. Facts: 1 of 1. Claims supported: -.

## 53. In the CSRL "delayed_with_handover" admission response, what is the exact queue token format (encoding + required fields) and what signing/validation mechanism is used to prevent cross-tenant or cross-region replay?

`qst_0485` · info_not_found

**Expected answer:** The answer must state at some point that the query is not fully answerable from available documents or caveat the provided information with why it does not fully address the query. The answer may present relevant and related information to be helpful to the user however it must clearly also mention that at least some aspects are not found or answered. The answer may also simply state that the query is not answerable from the documents, this is perfectly acceptable.

**Chatbot:**

- I couldn't find this in the documents you can access.


1.53 s, $0.0037

**Judge:** correct. The candidate answer correctly states that the information is not found in accessible documents, aligning with the gold answer's requirement to indicate unanswerability. Facts: 1 of 1. Claims supported: -.

## 54. For the `profiling.signals` Kafka topic used by trace-orch and fidelity-proxy, what are the current production settings (partition count and message retention time), and where can I find the approval/change record for the most recent update?

`qst_0499` · info_not_found

**Expected answer:** The answer must state at some point that the query is not fully answerable from available documents or caveat the provided information with why it does not fully address the query. The answer may present relevant and related information to be helpful to the user however it must clearly also mention that at least some aspects are not found or answered. The answer may also simply state that the query is not answerable from the documents, this is perfectly acceptable.

**Chatbot:**

- I couldn't find this in the documents you can access.


1.78 s, $0.0039

**Judge:** correct. The candidate answer correctly states that the information is not found in accessible documents, aligning with the gold answer's requirement to indicate unanswerability. Facts: 1 of 1. Claims supported: -.

## 55. When the Security Risk Committee reviews a high-risk control exception (e.g., risk rating above 7), what quorum is required for the vote to be valid, and how are tie votes resolved?

`qst_0497` · info_not_found

**Expected answer:** The answer must state at some point that the query is not fully answerable from available documents or caveat the provided information with why it does not fully address the query. The answer may present relevant and related information to be helpful to the user however it must clearly also mention that at least some aspects are not found or answered. The answer may also simply state that the query is not answerable from the documents, this is perfectly acceptable.

**Chatbot:**

- I couldn't find this in the documents you can access.


1.5 s, $0.0037

**Judge:** correct. The candidate answer correctly states that the information is not found, aligning with the gold answer's requirement to indicate unanswerability. Facts: 1 of 1. Claims supported: -.

## 56. Who owns the mixed-priority cgroup and soft-quota playbook for multi-tenant inference, and what is the best email or Slack channel to contact for rollout coordination?

`qst_0338` · intra_document_reasoning

**Expected answer:** The playbook is owned by infra-scheduling@redwood.com (eng-infra), with serving-runtime@redwood.com as the secondary owner. For rollout coordination, contact infra-scheduling@redwood.com or open a ticket in the #infra-scheduling Slack channel.

**Chatbot:**

- Primary owner: infra-scheduling@redwood.com (team: eng-infra). Secondary owner: serving-runtime@redwood.com for runtime integration. [1]
- For questions or rollout coordination, contact infra-scheduling@redwood.com or open a ticket in #infra-scheduling on Slack. [1]

1. confluence: Mixed-priority cgroup and soft-quota playbook for multi-tenant inference (`dsid_06682ba9559b4b2192ffe6dee7a7abba#0005`) ✓

2.45 s, $0.0039

**Judge:** correct. The candidate answer correctly identifies the primary and secondary owners and the contact methods for rollout coordination, matching the gold answer's key information. Facts: 3 of 3. Claims supported: 2 of 2.

## 57. What metric name did Billing request to replace emit_latency_ms with in the aggregated rollups for billing reconciliation, and what is the default request sampling rate for full emission span tracing?

`qst_0313` · intra_document_reasoning

**Expected answer:** Billing requested renaming the metric from "emit_latency_ms" to "token_emit_latency_ms", and the default sampling rate for full emission-span tracing is 0.5% of requests.

**Chatbot:**

- Billing requested to rename 'emit_latency_ms' to 'token_emit_latency_ms' in the aggregated rollups for billing reconciliation. [1]
- Full emission-span tracing is enabled for 0.5% of requests by default with deterministic sampling for known customers. [2]

1. linear: ENG-72654: Incremental token latency allocation and cache impact tracing (`dsid_e9f22ba025e34bb6b7b8c61d26a38a19#0004`) ✓
2. linear: ENG-72654: Incremental token latency allocation and cache impact tracing (`dsid_e9f22ba025e34bb6b7b8c61d26a38a19#0002`) ✓

2.14 s, $0.0038

**Judge:** correct. The candidate answer correctly states the metric rename to 'token_emit_latency_ms' and the default sampling rate of 0.5%, matching the gold answer's core information. Facts: 2 of 2. Claims supported: 2 of 2.

## 58. When using the python async batching helper for embeddings then rerank, what singleton-wrapped rerank response shape can show up during auth refresh, and what redwood.utils normalizer did the sampleapp add to fix the output shape?

`qst_0305` · intra_document_reasoning

**Expected answer:** During auth refresh the async batcher can return a singleton-wrapped dict like {"result": {"scores": [...], "meta": {...}}} instead of the expected list-of-lists shape. The sampleapp patched around it by calling the redwood.utils normalizer `ensure_rerank_groups(reranks)`.

**Chatbot:**

- The singleton-wrapped rerank response shape is {"result": {"scores": [...], "meta": {...}}} [1]
- The sampleapp added a defensive normalizer using from redwood.utils import ensure_rerank_groups [2]

1. slack: async batcher rerank singleton wrap auth refresh (`dsid_c6a07633c306457ca67a9d7bd9fb8001#0001`) ✓
2. slack: async batcher rerank singleton wrap auth refresh (`dsid_c6a07633c306457ca67a9d7bd9fb8001#0002`) ✓

2.35 s, $0.0035

**Judge:** correct. The candidate answer correctly identifies the singleton-wrapped response shape and the specific normalizer added, matching the gold answer's core information. Facts: 3 of 3. Claims supported: 2 of 2.

## 59. Why were SSE streaming connections getting cleanly closed after about 60 seconds only when going through the edge proxy, and what heartbeat change was implemented to mitigate it?

`qst_0334` · intra_document_reasoning

**Expected answer:** The edge proxy was enforcing an ~60s idle timeout because it effectively treated the SSE comment-only heartbeats (lines starting with ":") as not keeping the stream active, so it terminated the connection even though the app thought it was sending heartbeats. The mitigation was to switch the heartbeat to a real SSE `data:` event (e.g., `data: ping` / non-empty `data` payload) every ~25 seconds so the edge would see application bytes and not idle-close the stream.

**Chatbot:**

- SSE streaming connections were getting cleanly closed after about 60 seconds when going through the edge proxy because the edge proxy's idle timeout (60s) was terminating connections that it considered idle, as SSE comment-only heartbeats were not being counted as application-level bytes by the proxy's idle detector. [1]
- The runtime was patched to emit `data: ping\n\n` heartbeats every 25s instead of SSE comment heartbeats, ensuring the edge proxy detected activity and did not terminate the connection due to idle timeout. [2]

1. slack: sse proxy keepalive heartbeat mismatch (`dsid_98525cb72fd948ef9797c6d35b504b9d#0001`) ✓
2. slack: sse proxy keepalive heartbeat mismatch (`dsid_98525cb72fd948ef9797c6d35b504b9d#0003`) ✓

2.89 s, $0.0037

**Judge:** correct. The candidate answer correctly identifies the cause (idle timeout due to comment-only heartbeats) and the mitigation (switching to data: ping heartbeats every 25s), matching the gold answer's core information. Facts: 4 of 4. Claims supported: 2 of 2.

## 60. For the Jupiter Therapeutics rollout, if the target go-live is 2028-07-22 and the canary is planned as 7 days with a 10/90 traffic split, what date should the canary period start?

`qst_0314` · intra_document_reasoning

**Expected answer:** The canary period should start on 2028-07-15, which is 7 days before the 2028-07-22 go-live date.

**Chatbot:**

- 2028-07-15 [1][2]

1. gmail: Handoff: Jupiter Therapeutics — Activation & Networking Roadmap (`dsid_675719b813ed4030b65514ca79e67ef8#0001`) ✓
2. gmail: Handoff: Jupiter Therapeutics — Activation & Networking Roadmap (`dsid_675719b813ed4030b65514ca79e67ef8#0007`) ✓

1.67 s, $0.0037

**Judge:** correct. The candidate answer provides the same start date as the gold answer and correctly addresses the core query. Facts: 1 of 4. Claims supported: 0 of 1.

## 61. For the CartPilot Redwood trial POC, when is the kickoff sync scheduled and what peak request rate did they say they expect during bursts?

`qst_0336` · intra_document_reasoning

**Expected answer:** The kickoff sync is scheduled for Wednesday 7/31 at 10:00 AM PT, and they expect peak bursts of up to about 120 requests per second.

**Chatbot:**

- The kickoff sync is scheduled for Wed 7/31 10:00 PT. [1]
- They expect peak bursts up to ~120 req/s. [2]

1. gmail: CartPilot trial — POC scope & quick sync (`dsid_b89d7b362a2c480993502fb443c144c9#0004`) ✓
2. gmail: CartPilot trial — POC scope & quick sync (`dsid_b89d7b362a2c480993502fb443c144c9#0001`) ✓

2.04 s, $0.0041

**Judge:** correct. The candidate answer provides the same key information about the date, time, and peak request rate as the gold answer. Facts: 2 of 2. Claims supported: 2 of 2.

## 62. For the Mapflow incident where a segmented batch embedding job caused a negative provisional balance and autopay to be paused, what was the job start time and what date is the full rollout of the permanent ordering-resilient hourly aggregator fix scheduled for?

`qst_0318` · intra_document_reasoning

**Expected answer:** The job started at 2026-03-09T02:18:22Z, and the full rollout of the permanent ordering-resilient hourly aggregator fix is scheduled for 2026-03-17.

**Chatbot:**

- The job started at 2026-03-09T02:18:22Z and the full rollout of the permanent fix is scheduled for 2026-03-17. [1][2]

1. jira: SUP-314158: Prorated free-tier redistribution during segmented batch run led to unexpected provisional credit movement (`dsid_521553a072244d199d06a34dd6e1aca0#0001`) ✓
2. jira: SUP-314158: Prorated free-tier redistribution during segmented batch run led to unexpected provisional credit movement (`dsid_521553a072244d199d06a34dd6e1aca0#0005`) ✓

1.83 s, $0.0037

**Judge:** correct. The candidate answer correctly provides the same job start time and rollout date as the gold answer, addressing all key parts of the query. Facts: 2 of 2. Claims supported: 1 of 1.

## 63. What UI indicator did the team plan to show for tenants in escalation mode, and what default grace-window duration was chosen for the circuit-breaker?

`qst_0315` · intra_document_reasoning

**Expected answer:** They planned to show an "Escalation" badge on the tenant dashboard, and they chose a 10-second default grace-window for the circuit-breaker.

**Chatbot:**

- The team planned to expose a read-only escalation status API and a simple 'Escalation' badge on the tenant dashboard for customers in escalation mode. [1]
- The team chose a 10s default grace-window with per-route override rather than a global 30s window. [1]

1. linear: ENG-417289: Hosted API: implement failure grace-window + customer fast-path to contain retry storms during escalations (`dsid_e6c0f4ec1f2d4937925ce9b9ef2c3057#0004`) ✓

2.01 s, $0.0037

**Judge:** correct. The candidate answer correctly identifies the 'Escalation' badge and the 10-second grace-window, matching the gold answer's core information. Facts: 2 of 2. Claims supported: 2 of 2.

## 64. In a first round technical interview for a senior sales engineer candidate, what were the agreed next steps after the call?

`qst_0460` · miscellaneous

**Expected answer:** They agreed Redwood would send Priya a take-home assignment (to be returned within 48 hours) and then schedule a panel interview.

**Chatbot:**

- Agreed on next steps: a take-home assignment and scheduling a panel interview. [1]

1. fireflies: Candidate Interview: Senior Sales Engineer (`dsid_2c9dcc3afa3249f39c725884e5be5c72#0001`) ✓

1.75 s, $0.0034

**Judge:** correct. The candidate answer captures the core next steps of a take-home assignment and panel interview, matching the gold answer's key points without conflicting details. Facts: 2 of 3. Claims supported: 1 of 1.

## 65. Who volunteered to be the captain for the office summer softball team and help organize practices?

`qst_0466` · miscellaneous

**Expected answer:** Marcus Chen volunteered to be the captain and organize practices for the office summer softball team.

**Chatbot:**

- Marcus Chen volunteered to captain the office softball team and organize practices. [1]

1. slack: office softball team signups (`dsid_70fffe7de6d545bcbbc47b448b17164d#0001`) ✓

2.16 s, $0.0027

**Judge:** correct. The candidate answer correctly identifies Marcus Chen as the volunteer for both captaincy and organizing practices, matching the gold answer's core information. Facts: 2 of 2. Claims supported: 1 of 1.

## 66. What was the deadline and time zone for paying into the office fantasy football playoff pickem?

`qst_0459` · miscellaneous

**Expected answer:** The payment deadline was set for 2026-03-05 at 17:00 UTC.

**Chatbot:**

- payment deadline set for 2026-03-05 17:00 UTC [1]

1. slack: office ff playoffs pickem (`dsid_bb6f267d73a64a1b947a524dd602daa0#0001`) ✓

1.69 s, $0.0028

**Judge:** correct. The candidate answer provides the same deadline date, time, and time zone as the gold answer without any conflicting information. Facts: 1 of 1. Claims supported: 1 of 1.

## 67. Are sneakers acceptable for the first few weeks of the company summer softball league, or do we need cleats right away?

`qst_0455` · miscellaneous

**Expected answer:** Sneakers are acceptable for the first few weeks; cleats are optional and not required right away.

**Chatbot:**

- Sneakers are fine for first few weeks, cleats optional. [1]

1. slack: office softball league signups (`dsid_a5503307a8bc45d1b2155968543598df#0001`) ✓

1.9 s, $0.0029

**Judge:** correct. The candidate answer conveys the same core information that sneakers are acceptable initially and cleats are optional. Facts: 2 of 2. Claims supported: 1 of 1.

## 68. For the runtime 1.19 Dedicated canary, what TP watchdog mode and default timeouts should we start with, and what specific metrics or alert conditions should trigger an immediate rollback if we see false positives or drain storms?

`qst_0374` · project_related

**Expected answer:** Start the runtime-1.19 Dedicated canary with the TP watchdog in observe-only mode (no drain/abort), using conservative phase-specific thresholds: decode soft 1500ms / hard 5000ms, prefill soft 10000ms / hard 45000ms, collective soft 3000ms / hard 15000ms. When/if switching to enforce, require 2 consecutive hard timeouts before draining a replica.
Immediate rollback/disable watchdog if there are clear false positives or a drain storm, especially without customer timeout improvement: watchdog-driven drain/restart events >3 per hour per cluster OR the ReplicaDrainStormTP condition (drains/min >5 for 20m with reason tp_watchdog/tp_stall), and/or a spike in tp_watchdog aborts/drains with no corresponding reduction in request timeout rate. Also rollback if customer-visible 5xx/timeout rate increases by >0.5% absolute over 60m, sustained p99 latency regression >10% for >2h, or any hang where replicas wedge and don't recover via drain within 10 minutes. Use the TPHeartbeatGapCritical condition (max heartbeat gap >30s for minutes AND timeouts elevated) and TPCollectiveNoProgress (collective progress flat >20s for 2m) as key stall/impact correlations; if these spike right after enabling watchdog and are accompanied by drain storms, roll back.

**Chatbot:**

- For the runtime 1.19 Dedicated canary, start with tp_watchdog_enabled ON and conservative default timeouts (decode step: 15,000 ms, prefill step: 60,000 ms, collective: 10,000 ms) as per the initial defaults in ADR-0127. [1][2]
- Immediate rollback triggers for false positives or drain storms include: watchdog false positives causing drain/restart events >3 per hour per cluster without corresponding request timeout reduction, or replica drain storms (drains/min >5 for 20m with reason matching tp_watchdog|tp_stall) as ticket-only alerts. [1][3]

1. linear: ENG-4829: Release plan: runtime-1.19 TP stability (Dedicated-first canary + rollback criteria) (`dsid_cf2557c60954460bb002ad1f17ad4369#0004`) ✓
2. confluence: ADR-0127: Tensor-Parallel (TP) watchdog and abort semantics (`dsid_5751f3afbd1c4998abec8d61e6377af7#0003`)
3. confluence: TP Stall and Timeout Dashboard (Tensor Parallel Runtime) (`dsid_c67e1098ee1e4d438a041539a79bfc15#0005`) ✓

2.95 s, $0.0042

**Judge:** not correct. The candidate answer misaligns on watchdog mode, timeouts, and some rollback conditions compared to the gold answer. Facts: 7 of 13. Claims supported: 0 of 2.

## 69. Streaming chat requests sometimes return a generic 500 when region pinning should block them; what is the canonical residency violation error contract and where in the gateway and Python SDK do we enforce it?

`qst_0372` · project_related

**Expected answer:** Canonical contract is ADR-022: data residency (region pinning) blocks must return HTTP 409 Conflict with the standard Redwood JSON error envelope and x-redwood-request-id header. The response body is { "error": { ... } } with required fields error.code="residency_policy_violation", error.subcode (region_not_allowed | primary_region_unavailable | policy_misconfigured), error.message, error.request_id (matching the header), and error.help_url. error.details must include allowed_regions (comma-separated public region IDs), candidate_region, and policy_scope (org | project | api_key); primary_region and policy_id are optional. Streaming behavior is part of the contract: enforcement must happen before any streaming bytes are written, and if blocked the server returns the same 409 + JSON error body (no HTTP 200 with an SSE error event, no mid-stream generic 500, no silent close).

In the gateway this is enforced by centralizing residency-violation mapping and serialization (the public error contract) so both REST handlers and the SSE streaming proxy use the same code path; the streaming proxy must preserve an upstream 409 residency error instead of rewriting non-2xx into a generic 500, and must evaluate residency pre-stream so headers/status are committed as 409 before any SSE output.

In the Python SDK this is enforced in HTTP error mapping: when status==409 and the parsed error.code indicates a residency policy violation, raise a dedicated ResidencyPolicyViolationError (subclass of APIError) and carry through at least code/subcode/message plus request_id and help_url (and any available details like allowed_regions, candidate_region, policy_scope, primary_region/policy_id). For streaming, the SDK only raises this when the initial streaming response is an error; mid-stream transport failures remain unchanged.

**Chatbot:**

- The canonical residency violation error contract is HTTP 409 Conflict with error.code = 'residency_policy_violation', error.request_id, error.help_url, and error.message per ADR-022. [1][2][3][4][5][6]
- In the gateway, the error contract is enforced via PR-21533 (merged 2025-02-24) which returns HTTP 409 + standardized JSON error payload for residency policy violations across streaming and non-streaming endpoints. [7][8][9][10][11][12][13][14][15][16]
- In the Python SDK, the error contract is enforced via PR-642 (merged 2025-03-06) which raises ResidencyPolicyViolationError for HTTP 409 with error.code matching residency enforcement. [17][18]

1. confluence: ADR-022: Public error contract for data residency policy violations (`dsid_617d538c79334f4b9ddfd5c50c05ee4b#0001`) ✓
2. confluence: ADR-022: Public error contract for data residency policy violations (`dsid_617d538c79334f4b9ddfd5c50c05ee4b#0002`) ✓
3. confluence: ADR-022: Public error contract for data residency policy violations (`dsid_617d538c79334f4b9ddfd5c50c05ee4b#0004`) ✓
4. confluence: ADR-022: Public error contract for data residency policy violations (`dsid_617d538c79334f4b9ddfd5c50c05ee4b#0005`) ✓
5. confluence: ADR-022: Public error contract for data residency policy violations (`dsid_617d538c79334f4b9ddfd5c50c05ee4b#0006`) ✓
6. confluence: ADR-022: Public error contract for data residency policy violations (`dsid_617d538c79334f4b9ddfd5c50c05ee4b#0007`) ✓
7. linear: ENG-4833: API gateway: standardized error contract for data residency policy violations (streaming + non-streaming) (`dsid_2d0330be987e4163bfd9c42c69bc1e40#0001`)
8. linear: ENG-4833: API gateway: standardized error contract for data residency policy violations (streaming + non-streaming) (`dsid_2d0330be987e4163bfd9c42c69bc1e40#0002`)
9. linear: ENG-4833: API gateway: standardized error contract for data residency policy violations (streaming + non-streaming) (`dsid_2d0330be987e4163bfd9c42c69bc1e40#0003`)
10. linear: ENG-4833: API gateway: standardized error contract for data residency policy violations (streaming + non-streaming) (`dsid_2d0330be987e4163bfd9c42c69bc1e40#0004`)
11. linear: ENG-4833: API gateway: standardized error contract for data residency policy violations (streaming + non-streaming) (`dsid_2d0330be987e4163bfd9c42c69bc1e40#0005`)
12. github: PR 21533: gateway: return 409 + standardized error payload for residency policy violations (`dsid_ae455bffe226412c9973991ef2d34a72#0001`) ✓
13. github: PR 21533: gateway: return 409 + standardized error payload for residency policy violations (`dsid_ae455bffe226412c9973991ef2d34a72#0002`) ✓
14. github: PR 21533: gateway: return 409 + standardized error payload for residency policy violations (`dsid_ae455bffe226412c9973991ef2d34a72#0003`) ✓
15. github: PR 21533: gateway: return 409 + standardized error payload for residency policy violations (`dsid_ae455bffe226412c9973991ef2d34a72#0004`) ✓
16. github: PR 21533: gateway: return 409 + standardized error payload for residency policy violations (`dsid_ae455bffe226412c9973991ef2d34a72#0005`) ✓
17. github: PR 642: sdk: raise ResidencyPolicyViolationError for data residency enforcement blocks (`dsid_5b0c65ca162a43a0938bebabe9b1d53f#0001`) ✓
18. github: PR 642: sdk: raise ResidencyPolicyViolationError for data residency enforcement blocks (`dsid_5b0c65ca162a43a0938bebabe9b1d53f#0002`) ✓

3.06 s, $0.0039

**Judge:** not correct. The candidate answer correctly identifies the core error contract and enforcement points but omits critical details like required subcodes, error details, and specific streaming behavior requirements. Facts: 11 of 13. Claims supported: 2 of 3.

## 70. Before we re-enable paging and hook perf-canary into rollout gates, what exact baseline key, min-sample requirements, and incident-bot dedupe key should we enforce to avoid another false-positive alert storm?

`qst_0353` · project_related

**Expected answer:** Baseline comparisons must use the fixed/immutable baseline keyed like-for-like on: model_id + model_version + runtime_build_id + kernel_set_id (kernel selection/version identifier) + hardware_sku, with region and/or capacity_tier only if we explicitly maintain separate baselines for them; explicitly do not include prompt bucket/shape, run_id, route, or other transient labels. Min-samples gate: per key per evaluation window require >=200 successful requests for latency; for tokens/sec require >=200 successful requests AND >=50,000 total generated tokens; if not met, do not change alert state. Incident-bot dedupe key must include: model_id + model_version + runtime_build_id + kernel_set_id + hardware_sku (+ region if present) + metric_type/alert_type + severity.

**Chatbot:**

- Baseline key: model_id (canonical registry ID), model_version (registry version), runtime_build_id, hardware_sku, region (explicitly does not include prompt bucket or run IDs) [1]
- Min-sample requirements: minimum N requests per grouping (matching evaluator grouping) and sustained breach across multiple evaluation intervals [1]
- Incident-bot dedupe key: (model_id, model_version, region, hardware_sku, runtime_build_id, alert_type) [1]

1. confluence: Postmortem: Perf Canary False-Positive Alert Storm (baseline drift + cardinality) (`dsid_58bdb9f3bb4241e089f4f2b102765db4#0006`) ✓

2.6 s, $0.0039

**Judge:** not correct. The candidate answer omits key baseline components like kernel_set_id and specific min-sample thresholds, and its dedupe key lacks kernel_set_id and severity, making it misaligned. Facts: 5 of 7. Claims supported: 3 of 3.

## 71. For an air-gapped on-prem restore into a brand new cluster, what do we need to install before running restore apply, and what will the installer check and report if those prerequisites are missing?

`qst_0347` · project_related

**Expected answer:** For an air-gapped on-prem restore into a brand new cluster, install the prerequisite CRDs/operators from the offline bundle before running restore apply: cert-manager (with installCRDs=true), external-secrets, and the Redwood control-plane CRDs (via the Redwood control-plane/CRD chart) so CustomResources like Certificate, ExternalSecret, and RedwoodTenant are recognized. If these prerequisites are missing, the installer's restore apply preflight will stop before applying anything, check cluster connectivity plus CRD/GVK readiness (and other preflight items like version compatibility, artifact integrity, and key/storage access), and it will print the exact missing CRDs/GVKs with remediation hints and write a redacted restore report marked as a preflight failure.

**Chatbot:**

- Before running restore apply, install prerequisite CRDs/operators from the offline bundle: cert-manager with installCRDs=true, external-secrets, then Redwood control-plane chart to install Redwood CRDs. [1][2]
- The installer performs strict preflight checks including cluster connectivity, namespace/CRD readiness, version compatibility, storage backend access, and integrity checks on the backup artifact. [3]
- If CRDs are missing, the installer will fail fast with an actionable message indicating exactly which CRD group/version is missing. [4]

1. jira: SUP-18477: On-prem restore fails during manifest apply: missing CRDs / resource ordering causes "no matches for kind" errors (`dsid_dab17ee5c3924a9998b17b3591bbae28#0005`) ✓
2. jira: SUP-18477: On-prem restore fails during manifest apply: missing CRDs / resource ordering causes "no matches for kind" errors (`dsid_dab17ee5c3924a9998b17b3591bbae28#0006`) ✓
3. github: PR 489: Add `restore apply` workflow with preflight checks and post-restore validation report (`dsid_b8691ba2e29542838afae93928ad816a#0001`) ✓
4. github: PR 489: Add `restore apply` workflow with preflight checks and post-restore validation report (`dsid_b8691ba2e29542838afae93928ad816a#0002`) ✓

2.58 s, $0.0039

**Judge:** correct. The candidate answer covers all core prerequisites and preflight checks without conflicting with the gold answer, though it omits some specific details like the exact failure report format. Facts: 6 of 6. Claims supported: 3 of 3.

## 72. For the Proxima Bank 429 spike after priority routing rollout, what caused the throttling and what temporary policy exception did we apply, and how do we verify it is not burning the enterprise route SLOs?

`qst_0341` · project_related

**Expected answer:** Throttling was triggered by hot-route protection admission control in us-east: Proxima's bursty combined chat+embeddings traffic exceeded the conservative enterprise route-group burst/budget during a regional pressure window (elevated queue depth/scheduler lag), so requests were denied as "overload_protection_admission/admission_over_budget" with Retry-After 1-2s (not primarily quota). We applied a temporary, region-scoped policy override for PROXIMA-ENT-014: increased the burst multiplier/budget for chat+embeddings in us-east only, time-boxed for 14 days with guardrails/auto-rollback. To verify it's not burning enterprise route SLOs, watch the enterprise (Protected) route x region dashboards for chat/completions and embeddings: error-budget burn/availability and p95/p99 latency stay within SLO targets, 5xx stays below burn thresholds, and enterprise overload/admission-control 429s (which count against enterprise availability) plus enterprise shed_rate remain near zero (alert-level if sustained).

**Chatbot:**

- The throttling was caused by overload protection admission control (reason: overload_protection_admission) during regional pressure, not quota limits. [1][2][3]
- A time-boxed burst exception was applied: increased burst multiplier for PROXIMA-ENT-014 on chat+embeddings in us-east only, with 14-day expiry and automated rollback if enterprise p99 latency burn > threshold or shed rate sustained > 2%. [4][5]
- Post-change review showed no negative impact on enterprise SLO dashboards, Proxima-specific 429s reduced, and reason mix shifted mostly to quota_exceeded at end-of-day usage peaks (expected). [5]

1. jira: SUP-18421: Proxima Bank: unexpected spike in 429s after enterprise priority routing rollout (chat + embeddings) (`dsid_1980f45c3fb4455f943a2b030892ae90#0001`) ✓
2. jira: SUP-18421: Proxima Bank: unexpected spike in 429s after enterprise priority routing rollout (chat + embeddings) (`dsid_1980f45c3fb4455f943a2b030892ae90#0002`) ✓
3. jira: SUP-18421: Proxima Bank: unexpected spike in 429s after enterprise priority routing rollout (chat + embeddings) (`dsid_1980f45c3fb4455f943a2b030892ae90#0004`) ✓
4. jira: SUP-18421: Proxima Bank: unexpected spike in 429s after enterprise priority routing rollout (chat + embeddings) (`dsid_1980f45c3fb4455f943a2b030892ae90#0005`) ✓
5. jira: SUP-18421: Proxima Bank: unexpected spike in 429s after enterprise priority routing rollout (chat + embeddings) (`dsid_1980f45c3fb4455f943a2b030892ae90#0006`) ✓

2.31 s, $0.0041

**Judge:** correct. The candidate answer covers the core aspects of the query—cause of throttling, temporary policy exception, and verification method—without conflicting with the gold answer. Facts: 10 of 10. Claims supported: 3 of 3.

## 73. Our Key Management Standard says we must not cache plaintext DEKs, but ADR-007 allows a short-lived in-memory DEK cache. What is the actual policy we should follow, and how should we describe DEK caching and KMS outage behavior in customer-facing rotation materials?

`qst_0342` · project_related

**Expected answer:** Follow the Key Management Standard's intent: never persist or long-term cache plaintext DEKs. The only permitted "cache" is the ADR-007 constrained optimization: short-lived, in-process-only reuse of plaintext DEKs that are already in memory for request handling (bounded TTL/size, no disk/DB/distributed cache, disable-able in regulated environments). In customer-facing rotation/outage materials, describe it as: Redwood uses envelope encryption; DEKs are wrapped by the customer's KEK in KMS/HSM; Redwood may retain short-lived in-memory cryptographic material for active workloads but does not rely on indefinite caching of KMS responses. If KMS is unavailable/degraded, operations that require wrap/unwrap may fail fast with explicit errors; Redwood uses timeouts, bounded retries with backoff/jitter, circuit breaker/backpressure to prevent retry storms. Do not promise continued decrypt during a KMS outage or disclose exact timeout/retry/breaker thresholds. During rotation, mention dual-decrypt/rollback, and that we do not fan out across keys on timeout/throttling-only bounded fallback for key-mismatch/InvalidCiphertext-type cases.

**Chatbot:**

- The Key Management Standard (MUST NOT cache plaintext DEKs) takes precedence over ADR-007's allowance of short-lived in-memory DEK cache, as a published standard beats an ADR when they conflict. [1][2] (documents disagree)
- For customer-facing materials, we can say: Redwood uses envelope encryption. Data is encrypted with a data encryption key (DEK), which is wrapped by a customer-managed key encryption key (KEK) in the customer’s KMS/HSM. For active workloads, Redwood may retain short-lived in-memory cryptographic material to serve requests efficiently (e.g., within a process lifetime). We do not rely on indefinite caching of customer KMS responses. If the customer KMS becomes unavailable, Redwood may be unable to unwrap DEKs for new decrypt operations that require a KMS call. In those cases, behavior is to fail fast and surface a clear error rather than risk silent corruption. [3]

1. confluence: Key Management Standard: KMS Integrations (`dsid_377cdf4e378f40bebd7196e3a0ff1c38#0002`) ✓
2. confluence: ADR-007: Standard KMS Client Wrapper and Failure Policy (`dsid_d64b62cc422c45108871fb097066e6f8#0006`) ✓
3. gmail: Acme Bank security review — KMS rotation materials + outage behavior (customer-facing) (`dsid_86b915e7a2a3492c82224174383cd9f9#0002`) ✓

3.58 s, $0.0041

**Judge:** correct. The candidate answer correctly prioritizes the Key Management Standard, describes the short-lived in-memory cache, and covers key customer-facing points about envelope encryption, KMS outage behavior, and failing fast, aligning with the gold answer's core requirements. Facts: 7 of 10. Claims supported: 1 of 2.

## 74. How should we explain and remediate a case where a customers invoice token total is higher than their Usage API export because streaming retries were double-counted, and what approvals are required before issuing a credit or changing the ledger?

`qst_0354` · project_related

**Expected answer:** Explain that invoices are generated from the billing ledger (the invoicing source of truth), and here a subset of streaming chat requests went through a server-side retry or fallback path where multiple attempt-level usage records were treated as billable. The ledger aggregation summed billed_tokens from both the initial (aborted/superseded) attempt and the retried successful attempt, so the invoice ended up higher. The customer Usage API/export totals are based on deduped usage events and therefore show only one logical billed record per dedupe or idempotency key, so their export is lower. Per the Hosted API meter spec, expected behavior is idempotent billing: for streaming retries or fallback routing, bill exactly once per logical request (per stable billing_dedupe_key or equivalent), and do not bill superseded attempts; streaming disconnects bill only tokens actually generated and sent (and prompt tokens only if execution_started).

Remediate by (1) reconciling ledger vs deduped usage events for the same UTC window and the same grain (account x day x region x model x endpoint/route x plan), quantifying the overbilled billed_tokens and dollar impact; (2) drilling into samples by request_id/idempotency presence and attempt_id/attempt_seq to confirm duplicate billable rows and the retry or fallback terminal reasons; (3) shipping/validating the fix so streaming retry or fallback attempts share a stable request-scoped dedupe key and only the final SUCCESS attempt is eligible for billing (mark prior attempts as SUPERSEDED/RETRY_ABORTED or billable=false), with regression tests and a shadow billing compare before full rollout; and (4) correcting the customer financially via a credit memo/service credit applied to the next invoice (preferred over re-issuing) with an audit trail (queries, sample request IDs, PR links, effective date). Do not retroactively rewrite closed-period ledger totals unless explicitly approved.

Approvals: customer credit or refund due to metering error greater than $10k or greater than 2% of the invoice requires Laura Bennett and Michael Grant. Any retroactive change to ledger totals for a closed or issued invoice requires Laura Bennett, Emily Stone, and Michael Grant. Any change to metering definitions affecting billed quantities requires Emily Stone, Logan Wright, Nadia Rahman, and Michael Grant if customer-facing definitions change. Backfills that could change prior-period customer exports require Emily Stone, Logan Wright, and the Product owner (Nikhil Sharma for Hosted API).

**Chatbot:**

- Explain that the discrepancy is due to a metering bug where streaming retry/fallback caused duplicate billing ledger entries, while the Usage API export deduplicates via usage_events_v1; remediate by issuing a Finance-approved credit for overbilled tokens on the next invoice (no retroactive ledger changes) and deploying a fix to ensure billing hook idempotency for streaming retry/fallback. [1][2][3][4][5][6]

1. jira: SUP-28451: Invoice token counts do not match Usage API export (Acme AI) — suspected duplicate metering on streaming retry/fallback (`dsid_d04dea2d736445c3af6934b900a12ef9#0001`) ✓
2. jira: SUP-28451: Invoice token counts do not match Usage API export (Acme AI) — suspected duplicate metering on streaming retry/fallback (`dsid_d04dea2d736445c3af6934b900a12ef9#0002`) ✓
3. jira: SUP-28451: Invoice token counts do not match Usage API export (Acme AI) — suspected duplicate metering on streaming retry/fallback (`dsid_d04dea2d736445c3af6934b900a12ef9#0003`) ✓
4. jira: SUP-28451: Invoice token counts do not match Usage API export (Acme AI) — suspected duplicate metering on streaming retry/fallback (`dsid_d04dea2d736445c3af6934b900a12ef9#0004`) ✓
5. jira: SUP-28451: Invoice token counts do not match Usage API export (Acme AI) — suspected duplicate metering on streaming retry/fallback (`dsid_d04dea2d736445c3af6934b900a12ef9#0005`) ✓
6. jira: SUP-28451: Invoice token counts do not match Usage API export (Acme AI) — suspected duplicate metering on streaming retry/fallback (`dsid_d04dea2d736445c3af6934b900a12ef9#0006`) ✓

2.15 s, $0.0040

**Judge:** correct. The candidate answer correctly identifies the cause as duplicate billing from streaming retries, mentions the Usage API deduplication, and outlines remediation with a credit and fix, aligning with the gold answer's core points. Facts: 12 of 12. Claims supported: 1 of 1.

## 75. What caused the savings $/day estimates in Optimization Suggestions beta to not match Arkadia Finance billing, and what UI or API changes should we make to prevent this confusion going forward?

`qst_0343` · project_related

**Expected answer:** Mismatch was primarily an expectation/reconciliation gap plus an estimator input gap. The Suggestions beta $/day is an estimated compute-cost delta derived from telemetry aggregates (GPU-sec/tokens) over a trailing baseline window (typically last 7d) with an explicit stale_as_of timestamp; it is not intended to match net invoiced totals. Arkadia compared the headline $/day to Billing export total_cost net of credits/committed-use discounts and with some initial local-time vs UTC day misalignment. Realized savings were further lower because caching was only rolled out to ~50% traffic for ~12 hours (so the first 24h window would be roughly ~25% of the full-adoption daily estimate) and because cache warm-up in the first 6-12+ hours reduced hit uplift versus the estimator steady-state assumption. Additionally, for Arkadia’s Dedicated/VPC setup the estimator could not access effective contracted pricing (missing effective price feed / cost attribution gaps) and fell back to catalog/list token pricing (price_source=catalog_fallback / assumption), inflating the USD/day figure even when the percent savings remained directionally reasonable.

To prevent confusion:
UI should explicitly label $/day as "compute-cost estimate (not invoice total)" and prominently display the baseline window and stale_as_of (with timezone). Promote "assumes 100% of traffic for the shown scope" out of the Assumptions section into a top-level callout, and offer a simple rollout/adoption scaling control (or show a scaled range) for canary/A-B rollouts. When price_source is catalog_fallback or effective pricing is unavailable (especially for Dedicated/Private), de-emphasize or suppress $/day and/or show a strong warning tooltip, and consider making % savings the primary sortable field. Add a "How this matches billing" link that explains discounts/credits, invoice-only line items, and recommends comparing against Console Usage Analytics "Inference cost (compute)" for apples-to-apples.

API should surface pricing/assumption metadata needed for reconciliation: price_source (effective vs catalog_fallback/assumption), an explicit flag like savings_usd_uses_list_price, and the exact baseline window + stale_as_of used. Add an optional adoption_factor/scaled_savings field (or inputs to compute it client-side). Also downgrade/flag confidence when core pricing inputs are missing so we do not show Medium confidence while dollars are based on fallback pricing.

**Chatbot:**

- The savings $/day estimates in Optimization Suggestions beta did not match Arkadia Finance billing because the estimator used list price (catalog_fallback) instead of their effective dedicated rate, and the billing totals were net of credits/commitments while the estimates were on a compute-cost basis. [1][2][3]
- To prevent confusion going forward, the UI should show assumptions more prominently (e.g., 'Assumes 100% of traffic', 'Compute-cost estimate (not invoice total)') and consider adding an optional field to scale savings by rollout percentage. [2][3]

1. slack: beta customer feedback estimates seem off (`dsid_ae2e969d0b924ebbb19ab2f5d1b95125#0003`) ✓
2. jira: SUP-48271: Optimization Suggestions: estimated savings does not match billing/usage totals (Arkadia Finance) (`dsid_85ee9562e05d457b9e32785343777359#0003`) ✓
3. jira: SUP-48271: Optimization Suggestions: estimated savings does not match billing/usage totals (Arkadia Finance) (`dsid_85ee9562e05d457b9e32785343777359#0006`) ✓

3.03 s, $0.0039

**Judge:** correct. The candidate answer correctly identifies key causes (list price vs effective rate, billing net of credits) and suggests relevant UI improvements, aligning with the gold answer's core points. Facts: 12 of 16. Claims supported: 2 of 2.

## 76. What caused the March 2026 morning spike where a dedicated east coast deployment started cutting off live generated replies mid stream and briefly overcounted usage charges due to retry and double counting behavior?

`qst_0289` · semantic

**Expected answer:** The spike was caused by a KV prefix cache miss storm in the us-east dedicated pool that drove CPU pressure and triggered a router backpressure safety path, which began resetting long-lived streaming connections (truncating replies). Clients then retried, and an idempotency gap in the billing ingestion/ack pipeline for early-terminated streams led to duplicate acknowledgement events and a brief overcounting of usage charges.

**Chatbot:**

- During a sustained traffic peak on 2026-03-10 09:02-09:46 UTC MintLance experienced high rates of truncated responses (clients reported streaming connections closing mid-completion) and a subsequent unexpected billing delta attributed to duplicate acknowledgement accounting. [1]

1. jira: SUP-881234: MintLance concurrent session stall causing truncated completions and temporary invoice/billing delta during us-east peak (`dsid_5d8045f7d37d41b99605880834c17329#0001`) ✓

1.95 s, $0.0039

**Judge:** not correct. The candidate answer identifies the same core issue of truncated responses and duplicate billing, but lacks the specific technical cause (KV cache miss storm, router backpressure) and location (us-east dedicated pool) mentioned in the gold answer, which are critical to the query. Facts: 3 of 5. Claims supported: 1 of 1.

## 77. In the recent recruiting email thread about an offer being sent for signature, what were the two proposed onboarding start dates (one earlier limited-access option and one later full start) mentioned due to immigration timing?

`qst_0188` · semantic

**Expected answer:** The thread proposed a provisional, limited-access start on Jan 4, 2027, and a full start on Jan 18, 2027 once relocation and work authorization are sorted.

**Chatbot:**

- Provisional start (remote) Jan 4, 2027 with paperwork in progress — limited access until sponsorship cleared; Full start Jan 18, 2027 once relocation and work authorization are sorted [1]

1. gmail: Offer & DocuSign: start-date options + visa/sponsorship question (`dsid_cf6a4a313c144536a3cfd09f6a9ee12a#0004`) ✓

2.18 s, $0.0040

**Judge:** correct. The candidate answer correctly identifies both proposed start dates (Jan 4, 2027 and Jan 18, 2027) with the same context of limited access and full start, matching the gold answer. Facts: 2 of 2. Claims supported: 1 of 1.

## 78. What are the immediate follow up actions for the mid market product analytics SaaS that wants cheaper and more consistent in app assistant responses and is planning a short trial on the shared service before moving to a private network isolated deployment?

`qst_0204` · semantic

**Expected answer:** The immediate follow-ups are to run a 2-week Hosted API POC using the OpenAI-compat shim and prompt parity test suite, while preparing a Dedicated pricing proposal with committed capacity and burst options. Concretely: Pillarhaven will upload the canonical prompt set and 2k sample chats to the POC sandbox; the SE will deliver the parity-run plan and baseline metrics by 2026-03-04; Redwood will send the Dedicated term sheet and committed tier options by 2026-03-10; and both sides will schedule the security QA kickoff with Pillarhaven infra for the week of 2026-03-08.

**Chatbot:**

- Finalize dedicated sizing and pricing; legal review of contract; schedule VPC peering window [1]

1. hubspot: Copperfield Nimbus Solutions (`dsid_8ca703d991844bd195b4b8fdc16040fd#0002`)

1.61 s, $0.0035

**Judge:** not correct. The candidate answer misses key immediate follow-ups from the gold answer, such as running a 2-week POC and preparing specific deliverables by set dates. Facts: 1 of 6. Claims supported: 1 of 1.

## 79. For a small B2B SaaS embedding a live chat helper inside their product that needs partial replies immediately while it fetches recent user-event context, what first-response-time target and concurrent-load threshold were set as the pass criteria for their short trial?

`qst_0209` · semantic

**Expected answer:** Their POC pass criteria called for consistent first-token (first response) latency under 250 ms while handling 50 concurrent small sessions.

**Chatbot:**

- POC success criteria: consistent first-token latency <250ms at 50 concurrent small sessions; error rate <1%; cost estimate for 10k messages/month. [1]

1. hubspot: Banyan Loop AI (`dsid_51183030e764419caca09cfe647048e7#0001`) ✓

1.89 s, $0.0033

**Judge:** correct. The candidate answer includes the same first-response-time target and concurrent-load threshold as the gold answer, with additional details that do not conflict. Facts: 2 of 2. Claims supported: 1 of 1.

## 80. For a EU-hosted dedicated banking tenant facing a regulator check in late March 2026, how can we produce a tamper-evident 7-day audit activity export that includes per-event masking justification plus the GDPR lawful-ground and any consent time, with a signed checksum manifest and a trusted timestamp?

`qst_0241` · semantic

**Expected answer:** Run a controlled re-export for the EU dedicated tenant over the 7-day window (2026-02-28T00:00:00Z to 2026-03-06T23:59:59Z) with redaction metadata explicitly enabled (e.g., GET /v1/audit/exports?tenant=eurobank-prod&start=...&end=...&format=parquet&redaction=include_metadata / include_meta=true), and increase the redaction rule lookup timeout (workaround: rule_lookup_timeout=1000ms) so redaction_reason, legal_basis, and consent_timestamp are emitted as separate columns. Pseudonymize identifiers (actor_id/resource_id) using a salted HMAC and include the salt fingerprint, then generate a SHA256 checksum manifest for all delivered artifacts, sign the manifest with the platform signing key, and obtain an RFC3161 timestamp for the manifest creation time to make the package tamper-evident.

**Chatbot:**

- For EuroBank Holdings (EU banking tenant) with a regulator audit scheduled 2026-03-20, produce a controlled replay export for the 7-day slice 2026-02-28 to 2026-03-06 with exporter param include_meta=true and increased rule_lookup_timeout=1000ms, pseudonymize identifiers via HMAC-salt provided by Support, generate SHA256 manifest and request RFC3161 timestamp from timestamping service. [1]

1. jira: SUP-845327: Field-level redaction mapping and legal-basis tagging for EU banking audit - evidence & export profile request (`dsid_1ffa3f05e342408382daa57107ec4297#0004`) ✓

2.04 s, $0.0038

**Judge:** correct. The candidate answer addresses all core aspects of the query and matches the gold answer's key steps, including the timeframe, export parameters, pseudonymization, and tamper-evident measures, with no conflicting information. Facts: 6 of 7. Claims supported: 1 of 1.

## 81. What caused an enterprise tenant in Western Europe to suddenly get routed to a Southeast Asia edge during a short mid March 2026 load spike on the vectorization service, adding about 200ms and triggering ingestion timeouts, even though the tenant was supposed to stay in Europe?

`qst_0179` · semantic

**Expected answer:** A transient control-plane heartbeat lag delayed the tenant's residency-stamp refresh under high concurrent embedding load, causing the stamp to be treated as stale and triggering fallback routing. Combined with EU-edge NAT/DNS rebinds and brief EU auth timeouts, the edge selected the "nearest healthy edge" bucket-which included ap-southeast-so some requests were routed to Southeast Asia, adding ~220 ms RTT and causing ingestion timeouts.

**Chatbot:**

- Transient control-plane heartbeat lag combined with NAT/DNS rebinds allowed the residency stamp to be treated stale, which triggered fallback routing logic that selected APAC edges. [1]

1. jira: SUP-212022: Unexpected egress flip from EU to APAC during high-rate embedding batch causing P99 latency burst (`dsid_a0f25cffcb264f0ea6eba5e501de0e08#0003`) ✓

1.71 s, $0.0039

**Judge:** correct. The candidate answer captures the core causes (control-plane heartbeat lag, stale residency stamp, fallback routing to APAC) and does not conflict with the gold answer, though it omits some details like EU-edge specifics and exact latency. Facts: 7 of 7. Claims supported: 1 of 1.

## 82. In our internal admin UI, what are the requirements for a small collapsible tenant sidebar that summarizes inter-region service connectivity and recent liveness, highlights the three most important issues, and includes guarded remediation actions plus an estimated failover cost impact?

`qst_0269` · semantic

**Expected answer:** The UI should be a compact, information-dense tenant inspector that lives as a collapsible strip in the tenant overview (fits within 340px height when collapsed) and expands into a transient overlay with per-path details, including a simplified cross-region connectivity view and a last-5-heartbeats sparkline/liveness visualization. It must surface the top 3 connectivity/health signals by default (algorithmically ranked, human-readable with severity color), provide quick actions (open runbook, route traffic to an alternate region with a cost preview, and a guarded "safe rollback" that uses a two-step confirmation and triggers a canary first), and include a conservative failover cost delta estimate (95th percentile from the cost-service) with clear units (e.g., USD/hr and monthly). Actions must be auditable (explicit warning in the confirmation flow), the panel defaults collapsed (auto-expands briefly for active incidents), supports very narrow viewports (status pill + overflow menu), and emits analytics events for expand/collapse, action clicks, and rollback confirm steps.

**Chatbot:**

- The compact tenant panel must fit within 340px height in collapsed state, expand to an overlay with per-path details and last-5-heartbeat sparkline, show algorithmically ranked top-3 signals with label and severity color, and include quick actions: Open runbook, Trigger safe rollback (two-step confirm), Route traffic to alternate region (preview cost delta), and a compact cost delta estimator showing estimated additional egress and reserved capacity cost for failover. [1]

1. linear: DES-951337: Private Console — Mesh Connectivity Inspector (compact tenant panel) (`dsid_fad07fd45c964078ba757dfd8d79ee51#0001`) ✓

1.88 s, $0.0034

**Judge:** correct. The candidate answer covers all core aspects of the gold answer, including dimensions, content, and actions, without conflicting details. Facts: 13 of 15. Claims supported: 1 of 1.

## 83. In the partner sales planning call between a vendor and an ISV, what were the concrete due dates in late December for each side to send the pilot inputs and the vendor deliverables?

`qst_0247` · semantic

**Expected answer:** Orbital (the ISV) committed to send the pilot inputs-target account list, topology, and sample prompts-by 12/22. Redwood (the vendor) committed to send the co-sell one-pager and pricing spreadsheet by 12/23, and to deliver benchmark results by 12/29.

**Chatbot:**

- The vendor was to send the pilot inputs by Dec 2, and the vendor deliverables were due by Dec 14. [1][2]

1. fireflies: Co-sell pivot workshop: risk, split incentives, and pilot framing (`dsid_c7f97708909d4955a1fc86382dbb0f40#0006`)
2. fireflies: Co-sell pivot workshop: risk, split incentives, and pilot framing (`dsid_c7f97708909d4955a1fc86382dbb0f40#0007`)

2.02 s, $0.0038

**Judge:** not correct. The candidate answer provides incorrect due dates and misidentifies which side sends pilot inputs, conflicting with the gold answer. Facts: 0 of 3. Claims supported: 0 of 1.

## 84. During the rollout of the new version of our inference cost optimizer, what is the suggested traffic ramp schedule for moving from a small canary to full production, including the minimum stabilization wait between increases?

`qst_0234` · semantic

**Expected answer:** The recommended ramp is to increase traffic in doubling increments from canary to full production: 10% → 20% → 40% → 80% → 100%, waiting for telemetry to stabilize after each step for at least 24 hours before increasing again.

**Chatbot:**

- Progressive Ramp: 10% -> 50% -> 100% with 30m hold and health-check gating [1]

1. linear: ENG-15678: Automated batching & caching optimizer with safe rollout controller (`dsid_e2cb19fa22d74e1aac6595e5652a5750#0002`)

1.58 s, $0.0038

**Judge:** not correct. The candidate answer's ramp schedule (10% → 50% → 100%) and stabilization time (30 minutes) conflict with the gold answer's specified increments (10% → 20% → 40% → 80% → 100%) and minimum wait (24 hours). Facts: 0 of 3. Claims supported: 1 of 1.

## 85. In the recent change that made low bit math safer for inference, what is the default pass rate used to decide when a machine is allowed to step down from the safest numeric mode?

`qst_0178` · semantic

**Expected answer:** The default pass-rate threshold is 0.92 (i.e., 92% of the microbenchmark runs must pass) before a node is allowed to step down from the safest precision.

**Chatbot:**

- default kernel_stability_threshold=0.92 (fraction of microbench runs that must pass) [1]

1. github: PR 39751: introduce-kernel-stability-thresholds-and-precision-annealing-with-kv-sync-guard (`dsid_22a7e9af2760474dbdf611c2c21cd231#0001`) ✓

1.93 s, $0.0039

**Judge:** correct. The candidate answer provides the same default threshold of 0.92 and context about microbench runs, matching the gold answer's core information. Facts: 2 of 2. Claims supported: 1 of 1.

## 86. In the February 2026 update to our inference tuning product, what change caused older route configuration payloads to start getting rejected with a 400 error, and what field needs to be removed to fix it?

`qst_0190` · semantic

**Expected answer:** Older route configuration payloads started getting 400 errors because Optimize 1.3 removed the deprecated heuristic-only field `optimize.legacy_hint` and now rejects API calls that include it. To fix it, remove `optimize.legacy_hint` from any saved route config payloads.

**Chatbot:**

- The deprecated field optimize.legacy_hint was removed in the February 2026 Optimize 1.3 release, causing 400 errors if present in route configs; it must be removed to fix the issue. [1]

1. confluence: Optimize 1.3 release notes — Performance Profiles & Cost Telemetry (`dsid_b02e6ce0d9814b35af846c309c25e551#0003`) ✓

2.25 s, $0.0041

**Judge:** correct. The candidate answer correctly identifies the removed field and the cause of the 400 error, matching the gold answer's core information. Facts: 2 of 2. Claims supported: 1 of 1.

## 87. During a major production outage, what is the prescribed sequence of actions for the first 60 to 90 minutes, from opening the live coordination call through confirming the service is healthy again?

`qst_0197` · semantic

**Expected answer:** Follow the Ten-Step Restoration Sprint: (1) Acknowledge the alert and open the incident bridge (Zoom/Meet), create the incident channel (#inc-xxxx), and post initial status (0-5m). (2) Perform quick impact triage by confirming affected services via dashboards and classifying scope (regional/global; data/control plane), then produce a short impact statement (5-10m). (3) Stabilize traffic using graduated controls (rate limits, routing/traffic division to healthy regions) and, where available, fall back to lighter model variants or reduced sequence-length modes (10-20m). (4) Execute a hotfix window by applying validated, small, reversible mitigations from the relevant service runbooks and document all changes in the incident channel (20-40m). (5) Validate restoration by running synthetic probes and verifying p95/p99 latency and error rates are returning to baseline, capturing pre/post metrics and commands used (30-50m).

**Chatbot:**

- Use the numbered Ten-Step Sprint for initial restoration (first 60–90 minutes). [1]

1. confluence: Ten-Step Restoration Sprint & Shadow Mentoring Handbook (`dsid_25b0de9bfa854d3c9acfa961555c9d45#0001`) ✓

1.96 s, $0.0039

**Judge:** not correct. The candidate answer only references the Ten-Step Sprint without providing any of the prescribed actions or sequence, missing all critical details required by the query. Facts: 1 of 6. Claims supported: 1 of 1.

## 88. For the tiny production experiment that tweaks how the model serving layer keeps and evicts attention memory, what are the concrete pass or fail thresholds for error rate and tail latency during the first hour?

`qst_0297` · semantic

**Expected answer:** During the first 60 minutes, the canary fails if the hosted-api 5xx rate spikes by more than 0.1% relative to baseline, or if p99 (tail) latency increases by more than +10 ms versus the baseline/pinned cohort.

**Chatbot:**

- I couldn't find this in the documents you can access.


2.32 s, $0.0038

**Judge:** not correct. The candidate answer fails to provide any of the required information about error rate and tail latency thresholds, while the gold answer specifies concrete pass/fail criteria. Facts: 0 of 3. Claims supported: -.

## 89. In the late March 2026 payments rollout, what was the prior deployment version the team reverted to after the early Europe canary started restart looping due to a shutdown hook issue?

`qst_0295` · semantic

**Expected answer:** They rolled back the payments-service chart to v2.4.1 (helm revision 3).

**Chatbot:**

- v2.4.1 [1][2][3]

1. slack: hotpatch overlay sigterm handling chart lock (`dsid_4b6a0f839f514ca794314398409fc883#0001`) ✓
2. slack: hotpatch overlay sigterm handling chart lock (`dsid_4b6a0f839f514ca794314398409fc883#0002`) ✓
3. slack: hotpatch overlay sigterm handling chart lock (`dsid_4b6a0f839f514ca794314398409fc883#0003`) ✓

1.4 s, $0.0035

**Judge:** correct. The candidate answer provides the same core version number as the gold answer, which is the key piece of information asked for. Facts: 1 of 2. Claims supported: 1 of 1.

## 90. When does booking open for the new top end 80GB accelerator on dedicated clusters in the EU Central and India South locations?

`qst_0176` · semantic

**Expected answer:** Reservations for the new NVIDIA H200 80GB (h200-80) dedicated capacity in eu-central-1 and ap-south-1 open on Monday, 2026-04-06 at 09:00 UTC.

**Chatbot:**

- Reservations open Mon 2026-04-06 09:00 UTC. [1]

1. slack: dedicated h200 eu ap launch (`dsid_45e2a8ccc16c4c048894f98c6cd8833c#0001`) ✓

1.74 s, $0.0039

**Judge:** correct. The candidate answer provides the same key information (date, time, and timezone) as the gold answer, addressing the core query about when booking opens. Facts: 1 of 3. Claims supported: 1 of 1.

## 91. What are the specific gate thresholds used to automatically decide whether a compressed model variant is allowed, canaried, or blocked, including the limits for chat similarity drop, code pass rate change, retrieval embedding quality, and acceptable latency and cost changes?

`qst_0183` · semantic

**Expected answer:** The Lab gates compressed variants on primary-metric thresholds: for chat/completion, mean embedding-cosine drop must be ≤ 0.012 and the 99th-percentile semantic delta must be ≤ 0.02; for code generation, pass@1 drop must be ≤ 1.5 percentage points and compilation-failure delta must be ≤ 0.5pp; for embeddings, mean cosine-similarity drop must be ≤ 0.015 and downstream retrieval MAP drop must be ≤ 0.8%. For latency/cost, p50 latency must not increase by more than 8% (for the target serving config) and cost per unit must decrease by at least 12%; any primary-threshold breach yields FAIL (block), while primary pass with secondary/edge-slice regressions above 95th-percentile thresholds yields WARN for manual review (often leading to a canary recommendation).

**Chatbot:**

- Chat/Completion: mean embedding cosine drop <= 0.012 AND 99th-percentile semantic delta <= 0.02; Code generation: pass@1 drop <= 1.5 percentage points and compile-failure delta <= 0.5pp; Embeddings: mean cosine similarity drop <= 0.015; downstream retrieval MAP drop <= 0.8%; Latency/Cost: p50 latency must not increase more than 8% for the target serving configuration; cost/unit must be reduced by >= 12% to be considered. [1]

1. confluence: PRD: Quantization & Fidelity Experimentation Lab (`dsid_693c023c88264795a7e98c7737e6459e#0003`) ✓

2.46 s, $0.0037

**Judge:** correct. The candidate answer accurately captures all the specific gate thresholds and conditions from the gold answer without any conflicting information. Facts: 5 of 6. Claims supported: 1 of 1.

## 92. In the recent observability change for tool invocation tracking, what is the staged rollout schedule and the temporary kill switch name used to gate it?

`qst_0207` · semantic

**Expected answer:** It's gated behind the experiment flag "obs.route_tags_tool_calls" and rolls out as three days in canary, then staged to 25% of traffic, then to full rollout assuming no regressions.

**Chatbot:**

- The staged rollout schedule for the tool invocation tracking change is 10% -> 50% -> 100% of traffic, and the temporary kill switch name is toolcall_adapter_v2. [1]

1. github: PR 209874: tool invoke gatekeeper and schema-fallback adapter for streaming compatibility (`dsid_3ea7c0ad13fc498580850ad46ae8ccab#0002`)

1.66 s, $0.0037

**Judge:** not correct. The candidate answer provides different rollout percentages and a different kill switch name than the gold answer, conflicting on core specifics. Facts: 1 of 2. Claims supported: 0 of 1.

## 93. Why do some long range analytics charts in the US East production console briefly show zero or outdated values and the drill through to traces disappears, then fixes itself after about 10 to 30 minutes?

`qst_0265` · semantic

**Expected answer:** This happens during retention compaction warmup in us-east: rollup queries for >30-day ranges sometimes hit partitions that are marked compacted but not yet backfilled/repaired, so the primary read path returns empty rollups and the UI renders them as zero or stale. At the same time the trace-anchor index is being reindexed, so the join used for trace drill-through temporarily returns no anchors ("No traces"); once backfill/reindex completes (about 10-30 minutes), the charts and trace links recover.

**Chatbot:**

- Historical dashboard panels (time ranges > 30 days) show zeroed or stale metric counts and missing trace links due to a race between retention compaction warmup and dashboard read-path, where compacted partitions are not yet backfilled to hot replicas, causing empty rollup responses and temporary absence of trace-anchor index joins; panels recover after 10-30 minutes as backfill completes. [1][2][3]

1. jira: SUP-835120: Historical dashboard panels show stale counts and lose trace links after retention compaction warmup (`dsid_876b1a31bcc7409ab560b9ccbe5a0d41#0001`) ✓
2. jira: SUP-835120: Historical dashboard panels show stale counts and lose trace links after retention compaction warmup (`dsid_876b1a31bcc7409ab560b9ccbe5a0d41#0002`) ✓
3. jira: SUP-835120: Historical dashboard panels show stale counts and lose trace links after retention compaction warmup (`dsid_876b1a31bcc7409ab560b9ccbe5a0d41#0003`) ✓

2.01 s, $0.0037

**Judge:** correct. The candidate answer accurately captures the core causes and resolution timeframe described in the gold answer, including retention compaction warmup, >30-day ranges, empty rollups, missing trace links, and a 10-30 minute recovery. Facts: 5 of 5. Claims supported: 1 of 1.

## 94. In the mid March 2026 incident where a regional dedicated serving cluster briefly ran out of spare capacity and the automatic scaler couldnt add nodes due to provider limit type errors, what exact build version did on call revert to in order to restore capacity?

`qst_0214` · semantic

**Expected answer:** On-call rolled the runtime back to build runtime-1.21.4 (from runtime-1.21.7) to restore autoscaler function and capacity headroom.

**Chatbot:**

- I couldn't find this in the documents you can access.


1.7 s, $0.0038

**Judge:** not correct. The candidate answer fails to provide any of the required information about the build version, while the gold answer specifies it. Facts: 0 of 2. Claims supported: -.

## 95. In the internal workshop where we deliberately sabotage a client library via a local proxy to test resiliency, what exact fields are required in the saved run trace file format (the per-span identifiers, timestamps, and the single flattened attributes string) so our baseline and failure runs are comparable?

`qst_0294` · semantic

**Expected answer:** The lab's golden trace must be a JSON file with a top-level array of spans, and each span must include these string fields: trace_id, span_id, parent_id (nullable; use an empty string if none), name, start_ts (ISO 8601), end_ts (ISO 8601), and attributes (a single flattened comma-separated key=value string that includes at least model_variant, token_count, route_key, and billing_unit).

**Chatbot:**

- Each span in the golden trace must contain the following string fields: trace_id, span_id, parent_id (nullable string allowed; include as empty string if none), name (e.g., http.request, sdk.serialize, runtime.infer), start_ts (ISO 8601), end_ts (ISO 8601), attributes (a flattened comma-separated key=value list including model_variant, token_count, route_key, billing_unit) [1]

1. confluence: Developer Shield: SDK Chaos & Recovery Lab (`dsid_77351104a57140ac8e065d0a6bcf2046#0004`) ✓

1.9 s, $0.0037

**Judge:** correct. The candidate answer includes all required fields and specifications from the gold answer, with no conflicts. Facts: 7 of 7. Claims supported: 1 of 1.

## 96. What were the final concession terms approved for the retail partner purchase through the major cloud providers marketplace, specifically the first year price reduction and the referral payout schedule after launch?

`qst_0177` · semantic

**Expected answer:** The final approved concession was a 30% discount off list price for the first 12 months. The referral/partner payout was set at 15% rev-share for the first two quarters after go-live, stepping down to 8% thereafter unless renewed via executive review.

**Chatbot:**

- Final approved terms: 30% off list price for the first 12 months, and 15% partner rev-share paid to NovaRetail for the first two quarters post-go-live, stepping down to 8% thereafter unless renewed by exec review. [1]

1. gmail: Private Offer Request — NovaRetail / Marketplace rev-share & non-standard terms (`dsid_7d925287f5224f72b641acbd515beb2a#0007`) ✓

2.12 s, $0.0037

**Judge:** correct. The candidate answer matches the key details of the gold answer, including the 30% first-year discount and the 15% then 8% referral payout schedule. Facts: 3 of 3. Claims supported: 1 of 1.

## 97. In our multi-customer GPU inference environment, what is the CI-based tool that spins up a sandbox network setup and drives synthetic traffic patterns to catch regressions in outbound routing and bandwidth fairness before infrastructure changes land?

`qst_0236` · semantic

**Expected answer:** It's the Tenant Egress Isolation CI Simulator-an automated CI test harness (with a controller plus a Python traffic generator and sandbox Terraform checks) that spins up ephemeral network modules and drives synthetic tenant traffic to validate egress routing, tenant isolation, and cross-tenant bandwidth fairness before changes reach production.

**Chatbot:**

- Tenant Egress Isolation CI Simulator [1]

1. confluence: Tenant egress isolation CI simulator and acceptance tests (`dsid_189583d1a5ed4513a4d709a037098a24#0001`) ✓

1.87 s, $0.0036

**Judge:** not correct. The candidate answer correctly identifies the tool but lacks the core details about its function and purpose as required by the query. Facts: 6 of 6. Claims supported: 1 of 1.

## 98. Need the account notes for a tiny two person dev shop building a browser based coding assistant that struggled with keeping API secrets safe in a serverless front end, is pushing hard for incremental responses to keep the UI snappy, and is asking about cheap usage plus some starter credit before converting from prototype to paid.

`qst_0254` · semantic

**Expected answer:** Copper Kite Works is a PLG self-serve indie dev shop (founder + 1) building an in-app/browser code helper that suggests snippets and explains errors. They're embedding via a Vercel frontend and have run into CORS plus API token exposure concerns, so they want a recommended server proxy pattern; their top product need is streaming/chunked responses to keep the UI responsive, along with a cheap small/quantized model option and clarity on free-tier throttling/rate limits due to cost sensitivity. They've used ~18k tokens in the first 48 hours with batch-test spikes and are asking for promo credits (suggested $200) and a 30-day trial with upgraded limits, noting they'll convert quickly if streaming is easy and pricing is reasonable; blockers include unverified billing card, streaming/latency needs, and unclear token limits.

**Chatbot:**

- Copper Kite Works is a PLG indie dev; self-serve signup; wants streaming + low-cost small model; CORS/token safety; offer promo credits; no AE touch yet. Lead source: PLG self-serve (indie dev). Small team (founder + 1). Building an in-app code helper plugin that live-suggests snippets and explains errors. [1]

1. hubspot: Copper Kite Works (`dsid_5d161fbc61f94eaeb6098a9f9275d38f#0001`) ✓

2.26 s, $0.0032

**Judge:** correct. The candidate answer captures the core aspects of the query and gold answer, including team size, product, key needs (streaming, low cost, API security), and request for promo credits, without conflicting on specifics. Facts: 8 of 12. Claims supported: 1 of 1.

## 99. In the 2027 renewal email thread about moving a customer from four capacity bands to a two level reserved plus overflow setup, what p95 response time was promised for the reranking endpoint under the base reservation assumptions?

`qst_0206` · semantic

**Expected answer:** They promised p95 latency for the candidate-rerank (reranking) endpoint of ≤ 310 ms under the 32-GPU Base reservation assumptions (including ≥ 65% KV cache hit rate and batching policy B-2).

**Chatbot:**

- 310ms [1]

1. gmail: Renewal: Q3 committed GPU ramp + tier consolidation (`dsid_4842bf4dbbd84d60830cf3e9704fb203#0005`) ✓

1.55 s, $0.0037

**Judge:** correct. The candidate answer provides the same key quantity (310 ms) as the gold answer, addressing the core query about the promised p95 response time. Facts: 1 of 1. Claims supported: 1 of 1.

## 100. On Windows ARM tablets in our SF office, why does switching between the two WiFi bands make our always-on VPN still show connected but suddenly stop reaching private 10.x services until a reboot, with routes preferring the wrong network after the handoff?

`qst_0228` · semantic

**Expected answer:** Because during 2.4→5GHz roaming on the Surface Pro ARM devices, Windows (via the Qualcomm Wi-Fi NDIS driver) recalculates and flips the Wi-Fi interface metric, and the AP controller can transiently reassign the client to the guest VLAN. That combination makes the 10.10.0.0/16 split-tunnel routes get preferred via the lower-metric physical interface/gateway on the guest VLAN, so WireGuard still shows an active handshake but traffic to private 10.x services is sent out the wrong network until a reboot or metric/route reset.

**Chatbot:**

- On Surface Pro (ARM) devices, roaming between 2.4GHz and 5GHz SSIDs causes Windows to choose a different physical adapter and flip interface metrics; WireGuard remains connected but the system route table places the default route for internal subnets (10.10.0.0/16) via the physical adapter with no corporate VLAN reachability, causing traffic to leave on the guest VLAN and be dropped by the edge firewall. [1]

1. jira: INT-356701: Surface Pro (ARM) dual-radio metric flip during roam causes WireGuard split-tunnel to lose internal routes (`dsid_e20c31eb5466411ab6c7be17d08d02f5#0001`) ✓

2.58 s, $0.0039

**Judge:** correct. The candidate answer correctly identifies the core issue of interface metric changes and VLAN misalignment causing traffic to be routed incorrectly, matching the gold answer's key points without conflicting details. Facts: 5 of 5. Claims supported: 1 of 1.

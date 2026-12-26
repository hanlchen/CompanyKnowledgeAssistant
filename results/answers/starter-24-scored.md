## 1. What is the default wait time used by the new tool-call batching invoker, and how does it differ between hosted and dedicated tiers?

`qst_0068` · basic

**Expected answer:** The coalescing invoker uses a short grace-window wait time before dispatching tool calls: 10ms by default for Dedicated tier and 5ms by default for Hosted tier.

**Chatbot:**

- The default wait time (grace period) for the coalescing invoker is 5ms for Hosted and 10ms for Dedicated. [1]

1. github: PR 176421: Coalescing Invoker: grace-period batching, deterministic injection, and structured-output streaming compatibility (`dsid_c7860fdbc17a48b0b6c5f9a0c5e3d054#0004`) ✓

2.61 s, $0.0032

**Judge:** correct. The candidate answer correctly states the default wait times for both tiers as 5ms for Hosted and 10ms for Dedicated, matching the gold answer. Facts: 3 of 3. Claims supported: 1 of 1.

## 2. In the email thread about renewing the feature flag vendor for Redwood, what peak burst capacity was proposed in the multi year renewal option SLA?

`qst_0058` · basic

**Expected answer:** The 24-month (multi-year) renewal option proposed a peak throughput SLA supporting bursts up to 4 million evaluations per minute.

**Chatbot:**

- peak throughput SLA for bursts up to 4M evaluations/min [1]

1. gmail: Feature flag licensing review & stakeholder sync — LaunchDarkly renewal (`dsid_a8f0c8524573431c9b789291d63b716a#0004`) ✓

2.61 s, $0.0028

**Judge:** correct. The candidate answer correctly states the peak burst capacity as 4 million evaluations per minute, matching the gold answer's key information. Facts: 1 of 1. Claims supported: 1 of 1.

## 3. What change was introduced to reduce tail latency in a paged key value cache by defragmenting free space during frees and keeping frequently used key prefixes from being evicted?

`qst_0146` · basic

**Expected answer:** It introduced an opportunistic KV freelist defragmenter that compacts/coalesces adjacent free pages inline on the free path (with larger coalesces deferred to background) along with a bounded hot-prefix selective pinning policy that keeps the top-N frequently accessed key prefixes resident using LRU eviction.

**Chatbot:**

- PR 63918 introduced an opportunistic freelist defragmenter that compacts adjacent free pages on free-paths and a lightweight hot-prefix selective pinning policy so frequently-accessed key prefixes avoid costly eviction. [1]

1. github: PR 63918: introduce KV freelist defragmenter and selective hot-prefix pinning (`dsid_7764c4d15ed141ecbeaaecf606098288#0001`) ✓

2.96 s, $0.0028

**Judge:** correct. The candidate answer correctly identifies the opportunistic freelist defragmenter and hot-prefix selective pinning policy, matching the core information in the gold answer without conflicting details. Facts: 5 of 5. Claims supported: 1 of 1.

## 4. What is the minimum cache time-to-live safeguard that was added to the new automated policy recommendation service to prevent cold-start issues after deploys?

`qst_0140` · basic

**Expected answer:** A minimum cache TTL safeguard of 100ms (safety_floor_min_ttl=100ms) was added to help avoid cold-start storms after deploys.

**Chatbot:**

- 100ms [1]

1. github: PR 49924: Introduce Batch-Cache Policy Synthesizer for automated batching, cache TTLs, and quant profiles (`dsid_aa532b5a3c634229b9a068654b945c6c#0003`) ✓

2.76 s, $0.0030

**Judge:** correct. The candidate answer provides the same key quantity (100ms) as the gold answer, addressing the core query about the minimum cache TTL safeguard. Facts: 1 of 2. Claims supported: 0 of 1.

## 5. What change was introduced to prevent oscillations in the new GPU scratch memory allocator that can trigger repeated micro-batch splits?

`qst_0075` · basic

**Expected answer:** They added a per-model backoff cooldown mechanism in the AdaptiveScratchManager (via `cooldown_ms`) to prevent allocator oscillations that would otherwise trigger repeated micro-batch splits.

**Chatbot:**

- A cooldown mechanism (AdaptiveScratchManager::cooldown_ms) was added to prevent oscillations in the allocator that could cause repeated micro-batch splits. [1]

1. github: PR 23145: adaptive-scratch-capacity-and-deferred-ckpt-scheduler-for-gpu-workspace-reduction (`dsid_caf02469a41c46cf8387713b83c628f3#0004`) ✓

2.48 s, $0.0030

**Judge:** correct. The candidate answer correctly identifies the cooldown mechanism and its purpose, matching the core information of the gold answer without conflicting details. Facts: 2 of 2. Claims supported: 1 of 1.

## 6. How many Fireflies sales-call transcripts mention a customer requirement for data residency (keeping data in a specific region/country)?

`qst_0450` · completeness

**Expected answer:** 8 transcripts mention a customer requirement for data residency (e.g., EU-only, UK-only, Germany-only, US-only/us‑east‑1, or strict in-country processing).

**Chatbot:**

- 4 [1][2][3][4]

1. fireflies: Technical Deep Dive - BroWerk (DE) private + residency (`dsid_51bac931bc704d7cb04438c33a2938da#0001`) ✓
2. fireflies: Nordic Bank — Security + data retention / residency review (Redwood Inference) (`dsid_0000f71c55b246a198703515a05074bf#0001`)
3. fireflies: Data sovereignty & logging discovery - Constellation Bank (`dsid_7203cedfce0f4a149573d79592022d9f#0001`) ✓
4. fireflies: Keystore residency & ops probe with Hollis Financial (data residency discovery) (`dsid_8255c273cfd94bd08a6d642903032f6a#0001`)

2.33 s, $0.0030

**Judge:** not correct. The candidate answer provides a different quantity (4) than the gold answer (8), which is a direct mismatch. Facts: 0 of 1. Claims supported: 0 of 1.

## 7. In the SLO→customer impact classifier, what score ranges map to Tiers 1-4 in v2, and what were the previous thresholds?

`qst_0418` · conflicting_info

**Expected answer:** V2 thresholds: Score ≥85 → Tier 1; 70-84 → Tier 2; 35-69 → Tier 3; <35 → Tier 4. Previous thresholds: Score ≥80 → Tier 1; 60-79 → Tier 2; 30-59 → Tier 3; <30 → Tier 4.

**Chatbot:**

- v2 thresholds: Score >= 85 -> Tier 1; 70–84 -> Tier 2; 35–69 -> Tier 3; < 35 -> Tier 4 [1]
- previous thresholds: Score >= 80 -> Tier 1; 60–79 -> Tier 2; 30–59 -> Tier 3; < 30 -> Tier 4 [2]

1. github: PR 27416: Add SLO→Customer Impact Classifier & Remediation Workflow doc (v2 scoring + updated comms) (`dsid_b837e1140d1a4c3d8efd2f42d9b6a799#0003`) ✓
2. confluence: SLO to Customer Impact Classifier and Remediation Workflow (`dsid_981f4a0281054f9aaaec7887156eebc4#0003`) ✓

2.43 s, $0.0031

**Judge:** correct. The candidate answer provides exactly the same score ranges and thresholds for both v2 and previous versions as the gold answer, with no conflicting information. Facts: 10 of 10. Claims supported: 1 of 2.

## 8. After the Console v4.3.2 rollout (March 2026), what caused saved dashboard filter presets to revert to the default right after you edit and save a linked sub-report in the widget editor modal, and what hotfix fixed it?

`qst_0389` · constrained

**Expected answer:** It was caused by a v4.3.2 frontend regression in the widget editor modal: the sub-report post-save handler (added in PR 4521 with propagateChanges enabled) dispatched a global presets:clear event that reset the dashboard's Redux filter preset state to Default. The hotfix (hotfix/disable-global-preset-clear) fixed it by scoping post-save events to the editor/local state so saving a linked sub-report no longer dispatches presets:clear to the global store.

**Chatbot:**

- The issue was caused by a regression in the editor modal's post-save state handler that dispatched a 'presets:clear' event to the global store, introduced in frontend PR 4521 which added 'propagateChanges=true' to the editor save path. [1][2]
- The hotfix scoped post-save events to local editor state (branch hotfix/disable-global-preset-clear), preventing the modal save from dispatching 'presets:clear' globally. [3][2]

1. jira: SUP-100012: Saved dashboard filter presets reset when editing a linked sub-report (`dsid_1d53445cc74b4d7db325cd585736f87f#0001`) ✓
2. jira: SUP-100012: Saved dashboard filter presets reset when editing a linked sub-report (`dsid_1d53445cc74b4d7db325cd585736f87f#0003`) ✓
3. jira: SUP-100012: Saved dashboard filter presets reset when editing a linked sub-report (`dsid_1d53445cc74b4d7db325cd585736f87f#0002`) ✓

3.31 s, $0.0031

**Judge:** correct. The candidate answer correctly identifies the cause as a regression from PR 4521 with propagateChanges and the hotfix as scoping events locally via hotfix/disable-global-preset-clear, matching the gold answer's core information. Facts: 9 of 9. Claims supported: 2 of 2.

## 9. In the hosted API incident in late April 2026 where streaming requests started returning 502/504 and non-streaming requests also saw a sharp tail-latency increase, what was the underlying trigger (involving an edge keepalive/connection-TTL change) and what immediate mitigations were used to restore service?

`qst_0391` · constrained

**Expected answer:** It was triggered by an edge configuration change that cut upstream connection keepalive/TTL from 90s to 10s, increasing connection churn and exposing a streaming-proxy TCP write-stall bug that caused 502/504 on streaming and sharp tail-latency for non-streaming. Service was restored by rolling restarting the streaming-proxy fleet to clear stuck buffers, rolling back the edge TTL/keepalive setting to 90s, and applying temporary traffic shaping (soft concurrency limits and rejecting new sessions on overloaded proxies).

**Chatbot:**

- The underlying trigger was an edge config tweak at 01:55 UTC that reduced keepalive/TTL for upstream connections from 90s to 10s, which increased connection churn and surfaced a proxy write-stall bug. [1]
- Immediate mitigations included a rolling restart of streaming-proxy processes at 02:18 UTC to clear stuck write buffers, rollback of the edge TTL config to 90s at 02:25 UTC, and deployment of temporary traffic shaping (soft concurrency limit and reject-new-session policy) at 02:55 UTC. [1]

1. google_drive: Streaming write-stall + TTL regression — hosted API outage postmortem (2026-04-25) (`dsid_0b0595a6d39247ada6238d8311b587f8#0003`) ✓

3.4 s, $0.0032

**Judge:** correct. The candidate answer correctly identifies the same trigger and mitigations as the gold answer, with matching quantities and no conflicting details. Facts: 10 of 10. Claims supported: 2 of 2.

## 10. What are the exact Azure Marketplace metering dimension names and units we use for Hosted API (input tokens, output tokens, embeddings, rerank), and what rounding/aggregation policy do we apply when reporting usage to Azure?

`qst_0493` · info_not_found

**Expected answer:** The answer must state at some point that the query is not fully answerable from available documents or caveat the provided information with why it does not fully address the query. The answer may present relevant and related information to be helpful to the user however it must clearly also mention that at least some aspects are not found or answered. The answer may also simply state that the query is not answerable from the documents, this is perfectly acceptable.

**Chatbot:**

- I couldn't find this in the documents you can access.


1.53 s, $0.0031

**Judge:** correct. The candidate answer correctly states that the information is not found, aligning with the gold answer's requirement to indicate unanswerability. Facts: 1 of 1. Claims supported: -.

## 11. In the CSRL "delayed_with_handover" admission response, what is the exact queue token format (encoding + required fields) and what signing/validation mechanism is used to prevent cross-tenant or cross-region replay?

`qst_0485` · info_not_found

**Expected answer:** The answer must state at some point that the query is not fully answerable from available documents or caveat the provided information with why it does not fully address the query. The answer may present relevant and related information to be helpful to the user however it must clearly also mention that at least some aspects are not found or answered. The answer may also simply state that the query is not answerable from the documents, this is perfectly acceptable.

**Chatbot:**

- I couldn't find this in the documents you can access.


1.32 s, $0.0029

**Judge:** correct. The candidate answer correctly states that the information is not found, aligning with the gold answer's requirement to indicate unanswerability. Facts: 1 of 1. Claims supported: -.

## 12. Who owns the mixed-priority cgroup and soft-quota playbook for multi-tenant inference, and what is the best email or Slack channel to contact for rollout coordination?

`qst_0338` · intra_document_reasoning

**Expected answer:** The playbook is owned by infra-scheduling@redwood.com (eng-infra), with serving-runtime@redwood.com as the secondary owner. For rollout coordination, contact infra-scheduling@redwood.com or open a ticket in the #infra-scheduling Slack channel.

**Chatbot:**

- Primary owner: infra-scheduling@redwood.com (team: eng-infra). Secondary owner: serving-runtime@redwood.com for runtime integration. For questions or rollout coordination, contact infra-scheduling@redwood.com or open a ticket in #infra-scheduling on Slack. [1]

1. confluence: Mixed-priority cgroup and soft-quota playbook for multi-tenant inference (`dsid_06682ba9559b4b2192ffe6dee7a7abba#0005`) ✓

2.18 s, $0.0031

**Judge:** correct. The candidate answer correctly identifies the primary and secondary owners and provides the same contact methods for rollout coordination as the gold answer. Facts: 3 of 3. Claims supported: 1 of 1.

## 13. What metric name did Billing request to replace emit_latency_ms with in the aggregated rollups for billing reconciliation, and what is the default request sampling rate for full emission span tracing?

`qst_0313` · intra_document_reasoning

**Expected answer:** Billing requested renaming the metric from "emit_latency_ms" to "token_emit_latency_ms", and the default sampling rate for full emission-span tracing is 0.5% of requests.

**Chatbot:**

- Billing requested to replace emit_latency_ms with token_emit_latency_ms in the aggregated rollups for billing reconciliation. [1]
- The default request sampling rate for full emission span tracing is 0.5% of requests. [2]

1. linear: ENG-72654: Incremental token latency allocation and cache impact tracing (`dsid_e9f22ba025e34bb6b7b8c61d26a38a19#0004`) ✓
2. linear: ENG-72654: Incremental token latency allocation and cache impact tracing (`dsid_e9f22ba025e34bb6b7b8c61d26a38a19#0002`) ✓

1.82 s, $0.0031

**Judge:** correct. The candidate answer correctly states the requested metric name change and the default sampling rate, matching the gold answer's core information. Facts: 2 of 2. Claims supported: 2 of 2.

## 14. In a first round technical interview for a senior sales engineer candidate, what were the agreed next steps after the call?

`qst_0460` · miscellaneous

**Expected answer:** They agreed Redwood would send Priya a take-home assignment (to be returned within 48 hours) and then schedule a panel interview.

**Chatbot:**

- Agreed on next steps: a take-home assignment and scheduling a panel interview. [1]

1. fireflies: Candidate Interview: Senior Sales Engineer (`dsid_2c9dcc3afa3249f39c725884e5be5c72#0001`) ✓

1.58 s, $0.0027

**Judge:** correct. The candidate answer captures the core next steps of a take-home assignment and panel interview, matching the gold answer's key points without conflicting details. Facts: 2 of 3. Claims supported: 1 of 1.

## 15. For the runtime 1.19 Dedicated canary, what TP watchdog mode and default timeouts should we start with, and what specific metrics or alert conditions should trigger an immediate rollback if we see false positives or drain storms?

`qst_0374` · project_related

**Expected answer:** Start the runtime-1.19 Dedicated canary with the TP watchdog in observe-only mode (no drain/abort), using conservative phase-specific thresholds: decode soft 1500ms / hard 5000ms, prefill soft 10000ms / hard 45000ms, collective soft 3000ms / hard 15000ms. When/if switching to enforce, require 2 consecutive hard timeouts before draining a replica.
Immediate rollback/disable watchdog if there are clear false positives or a drain storm, especially without customer timeout improvement: watchdog-driven drain/restart events >3 per hour per cluster OR the ReplicaDrainStormTP condition (drains/min >5 for 20m with reason tp_watchdog/tp_stall), and/or a spike in tp_watchdog aborts/drains with no corresponding reduction in request timeout rate. Also rollback if customer-visible 5xx/timeout rate increases by >0.5% absolute over 60m, sustained p99 latency regression >10% for >2h, or any hang where replicas wedge and don't recover via drain within 10 minutes. Use the TPHeartbeatGapCritical condition (max heartbeat gap >30s for minutes AND timeouts elevated) and TPCollectiveNoProgress (collective progress flat >20s for 2m) as key stall/impact correlations; if these spike right after enabling watchdog and are accompanied by drain storms, roll back.

**Chatbot:**

- For the runtime 1.19 Dedicated canary, start with tp_watchdog_enabled ON and conservative default timeouts (decode step: 15,000 ms, prefill step: 60,000 ms, collective: 10,000 ms) [1][2]
- Immediate rollback triggers for false positives or drain storms: watchdog false positives (drain/restart events >3 per hour per cluster without corresponding request timeout reduction) [3]

1. linear: ENG-4829: Release plan: runtime-1.19 TP stability (Dedicated-first canary + rollback criteria) (`dsid_cf2557c60954460bb002ad1f17ad4369#0003`) ✓
2. confluence: ADR-0127: Tensor-Parallel (TP) watchdog and abort semantics (`dsid_5751f3afbd1c4998abec8d61e6377af7#0003`)
3. linear: ENG-4829: Release plan: runtime-1.19 TP stability (Dedicated-first canary + rollback criteria) (`dsid_cf2557c60954460bb002ad1f17ad4369#0004`) ✓

2.94 s, $0.0033

**Judge:** not correct. The candidate answer misaligns on watchdog mode, timeouts, and lacks key rollback conditions like ReplicaDrainStormTP and specific metrics. Facts: 9 of 13. Claims supported: 2 of 2.

## 16. Streaming chat requests sometimes return a generic 500 when region pinning should block them; what is the canonical residency violation error contract and where in the gateway and Python SDK do we enforce it?

`qst_0372` · project_related

**Expected answer:** Canonical contract is ADR-022: data residency (region pinning) blocks must return HTTP 409 Conflict with the standard Redwood JSON error envelope and x-redwood-request-id header. The response body is { "error": { ... } } with required fields error.code="residency_policy_violation", error.subcode (region_not_allowed | primary_region_unavailable | policy_misconfigured), error.message, error.request_id (matching the header), and error.help_url. error.details must include allowed_regions (comma-separated public region IDs), candidate_region, and policy_scope (org | project | api_key); primary_region and policy_id are optional. Streaming behavior is part of the contract: enforcement must happen before any streaming bytes are written, and if blocked the server returns the same 409 + JSON error body (no HTTP 200 with an SSE error event, no mid-stream generic 500, no silent close).

In the gateway this is enforced by centralizing residency-violation mapping and serialization (the public error contract) so both REST handlers and the SSE streaming proxy use the same code path; the streaming proxy must preserve an upstream 409 residency error instead of rewriting non-2xx into a generic 500, and must evaluate residency pre-stream so headers/status are committed as 409 before any SSE output.

In the Python SDK this is enforced in HTTP error mapping: when status==409 and the parsed error.code indicates a residency policy violation, raise a dedicated ResidencyPolicyViolationError (subclass of APIError) and carry through at least code/subcode/message plus request_id and help_url (and any available details like allowed_regions, candidate_region, policy_scope, primary_region/policy_id). For streaming, the SDK only raises this when the initial streaming response is an error; mid-stream transport failures remain unchanged.

**Chatbot:**

- The canonical residency violation error contract is HTTP 409 Conflict with error.code = residency_policy_violation, a standardized JSON error body including request_id and help_url, and must be returned before any streaming bytes are written. [1][2][3][4][5][6][7][8]
- In the gateway, the error contract is enforced via PR-21533 (merged 2025-02-24) which adds a dedicated ResidencyViolationError type, centralizes error serialization in gateway/errors/public_errors.ts, and ensures streaming endpoints return 409 JSON pre-stream or an SSE error event if headers are already committed. [4][5][6][9][10][7][8][11][12][13]
- In the Python SDK, the error contract is enforced via PR-642 (merged 2025-03-06) which adds a dedicated ResidencyPolicyViolationError exception that maps HTTP 409 responses with error.code matching residency enforcement, preserving request_id and help_url for support correlation. [14][15]

1. confluence: ADR-022: Public error contract for data residency policy violations (`dsid_617d538c79334f4b9ddfd5c50c05ee4b#0001`) ✓
2. confluence: ADR-022: Public error contract for data residency policy violations (`dsid_617d538c79334f4b9ddfd5c50c05ee4b#0002`) ✓
3. confluence: ADR-022: Public error contract for data residency policy violations (`dsid_617d538c79334f4b9ddfd5c50c05ee4b#0004`) ✓
4. linear: ENG-4833: API gateway: standardized error contract for data residency policy violations (streaming + non-streaming) (`dsid_2d0330be987e4163bfd9c42c69bc1e40#0001`)
5. linear: ENG-4833: API gateway: standardized error contract for data residency policy violations (streaming + non-streaming) (`dsid_2d0330be987e4163bfd9c42c69bc1e40#0002`)
6. linear: ENG-4833: API gateway: standardized error contract for data residency policy violations (streaming + non-streaming) (`dsid_2d0330be987e4163bfd9c42c69bc1e40#0003`)
7. github: PR 21533: gateway: return 409 + standardized error payload for residency policy violations (`dsid_ae455bffe226412c9973991ef2d34a72#0001`) ✓
8. github: PR 21533: gateway: return 409 + standardized error payload for residency policy violations (`dsid_ae455bffe226412c9973991ef2d34a72#0002`) ✓
9. linear: ENG-4833: API gateway: standardized error contract for data residency policy violations (streaming + non-streaming) (`dsid_2d0330be987e4163bfd9c42c69bc1e40#0004`)
10. linear: ENG-4833: API gateway: standardized error contract for data residency policy violations (streaming + non-streaming) (`dsid_2d0330be987e4163bfd9c42c69bc1e40#0005`)
11. github: PR 21533: gateway: return 409 + standardized error payload for residency policy violations (`dsid_ae455bffe226412c9973991ef2d34a72#0003`) ✓
12. github: PR 21533: gateway: return 409 + standardized error payload for residency policy violations (`dsid_ae455bffe226412c9973991ef2d34a72#0004`) ✓
13. github: PR 21533: gateway: return 409 + standardized error payload for residency policy violations (`dsid_ae455bffe226412c9973991ef2d34a72#0005`) ✓
14. github: PR 642: sdk: raise ResidencyPolicyViolationError for data residency enforcement blocks (`dsid_5b0c65ca162a43a0938bebabe9b1d53f#0001`) ✓
15. github: PR 642: sdk: raise ResidencyPolicyViolationError for data residency enforcement blocks (`dsid_5b0c65ca162a43a0938bebabe9b1d53f#0002`) ✓

2.99 s, $0.0032

**Judge:** correct. The candidate answer correctly identifies the core error contract as HTTP 409 with residency_policy_violation and pre-stream enforcement, and accurately describes enforcement in both the gateway and Python SDK, aligning with the gold answer's key points. Facts: 12 of 13. Claims supported: 3 of 3.

## 17. What caused the March 2026 morning spike where a dedicated east coast deployment started cutting off live generated replies mid stream and briefly overcounted usage charges due to retry and double counting behavior?

`qst_0289` · semantic

**Expected answer:** The spike was caused by a KV prefix cache miss storm in the us-east dedicated pool that drove CPU pressure and triggered a router backpressure safety path, which began resetting long-lived streaming connections (truncating replies). Clients then retried, and an idempotency gap in the billing ingestion/ack pipeline for early-terminated streams led to duplicate acknowledgement events and a brief overcounting of usage charges.

**Chatbot:**

- The March 2026 morning spike was caused by a model-variant rollback during a canary deploy window that triggered upstream proxy retries and router-created transient duplicate deliveries, leading to duplicated metering records due to dedupe key omitting 'routing_event_id'. [1]

1. jira: SUP-99821: Unexpected overage alert and invoice spike after model-variant rollback (`dsid_af86e698f3a2445984e2c5b045455081#0002`)

2.09 s, $0.0031

**Judge:** not correct. The candidate answer provides a different root cause and mechanism for the spike, conflicting with the gold answer on key details like the cause (cache miss vs. model rollback) and the billing issue source. Facts: 2 of 5. Claims supported: 1 of 1.

## 18. In the recent recruiting email thread about an offer being sent for signature, what were the two proposed onboarding start dates (one earlier limited-access option and one later full start) mentioned due to immigration timing?

`qst_0188` · semantic

**Expected answer:** The thread proposed a provisional, limited-access start on Jan 4, 2027, and a full start on Jan 18, 2027 once relocation and work authorization are sorted.

**Chatbot:**

- Provisional start (remote) Jan 4, 2027 with paperwork in progress — limited access until sponsorship cleared; Full start Jan 18, 2027 once relocation and work authorization are sorted [1]

1. gmail: Offer & DocuSign: start-date options + visa/sponsorship question (`dsid_cf6a4a313c144536a3cfd09f6a9ee12a#0004`) ✓

2.14 s, $0.0031

**Judge:** correct. The candidate answer correctly identifies both proposed start dates (Jan 4, 2027 and Jan 18, 2027) with the same context of limited access and full start, matching the gold answer. Facts: 2 of 2. Claims supported: 1 of 1.

## 19. What are the immediate follow up actions for the mid market product analytics SaaS that wants cheaper and more consistent in app assistant responses and is planning a short trial on the shared service before moving to a private network isolated deployment?

`qst_0204` · semantic

**Expected answer:** The immediate follow-ups are to run a 2-week Hosted API POC using the OpenAI-compat shim and prompt parity test suite, while preparing a Dedicated pricing proposal with committed capacity and burst options. Concretely: Pillarhaven will upload the canonical prompt set and 2k sample chats to the POC sandbox; the SE will deliver the parity-run plan and baseline metrics by 2026-03-04; Redwood will send the Dedicated term sheet and committed tier options by 2026-03-10; and both sides will schedule the security QA kickoff with Pillarhaven infra for the week of 2026-03-08.

**Chatbot:**

- Finalize dedicated sizing and pricing; legal review of contract; schedule VPC peering window [1]

1. hubspot: Copperfield Nimbus Solutions (`dsid_8ca703d991844bd195b4b8fdc16040fd#0002`)

2.22 s, $0.0032

**Judge:** not correct. The candidate answer omits critical immediate actions from the gold answer, such as running the POC and preparing specific deliverables by set dates. Facts: 1 of 6. Claims supported: 1 of 1.

## 20. For a small B2B SaaS embedding a live chat helper inside their product that needs partial replies immediately while it fetches recent user-event context, what first-response-time target and concurrent-load threshold were set as the pass criteria for their short trial?

`qst_0209` · semantic

**Expected answer:** Their POC pass criteria called for consistent first-token (first response) latency under 250 ms while handling 50 concurrent small sessions.

**Chatbot:**

- first-token <1.5s 95th percentile for typical agent session (target 500ms median), sustain 50 concurrent agent sessions during peak test [1]

1. hubspot: Kestrel Helpdesk Systems (`dsid_c264b5d312534f44a97cce8b6eb104b6#0001`)

2.16 s, $0.0032

**Judge:** not correct. The candidate answer's first-token latency target of 500ms median and 95th percentile under 1.5s conflicts with the gold answer's requirement of under 250 ms, and the concurrent session threshold of 50 matches but the description differs. Facts: 1 of 2. Claims supported: 1 of 1.

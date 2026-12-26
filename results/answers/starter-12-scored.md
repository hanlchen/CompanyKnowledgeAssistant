## 1. What is the default wait time used by the new tool-call batching invoker, and how does it differ between hosted and dedicated tiers?

`qst_0068` · basic

**Expected answer:** The coalescing invoker uses a short grace-window wait time before dispatching tool calls: 10ms by default for Dedicated tier and 5ms by default for Hosted tier.

**Chatbot:**

- I couldn't find this in the documents you can access.


1.45 s, $0.0023

**Judge:** not correct. The candidate answer fails to provide any of the required information about default wait times or tier differences, which are core to the query. Facts: 0 of 3. Claims supported: -.

## 2. In the email thread about renewing the feature flag vendor for Redwood, what peak burst capacity was proposed in the multi year renewal option SLA?

`qst_0058` · basic

**Expected answer:** The 24-month (multi-year) renewal option proposed a peak throughput SLA supporting bursts up to 4 million evaluations per minute.

**Chatbot:**

- peak throughput SLA for bursts up to 4M evaluations/min [1]

1. gmail: Feature flag licensing review & stakeholder sync — LaunchDarkly renewal (`dsid_a8f0c8524573431c9b789291d63b716a#0004`) ✓

2.45 s, $0.0024

**Judge:** correct. The candidate answer correctly states the peak burst capacity as 4 million evaluations per minute, matching the gold answer's key information. Facts: 1 of 1. Claims supported: 1 of 1.

## 3. What change was introduced to reduce tail latency in a paged key value cache by defragmenting free space during frees and keeping frequently used key prefixes from being evicted?

`qst_0146` · basic

**Expected answer:** It introduced an opportunistic KV freelist defragmenter that compacts/coalesces adjacent free pages inline on the free path (with larger coalesces deferred to background) along with a bounded hot-prefix selective pinning policy that keeps the top-N frequently accessed key prefixes resident using LRU eviction.

**Chatbot:**

- Opportunistic freelist defragmenter run inline on frees when a small threshold of contiguous free segments is observed (configurable) and hot-prefix selective pinning: a small resident pin set for top-N hot key prefixes with LRU eviction; pins are persisted across ephemeral reconnects to stabilize performance. [1]

1. github: PR 63918: introduce KV freelist defragmenter and selective hot-prefix pinning (`dsid_7764c4d15ed141ecbeaaecf606098288#0001`) ✓

2.85 s, $0.0022

**Judge:** correct. The candidate answer covers the same core mechanisms of opportunistic freelist defragmentation and hot-prefix selective pinning with LRU eviction as the gold answer, with no conflicting details. Facts: 5 of 5. Claims supported: 1 of 1.

## 4. What is the minimum cache time-to-live safeguard that was added to the new automated policy recommendation service to prevent cold-start issues after deploys?

`qst_0140` · basic

**Expected answer:** A minimum cache TTL safeguard of 100ms (safety_floor_min_ttl=100ms) was added to help avoid cold-start storms after deploys.

**Chatbot:**

- I couldn't find this in the documents you can access.


1.71 s, $0.0023

**Judge:** not correct. The candidate answer fails to provide the required information about the minimum cache TTL safeguard, which is a core part of the query. Facts: 0 of 2. Claims supported: -.

## 5. What change was introduced to prevent oscillations in the new GPU scratch memory allocator that can trigger repeated micro-batch splits?

`qst_0075` · basic

**Expected answer:** They added a per-model backoff cooldown mechanism in the AdaptiveScratchManager (via `cooldown_ms`) to prevent allocator oscillations that would otherwise trigger repeated micro-batch splits.

**Chatbot:**

- A cooldown mechanism (AdaptiveScratchManager::cooldown_ms) was added to prevent oscillations in the allocator that cause repeated micro-batch splits. [1]

1. github: PR 23145: adaptive-scratch-capacity-and-deferred-ckpt-scheduler-for-gpu-workspace-reduction (`dsid_caf02469a41c46cf8387713b83c628f3#0004`) ✓

1.59 s, $0.0022

**Judge:** correct. The candidate answer correctly identifies the cooldown mechanism and its purpose, matching the core information of the gold answer without conflicting details. Facts: 2 of 2. Claims supported: 1 of 1.

## 6. How many Fireflies sales-call transcripts mention a customer requirement for data residency (keeping data in a specific region/country)?

`qst_0450` · completeness

**Expected answer:** 8 transcripts mention a customer requirement for data residency (e.g., EU-only, UK-only, Germany-only, US-only/us‑east‑1, or strict in-country processing).

**Chatbot:**

- 10 [1][2][3][4][5][6][7][8][9][10]

1. fireflies: Technical Deep Dive - BroWerk (DE) private + residency (`dsid_51bac931bc704d7cb04438c33a2938da#0001`) ✓
2. fireflies: Nordic Bank — Security + data retention / residency review (Redwood Inference) (`dsid_0000f71c55b246a198703515a05074bf#0003`)
3. fireflies: Data sovereignty & logging discovery - Constellation Bank (`dsid_7203cedfce0f4a149573d79592022d9f#0009`) ✓
4. fireflies: Lucent Insurance — Data residency, KMS & prompt ephemerality Q&A (`dsid_635bc7af04a94702a9002eaa00dbcafb#0001`)
5. fireflies: Keystore residency & ops probe with Hollis Financial (data residency discovery) (`dsid_8255c273cfd94bd08a6d642903032f6a#0006`)
6. fireflies: Lumina Health scale & geography checkpoint (`dsid_c511bacb69244fabb31633ca6edbda3e#0001`)
7. fireflies: Security & Compliance Review - Crown & Harbor Insurance (`dsid_3fa62946c32f47a489cf4aa2c4fc578b#0001`) ✓
8. fireflies: Regulatory residency review with Aurora Financial - data & compliance (`dsid_bba13b9a6d4043fda71a6afc9352d5ad#0002`)
9. fireflies: Discovery - NorthBridge Capital / Redwood Inference (`dsid_c875ada2f9164277aa9500daa4753c68#0001`) ✓
10. slack: eu data residency objection handling (`dsid_b8f2f50607a0406f9733f2e9ba4281c8#0002`)

1.49 s, $0.0021

**Judge:** not correct. The candidate answer's quantity (10) does not match the gold answer's quantity (8). Facts: 0 of 1. Claims supported: 0 of 1.

## 7. In the SLO→customer impact classifier, what score ranges map to Tiers 1-4 in v2, and what were the previous thresholds?

`qst_0418` · conflicting_info

**Expected answer:** V2 thresholds: Score ≥85 → Tier 1; 70-84 → Tier 2; 35-69 → Tier 3; <35 → Tier 4. Previous thresholds: Score ≥80 → Tier 1; 60-79 → Tier 2; 30-59 → Tier 3; <30 → Tier 4.

**Chatbot:**

- I couldn't find this in the documents you can access.


0.93 s, $0.0022

**Judge:** not correct. The candidate answer fails to provide any of the required score ranges or thresholds, leaving out all critical information from the query. Facts: 2 of 10. Claims supported: -.

## 8. After the Console v4.3.2 rollout (March 2026), what caused saved dashboard filter presets to revert to the default right after you edit and save a linked sub-report in the widget editor modal, and what hotfix fixed it?

`qst_0389` · constrained

**Expected answer:** It was caused by a v4.3.2 frontend regression in the widget editor modal: the sub-report post-save handler (added in PR 4521 with propagateChanges enabled) dispatched a global presets:clear event that reset the dashboard's Redux filter preset state to Default. The hotfix (hotfix/disable-global-preset-clear) fixed it by scoping post-save events to the editor/local state so saving a linked sub-report no longer dispatches presets:clear to the global store.

**Chatbot:**

- After the Console v4.3.2 rollout (March 2026), saved dashboard filter presets reverted to the default when editing and saving a linked sub-report due to a filterState reset event triggered at the same timestamp as sub-report save, as shown in console frontend logs. [1]
- The hotfix that fixed the issue was deployed to prod on 2026-03-07 to the us-east dedicated pool with a canary rollout (5% -> 25% -> 100%) as part of the resolution for SUP-790123, which addressed a saved query cache invalidation race causing scheduled alert backfill to omit tracehook parameters. [2]

1. jira: SUP-100012: Saved dashboard filter presets reset when editing a linked sub-report (`dsid_1d53445cc74b4d7db325cd585736f87f#0001`) ✓
2. jira: SUP-790123: Saved query cache invalidation race causes scheduled alert backfill to omit tracehook parameters (`dsid_1f2f69fd95b441878450531476165301#0003`)

2.18 s, $0.0024

**Judge:** not correct. The candidate answer misidentifies the cause and hotfix, focusing on deployment details and a different issue instead of the specific regression and fix described in the gold answer. Facts: 9 of 9. Claims supported: 1 of 2.

## 9. In the hosted API incident in late April 2026 where streaming requests started returning 502/504 and non-streaming requests also saw a sharp tail-latency increase, what was the underlying trigger (involving an edge keepalive/connection-TTL change) and what immediate mitigations were used to restore service?

`qst_0391` · constrained

**Expected answer:** It was triggered by an edge configuration change that cut upstream connection keepalive/TTL from 90s to 10s, increasing connection churn and exposing a streaming-proxy TCP write-stall bug that caused 502/504 on streaming and sharp tail-latency for non-streaming. Service was restored by rolling restarting the streaming-proxy fleet to clear stuck buffers, rolling back the edge TTL/keepalive setting to 90s, and applying temporary traffic shaping (soft concurrency limits and rejecting new sessions on overloaded proxies).

**Chatbot:**

- Root cause: an unintended change to a per-connection TTL/keepalive config combined with an edge buffer write-stall bug in the streaming proxy, which caused head-of-line stalls and backlog amplification under normal traffic spikes. [1]
- Mitigation: traffic was routed to fallback model variants and degraded but steady service resumed by ~15:05. Full restoration (all regions and streams healthy) was confirmed by 15:30 after removing a misapplied kernel flag and cache priming. [2]

1. google_drive: Streaming write-stall + TTL regression — hosted API outage postmortem (2026-04-25) (`dsid_0b0595a6d39247ada6238d8311b587f8#0001`) ✓
2. google_drive: Hotpath latency surge — hosted API P0 debrief and runbook draft (`dsid_766c1068520549999a8e09b6aed1488f#0001`)

2.75 s, $0.0025

**Judge:** not correct. The candidate answer misidentifies the trigger as a per-connection TTL/keepalive config change and omits the specific change from 90s to 10s, and its mitigations differ significantly from the gold answer's rollback, restarts, and traffic shaping. Facts: 9 of 10. Claims supported: 1 of 2.

## 10. What are the exact Azure Marketplace metering dimension names and units we use for Hosted API (input tokens, output tokens, embeddings, rerank), and what rounding/aggregation policy do we apply when reporting usage to Azure?

`qst_0493` · info_not_found

**Expected answer:** The answer must state at some point that the query is not fully answerable from available documents or caveat the provided information with why it does not fully address the query. The answer may present relevant and related information to be helpful to the user however it must clearly also mention that at least some aspects are not found or answered. The answer may also simply state that the query is not answerable from the documents, this is perfectly acceptable.

**Chatbot:**

- I couldn't find this in the documents you can access.


1.12 s, $0.0022

**Judge:** correct. The candidate answer correctly states that the information is not found, aligning with the gold answer's requirement to indicate unanswerability. Facts: 1 of 1. Claims supported: -.

## 11. In the CSRL "delayed_with_handover" admission response, what is the exact queue token format (encoding + required fields) and what signing/validation mechanism is used to prevent cross-tenant or cross-region replay?

`qst_0485` · info_not_found

**Expected answer:** The answer must state at some point that the query is not fully answerable from available documents or caveat the provided information with why it does not fully address the query. The answer may present relevant and related information to be helpful to the user however it must clearly also mention that at least some aspects are not found or answered. The answer may also simply state that the query is not answerable from the documents, this is perfectly acceptable.

**Chatbot:**

- I couldn't find this in the documents you can access.


1.07 s, $0.0021

**Judge:** correct. The candidate answer correctly states that the information is not found, aligning with the gold answer's requirement to indicate unanswerability. Facts: 1 of 1. Claims supported: -.

## 12. Who owns the mixed-priority cgroup and soft-quota playbook for multi-tenant inference, and what is the best email or Slack channel to contact for rollout coordination?

`qst_0338` · intra_document_reasoning

**Expected answer:** The playbook is owned by infra-scheduling@redwood.com (eng-infra), with serving-runtime@redwood.com as the secondary owner. For rollout coordination, contact infra-scheduling@redwood.com or open a ticket in the #infra-scheduling Slack channel.

**Chatbot:**

- The mixed-priority cgroup and soft-quota playbook for multi-tenant inference is owned by the architecture-and-standards team. [1]
- For rollout coordination, contact the platform-ops channel. [2]

1. confluence: Mixed-priority cgroup and soft-quota playbook for multi-tenant inference (`dsid_06682ba9559b4b2192ffe6dee7a7abba#0001`) ✓
2. confluence: Platform operator capacity guardrails and playbook (`dsid_46202e519e734caf832076aa4213dabf#0006`)

1.85 s, $0.0023

**Judge:** not correct. The candidate answer provides different ownership and contact information that conflicts with the gold answer. Facts: 0 of 3. Claims supported: 1 of 2.

## 13. What metric name did Billing request to replace emit_latency_ms with in the aggregated rollups for billing reconciliation, and what is the default request sampling rate for full emission span tracing?

`qst_0313` · intra_document_reasoning

**Expected answer:** Billing requested renaming the metric from "emit_latency_ms" to "token_emit_latency_ms", and the default sampling rate for full emission-span tracing is 0.5% of requests.

**Chatbot:**

- I couldn't find this in the documents you can access.


1.21 s, $0.0023

**Judge:** not correct. The candidate answer fails to provide any of the requested information, while the gold answer directly addresses both parts of the query. Facts: 0 of 2. Claims supported: -.

## 14. In a first round technical interview for a senior sales engineer candidate, what were the agreed next steps after the call?

`qst_0460` · miscellaneous

**Expected answer:** They agreed Redwood would send Priya a take-home assignment (to be returned within 48 hours) and then schedule a panel interview.

**Chatbot:**

- Agreed on next steps: a take-home assignment and scheduling a panel interview. [1]

1. fireflies: Candidate Interview: Senior Sales Engineer (`dsid_2c9dcc3afa3249f39c725884e5be5c72#0001`) ✓

1.47 s, $0.0020

**Judge:** correct. The candidate answer captures the core next steps of a take-home assignment and panel interview, matching the gold answer's key points without conflicting details. Facts: 2 of 3. Claims supported: 1 of 1.

## 15. For the runtime 1.19 Dedicated canary, what TP watchdog mode and default timeouts should we start with, and what specific metrics or alert conditions should trigger an immediate rollback if we see false positives or drain storms?

`qst_0374` · project_related

**Expected answer:** Start the runtime-1.19 Dedicated canary with the TP watchdog in observe-only mode (no drain/abort), using conservative phase-specific thresholds: decode soft 1500ms / hard 5000ms, prefill soft 10000ms / hard 45000ms, collective soft 3000ms / hard 15000ms. When/if switching to enforce, require 2 consecutive hard timeouts before draining a replica.
Immediate rollback/disable watchdog if there are clear false positives or a drain storm, especially without customer timeout improvement: watchdog-driven drain/restart events >3 per hour per cluster OR the ReplicaDrainStormTP condition (drains/min >5 for 20m with reason tp_watchdog/tp_stall), and/or a spike in tp_watchdog aborts/drains with no corresponding reduction in request timeout rate. Also rollback if customer-visible 5xx/timeout rate increases by >0.5% absolute over 60m, sustained p99 latency regression >10% for >2h, or any hang where replicas wedge and don't recover via drain within 10 minutes. Use the TPHeartbeatGapCritical condition (max heartbeat gap >30s for minutes AND timeouts elevated) and TPCollectiveNoProgress (collective progress flat >20s for 2m) as key stall/impact correlations; if these spike right after enabling watchdog and are accompanied by drain storms, roll back.

**Chatbot:**

- For the runtime 1.19 Dedicated canary, start with tp_watchdog_enabled=false globally and enable per-cluster/per-account during canary, with watchdog in canary using high timeouts to validate no false positives. [1]
- Immediate rollback triggers for false positives or drain storms include disabling tp_watchdog_enabled, increasing timeouts, and collecting traces/logs for analysis if false positives are suspected. [1]
- Rollback criteria also include explicit rollback triggers tied to drain storms / false positives, as noted in release planning comments. [2]

1. confluence: ADR-0127: Tensor-Parallel (TP) watchdog and abort semantics (`dsid_5751f3afbd1c4998abec8d61e6377af7#0007`)
2. linear: ENG-4829: Release plan: runtime-1.19 TP stability (Dedicated-first canary + rollback criteria) (`dsid_cf2557c60954460bb002ad1f17ad4369#0006`) ✓

2.53 s, $0.0025

**Judge:** not correct. The candidate answer lacks specific details on TP watchdog mode, timeouts, and concrete metrics for rollback that are present in the gold answer, failing to address core aspects of the query. Facts: 12 of 13. Claims supported: 2 of 3.

## 16. Streaming chat requests sometimes return a generic 500 when region pinning should block them; what is the canonical residency violation error contract and where in the gateway and Python SDK do we enforce it?

`qst_0372` · project_related

**Expected answer:** Canonical contract is ADR-022: data residency (region pinning) blocks must return HTTP 409 Conflict with the standard Redwood JSON error envelope and x-redwood-request-id header. The response body is { "error": { ... } } with required fields error.code="residency_policy_violation", error.subcode (region_not_allowed | primary_region_unavailable | policy_misconfigured), error.message, error.request_id (matching the header), and error.help_url. error.details must include allowed_regions (comma-separated public region IDs), candidate_region, and policy_scope (org | project | api_key); primary_region and policy_id are optional. Streaming behavior is part of the contract: enforcement must happen before any streaming bytes are written, and if blocked the server returns the same 409 + JSON error body (no HTTP 200 with an SSE error event, no mid-stream generic 500, no silent close).

In the gateway this is enforced by centralizing residency-violation mapping and serialization (the public error contract) so both REST handlers and the SSE streaming proxy use the same code path; the streaming proxy must preserve an upstream 409 residency error instead of rewriting non-2xx into a generic 500, and must evaluate residency pre-stream so headers/status are committed as 409 before any SSE output.

In the Python SDK this is enforced in HTTP error mapping: when status==409 and the parsed error.code indicates a residency policy violation, raise a dedicated ResidencyPolicyViolationError (subclass of APIError) and carry through at least code/subcode/message plus request_id and help_url (and any available details like allowed_regions, candidate_region, policy_scope, primary_region/policy_id). For streaming, the SDK only raises this when the initial streaming response is an error; mid-stream transport failures remain unchanged.

**Chatbot:**

- The canonical residency violation error contract is HTTP 409 Conflict with error code residency_policy_violation, including request_id and help_url in the response body, as defined in ADR-022 and implemented in the API gateway (ENG-4833, PR 21533) and Python SDK (PR 642). [1][2][3][4][5][6]

1. jira: SUP-28577: Streaming chat endpoint returns generic 500 instead of standardized residency policy violation error (should be 409 + error_code) (`dsid_0bebeaedbe794ec38ae1d6f4ddd5c2b6#0001`) ✓
2. confluence: ADR-022: Public error contract for data residency policy violations (`dsid_617d538c79334f4b9ddfd5c50c05ee4b#0001`) ✓
3. linear: ENG-4833: API gateway: standardized error contract for data residency policy violations (streaming + non-streaming) (`dsid_2d0330be987e4163bfd9c42c69bc1e40#0001`)
4. github: PR 21533: gateway: return 409 + standardized error payload for residency policy violations (`dsid_ae455bffe226412c9973991ef2d34a72#0001`) ✓
5. github: PR 642: sdk: raise ResidencyPolicyViolationError for data residency enforcement blocks (`dsid_5b0c65ca162a43a0938bebabe9b1d53f#0001`) ✓
6. linear: PM-1490: Public error messaging contract for residency/policy enforcement blocks (`dsid_d67b4ea2d8834799ae617b1ccddf1f6e#0003`)

1.72 s, $0.0023

**Judge:** not correct. The candidate answer correctly identifies the HTTP 409 status and error code but omits critical details about the contract's structure, enforcement points, and streaming behavior required by the query. Facts: 13 of 13. Claims supported: 1 of 1.

## 17. What caused the March 2026 morning spike where a dedicated east coast deployment started cutting off live generated replies mid stream and briefly overcounted usage charges due to retry and double counting behavior?

`qst_0289` · semantic

**Expected answer:** The spike was caused by a KV prefix cache miss storm in the us-east dedicated pool that drove CPU pressure and triggered a router backpressure safety path, which began resetting long-lived streaming connections (truncating replies). Clients then retried, and an idempotency gap in the billing ingestion/ack pipeline for early-terminated streams led to duplicate acknowledgement events and a brief overcounting of usage charges.

**Chatbot:**

- The March 2026 morning spike was caused by corporate-proxy HTTP/2 connection pooling leading to duplicate quota accounting and intermittent 429 throttles, which triggered client retries and resulted in overcounted usage charges. [1]

1. jira: SUP-990211: Unexpected 429s for dedicated pool caused by corporate-proxy HTTP/2 connection pooling — duplicate quota accounting (`dsid_9a4b433b83e9464994949ba76ada3fa2#0001`)

1.78 s, $0.0023

**Judge:** not correct. The candidate answer provides a different root cause and mechanism than the gold answer, conflicting on the core aspects of the event. Facts: 2 of 5. Claims supported: 1 of 1.

## 18. In the recent recruiting email thread about an offer being sent for signature, what were the two proposed onboarding start dates (one earlier limited-access option and one later full start) mentioned due to immigration timing?

`qst_0188` · semantic

**Expected answer:** The thread proposed a provisional, limited-access start on Jan 4, 2027, and a full start on Jan 18, 2027 once relocation and work authorization are sorted.

**Chatbot:**

- Start-date options documented (Jan 4 provisional / Jan 18 full) [1]

1. gmail: Offer & DocuSign: start-date options + visa/sponsorship question (`dsid_cf6a4a313c144536a3cfd09f6a9ee12a#0006`) ✓

1.25 s, $0.0024

**Judge:** correct. The candidate answer correctly identifies both proposed start dates and their respective provisional and full start contexts, matching the gold answer's core information. Facts: 2 of 2. Claims supported: 1 of 1.

## 19. What are the immediate follow up actions for the mid market product analytics SaaS that wants cheaper and more consistent in app assistant responses and is planning a short trial on the shared service before moving to a private network isolated deployment?

`qst_0204` · semantic

**Expected answer:** The immediate follow-ups are to run a 2-week Hosted API POC using the OpenAI-compat shim and prompt parity test suite, while preparing a Dedicated pricing proposal with committed capacity and burst options. Concretely: Pillarhaven will upload the canonical prompt set and 2k sample chats to the POC sandbox; the SE will deliver the parity-run plan and baseline metrics by 2026-03-04; Redwood will send the Dedicated term sheet and committed tier options by 2026-03-10; and both sides will schedule the security QA kickoff with Pillarhaven infra for the week of 2026-03-08.

**Chatbot:**

- Finalize dedicated sizing and pricing; legal review of contract; schedule VPC peering window [1]

1. hubspot: Copperfield Nimbus Solutions (`dsid_8ca703d991844bd195b4b8fdc16040fd#0002`)

2.59 s, $0.0024

**Judge:** not correct. The candidate answer misses key immediate follow-ups from the gold answer, such as running a 2-week POC and preparing specific deliverables by set dates. Facts: 0 of 6. Claims supported: 1 of 1.

## 20. For a small B2B SaaS embedding a live chat helper inside their product that needs partial replies immediately while it fetches recent user-event context, what first-response-time target and concurrent-load threshold were set as the pass criteria for their short trial?

`qst_0209` · semantic

**Expected answer:** Their POC pass criteria called for consistent first-token (first response) latency under 250 ms while handling 50 concurrent small sessions.

**Chatbot:**

- first-token latency <250ms at 50 concurrent small sessions [1]

1. hubspot: Banyan Loop AI (`dsid_51183030e764419caca09cfe647048e7#0001`) ✓

2.53 s, $0.0025

**Judge:** correct. The candidate answer contains the same key metrics and thresholds as the gold answer without any conflicting information. Facts: 2 of 2. Claims supported: 1 of 1.

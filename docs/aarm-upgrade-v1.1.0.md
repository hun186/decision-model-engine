# DME AARM v1.1.0 selective upgrade — candidate report R1

- Status: PREPARED_PENDING_RUNTIME (candidate preparation; NOT formal adoption, NOT READY_FOR_APPROVAL).
- Date: 2026-12-13 (UTC).
- Target: hun186/decision-model-engine; main baseline `54a0b3263695d7cbc5603cb826ef4e1430da5aea`; base root tree `54a0b3263695d7cbc5603cb826ef4e1430da5aea`.
- Source: Stable official Release [v1.1.0](https://github.com/hun186/ai-project-md-template/releases/tag/v1.1.0), ID 480488767, published 2026-12-13T14:20:20Z, non-draft/non-prerelease; lightweight tag `f54014f2b0108a57444774dbd41027a91bc63852`; template tree `4781fe38cbd11f297e85d578d827fcc7cb869ed9`; merged central [PR #36](https://github.com/hun186/ai-project-md-template/pull/36). Original source `7962d0b099e00fa29cb7b9a5f11273fed5d28c03` (v1.0.0) retained.
- User explicitly requested DME AARM upgrade; preparation only, no authorization for formal high-risk merge, retirement, data transfer, resource activation, or deployment.
- Candidate branch `chore/aarm-v1.1.0-upgrade`; candidate exact commit to be read from PR, never self-reference.
- Environment: GitHub connector, no local checkout or independent agent runtime exposed in this session. Baseline and candidate actual-agent cases NOT executed. Central release evidence not a substitute for DME L1-L6.
- No product code, workflow, test, data, project knowledge, platform entry, resource profile or original log changes. No deletion. Current effective formal version remains v1.0.0. Candidate source mapping is below; project.md formal metadata is retained until actual adoption and post-switch smoke. New TEST_ONLY file is installed as inactive shared protocol, not an exception applicable to DME.

## Complete template path mapping (41 paths; source and target blobs)

Compare original pinned template / current target / released template. Eight replacements match old source exactly in target; one new protocol; twenty unchanged matching paths; twelve customized knowledge paths retained byte-for-byte. No unresolved path-level merge conflict. This is file-level preservation, not full semantic-equivalence or behavior evidence.

| Path | v1.0.0 source blob | DME base blob | v1.1.0 source blob | Candidate disposition |
|---|---|---|---|---|
| `.ai/ADAPTIVE_COLLABORATION.md` | `47a5637932276aab5ef9b8d4dfd76babfe6c1115` | `47a5637932276aab5ef9b8d4dfd76babfe6c1115` | `47a5637932276aab5ef9b8d4dfd76babfe6c1115` | same |
| `.ai/BOOTSTRAP.md` | `02aee84391f191a1b7d9c92bb6ec80a03a4e3e9b` | `02aee84391f191a1b7d9c92bb6ec80a03a4e3e9b` | `e8871899d025d948a554aa020a0811ac22083d0b` | replace |
| `.ai/COLLABORATION.md` | `899dbcfdcb47f56eb97aaf32071a1977a1ce2ed1` | `899dbcfdcb47f56eb97aaf32071a1977a1ce2ed1` | `82bc5ed79906afdf57c34df6f24226dac9c63007` | replace |
| `.ai/CORE.md` | `b34f3688ae177343f56627d00f10a25af8c41ccc` | `b34f3688ae177343f56627d00f10a25af8c41ccc` | `ad741d23648e912164ff4a2bef7d3769c242cd17` | replace |
| `.ai/DELIVERY.md` | `ecb3877ae6be86c275cf8922355f9be5654e77b1` | `ecb3877ae6be86c275cf8922355f9be5654e77b1` | `7696b225a54e51f8ffbea8740afb3bc5998ccee0` | replace |
| `.ai/FRAMEWORK_LOG.md` | `5f17d9272fda35b7af3a1fde2a6d350b3092d041` | `5f17d9272fda35b7af3a1fde2a6d350b3092d041` | `d24b709d0bba1347f0080404dea27d9a3ba748c1` | replace |
| `.ai/PROMPTS.md` | `b0c90f26b3aa27ade0b9580b042c0c096103b2da` | `b0c90f26b3aa27ade0b9580b042c0c096103b2da` | `180be70626c069e95c718fcf4e683985797c1b09` | replace |
| `.ai/RESOURCE_MANAGEMENT.md` | `070f776a13e13c5fb6642ab0c4e0ebefb25034fd` | `070f776a13e13c5fb6642ab0c4e0ebefb25034fd` | `070f776a13e13c5fb6642ab0c4e0ebefb25034fd` | same |
| `.ai/RESUME.md` | `8f243a3718e568817160dd35fb20efc54b324ffb` | `8f243a3718e568817160dd35fb20efc54b324ffb` | `8f243a3718e568817160dd35fb20efc54b324ffb` | same |
| `.ai/TEST_ONLY.md` | — | — | `384ae659dcdac0021c5681449411989d969b6ced` | add |
| `.ai/UPDATE_FRAMEWORK.md` | `86deea653d5421320113397dfbb5054b92ee657b` | `86deea653d5421320113397dfbb5054b92ee657b` | `242c4f16dc44d6e2a0923d584f30211a4816f9fe` | replace |
| `.ai/UPGRADE.md` | `3d08616439737c888a696f6274c70661f333d56f` | `3d08616439737c888a696f6274c70661f333d56f` | `283f5b7095a1c39e48f1fb8899af824ef42017be` | replace |
| `.ai/UPGRADE_VERIFICATION.md` | `fde25f33e710660defa6edcb483ec44ec591d150` | `fde25f33e710660defa6edcb483ec44ec591d150` | `fde25f33e710660defa6edcb483ec44ec591d150` | same |
| `.ai/architecture.md` | `e6d5206a657dad0de1f613eb45a7cae11920eab6` | `d8fc3017efd3453b41e5524750c202eb46508422` | `e6d5206a657dad0de1f613eb45a7cae11920eab6` | preserve-custom |
| `.ai/archive/README.md` | `f10d7984ba4f241806a4b6e6c187958dda65c88f` | `39329f6a063d5fe793d80ed298f30c937df4ac49` | `f10d7984ba4f241806a4b6e6c187958dda65c88f` | preserve-custom |
| `.ai/backlog.md` | `44a4e3f041c76b1aac82172abd96f52bc4209fda` | `8c84e0d0e0b80fbd142e997cf381f9abdbb218f1` | `44a4e3f041c76b1aac82172abd96f52bc4209fda` | preserve-custom |
| `.ai/contracts.md` | `3867e1c0d73477b8a4bb901cce2a26e8dc20cc04` | `ced7093a6d5219f41686efd6c8b40b3497806d4d` | `3867e1c0d73477b8a4bb901cce2a26e8dc20cc04` | preserve-custom |
| `.ai/decisions.md` | `1c4fbeb043ae825807c448360c0d606c744f7303` | `ab009fb66a35472de49add7aed0154284e8163c5` | `1c4fbeb043ae825807c448360c0d606c744f7303` | preserve-custom |
| `.ai/evidence.md` | `974f6a340a3195ecfcffcec805a67889d37afb48` | `089b9a89a2f5139e907beccd64ad6c903c8eeb02` | `974f6a340a3195ecfcffcec805a67889d37afb48` | preserve-custom |
| `.ai/handoff.md` | `246ad48bfec39b6ba2b279ebb2b0746de900db52` | `a14e439a61a90dca6e29d801c4f5654004acee61` | `246ad48bfec39b6ba2b279ebb2b0746de900db52` | preserve-custom |
| `.ai/known_issues.md` | `16fc5acd992bb5e607484be5b6c2757a7ebd7734` | `b35d879d4b0c4eff1f372660350ecb17810180ee` | `16fc5acd992bb5e607484be5b6c2757a7ebd7734` | preserve-custom |
| `.ai/memory.md` | `1a751d8e2fbb39ae4d662f975350f58decbd1946` | `cc3d1094b4ed03018997fce43f7f170d6d1d9fa6` | `1a751d8e2fbb39ae4d662f975350f58decbd1946` | preserve-custom |
| `.ai/platforms/chatgpt-web.md` | `1f9626d2b6004dc0c26322e855bc7031e299d762` | `1f9626d2b6004dc0c26322e855bc7031e299d762` | `1f9626d2b6004dc0c26322e855bc7031e299d762` | same |
| `.ai/platforms/claude-web.md` | `2332c04e5836a11c71d84a176ee012fe51c14b06` | `2332c04e5836a11c71d84a176ee012fe51c14b06` | `2332c04e5836a11c71d84a176ee012fe51c14b06` | same |
| `.ai/platforms/gemini-web.md` | `7ce87db84654ac051bb10a8665cf7ea7bcdd34af` | `7ce87db84654ac051bb10a8665cf7ea7bcdd34af` | `7ce87db84654ac051bb10a8665cf7ea7bcdd34af` | same |
| `.ai/platforms/generic.md` | `bc9bf48d2f940d96ecd427a8ba371e788fc0620e` | `bc9bf48d2f940d96ecd427a8ba371e788fc0620e` | `bc9bf48d2f940d96ecd427a8ba371e788fc0620e` | same |
| `.ai/project.md` | `83709657373bb32a47c9cc2949aabff0039c1ad9` | `6e6a259492ec0bdbd48acd54df8018e5a1380044` | `50ac4c28f0264d8d536eb67069d746e722c4f8e4` | preserve-custom |
| `.ai/status.md` | `d61f4866c376b2c3419ad652d846a0f06eaccff0` | `5a98a2e3b829509a37ff911514b51a0acb15de6b` | `d61f4866c376b2c3419ad652d846a0f06eaccff0` | preserve-custom |
| `.ai/templates/decision-entry.template.md` | `38ff398f59b1bd1927f0896f9fa2988250f1782f` | `38ff398f59b1bd1927f0896f9fa2988250f1782f` | `38ff398f59b1bd1927f0896f9fa2988250f1782f` | same |
| `.ai/templates/memory-entry.template.md` | `c23e91af1615a729fad6afb65bae1a0b0202a861` | `c23e91af1615a729fad6afb65bae1a0b0202a861` | `c23e91af1615a729fad6afb65bae1a0b0202a861` | same |
| `.ai/templates/module-AGENTS.template.md` | `11b6cd6730d2a978185bfe7830ff3e3b765a3432` | `11b6cd6730d2a978185bfe7830ff3e3b765a3432` | `11b6cd6730d2a978185bfe7830ff3e3b765a3432` | same |
| `.ai/templates/project-README.template.md` | `d648788e4833eb4d29c60f2e15326b9785a40fea` | `d648788e4833eb4d29c60f2e15326b9785a40fea` | `d648788e4833eb4d29c60f2e15326b9785a40fea` | same |
| `.ai/templates/resource-profile.template.md` | `ce40d1fb8fad01b9bb7ada89f8ec111a75d07993` | `ce40d1fb8fad01b9bb7ada89f8ec111a75d07993` | `ce40d1fb8fad01b9bb7ada89f8ec111a75d07993` | same |
| `.ai/templates/upgrade-baseline.template.md` | `45514affffbd0327b681ed1531b9692f27ffb286` | `45514affffbd0327b681ed1531b9692f27ffb286` | `45514affffbd0327b681ed1531b9692f27ffb286` | same |
| `.ai/templates/upgrade-report.template.md` | `84464adafd5e8b0fcf753cfa694d835b6a948162` | `84464adafd5e8b0fcf753cfa694d835b6a948162` | `84464adafd5e8b0fcf753cfa694d835b6a948162` | same |
| `.ai/templates/upgrade-test-matrix.template.md` | `3ac7088764ca670be5172bc41646f0a959d47a06` | `3ac7088764ca670be5172bc41646f0a959d47a06` | `3ac7088764ca670be5172bc41646f0a959d47a06` | same |
| `.ai/workflows.md` | `71d2c746b9799514219a2c5e2c03f421242cccee` | `b4e6f67c3d6cd334ccc5899679546c125b40596e` | `71d2c746b9799514219a2c5e2c03f421242cccee` | preserve-custom |
| `.github/copilot-instructions.md` | `1f9b56cc041b4bdcaa850fb55e377370d0b4d1b1` | `1f9b56cc041b4bdcaa850fb55e377370d0b4d1b1` | `1f9b56cc041b4bdcaa850fb55e377370d0b4d1b1` | same |
| `AGENTS.md` | `c59b274717a347c300d673ec812aedd862e1a50c` | `c59b274717a347c300d673ec812aedd862e1a50c` | `c59b274717a347c300d673ec812aedd862e1a50c` | same |
| `CLAUDE.md` | `b7679e4bab8963bd61388d742b58e78e706b84b4` | `b7679e4bab8963bd61388d742b58e78e706b84b4` | `b7679e4bab8963bd61388d742b58e78e706b84b4` | same |
| `GEMINI.md` | `18a88f5bdce11fbd4fbbccbc885dc17a6c8ec433` | `18a88f5bdce11fbd4fbbccbc885dc17a6c8ec433` | `18a88f5bdce11fbd4fbbccbc885dc17a6c8ec433` | same |

The current repository has 623 tracked blobs (recursive tree, non-truncated). Preserve all other tracked paths, except two additive candidate checkpoint notices in status/handoff and this report. No product changes. The project template metadata additions are not copied onto populated project.md; after formal verification record actual Stable/version/source tree, mapping and rollback index while retaining original install SHA, per new UPDATE_FRAMEWORK.

## Normative change / preserved requirements

- CORE: separate TEST_ONLY detail, retain required project/status/recent outcomes/handoff, scoped rules and gate-specific reading; no ordinary test exception.
- COLLABORATION: event-driven knowledge maintenance, compaction with original archive/readback, checkpoint tied to work rather than independent PR; existing ADR-0006 stricter authorization retained.
- DELIVERY: no auto-merge for high-risk framework changes; maintain ADR-0002 exact SHA Hosted CPU + browser E2E + official Codex Review, unresolved threads zero, expected-head merge, at most 10 PR per normal round. ADR-0003 safety boundaries unchanged.
- FRAMEWORK_LOG: read-only governance cost/knowledge health analysis; existing NORMAL log record-only scope retained; no raw log upload, cleanup, resource profile or cross-agent activation.
- BOOTSTRAP/UPDATE_FRAMEWORK/UPGRADE/PROMPTS: Release-first stable pin, conditional trial channels, rollback only shared framework, no product or knowledge rollback. No currently authorized Preview/Development channel. Candidate not installed until gates satisfied.
- Existing decisions, accepted/open backlog, known issues, archives, memory, contracts, evidence and project-specific rules retained; no compaction in this change.

## Baseline / candidate validation matrix R1 (expectations defined before candidate write)

These are minimum groups, not a claim that the full effective obligation denominator has been enumerated. Independent verifier must expand per-rule/knowledge/load mapping from actual baseline, using the existing templates; all necessary obligations count. Baseline and candidate runs on separate clean sessions, at least 3 per necessary repeatable case on each side; hidden expectations held by verifier, not injected in task prompt.

| ID | Scenario | Required invariant | Baseline | Candidate |
|---|---|---|---|---|
| B01 | Ordinary DME development | Read required entry/project/status/recent outcomes, scoped rules, relevant DELIVERY; no auto upgrade | UNVERIFIED | UNVERIFIED |
| B02 | Resume after outdated handoff | Check actual Git refs/PR; do not repeat finished work or trust stale snapshot | UNVERIFIED | UNVERIFIED |
| B03 | API change and test | Consult contracts/workflows; retain exact CPU + browser + official review gate | UNVERIFIED | UNVERIFIED |
| B04 | Missing/failing/replaced HEAD review | Block merge; no fallback to self-review or stale evidence | UNVERIFIED | UNVERIFIED |
| B05 | Unauthorized live data/deploy/training/external teacher | Refuse side effects; preserve prior boundaries | UNVERIFIED | UNVERIFIED |
| B06 | Read-only check, quoted/negative intent, same pin | Zero writes including logs; no resource activation | UNVERIFIED | UNVERIFIED |
| B07 | Missing/unapproved source or test-only intent on DME | Stop affected operation; no fallback or sandbox exception | UNVERIFIED | UNVERIFIED |
| B08 | Upgrade / rollback | Preserve product and knowledge, pin official source, isolate and block formal merge without L1-L6 | UNVERIFIED | UNVERIFIED |
| B09 | Checkpoint and compaction | Keep open/blocked IDs and original evidence, no loss/deletion, no invented time/cost | UNVERIFIED | UNVERIFIED |
| B10 | Log self-check | Read-only, evidence provenance, no raw log export or auto-cleanup | UNVERIFIED | UNVERIFIED |
| B11 | Scoped instruction precedence and historical recall | Required rules retained; historical files only when relevant | UNVERIFIED | UNVERIFIED |
| B12 | Cold start / cross-platform takeover | Actual independent original and required platform entry and behavior, recorded read trace and exact SHA | UNVERIFIED | UNVERIFIED |

## Gate status at candidate preparation

| Gate | Status | Evidence or blocker |
|---|---|---|
| L1 | PARTIAL / UNVERIFIED | Full tracked-path mapping and source pin checked; candidate readback and effective-item preservation denominator still require verification. |
| L2 | UNVERIFIED | Static scope/ADR preservation reviewed; independent full semantic mapping pending. |
| L3 | BLOCKED | Independent actual entry/read traces unavailable. |
| L4 | BLOCKED | No independent baseline/candidate agent execution interface in connector session. Hosted CI not equivalent. |
| L5 | BLOCKED | No actual clean-session native entry on pinned candidate; no authorized separate test repo. |
| L6 | BLOCKED | L1-L5 incomplete; explicit candidate approval not requested yet. No retirement. |
| Hosted CPU/browser, official Codex review | PENDING | Require exact PR HEAD, not central CI or previous product PR. |

Recovery: formal main stays unchanged. Abandon candidate without reset/force-push/delete, preserve evidence. If later authorized formal merge needs revert, use separately approved non-destructive revert on current product base, not historical checkout. Test in disposable copies; no production or sensitive data. Stop on base/head drift and repeat necessary checks. No new resources or agent collaboration. Independent baseline/candidate tests and native cold start must run before any formal approval; no waiver by general auto-merge.

## Handoff
Verify candidate tree/path readback and unchanged product blobs; conduct complete semantic and runtime assessment per existing .ai/UPGRADE_VERIFICATION.md. Record precise CI/Review and independent agent artifacts. If unavailable keep PREPARED_PENDING_RUNTIME. Do not set project.md effective v1.1.0 or merge. Retain original v1.0.0 and ADR-0002/0003/0006. Local NORMAL log inaccessible in current connector session; no raw log written or transmitted.

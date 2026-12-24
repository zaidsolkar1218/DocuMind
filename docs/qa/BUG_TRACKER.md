# Bug Tracker

| ID | Description | Severity | Root cause | Component | Fix / status | Regression |
|---|---|---|---|---|---|---|
| BUG-001 | Semantic search returned HTTP 500 when embeddings were unavailable. | HIGH | Provider `RuntimeError` occurred before the existing Chroma error handler. | Backend search/embeddings | Fixed by translating provider failure to `embedding_unavailable` HTTP 503. | 25 backend tests pass; live endpoint verified 503 |
| BUG-002 | AI/RAG/search could not execute in the initial backend image. | HIGH | Compose was built with `INSTALL_AI_DEPS=false`; `sentence-transformers` and `chromadb` were absent. | Backend image / AI runtime | Fixed by activating the AI-enabled build and validating local embeddings/Chroma/RAG. | 28 backend tests and live AI workflow pass |
| BUG-006 | RAG generation returned HTTP 500 with the configured Gemini model. | HIGH | Default `gemini-2.5-flash` was unavailable to the configured account; raw SDK exception escaped. | Gemini provider/configuration | Fixed model default to `gemini-3.5-flash-lite` and normalize provider failures to safe runtime errors. | Live RAG returned 200; failure-path test passes |
| BUG-007 | Browser document status remained `uploaded` after backend processing completed. | HIGH | Documents page refetched only once after upload and had no processing polling. | Frontend Documents page | Fixed with status-aware React Query polling; browser test now observes `completed` and Chat source availability. | Playwright 5/5 pass |
| BUG-003 | Document preview/download endpoint returns 501. | MEDIUM | `documents.py` explicitly marks preview as pending. | Backend document viewer | Open incomplete feature; implement only with a defined preview/download contract. | Not fixed; source-confirmed |
| BUG-004 | Dashboard metrics and several UI actions are placeholders. | LOW | Frontend pages contain explicit phase-placeholder copy and non-wired controls. | Frontend dashboard/library | Open product completeness item. | Browser test not available |
| BUG-005 | Backend production image does not contain pytest. | INFO | Runtime image installs runtime requirements only. | Docker/CI | Not changed; tests run from the development environment. Consider a separate CI/test image. | CI command should run outside runtime image |

# Phase 4 resolved findings

| ID | Severity | Finding | Resolution | Status |
|---|---|---|---|---|
| P4-001 | HIGH | Dashboard metrics were placeholders | Added authenticated dashboard summary endpoint and live cards | CLOSED |
| P4-002 | HIGH | Library search/filter controls were visual-only | Added query parameters and frontend query integration | CLOSED |
| P4-003 | HIGH | Document download returned 501 | Added owned local-storage `FileResponse` | CLOSED |
| P4-004 | MEDIUM | Document rows lacked details/delete/download actions | Added actions, confirmation and cache refresh | CLOSED |
| P4-005 | MEDIUM | Tablet library toolbar overflowed | Added tablet responsive wrapping rules | CLOSED |
| P4-006 | LOW | Full screen-reader audit incomplete | Requires dedicated assistive-technology pass | OPEN |
| P4-007 | MEDIUM | Browser PDF/DOCX lifecycle coverage incomplete | Requires generated browser fixtures and dedicated run | OPEN |

# Phase 5 findings

| ID | Severity | Finding | Resolution | Status |
|---|---|---|---|---|
| P5-001 | HIGH | Multi-page PDF chunks reused index zero per page, causing database IntegrityError and no vectors | Indexer now assigns a document-wide chunk sequence | CLOSED |
| P5-002 | MEDIUM | Processing status became completed before vector indexing finished | Status remains processing until indexing settles | CLOSED |
| P5-003 | MEDIUM | Several muted UI colors failed WCAG AA contrast | Updated shell/dashboard/chat contrast colors; axe scan passes | CLOSED |
| P5-004 | MEDIUM | Details dialog lacked focus placement, Escape close and focus return | Added dialog focus lifecycle and keyboard close behavior | CLOSED |
| P5-005 | LOW | Manual screen-reader verification unavailable | Documented as not tested; axe coverage added | OPEN |
| P5-006 | MEDIUM | Public-production hardening remains incomplete | Secret enforcement, Redis rate limiting, malware scanning and private data ports remain deployment work | OPEN |
| P5-007 | MEDIUM | Settings Appearance, Notifications and Privacy & security controls were inert | Added functional panels, persisted local preferences and real session/logout controls | CLOSED |
| P5-008 | MEDIUM | New workspace sidebar control was inert | Added a validated workspace profile dialog with persistence, Escape close and focus restoration. Current backend has no Workspace entity/API, so this remains a device-local profile rather than multi-tenant workspace isolation. | CLOSED |


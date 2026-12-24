# Test Cases

| ID | Feature | Scenario | Preconditions / steps | Expected | Actual | Status |
|---|---|---|---|---|---|---|
| TC-001 | Infrastructure | Compose services stable | Run `docker compose ps` and inspect state | Services running, no loop | Four services running; zero restarts | PASS |
| TC-002 | Database | Readiness | GET `/health/ready` | 200, database ok | 200, ready, database ok | PASS |
| TC-003 | Frontend | Root availability | GET `http://localhost:5173/` | 200 | 200 | PASS |
| TC-004 | Migrations | Startup migration | Inspect backend logs | Current migrations complete | 0001–0004 complete | PASS |
| TC-005 | Auth | Register valid user | POST valid synthetic payload | 201 and user/token | 201 | PASS |
| TC-006 | Auth | Duplicate email | Register same email twice | 409 | 409 | PASS |
| TC-007 | Auth | Valid login | POST valid credentials | 200 | 200 | PASS |
| TC-008 | Auth | Invalid/protected access | Bad token or no token on protected route | 401 | 401 | PASS |
| TC-009 | Auth | Current profile | GET `/auth/me` with token | 200, no password | 200, safe user response | PASS |
| TC-010 | Collections | Create/delete collection | Authenticated CRUD calls | 201/204 | 201/204 | PASS |
| TC-011 | Documents | TXT upload | Multipart synthetic TXT upload | 201 | 201 | PASS |
| TC-012 | Documents | Processing | Poll status after upload | Completed extraction | completed, 1 unit | PASS |
| TC-013 | Documents | List/detail/status | Authenticated GETs | 200 and persisted metadata | 200 | PASS |
| TC-014 | Documents | Duplicate content | Upload same content twice | 409 | Covered by automated tests | PASS |
| TC-015 | Authorization | Cross-user read | User B reads User A document | 404 | 404 | PASS |
| TC-016 | Authorization | Cross-user delete | User B deletes User A document | 404 | 404 | PASS |
| TC-017 | Documents | Owner delete | Owner deletes document | 204 and cleanup | 204 | PASS |
| TC-018 | Search | Missing embedding runtime | POST semantic search without optional package | Graceful 503 | Fixed; 503 `embedding_unavailable` | PASS |
| TC-019 | Search | Semantic retrieval | Synthetic document, embedding, Chroma query | Relevant result | 1 relevant result | PASS |
| TC-020 | RAG | Grounded answer/citations | Synthetic fact + configured Gemini | Answer with citations | 200, retrieved 1, citations 2 | PASS |
| TC-021 | AI | Missing API key | Provider unit path with no key | Controlled 503 path | Safe runtime error regression passes | PASS |
| TC-031 | AI | Vector store failure | Synthetic Chroma exception | Controlled 503 | `vector_search_unavailable` regression passes | PASS |
| TC-032 | Reliability | Chroma restart persistence | Index document, restart backend, query | Result survives restart | 1 result after restart | PASS |
| TC-033 | AI | Provider timeout/invalid credentials | Induce external provider fault | Controlled 503 without secret leakage | Not induced against live provider | NOT TESTED |
| TC-022 | UI | Type-check | `npm run lint` | No TS errors | Passed | PASS |
| TC-023 | UI | Production build | `npm run build` | Build succeeds | Passed | PASS |
| TC-024 | UI | Browser navigation/console | Automated browser | No errors, responsive views | Browser tool unavailable | NOT TESTED |
| TC-025 | Performance | Health latency | Ten local probes | Reasonable local response | 10–102 ms, avg 20.2 ms | PASS |
| TC-026 | Security | Password storage | Inspect implementation | Argon2/no plaintext | Argon2 implementation | PASS |
| TC-027 | Security | Upload path safety | Inspect filename/storage logic | No traversal/storage overwrite | Basename + generated filename | PASS |
| TC-028 | Security | CORS | Inspect middleware/config | Origin restricted | Configured frontend origin only | PASS |
| TC-029 | Formats | PDF/DOCX/office/image | Live uploads | Supported adapters work | Not run in this pass | NOT TESTED |
| TC-030 | Exports/research | Full workflows | Authenticated end-to-end calls | Completed artifacts | Not fully exercised | NOT TESTED |

## Phase 3 browser regression

See [E2E_TEST_CASES.md](E2E_TEST_CASES.md) for the complete Chromium browser matrix. The final Playwright run passed 5/5 tests.

# Phase 4 regression addendum

| ID | Feature | Scenario | Result |
|---|---|---|---|
| P4-T01 | Dashboard | Authenticated live metrics and recent uploads | PASS |
| P4-T02 | Library | Filename search, format/status filters and sorting | PASS |
| P4-T03 | Documents | Owned details, download and delete actions | PASS |
| P4-T04 | Security | Dashboard/download results remain user-scoped | PASS |
| P4-T05 | Responsive UI | Library at tablet/mobile widths without horizontal overflow | PASS |
| P4-T06 | Accessibility | Accessible action names, labels and details dialog | PASS |
| P4-T07 | Formats | Browser PDF/DOCX end-to-end lifecycle | NOT TESTED |

# Phase 5 regression addendum

| ID | Feature | Scenario | Result |
|---|---|---|---|
| P5-T01 | Accessibility | Axe scan of dashboard, library and chat | PASS |
| P5-T02 | Accessibility | Dialog focus, Escape close and focus return | PASS |
| P5-T03 | PDF | Multi-page upload, extraction, indexing, RAG, download integrity and delete | PASS |
| P5-T04 | DOCX | Headings, paragraphs, table, Unicode extraction/indexing, RAG, download and delete | PASS |
| P5-T05 | Validation | Empty, unsupported, corrupt PDF and corrupt DOCX uploads | PASS |
| P5-T06 | Security | Cross-user document/download/dashboard isolation | PASS |
| P5-T07 | Screen reader | Manual NVDA/VoiceOver/Narrator pass | NOT TESTED |

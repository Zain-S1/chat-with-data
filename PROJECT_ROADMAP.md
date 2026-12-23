# Chat with Data — Project Roadmap

## Project Scope

Build a containerized, AI-powered application that allows
users to query relational datasets using natural language.

### Supported datasets (MVP)

- [ ] Retail Analytics
- [ ] E-commerce Analytics
- [ ] HR Analytics

### Future capabilities

- [ ] Custom CSV uploads
- [ ] Custom Excel uploads
- [ ] Automatic metadata extraction
- [ ] Dynamic embedding generation
- [ ] Isolated user datasets
- [ ] Upload quotas and automatic cleanup

## Phase 1 — Foundation

- [x] Create GitHub repository
- [x] Clone repository
- [x] Configure Python environment
- [x] Create project structure
- [x] Configure VS Code
- [x] Configure Docker Compose
- [x] Verify PostgreSQL and Qdrant
- [x] Initial Git commit and push

## Phase 2 — Database

- [x] Design PostgreSQL database architecture
- [x] Create retail schema
- [x] Create e-commerce schema
- [x] Create HR schema
- [x] Define primary and foreign keys
- [x] Define constraints and indexes
- [x] Generate sample datasets
- [x] Load data into PostgreSQL
- [x] Verify relationships and queries

**Dataset summary**

| Dataset              | Tables |     Records |
| -------------------- | -----: | ----------: |
| Retail Analytics     |      5 |      49,500 |
| E-commerce Analytics |      5 |      43,550 |
| HR Analytics         |      6 |      31,012 |
| **Total**            | **16** | **124,062** |

**Database audit:** Pending independent verification of row counts, foreign-key integrity, and runtime-role permissions.

## Phase 3 — Metadata Layer

- [ ] Extract metadata from all three schemas
- [ ] Enrich metadata with descriptions
- [ ] Normalize metadata documents
- [ ] Generate embeddings
- [ ] Store embeddings in Qdrant
- [ ] Implement dataset-level filtering

## Phase 4 — Retrieval

- [ ] Embed user questions
- [ ] Retrieve relevant schema elements
- [ ] Expand related table context
- [ ] Evaluate retrieval quality

## Phase 5 — SQL Generation

- [ ] Design prompt templates
- [ ] Generate SQL
- [ ] Validate SQL
- [ ] Execute against PostgreSQL

## Phase 6 — Response Layer

- [ ] Format query results
- [ ] Generate natural-language summaries
- [ ] Implement automatic chart selection

## Phase 7 — Frontend

- [ ] Build Streamlit interface
- [ ] Add dataset selector
- [ ] Connect to FastAPI
- [ ] Display SQL and results
- [ ] Implement charts

## Phase 8 — Deployment

- [ ] Dockerize all services
- [ ] Publish to GitHub
- [ ] Deploy to Hugging Face Spaces
- [ ] Configure production secrets
- [ ] Test public application

## Future Phase — Custom Datasets

- [ ] CSV and Excel upload
- [ ] File validation
- [ ] Dynamic schema extraction
- [ ] User-specific metadata and embeddings
- [ ] DuckDB execution support
- [ ] Usage limits and cleanup

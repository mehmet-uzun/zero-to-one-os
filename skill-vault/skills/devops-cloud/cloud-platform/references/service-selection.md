# Service selection

Principles: managed before self-run, boring before novel, one region with multiple availability zones before multi-region, and the simplest service that meets the written requirement. Record the rejected alternative for every choice.

## Compute

| Need | First choice | Move to | Avoid when |
|---|---|---|---|
| HTTP API or web app, stateless, variable traffic | serverless containers (scale to zero, per-request billing) | managed Kubernetes when many services need shared platform features | requests longer than the platform's timeout, sticky in-memory state |
| Event handlers, glue code, scheduled jobs under the runtime limit | functions | serverless containers or batch when the limit or package size bites | sustained high throughput (per-invocation cost), heavy cold-start sensitivity |
| Many services, service mesh, custom operators, team already runs Kubernetes | managed Kubernetes | | small team with a few services: fixed cost and upgrade work dominate |
| Steady high utilization, special OS or kernel, licensed software, GPUs on long jobs | VMs in autoscaling groups (or GPU instances) | committed-use pricing after a month of steady usage | the workload fits containers and scales with traffic |
| Batch, data processing, interruptible work | managed batch with spot or preemptible capacity | | jobs that cannot checkpoint or restart |

Questions that decide: longest request or job duration, memory and CPU per unit of work, startup time tolerance, need for local disk or GPUs, steady vs spiky utilization, operational skills.

## Storage

| Data | Choice | Notes |
|---|---|---|
| Files, media, backups, static assets, data lake | object storage | versioning on, lifecycle rules to colder tiers, public access blocked unless it is a public asset bucket behind a CDN |
| Disk for one VM or a self-run database | block storage | snapshots scheduled and copied to another region |
| Shared POSIX or SMB file system for several instances | managed file storage | for lift-and-shift; new designs prefer object storage |
| Archive kept for compliance | archive tier of object storage with retention lock | retrieval takes hours and costs per request |

## Databases

| Access pattern | Choice | Watch out |
|---|---|---|
| Transactions, joins, constraints, reporting on the same data | managed relational database (multi-AZ, PITR) | connection limits with serverless clients: use a pooling proxy |
| Spiky or dev workloads on relational data | serverless relational tier | cold start after scale to zero; minimum capacity costs |
| Known key-based access at very high scale, single-digit ms | managed key-value or wide-column store | design the keys from the queries first; ad-hoc queries are expensive or impossible |
| Flexible per-entity documents, moderate scale | managed document database | unbounded document growth, cross-document transactions |
| Analytics over large data, ad-hoc SQL | cloud data warehouse or query-in-place over object storage | pay per scanned bytes: partition and cluster tables |
| Read-heavy hot data, sessions, rate limits | managed in-memory cache | treat as disposable; set TTLs |
| Full-text and vector search | managed search service or a vector extension of the relational database | start with the extension when data is modest |

Default: managed relational unless an access pattern forces otherwise.

## Messaging and integration

| Need | Choice | Notes |
|---|---|---|
| Distribute work, one consumer per message, retries | queue | visibility timeout above processing time, dead-letter queue, idempotent consumers |
| Fan-out one event to several independent subscribers | pub/sub topic (often topic plus one queue per subscriber) | filter at subscription, not in consumers |
| Ordered, replayable event log, many consumers at their own pace | stream or log service | partitions decide ordering and parallelism; retention costs |
| Route events between services and SaaS sources by rules | event bus | schema registry for event contracts |
| Multi-step process with state, waits and compensation | workflow orchestrator (state machine service) | keep steps idempotent; avoid chaining functions by hand |
| Scheduled tasks | managed scheduler triggering functions or containers | one schedule source of truth |

## Cross-provider service map

| Category | AWS | Google Cloud | Azure | Oracle Cloud |
|---|---|---|---|---|
| Serverless containers | App Runner, ECS on Fargate | Cloud Run | Container Apps | Container Instances |
| Functions | Lambda | Cloud Run functions | Functions | Functions |
| Managed Kubernetes | EKS | GKE | AKS | OKE |
| VMs and autoscaling | EC2, Auto Scaling groups | Compute Engine, managed instance groups | Virtual Machines, VM Scale Sets | Compute, instance pools |
| Batch | AWS Batch | Batch | Batch | |
| Object storage | S3 | Cloud Storage | Blob Storage | Object Storage |
| Block and file | EBS, EFS, FSx | Persistent Disk, Filestore | Managed Disks, Azure Files | Block Volume, File Storage |
| Relational | RDS, Aurora | Cloud SQL, AlloyDB, Spanner | Azure SQL Database, Database for PostgreSQL/MySQL | Autonomous Database, MySQL HeatWave |
| Key-value or wide-column | DynamoDB | Bigtable, Firestore | Cosmos DB | NoSQL Database |
| Document | DocumentDB | Firestore | Cosmos DB | |
| Cache | ElastiCache, MemoryDB | Memorystore | Managed Redis | Cache |
| Warehouse | Redshift, Athena | BigQuery | Synapse, Fabric | Autonomous Data Warehouse |
| Queue | SQS | Cloud Tasks, Pub/Sub pull | Service Bus queues, Storage Queues | Queue |
| Pub/sub | SNS | Pub/Sub | Service Bus topics, Event Grid | Notifications |
| Stream | Kinesis, MSK | Pub/Sub, Managed Service for Apache Kafka | Event Hubs | Streaming |
| Event bus | EventBridge | Eventarc | Event Grid | Events |
| Workflow | Step Functions | Workflows | Logic Apps, Durable Functions | |
| Secrets | Secrets Manager, Parameter Store | Secret Manager | Key Vault | Vault |
| Keys | KMS | Cloud KMS | Key Vault keys, Managed HSM | Vault keys |
| CDN and WAF | CloudFront, WAF | Cloud CDN, Cloud Armor | Front Door, WAF | CDN, WAF |
| Guardrails | Organizations SCPs, Config | Organization Policy | Azure Policy, management groups | Security Zones, Cloud Guard |
| Audit log | CloudTrail | Cloud Audit Logs | Activity Log, Entra audit logs | Audit |
| Budgets | Budgets, Cost Anomaly Detection | Cloud Billing budgets | Cost Management budgets | Budgets |

Service names change; confirm the current offering and regional availability in the provider documentation before committing.

## Portability vs lock-in

- Portable choices: containers, PostgreSQL or MySQL compatible databases, object storage through S3-compatible APIs, OpenTelemetry, open messaging protocols.
- Proprietary services (serverless databases, event buses, workflow engines) cut operational work; accept the lock-in deliberately where the saving is real and note it in the design record.
- Multi-cloud for the same workload doubles operational load; use it for a concrete reason (regulation, a required service, negotiated pricing), not as a default.

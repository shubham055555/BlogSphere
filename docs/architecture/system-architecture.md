# BlogSphere 2.0 - System Architecture

```mermaid
flowchart TD
    DEV[Developer] --> GIT[GitHub]
    GIT --> CI[Jenkins CI/CD]
    CI --> BUILD[Docker Build]
    BUILD --> TEST[Pytest - 16 Tests]
    TEST --> SONAR[SonarQube Quality Gate]
    SONAR --> PKG[Docker Image Package]

    PKG --> WEB
    WEB --> CHECK[Health Check]
    CHECK --> PROMOTE[GitOps Green Promotion]
    PROMOTE --> GIT
    GIT --> ARGO[ArgoCD]

    USER[End User] --> WEB
    USER --> PROD
    USER --> PREVIEW

    subgraph Docker
        WEB[Flask Application - 8090]
        WEB --> DB1[(PostgreSQL)]
        DB1 --> VOL[Persistent Volume]
    end

    subgraph Kubernetes
        ARGO --> BLUE
        ARGO --> GREEN
        PROD[Production - 30090] --> BLUE[Blue Deployment]
        PREVIEW[Preview - 30092] --> GREEN[Green Deployment]
        HPA[HPA - 2 to 5 Replicas] --> BLUE
        BLUE --> DB2[(PostgreSQL)]
        GREEN --> DB2
        DB2 --> PVC[2 GiB PVC]
        SECRET[Application Secrets] --> BLUE
        SECRET --> GREEN
        RBAC[RBAC and Service Accounts] --> BLUE
        RBAC --> GREEN
    end

    subgraph Infrastructure
        TF[Terraform] --> NETWORK[Docker Network]
        NETWORK --> WEB
        ANSIBLE[Ansible] --> WEB
        ANSIBLE --> BLUE
        ANSIBLE --> GREEN
    end

    subgraph Observability
        WEB --> PROM[Docker Prometheus]
        BLUE --> KPROM[Kubernetes Prometheus]
        GREEN --> KPROM
        PROM --> GRAFANA[Grafana]
        KPROM --> GRAFANA
        WEB --> COLLECTOR[Log Collector]
        BLUE --> COLLECTOR
        GREEN --> COLLECTOR
        COLLECTOR --> LOGSTASH[Logstash]
        LOGSTASH --> ES[(Elasticsearch)]
        ES --> KIBANA[Kibana]
    end

    classDef ci fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef infra fill:#ede9fe,stroke:#7c3aed,color:#2e1065
    classDef monitor fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef security fill:#fef3c7,stroke:#d97706,color:#78350f

    class CI,BUILD,PKG,WEB,BLUE,GREEN ci
    class TF,ANSIBLE,ARGO,PROMOTE,NETWORK infra
    class PROM,KPROM,GRAFANA,LOGSTASH,ES,KIBANA monitor
    class TEST,SONAR,RBAC,SECRET security
```

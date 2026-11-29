# BlogSphere 2.0 - Blue-Green Deployment

```mermaid
flowchart TD
    USER[End User] --> PROD[Production Service - 30090]
    TEST[Preview User] --> PREVIEW[Preview Service - 30092]

    PROD --> BLUE[Blue Deployment]
    PREVIEW --> GREEN[Green Deployment]

    BLUE --> B1[Blue Pod 1]
    BLUE --> B2[Blue Pod 2]
    GREEN --> G1[Green Pod]

    HPA[HPA - 2 to 5 Replicas] --> BLUE

    B1 --> DB[(Shared PostgreSQL)]
    B2 --> DB
    G1 --> DB

    DB --> PVC[2 GiB Persistent Volume Claim]

    JENKINS[Jenkins CI/CD] --> GIT[GitHub Manifest Update]
    GIT --> ARGO[ArgoCD]
    ARGO --> GREEN

    ADMIN[Manual Traffic Switch] -.-> PROD

    classDef blue fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef green fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef infra fill:#ede9fe,stroke:#7c3aed,color:#2e1065

    class PROD,BLUE,B1,B2 blue
    class PREVIEW,GREEN,G1 green
    class JENKINS,GIT,ARGO,HPA infra
```

Blue serves production traffic. Green receives automated GitOps updates for preview testing. Production traffic switching is manual.

# 🌐 BlogSphere 2.0 — DevOps Capstone Project

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-Backend-000000?logo=flask)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-4169E1?logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Containerization-2496ED?logo=docker&logoColor=white)
![Kubernetes](https://img.shields.io/badge/Kubernetes-Orchestration-326CE5?logo=kubernetes&logoColor=white)
![Jenkins](https://img.shields.io/badge/Jenkins-CI%2FCD-D24939?logo=jenkins&logoColor=white)
![Terraform](https://img.shields.io/badge/Terraform-IaC-844FBA?logo=terraform&logoColor=white)
![Ansible](https://img.shields.io/badge/Ansible-Automation-EE0000?logo=ansible&logoColor=white)
![ArgoCD](https://img.shields.io/badge/ArgoCD-GitOps-EF7B4D?logo=argo&logoColor=white)
![Prometheus](https://img.shields.io/badge/Prometheus-Monitoring-E6522C?logo=prometheus&logoColor=white)
![Grafana](https://img.shields.io/badge/Grafana-Visualization-F46800?logo=grafana&logoColor=white)
![Elastic](https://img.shields.io/badge/ELK-Centralized_Logging-005571?logo=elastic&logoColor=white)
![SonarQube](https://img.shields.io/badge/SonarQube-Code_Quality-4E9BCD?logo=sonarqube&logoColor=white)
![Coverage](https://img.shields.io/badge/Test_Coverage-93%25-brightgreen)
![Tests](https://img.shields.io/badge/Tests-16_Passed-brightgreen)
![Build](https://img.shields.io/badge/Verified_Build-%2323_SUCCESS-brightgreen)

> A modern blogging platform demonstrating an end-to-end DevOps lifecycle, from application development and automated testing to container orchestration, infrastructure automation, observability, security and GitOps.

---

## 📑 Table of Contents

- [Project Overview](#-project-overview)
- [Project Objectives](#-project-objectives)
- [Application Features](#-application-features)
- [Technology Stack](#-technology-stack)
- [System Architecture](#-system-architecture)
- [Repository Structure](#-repository-structure)
- [Getting Started](#-getting-started)
- [CI/CD Pipeline](#-cicd-pipeline)
- [Kubernetes Deployment](#-kubernetes-deployment)
- [Infrastructure as Code](#-infrastructure-as-code)
- [Configuration Management](#-configuration-management)
- [Monitoring and Observability](#-monitoring-and-observability)
- [Centralized Logging](#-centralized-logging)
- [Code Quality and Testing](#-code-quality-and-testing)
- [Security Implementation](#-security-implementation)
- [Blue-Green Deployment](#-blue-green-deployment)
- [GitOps with ArgoCD](#-gitops-with-argocd)
- [REST API](#-rest-api)
- [Service Endpoints](#-service-endpoints)
- [Project Results](#-project-results)
- [Screenshots](#-screenshots)
- [Limitations and Future Scope](#-limitations-and-future-scope)
- [Author](#-author)

---

## 📖 Project Overview

**BlogSphere 2.0** is a responsive, full-stack blogging platform developed using Flask, Jinja2, CSS and PostgreSQL.

The platform allows users to create accounts, publish stories, manage drafts, interact with other writers and discover content through a modern blogging interface.

Beyond application development, BlogSphere demonstrates practical implementation of modern DevOps methodologies through automated CI/CD, containerization, Kubernetes orchestration, infrastructure as code, monitoring, centralized logging, security and GitOps.

The project was implemented and validated in a local Windows, WSL2 and Docker Desktop environment.

---

## 🎯 Project Objectives

- Develop a functional and responsive full-stack web application.
- Implement Git-based version control and collaborative development workflows.
- Automate application building, testing, packaging and deployment.
- Containerize the application and database using Docker.
- Implement Kubernetes orchestration, scaling and persistent storage.
- Automate infrastructure and configuration management.
- Monitor application health and performance.
- Centralize application logs across Docker and Kubernetes.
- Integrate automated code quality analysis and security controls.
- Demonstrate Blue-Green deployment and GitOps-based delivery.

---

## ✨ Application Features

### User Authentication

- User registration and login
- Secure password hashing
- Session-based authentication
- Logout functionality
- Protected application routes
- CSRF protection

### Blog Management

- Create and publish stories
- Save unpublished drafts
- Edit and delete personal stories
- Browse published articles
- Search stories
- Category-based filtering
- Ownership-based access control

### Social Features

- Like and unlike stories
- Bookmark and save articles
- Comment on published stories
- Follow other writers
- Personalized following feed
- Discover writers

### User Dashboard

- Personal profile
- Profile editing
- My Stories
- Saved stories and reading history
- Story statistics
- Page view tracking
- Responsive user interface

### Backend Features

- REST API
- PostgreSQL persistence
- Input validation
- HTTP error handling
- Application health endpoint
- Prometheus metrics endpoint
- Deployment version endpoint

---

## 🛠 Technology Stack

| Category | Technology |
|---|---|
| Frontend | HTML5, CSS3, Jinja2 |
| Backend | Python, Flask |
| ORM | SQLAlchemy |
| Database | PostgreSQL |
| Application Server | Gunicorn |
| Version Control | Git, GitHub |
| CI/CD | Jenkins |
| Containerization | Docker, Docker Compose |
| Orchestration | Kubernetes |
| Infrastructure as Code | Terraform |
| Configuration Management | Ansible |
| Monitoring | Prometheus, cAdvisor |
| Visualization | Grafana |
| Centralized Logging | Elasticsearch, Logstash, Kibana |
| Code Quality | SonarQube |
| Automated Testing | Pytest, pytest-cov |
| GitOps | ArgoCD |
| Deployment Strategy | Blue-Green Deployment |
| Security | Kubernetes RBAC, Secrets, CSRF |
| Development Environment | Windows, WSL2, Ubuntu, Docker Desktop |

---

## 🏗 System Architecture

```mermaid
flowchart TD
    DEV[Developer] --> GIT[GitHub Repository]
    GIT -->|SCM Polling| JENKINS[Jenkins CI/CD]

    JENKINS --> BUILD[Docker Image Build]
    BUILD --> TEST[Pytest and Coverage]
    TEST --> SONAR[SonarQube Quality Gate]
    SONAR --> PACKAGE[Package and Archive]
    PACKAGE --> DEPLOY[Docker Compose Deployment]
    DEPLOY --> HEALTH[Health Verification]

    DEPLOY --> WEB[Flask and Gunicorn]
    WEB --> DB[(Docker PostgreSQL)]
    DB --> VOL[Persistent Docker Volume]

    HEALTH --> PROMOTE[Green Promotion Script]
    PROMOTE -->|Manifest Commit| GIT
    GIT --> ARGO[ArgoCD]

    ARGO --> K8S[Kubernetes Cluster]
    K8S --> BLUE[Blue Production Deployment]
    K8S --> GREEN[Green Preview Deployment]

    BLUE --> KDB[(Kubernetes PostgreSQL)]
    GREEN --> KDB
    KDB --> PVC[2 GiB Persistent Volume Claim]

    HPA[Horizontal Pod Autoscaler] --> BLUE

    WEB --> PROM[Prometheus]
    BLUE --> KPROM[Kubernetes Prometheus]
    GREEN --> KPROM

    PROM --> GRAFANA[Grafana]
    KPROM --> GRAFANA

    WEB --> COLLECTOR[Log Collector]
    BLUE --> COLLECTOR
    GREEN --> COLLECTOR

    COLLECTOR --> LOGSTASH[Logstash]
    LOGSTASH --> ELASTIC[Elasticsearch]
    ELASTIC --> KIBANA[Kibana]

    TERRAFORM[Terraform] --> NETWORK[Docker Network and Volume]
    NETWORK --> WEB

    ANSIBLE[Ansible] --> K8S
    RBAC[RBAC and Secrets] --> K8S
```

Docker Compose and Kubernetes maintain independent PostgreSQL databases. Blue and Green deployments within Kubernetes share the Kubernetes database.

---

## 📂 Repository Structure

```text
BlogSphere/
├── ansible/
│   ├── deploy.yml
│   ├── inventory.ini
│   └── provision.yml
├── argocd/
│   └── application.yaml
├── backend/
│   ├── static/
│   │   └── style.css
│   ├── templates/
│   ├── .dockerignore
│   ├── app.py
│   ├── Dockerfile
│   ├── requirements.txt
│   └── test_app.py
├── jenkins/
│   ├── Dockerfile
│   └── compose.yml
├── kubernetes/
│   ├── app.yaml
│   ├── green.yaml
│   └── hpa.yaml
├── logging/
│   ├── elk/
│   │   ├── collector.py
│   │   ├── elasticsearch/
│   │   ├── kibana/
│   │   └── logstash/
│   └── fluent.conf
├── monitoring/
│   ├── grafana/
│   │   └── provisioning/
│   ├── kubernetes/
│   │   └── prometheus.yaml
│   └── prometheus.yml
├── scripts/
│   ├── init-env.py
│   └── promote_green.py
├── security/
│   ├── app-serviceaccount.yaml
│   └── rbac.yaml
├── terraform/
│   ├── modules/
│   │   └── blog/
│   ├── main.tf
│   ├── variables.tf
│   ├── outputs.tf
│   └── terraform.tfvars.example
├── compose.yml
├── compose.elk.yml
├── compose.logging.yml
├── compose.monitoring.yml
├── compose.sonarqube.yml
├── Jenkinsfile
├── kustomization.yaml
├── sonar-project.properties
├── .gitignore
└── README.md
```

---

## 🚀 Getting Started

### Prerequisites

Install and configure the following tools:

- Git
- Python 3
- Docker Desktop with Linux containers
- Docker Compose
- WSL2 with Ubuntu
- Kubernetes and kubectl
- Terraform
- Ansible

Docker Desktop WSL integration must be enabled when using Ubuntu.

### 1. Clone the Repository

```bash
git clone https://github.com/shubham055555/BlogSphere.git
cd BlogSphere
```

### 2. Generate Environment Variables

```bash
python3 scripts/init-env.py
```

Keep the generated `.env` file private. Preserve existing database credentials when restarting an existing installation.

### 3. Provision Terraform Infrastructure

The application uses an external Docker network managed by Terraform.

```bash
cd terraform

terraform init
terraform validate
terraform plan
terraform apply

terraform output

cd ..
```

### 4. Start the Application

Use a consistent Compose project name:

```bash
docker compose -p blogsphere2 up -d --build --wait
```

### 5. Verify the Deployment

```bash
docker compose -p blogsphere2 ps

curl -fsS http://localhost:8090/health
```

Expected response:

```json
{"status":"ok"}
```

Open the application:

**http://localhost:8090**

Register an account and start creating stories.

### Stop the Application Safely

```bash
docker compose -p blogsphere2 stop
```

Do not remove persistent volumes unless intentional data deletion is required.

---

## ⚙️ CI/CD Pipeline

Jenkins automates the application delivery lifecycle using a declarative Jenkinsfile.

### Pipeline Stages

```mermaid
flowchart LR
    A[Checkout] --> B[Build]
    B --> C[Test and Coverage]
    C --> D[SonarQube Quality Gate]
    D --> E[Package]
    E --> F[Deploy]
    F --> G[Health Check]
    G --> H[Promote Green via GitOps]
```

| Stage | Responsibility |
|---|---|
| Checkout | Retrieve the latest GitHub source code |
| Build | Create a versioned Docker image |
| Test and Coverage | Execute Pytest and generate coverage reports |
| SonarQube | Perform static analysis and enforce Quality Gate |
| Package | Archive Docker image and build artifacts |
| Deploy | Update the Docker Compose application |
| Health Check | Verify application and database health |
| Promote Green via GitOps | Update the Green deployment manifest when backend changes |

### Automated Build Trigger

The pipeline uses SCM polling:

```groovy
triggers {
    pollSCM('H/2 * * * *')
}
```

New GitHub commits are detected automatically.

### Jenkins Setup

After configuring the SonarQube stack and its external Docker network:

```bash
docker compose -f jenkins/compose.yml up -d --build
```

Open:

**http://localhost:8082**

Configure a Pipeline from SCM using the BlogSphere repository, main branch and Jenkinsfile.

The Jenkins environment requires:

- Docker engine access
- SonarQube Scanner installation
- SonarQube server configuration named `BlogSphere-SonarQube`
- SonarQube token stored as `sonarqube-token`
- GitHub credentials stored as `github-gitops`
- A protected deployment environment file at `/var/jenkins_home/deploy/blogsphere.env`

### Verified Pipeline Result

```text
Build: #23
Trigger: SCM change
Tests: 16 passed
Coverage: 93%
Quality Gate: PASSED
Docker Application: Healthy
PostgreSQL: Healthy
GitOps: Duplicate promotion skipped
Final Status: SUCCESS
```

The pipeline avoids unnecessary Green promotions when the backend source tree has not changed.

---

## ☸️ Kubernetes Deployment

BlogSphere runs in the dedicated `blogsphere` namespace.

### Kubernetes Resources

- Application Deployments
- PostgreSQL Deployment
- ClusterIP and NodePort Services
- ConfigMap
- Secret
- Persistent Volume Claim
- Horizontal Pod Autoscaler
- Service Accounts
- Roles and RoleBindings
- Readiness and liveness probes

### Initial Setup

Enable Kubernetes in Docker Desktop.

```bash
kubectl get nodes

kubectl create namespace blogsphere

docker build -t blogsphere:k8s-v1 backend
```

Create the database and application secret only for a new installation:

```bash
DB_PASSWORD=$(python3 -c 'import secrets; print(secrets.token_hex(24))')

APP_SECRET=$(python3 -c 'import secrets; print(secrets.token_hex(32))')

kubectl create secret generic blog-secret \
  -n blogsphere \
  --from-literal=POSTGRES_PASSWORD="$DB_PASSWORD" \
  --from-literal=SECRET_KEY="$APP_SECRET" \
  --from-literal=DATABASE_URL="postgresql+psycopg://blog:${DB_PASSWORD}@blog-db:5432/blog"

unset DB_PASSWORD APP_SECRET
```

Do not regenerate this secret for an existing PostgreSQL deployment without a planned credential rotation.

The Green deployment image must also be available locally and match the image specified in `kubernetes/green.yaml`. The Jenkins promotion workflow normally creates this image.

Apply the manifests:

```bash
kubectl apply -k .
```

### Deployment Verification

```bash
kubectl get pods -n blogsphere

kubectl get deployments -n blogsphere

kubectl get services -n blogsphere

kubectl get pvc -n blogsphere

kubectl get hpa -n blogsphere
```

### Horizontal Pod Autoscaling

| Parameter | Configuration |
|---|---|
| Target deployment | blogsphere |
| Minimum replicas | 2 |
| Maximum replicas | 5 |
| Target CPU utilization | 50% |
| Metrics provider | Kubernetes Metrics Server |

The HPA was validated by generating application load and observing scaling up to five replicas.

Metrics Server must be installed separately.

### Persistent Storage

| Parameter | Configuration |
|---|---|
| PVC | blog-data |
| Capacity | 2 GiB |
| Access mode | ReadWriteOnce |
| Storage class | hostpath |

### Rolling Updates and Rollback

```bash
kubectl rollout status deployment/blogsphere -n blogsphere

kubectl rollout history deployment/blogsphere -n blogsphere

kubectl rollout undo deployment/blogsphere -n blogsphere
```

For GitOps-managed deployments, permanent changes should be made through Git. ArgoCD may revert direct cluster modifications.

---

## 🏛 Infrastructure as Code

Terraform manages reusable Docker infrastructure using variables, outputs and a custom module.

### Managed Resources

- Docker bridge network: `blogsphere-infra`
- Docker volume: `blogsphere-infra-data`

The application is connected to the Terraform-managed network while retaining its original database volume.

The Terraform-managed volume is reserved for infrastructure use and is not the active application database volume.

### Terraform Commands

```bash
cd terraform

terraform init

terraform fmt -recursive

terraform validate

terraform plan

terraform apply

terraform state list

terraform output
```

### Verified Terraform Result

```text
Success! The configuration is valid.

No changes. Your infrastructure matches the configuration.
```

Terraform state and sensitive variable files are excluded from Git.

---

## 🤖 Configuration Management

Ansible automates infrastructure readiness checks and Kubernetes application deployment.

### Provisioning Playbook

```bash
ansible-playbook \
  -i ansible/inventory.ini \
  ansible/provision.yml
```

The default provisioning mode verifies existing Docker, Kubernetes and Terraform installations.

An optional native Linux provisioning mode is included for supported Ubuntu environments. It has not been validated through a fresh native installation.

### Deployment Playbook

```bash
ansible-playbook \
  -i ansible/inventory.ini \
  ansible/deploy.yml
```

The deployment playbook:

- Validates the local environment
- Reads deployment manifests
- Resolves application image versions
- Verifies image availability
- Applies Kubernetes resources
- Checks rollout status
- Verifies health and deployment versions

### Verified Ansible Result

```text
ok=19
changed=3
unreachable=0
failed=0
skipped=0
```

Use the latest Git revision when running Ansible to avoid conflicts with ArgoCD-managed resources.

---

## 📊 Monitoring and Observability

Prometheus and Grafana provide application and infrastructure observability.

### Monitoring Components

| Component | Responsibility |
|---|---|
| Prometheus | Metrics collection and querying |
| Grafana | Metrics visualization |
| cAdvisor | Container resource metrics |
| Kubernetes Prometheus | Kubernetes application pod monitoring |
| Metrics Server | CPU metrics for autoscaling |

### Start Docker Monitoring

```bash
docker compose -p blogsphere-monitoring \
  -f compose.monitoring.yml up -d
```

### Monitoring Endpoints

- Prometheus: http://localhost:9090
- Grafana: http://localhost:3000
- cAdvisor: http://localhost:8083
- Kubernetes Prometheus: http://localhost:30091

### Provisioned Grafana Dashboards

1. BlogSphere DevOps Dashboard
2. BlogSphere Kubernetes Dashboard

Dashboard configurations are version-controlled under `monitoring/grafana/provisioning/`.

### Monitored Metrics

- Application availability
- HTTP request counts
- Request rate
- Application CPU usage
- Application memory usage
- Process uptime
- HTTP errors
- Prometheus target availability
- Kubernetes pod availability
- Aggregate container resource usage

### Example PromQL Queries

Application availability:

```promql
up{job="blogsphere"}
```

HTTP request rate:

```promql
sum(rate(blogsphere_http_requests_total[5m]))
```

Process memory:

```promql
process_resident_memory_bytes
```

Kubernetes application availability:

```promql
up{job="kubernetes-blogsphere"}
```

Container-level metric availability depends on Docker Desktop and cAdvisor compatibility.

---

## 📋 Centralized Logging

BlogSphere implements centralized logging using the ELK Stack.

```mermaid
flowchart LR
    A[Docker Logs] --> C[Python Log Collector]
    B[Kubernetes Logs] --> C
    C --> D[Logstash]
    D --> E[Elasticsearch]
    E --> F[Kibana Dashboard]
```

### Logging Components

- Elasticsearch
- Logstash
- Kibana
- Python-based log collector
- Persistent log indexes
- Index template
- Seven-day index retention policy

### Start the ELK Stack

```bash
docker compose -p blogsphere-elk \
  -f compose.elk.yml up -d
```

After Elasticsearch and Kibana become available, start the collector if it is not already running:

```bash
nohup python3 logging/elk/collector.py \
  > /tmp/blogsphere-collector.log 2>&1 &
```

### Verify Elasticsearch

```bash
curl -fsS http://localhost:9200/_cluster/health?pretty
```

### Kibana Dashboard

Open:

**http://localhost:5601**

The exported dashboard and related data view are available at:

```text
logging/elk/kibana/blogsphere-dashboard.ndjson
```

Import the saved objects through Kibana Stack Management when restoring the dashboard on a new installation.

### Verified Logging Results

| Metric | Recorded snapshot |
|---|---:|
| Indexed records | 314 |
| HTTP 302 and 304 responses | 256 |
| HTTP client errors | 3 |
| HTTP server errors | 0 |
| Elasticsearch cluster health | GREEN |

The dashboard includes Docker and Kubernetes log sources, HTTP response metrics and most requested URLs.

These figures represent a recorded verification snapshot, not live statistics.

The collector is a best-effort polling implementation rather than a guaranteed lossless production logging agent.

---

## 🧪 Code Quality and Testing

SonarQube is integrated into the Jenkins pipeline to perform automated static analysis and enforce a Quality Gate.

### Automated Test Coverage

| Metric | Result |
|---|---:|
| Automated tests | 16 |
| Passed tests | 16 |
| Failed tests | 0 |
| Python statements | 218 |
| Covered statements | 203 |
| Uncovered statements | 15 |
| Overall Python coverage | 93% |
| SonarQube Quality Gate | PASSED |

### Coverage Improvement

```text
Initial coverage    74%
Final coverage      93%
Improvement         19 percentage points
```

### Execute Tests

```bash
docker build -t blogsphere:test backend

docker run --rm \
  -e COVERAGE_FILE=/tmp/.coverage \
  blogsphere:test \
  pytest -q -p no:cacheprovider \
  --cov=app \
  --cov-report=term-missing
```

### Tested Functionality

- Registration and authentication
- Login and logout
- Invalid and duplicate registration
- Blog CRUD operations
- API authentication
- CSRF validation
- Ownership restrictions
- Draft access protection
- Social interactions
- Profile settings
- Input validation
- Search and filtering
- Health and metrics endpoints
- Deployment version endpoint
- Security response headers

### SonarQube

Dashboard:

**http://localhost:9000/dashboard?id=BlogSphere**

The SonarQube Compose configuration requires a private `sonarqube/.env` file containing `SONAR_DB_PASSWORD`.

```bash
docker compose --env-file sonarqube/.env \
  -p blogsphere-sonar \
  -f compose.sonarqube.yml up -d
```

A passing Quality Gate demonstrates compliance with the configured analysis rules. It does not establish that the entire application is vulnerability-free.

---

## 🔐 Security Implementation

BlogSphere includes application-level and infrastructure-level security controls.

### Application Security

- Password hashing
- Session-based authentication
- CSRF token validation
- HTTP-only session cookies
- SameSite cookie configuration
- Ownership-based authorization
- Input validation
- Request size limits
- Security response headers

### Kubernetes Security

- Dedicated application ServiceAccount
- Namespace-scoped RBAC
- Read-only monitoring and reader permissions
- Disabled automatic application ServiceAccount token mounting
- Non-root application containers
- Dropped Linux capabilities
- RuntimeDefault seccomp profile
- Disabled privilege escalation
- Kubernetes Secrets for sensitive configuration

### CI/CD Security

- Jenkins credential management
- Masked authentication credentials
- SonarQube Quality Gate
- Automated tests before deployment
- Private environment configuration
- Git exclusions for secrets and Terraform state

### RBAC Verification

```bash
kubectl auth can-i get pods \
  --as=system:serviceaccount:blogsphere:blog-reader \
  -n blogsphere
```

Expected:

```text
yes
```

```bash
kubectl auth can-i get secrets \
  --as=system:serviceaccount:blogsphere:blog-reader \
  -n blogsphere
```

Expected:

```text
no
```

---

## 🔵 Blue-Green Deployment

BlogSphere demonstrates Blue-Green deployment using independent Kubernetes application deployments.

```mermaid
flowchart TD
    USER[Application Users] --> SERVICE[Production Service]
    SERVICE -->|Active Selector| BLUE[Blue Deployment]

    PREVIEW[Preview Service] --> GREEN[Green Deployment]

    BLUE --> DB[(Shared Kubernetes PostgreSQL)]
    GREEN --> DB

    JENKINS[Jenkins] --> GIT[GitHub Manifest Update]
    GIT --> ARGO[ArgoCD]
    ARGO --> GREEN
```

| Environment | Purpose | Endpoint |
|---|---|---|
| Blue | Active production-designated environment | localhost:30090 |
| Green | Preview and release validation | localhost:30092 |

### Deployment Verification

```bash
curl -fsS http://localhost:30090/health

curl -fsS http://localhost:30092/health

curl -fsS http://localhost:30092/version
```

### Traffic Switching

The production Kubernetes Service can switch between Blue and Green using label selectors.

Manual switching and rollback were demonstrated successfully. Permanent production traffic changes should be committed to Git because ArgoCD self-healing is enabled.

Automated Green promotion is implemented. Production traffic switching remains a controlled manual release decision.

---

## 🔄 GitOps with ArgoCD

ArgoCD continuously reconciles Kubernetes resources with the desired state stored in GitHub.

### GitOps Workflow

1. Developer pushes application changes to GitHub.
2. Jenkins detects the source change.
3. Jenkins builds and tests the Docker image.
4. SonarQube validates the Quality Gate.
5. Jenkins verifies the Docker deployment.
6. The promotion script generates a backend-source-based Green image tag.
7. Jenkins updates the Green Kubernetes manifest in GitHub.
8. ArgoCD detects and synchronizes the manifest change.
9. Kubernetes rolls out the updated Green deployment.
10. The Green environment is verified using health and version endpoints.

### ArgoCD Features

- Automated synchronization
- Self-healing
- Git-based desired state
- Kustomize integration
- Deployment health monitoring
- HPA replica difference handling
- Duplicate Green promotion prevention

### ArgoCD Verification

```bash
kubectl get application blogsphere -n argocd
```

Verified result:

```text
NAME         SYNC STATUS   HEALTH STATUS
blogsphere   Synced        Healthy
```

### Access ArgoCD

```bash
kubectl port-forward \
  svc/argocd-server -n argocd 8084:443
```

Open:

**https://localhost:8084**

ArgoCD must be installed in the cluster before applying `argocd/application.yaml`.

---

## 🔌 REST API

| Method | Endpoint | Description |
|---|---|---|
| GET | /api/posts | Retrieve published posts |
| POST | /api/posts | Create a post |
| GET | /api/posts/{id} | Retrieve an accessible post |
| PUT | /api/posts/{id} | Update an owned post |
| DELETE | /api/posts/{id} | Delete an owned post |
| GET | /health | Application and database health |
| GET | /metrics | Prometheus metrics |
| GET | /version | Application deployment version |

Post API endpoints require an authenticated session.

Mutation requests require a valid CSRF token supplied through the `X-CSRF-Token` header or form data.

Example post payload:

```json
{
  "title": "Introduction to DevOps",
  "category": "Technology",
  "body": "Exploring modern software delivery practices.",
  "published": true
}
```

---

## 🌍 Service Endpoints

| Service | Local URL |
|---|---|
| BlogSphere Docker | http://localhost:8090 |
| Jenkins | http://localhost:8082 |
| Kubernetes Blue | http://localhost:30090 |
| Kubernetes Green | http://localhost:30092 |
| Prometheus | http://localhost:9090 |
| Kubernetes Prometheus | http://localhost:30091 |
| Grafana | http://localhost:3000 |
| cAdvisor | http://localhost:8083 |
| Elasticsearch | http://localhost:9200 |
| Kibana | http://localhost:5601 |
| SonarQube | http://localhost:9000 |
| ArgoCD | https://localhost:8084 |

Endpoints require their corresponding services to be running. ArgoCD requires an active port-forward.

---

## 🏆 Project Results

The following results were recorded during final implementation verification.

| Component | Verified Result |
|---|---|
| Jenkins Build #23 | SUCCESS |
| Automated test execution | 16/16 passed |
| Python test coverage | 93% |
| SonarQube Quality Gate | PASSED |
| Docker application health | Healthy |
| Docker PostgreSQL | Healthy |
| Kubernetes Blue | Healthy |
| Kubernetes Green | Healthy |
| Kubernetes pods | 5/5 Ready |
| Kubernetes PVC | Bound — 2 GiB |
| HPA | Successfully scaled from 2 to 5 replicas |
| Terraform | Valid configuration and no pending changes |
| Ansible | Successful deployment with zero failures |
| ArgoCD synchronization | Synced |
| ArgoCD application health | Healthy |
| Blue-Green switching | Demonstrated |
| GitOps Green promotion | Automated and verified |
| Duplicate promotion prevention | Verified |
| Elasticsearch cluster | GREEN during logging verification |
| Centralized logging | Docker and Kubernetes logs indexed |

### Final Health Verification

```bash
curl -fsS http://localhost:8090/health

curl -fsS http://localhost:30090/health

curl -fsS http://localhost:30092/health

kubectl get application blogsphere -n argocd

kubectl get pods -n blogsphere

kubectl get pvc -n blogsphere
```

---

## 📸 Screenshots

Project demonstration screenshots will be organized under `docs/screenshots/`.

Planned documentation includes:

| Screenshot | Description |
|---|---|
| Authentication | Login and registration interface |
| Application Home | Published stories and navigation |
| Story Editor | Blog creation and editing |
| User Profile | Profile and social functionality |
| Jenkins Pipeline | Successful automated build |
| SonarQube | Quality Gate and coverage |
| Kubernetes | Deployments, pods and persistent storage |
| Grafana | Application and Kubernetes monitoring |
| Kibana | Centralized logging dashboard |
| ArgoCD | Synced and Healthy application |
| Blue-Green | Production and preview environments |
| Terraform | Infrastructure validation |
| Ansible | Successful deployment recap |

---

## ⚠️ Limitations and Future Scope

### Current Limitations

- The project is validated in a local development environment rather than a public production cloud.
- Kubernetes uses locally available Docker images instead of a remote container registry.
- Docker and Kubernetes maintain separate databases.
- ELK and SonarQube may need to run separately on memory-constrained systems.
- Elasticsearch authentication and TLS are disabled for the local demonstration.
- Native Ansible infrastructure installation has not been tested on a fresh Linux server.
- SonarQube Community Build provides limited security analysis; dependency analysis was skipped during the verified build.
- The Green preview uses one replica, while HPA manages the Blue deployment.
- The log collector does not guarantee lossless or exactly-once delivery.
- Production traffic switching is manual; automated Green promotion is implemented.
- The current configuration is not a production security certification.

### Future Enhancements

- Cloud deployment using AWS, Azure or GCP
- Managed Kubernetes infrastructure
- Private container registry
- HTTPS and ingress configuration
- Automated database backups and disaster recovery
- External secret management
- Container image and dependency vulnerability scanning
- Production-grade log collection
- Automated release approval and traffic switching
- Distributed tracing and latency monitoring

---

## 👨‍💻 Author

**Shubham Sharma**

**Suryansh Dhama**

B.Tech — Computer Science and Engineering (Artificial Intelligence and Machine Learning)

K.R. Mangalam University

GitHub: [shubham055555](https://github.com/shubham055555)

Project Repository: [BlogSphere](https://github.com/shubham055555/BlogSphere)

---

## 🎓 Academic Project

BlogSphere 2.0 was developed as a DevOps Capstone Project to demonstrate practical implementation of modern software development, infrastructure automation, continuous integration, continuous delivery, container orchestration, monitoring, security and GitOps.

---

**Developed with Python, Flask and modern DevOps technologies.**

⭐ If you find this project useful, consider starring the repository.

## 📸 Project Screenshot Gallery

### Login

![Login](docs/screenshots/01-login.png)

### Register

![Register](docs/screenshots/02-register.png)

### Home

![Home](docs/screenshots/03-home.png)

### Editor

![Editor](docs/screenshots/04-editor.png)

### Profile

![Profile](docs/screenshots/05-profile.png)

### Jenkins

![Jenkins](docs/screenshots/06-jenkins.png)

### Sonarqube

![Sonarqube](docs/screenshots/07-sonarqube.png)

### Kubernetes

![Kubernetes](docs/screenshots/08-kubernetes.png)

### Grafana Docker

![Grafana Docker](docs/screenshots/09-grafana-docker.png)

### Grafana Kubernetes

![Grafana Kubernetes](docs/screenshots/10-grafana-kubernetes.png)

### Kibana

![Kibana](docs/screenshots/11-kibana.png)

### Argocd

![Argocd](docs/screenshots/12-argocd.png)

### Blue Deployment

![Blue Deployment](docs/screenshots/13-blue-deployment.png)

### Green Deployment

![Green Deployment](docs/screenshots/14-green-deployment.png)

### Terraform

![Terraform](docs/screenshots/15-terraform.png)

### Ansible

![Ansible](docs/screenshots/16-ansible.png)

## System Architecture Diagrams

- [Complete DevOps System Architecture](docs/architecture/system-architecture.md)
- [Blue-Green Deployment Architecture](docs/architecture/blue-green-architecture.md)

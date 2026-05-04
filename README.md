# 🚀 Posts API — Scalable Backend on Kubernetes (AWS EKS)

A production-grade CRUD API for Posts built with **FastAPI + MongoDB**, containerized with **Docker**, deployed on **AWS EKS** using **Terraform**, with auto-scaling and high availability.

---

## 📐 Architecture

```
                        Internet
                           │
              ┌────────────▼─────────────┐
              │   AWS Network Load       │
              │   Balancer (NLB)         │
              └────────────┬─────────────┘
                           │
              ┌────────────▼─────────────┐
              │   NGINX Ingress          │
              │   Controller             │
              │ (installed by Terraform) │
              └────────────┬─────────────┘
                           │
              ┌────────────▼─────────────┐
              │   posts-api Service      │
              │   (ClusterIP)            │
              └────────────┬─────────────┘
                           │
         ┌─────────────────┼──────────────────┐
         ▼                 ▼                  ▼
    ┌─────────┐       ┌─────────┐       ┌─────────┐
    │posts-api│       │posts-api│  ...  │posts-api│  ← HPA (1-5 pods)
    │ pod 1   │       │ pod 2   │       │ pod N   │
    └────┬────┘       └────┬────┘       └────┬────┘
         └────────────────┬─────────────────┘
                          │
              ┌───────────▼──────────────┐
              │   mongo-service          │
              │   (Headless)             │
              └───────────┬──────────────┘
                          │
         ┌────────────────┼────────────────┐
         ▼                ▼                ▼
    ┌─────────┐      ┌─────────┐      ┌─────────┐
    │ mongo-0 │◄────►│ mongo-1 │◄────►│ mongo-2 │  ← StatefulSet
    │PRIMARY  │      │SECONDARY│      │SECONDARY│     Replica Set
    └────┬────┘      └────┬────┘      └────┬────┘
    ┌────┘           ┌────┘           ┌────┘
    │ PVC 10Gi       │ PVC 10Gi       │ PVC 10Gi     ← EBS gp3 Volumes
```

### Component Overview

| Component | Technology | Role |
|-----------|-----------|------|
| API | FastAPI (Python 3.12) | CRUD REST API |
| Container | Docker multi-stage | Image packaging |
| Cloud | AWS EKS | Managed Kubernetes |
| Infrastructure | Terraform | Provision VPC + EKS |
| Orchestration | Kubernetes | Scheduling & self-healing |
| Auto-scaling | HPA | Scale 1→5 pods at 70% CPU |
| Database | MongoDB 7 Replica Set | HA data layer |
| DB Deployment | StatefulSet (3 pods) | Stable identity + PVCs |
| Networking | ClusterIP + NGINX Ingress | Internal + external routing |
| Storage | EBS gp3 | Persistent encrypted volumes |

---

## 📋 Prerequisites

| Tool | Version | Check |
|------|---------|-------|
| AWS CLI | 2.x | `aws --version` |
| Terraform | 1.6+ | `terraform --version` |
| Docker | 24+ | `docker --version` |
| kubectl | 1.29+ | `kubectl version --client` |
| Python | 3.12+ | `python3 --version` |
| Git | any | `git --version` |

---

## 🗂️ Project Structure

```
posts-k8s-app/
├── app/
│   ├── main.py              # FastAPI app entry point
│   ├── routes.py            # CRUD endpoints
│   ├── models.py            # Pydantic models
│   ├── database.py          # MongoDB async connection
│   └── requirements.txt     # Python dependencies
├── k8s/
│   ├── namespace.yaml       # posts-app namespace
│   ├── backend/
│   │   ├── configmap.yaml   # Environment variables
│   │   ├── deployment.yaml  # Backend deployment (HPA-ready)
│   │   ├── service.yaml     # ClusterIP service
│   │   └── hpa.yaml         # Auto-scaling (CPU 70%, 1-5 pods)
│   ├── mongodb/
│   │   ├── secret.yaml      # MongoDB credentials
│   │   └── statefulset.yaml # 3-node replica set + headless service
│   └── ingress/
│       └── ingress.yaml     # NGINX Ingress (external access)
├── terraform/
│   ├── providers.tf         # AWS, Kubernetes, Helm providers
│   ├── main.tf              # VPC, EKS, NGINX, Metrics Server
│   ├── variables.tf         # Input variables
│   └── outputs.tf           # Output values
├── Dockerfile               # Multi-stage, non-root user
├── docker-compose.yml       # Local development
├── load_test.py             # HPA stress test script
├── .dockerignore
├── .gitignore
└── README.md
```

---

## 🛠️ Setup Guide

---

### PART 1 — Docker

---

### Step 1 — Clone the Repository

```bash
git clone https://github.com/<your-username>/posts-k8s-app.git
cd posts-k8s-app
```

---

### Step 2 — Build the Docker Image

```bash
docker build -t <your-dockerhub-username>/posts-api:1.0.0 .
```

Verify:
```bash
docker images | grep posts-api
```

---

### Step 3 — Push Image to Docker Hub

```bash
# Login first
docker login

# Push
docker push <your-dockerhub-username>/posts-api:1.0.0
```

Then update the image in `k8s/backend/deployment.yaml`:
```yaml
image: <your-dockerhub-username>/posts-api:1.0.0
```

---

### Step 4 — Test Locally (Optional)

```bash
docker compose up --build

# Test
curl http://localhost:8000/health
# → {"status":"healthy","service":"posts-api"}

# Swagger UI → http://localhost:8000/docs

# Stop
docker compose down
```

---

### PART 2 — Terraform (Provision AWS EKS)

> **What Terraform creates automatically:**
> - VPC with public + private subnets across 3 AZs
> - EKS cluster with managed node group (3x t3.medium)
> - EBS CSI Driver (for MongoDB persistent volumes)
> - Metrics Server (required by HPA)
> - ✅ **NGINX Ingress Controller** (via Helm — no manual install needed)
> - gp3 encrypted StorageClass

---

### Step 5 — Configure AWS Credentials

```bash
aws configure
```

Enter your details:
```
AWS Access Key ID:     <your-access-key>
AWS Secret Access Key: <your-secret-key>
Default region name:   us-east-1
Default output format: json
```

Verify:
```bash
aws sts get-caller-identity
```

Expected:
```json
{
  "UserId": "AIDXXXXXXXXXXXXXXXXX",
  "Account": "123456789012",
  "Arn": "arn:aws:iam::123456789012:user/your-user"
}
```

---

### Step 6 — Initialize Terraform

```bash
cd terraform
terraform init
```

Expected output:
```
Initializing modules...
Downloading terraform-aws-modules/eks/aws 20.x.x...
Downloading terraform-aws-modules/vpc/aws 5.x.x...

Initializing provider plugins...
- Installing hashicorp/aws v5.x.x...
- Installing hashicorp/kubernetes v2.x.x...
- Installing hashicorp/helm v2.x.x...

Terraform has been successfully initialized!
```

---

### Step 7 — Preview the Plan

```bash
terraform plan
```

Key resources you will see:
```
+ module.vpc.aws_vpc.this
+ module.vpc.aws_subnet.private[0,1,2]
+ module.vpc.aws_subnet.public[0,1,2]
+ module.vpc.aws_nat_gateway.this[0,1,2]
+ module.eks.aws_eks_cluster.this
+ module.eks.aws_eks_node_group.managed["main"]
+ helm_release.metrics_server
+ helm_release.nginx_ingress          ← NGINX installed here automatically
+ kubernetes_storage_class.gp3

Plan: ~52 to add, 0 to change, 0 to destroy.
```

---

### Step 8 — Apply Terraform

```bash
terraform apply
```

Type `yes` when prompted. ⏳ Takes **15–20 minutes**.

When done:
```
Apply complete! Resources: 52 added, 0 changed, 0 destroyed.

Outputs:
cluster_name      = "posts-app-cluster"
cluster_endpoint  = "https://XXXXXXXX.gr7.us-east-1.eks.amazonaws.com"
configure_kubectl = "aws eks update-kubeconfig --region us-east-1 --name posts-app-cluster"
vpc_id            = "vpc-XXXXXXXXXXXXXXXXX"
```

---

### Step 9 — Connect kubectl to EKS

```bash
aws eks update-kubeconfig --region us-east-1 --name posts-app-cluster
```

Verify nodes are ready:
```bash
kubectl get nodes
```

Expected:
```
NAME                          STATUS   ROLES    AGE   VERSION
ip-10-0-1-xx.ec2.internal     Ready    <none>   2m    v1.29.x
ip-10-0-2-xx.ec2.internal     Ready    <none>   2m    v1.29.x
ip-10-0-3-xx.ec2.internal     Ready    <none>   2m    v1.29.x
```

Verify NGINX Ingress Controller was installed by Terraform:
```bash
kubectl get pods -n ingress-nginx
# ingress-nginx-controller-xxxxxxxxx   1/1   Running  ← installed by Terraform ✅
```

---

### PART 3 — Kubernetes Deployment

---

### Step 10 — Create Namespace

```bash
cd ..   # back to project root
kubectl apply -f k8s/namespace.yaml
```

Verify:
```bash
kubectl get namespace posts-app
# NAME        STATUS   AGE
# posts-app   Active   5s
```

---

### Step 11 — Deploy MongoDB Replica Set

> ⚠️ **Before applying** — encode your own credentials:
> ```bash
> echo -n 'your-username' | base64
> echo -n 'your-password' | base64
> ```
> Update the values in `k8s/mongodb/secret.yaml`, then:

```bash
kubectl apply -f k8s/mongodb/secret.yaml
kubectl apply -f k8s/mongodb/statefulset.yaml
```

Wait for all 3 pods (takes ~2 min):
```bash
kubectl get pods -n posts-app -w
```

Expected:
```
NAME      READY   STATUS    AGE
mongo-0   1/1     Running   2m
mongo-1   1/1     Running   90s
mongo-2   1/1     Running   60s
```

Verify replica set is healthy:
```bash
kubectl exec -it mongo-0 -n posts-app -- \
  mongosh --eval 'rs.status().members.map(m => ({name:m.name, state:m.stateStr}))'
```

Expected:
```json
[
  { "name": "mongo-0...", "state": "PRIMARY"   },
  { "name": "mongo-1...", "state": "SECONDARY" },
  { "name": "mongo-2...", "state": "SECONDARY" }
]
```

Verify persistent volumes:
```bash
kubectl get pvc -n posts-app
# NAME                 STATUS   CAPACITY
# mongo-data-mongo-0   Bound    10Gi
# mongo-data-mongo-1   Bound    10Gi
# mongo-data-mongo-2   Bound    10Gi
```

---

### Step 12 — Deploy Backend API

```bash
kubectl apply -f k8s/backend/configmap.yaml
kubectl apply -f k8s/backend/deployment.yaml
kubectl apply -f k8s/backend/service.yaml
kubectl apply -f k8s/backend/hpa.yaml
```

Verify:
```bash
kubectl get pods -n posts-app -l app=posts-api
kubectl get hpa -n posts-app
```

Expected:
```
NAME            TARGETS   MINPODS   MAXPODS   REPLICAS
posts-api-hpa   5%/70%    1         5         1
```

---

### Step 13 — Deploy Ingress

> ✅ NGINX Ingress Controller is already running (installed by Terraform in Step 8).
> This step only applies the routing rules for your app.

```bash
kubectl apply -f k8s/ingress/ingress.yaml
```

Wait for the address to appear (~3 min):
```bash
kubectl get ingress -n posts-app -w
```

Expected:
```
NAME                CLASS   HOSTS   ADDRESS                                                    PORTS
posts-api-ingress   nginx   *       xxxxxxxx-xxxx.elb.us-east-1.amazonaws.com                 80
```

> ⚠️ **AWS gives a hostname, not an IP address** — this is normal behavior for NLB/ALB on AWS.

Save the hostname:
```bash
export INGRESS_HOST=$(kubectl get ingress posts-api-ingress -n posts-app \
  -o jsonpath='{.status.loadBalancer.ingress[0].hostname}')

echo "✅ API is live at: http://$INGRESS_HOST"
```

Test the API:
```bash
curl http://$INGRESS_HOST/health
# → {"status":"healthy","service":"posts-api"}
```

> 💡 If the hostname returns empty, wait 1-2 more minutes and try again — NLB provisioning takes time.

---

### Step 14 — Verify Full Deployment

```bash
kubectl get all -n posts-app
```

Expected:
```
NAME                             READY   STATUS
pod/mongo-0                      1/1     Running
pod/mongo-1                      1/1     Running
pod/mongo-2                      1/1     Running
pod/posts-api-xxx                1/1     Running

NAME                        TYPE        PORT(S)
service/mongo-service       ClusterIP   27017/TCP
service/posts-api-service   ClusterIP   80/TCP

NAME                        READY   AVAILABLE
deployment.apps/posts-api   1/1     1

NAME                                    TARGETS   MINPODS   MAXPODS
horizontalpodautoscaler/posts-api-hpa   5%/70%    1         5

NAME                   READY
statefulset.apps/mongo 3/3
```

---

## 📡 API Endpoints

Base URL: `http://<INGRESS-HOSTNAME>/api/v1`

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Health check |
| `POST` | `/api/v1/posts` | Create a post |
| `GET` | `/api/v1/posts` | List all posts |
| `GET` | `/api/v1/posts/{id}` | Get a post |
| `PUT` | `/api/v1/posts/{id}` | Update a post |
| `DELETE` | `/api/v1/posts/{id}` | Delete a post |
| `GET` | `/api/v1/posts/search/?q=word` | Search posts |
| `GET` | `/docs` | Swagger UI |

### Example Requests

**Health Check:**
```bash
curl http://$INGRESS_HOST/health
# → {"status":"healthy","service":"posts-api"}
```

**Create a Post:**
```bash
curl -X POST http://$INGRESS_HOST/api/v1/posts \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Hello Kubernetes",
    "content": "My first post on K8s!",
    "author": "your-name",
    "tags": ["k8s", "devops"],
    "published": true
  }'
```

**List Posts:**
```bash
curl http://$INGRESS_HOST/api/v1/posts
```

**Update a Post:**
```bash
curl -X PUT http://$INGRESS_HOST/api/v1/posts/<id> \
  -H "Content-Type: application/json" \
  -d '{"published": false}'
```

**Delete a Post:**
```bash
curl -X DELETE http://$INGRESS_HOST/api/v1/posts/<id>
```

**Search Posts:**
```bash
curl "http://$INGRESS_HOST/api/v1/posts/search/?q=kubernetes"
```

---

## ✅ Validation Demos

### 1️⃣ API Accessible via Ingress

```bash
curl http://$INGRESS_HOST/health
# ✅ {"status":"healthy","service":"posts-api"}

curl http://$INGRESS_HOST/api/v1/posts
# ✅ {"posts":[],"total":0,"page":1,"page_size":10}
```

---

### 2️⃣ Auto-Scaling (HPA)

Open **2 terminals**:

**Terminal 1 — Watch scaling:**
```bash
watch -n2 'kubectl get hpa,pods -n posts-app'
```

**Terminal 2 — Run load test:**
```bash
pip install httpx
python load_test.py --url http://$INGRESS_HOST --workers 50 --duration 120
```

Watch pods scale from **1 → 5** as CPU exceeds 70%:
```
NAME            TARGETS    MINPODS   MAXPODS   REPLICAS
posts-api-hpa   5%/70%     1         5         1
posts-api-hpa   85%/70%    1         5         1
posts-api-hpa   91%/70%    1         5         3
posts-api-hpa   74%/70%    1         5         5
```

---

### 3️⃣ High Availability — Delete Backend Pod

```bash
# Get pod name
kubectl get pods -n posts-app -l app=posts-api

# Delete it
kubectl delete pod <posts-api-pod-name> -n posts-app

# Watch Kubernetes recreate it automatically
kubectl get pods -n posts-app -l app=posts-api -w

# API keeps responding with no downtime
while true; do curl -s http://$INGRESS_HOST/health; sleep 0.5; done
```

---

### 4️⃣ MongoDB Failover — No Data Loss

```bash
# Step 1: Create test data
curl -X POST http://$INGRESS_HOST/api/v1/posts \
  -H "Content-Type: application/json" \
  -d '{"title":"Failover Test","content":"Must survive pod deletion!","author":"tester","published":true}'

# Step 2: Delete primary MongoDB pod
kubectl delete pod mongo-0 -n posts-app

# Step 3: Watch new primary get elected
kubectl exec -it mongo-1 -n posts-app -- \
  mongosh --eval 'rs.status().members.map(m => ({name:m.name, state:m.stateStr}))'

# Step 4: Verify data is still there ✅
curl http://$INGRESS_HOST/api/v1/posts

# Step 5: mongo-0 rejoins as secondary automatically
kubectl get pods -n posts-app -l app=mongodb -w
```

---

## 🧹 Teardown

**Delete Kubernetes resources:**
```bash
kubectl delete namespace posts-app
```

**Destroy all AWS infrastructure:**
```bash
cd terraform
terraform destroy
```

Type `yes` when prompted.

> ⚠️ This permanently deletes EKS cluster, VPC, EBS volumes, NLB, and all data.

---

## 🔒 Security Notes

- Docker image runs as **non-root user** (`appuser`)
- MongoDB credentials stored in **Kubernetes Secret** (base64 encoded)
- API exposed only through **Ingress** — no direct NodePort access
- EBS volumes are **encrypted** (gp3 StorageClass)
- Worker nodes run in **private subnets** — no direct internet access

---

## 📊 Resource Limits

| Pod | CPU Request | CPU Limit | Memory Request | Memory Limit |
|-----|-------------|-----------|----------------|--------------|
| posts-api | 100m | 500m | 128Mi | 512Mi |
| mongo | 250m | 500m | 512Mi | 1Gi |

> HPA scales when average CPU > **70% of 100m = 70m cores**

---



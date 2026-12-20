# What you'll build

```
A mini internal developer platform that two product teams (say team-shop and team-payments) share:

Microservices: frontend, orders, payments and inventory, each owned by a team
Platform layer: Istio (mTLS, traffic management, ingress), ArgoCD (GitOps), Argo Rollouts (canary and blue/green)
Multi-tenancy: a namespace per team per environment, with quotas, RBAC, network isolation and ArgoCD AppProjects
Security: Pod Security Standards, Kyverno policies, strict mTLS, image scanning and signing
Cost control: right-sizing, HPA/KEDA, OpenCost, scale-to-zero for dev
CI/CD: GitHub Actions builds, scans and pushes the image, then updates the GitOps repo, and ArgoCD syncs it

GitHub Actions (CI) → Docker Hub image → PR/commit to gitops repo → ArgoCD (CD) → kind cluster
                                                                   └─ Istio, Rollouts, Kyverno, OpenCost

```
# Repository layout (use two repos)

```
platform-gitops/
├── bootstrap/root-app.yaml        # the single "app of apps" applied by hand
├── .github/workflows/
│   ├── shop-image.yml             # test and publish prab2528/shop
│   └── payment-image.yml          # test and publish prab2528/payment
├── services/
│   ├── shop/                      # Python demo shop UI and API
│   └── payment/                   # Python simulated-payment UI and API
├── apps/
│   ├── tenants-appset.yaml        # creates one tenant Application per environment
│   ├── tenant-projects-appset.yaml # creates an AppProject Application per team config
│   └── tenant-baseline-appset.yaml # applies platform policies per team/environment
├── projects/project-chart/        # Helm chart that renders team-scoped AppProjects
├── platform/
│   └── tenant-baseline/            # platform-owned quota, RBAC, and network policies
└── tenants/
  ├── apps/
  │   ├── shop.yaml              # shared team settings plus environment overrides
  │   └── payments.yaml          # payments team app settings
  ├── charts/
  │   ├── shop-service/          # Helm chart for shop services
  │   └── payments-service/      # Helm chart for the payments service
    └── values/
        ├── shop-dev.yaml          # Helm chart values for dev
      ├── shop-stg.yaml          # Helm chart values for staging
    ├── payments-dev.yaml      # payments Helm values for dev
      └── payments-stg.yaml      # payments Helm values for staging
```

For this demo the app source and GitHub Actions are kept in the same repository as the GitOps configuration. They can be split into separate application repositories later if desired.

## Python demo services and image publishing

The Python apps live under `services/shop/` and `services/payment/`. Both use only Python's standard library and provide a responsive web UI plus a `/healthz` endpoint. The shop exposes a small in-memory product list and simulated order endpoint. Payment checkout is a sandbox simulation only: it never accepts card/bank details and does not connect to a payment processor.

Run locally with Python 3.13 or later; use separate terminal tabs because both apps listen on port 8080:

```sh
cd services/shop && python3 app.py
# Open http://localhost:8080

cd services/payment && python3 app.py
# Open http://localhost:8080 (stop the first service before starting the second)
```

Each app has its own Dockerfile and GitHub Actions workflow. The workflows run unit tests on pull requests and, after pushes to `main` or a manual dispatch, build multi-architecture images and push `latest` and commit-SHA tags to Docker Hub. In the GitHub repository settings, add Actions secrets `DOCKERHUB_USERNAME` (`prab2528`) and `DOCKERHUB_TOKEN` (a Docker Hub access token with write access). Never put the token in the repository.

- Shop image: `docker.io/prab2528/shop`
- Payment image: `docker.io/prab2528/payment`

Tenant Helm values use the mutable `latest` tag for this demo and set `imagePullPolicy: Always`. For production, prefer immutable SHA/digest tags and have CI open a GitOps update rather than deploying a mutable tag.

## Tenant application generation

Apply `bootstrap/root-app.yaml` once. It tracks `apps/`. The project ApplicationSet reads each `tenants/apps/*.yaml` file and creates a project-rendering Application; its Helm chart creates `team-<team>` AppProjects. The tenant ApplicationSet combines each team file with `dev` and `stg`, creating one workload Application per environment.

In each team config, shared cluster, sync policy, and Helm chart source are set once at the top level. Under `environments`, keep only values that vary per environment, such as namespace and `valuesFile`. Tenant values contain only application workload settings; they do not set quota, RBAC, or network policy.

```sh
kubectl apply -f bootstrap/root-app.yaml
```

To onboard another team/environment:

1. Copy a team config under `tenants/apps/`, set its shared cluster and auto-sync setting, and point `chart.path` to a chart under `tenants/charts/`.
2. Add environment entries with their namespace and `valuesFile` path, then add those Helm values files under `tenants/values/`.
3. Keep the GitHub source URLs aligned with `https://github.com/cloudyfy/platform-gitops` and pin `chart.targetRevision` to a branch or tag.

The project ApplicationSet derives the AppProject name (`team-<team>`) for every tenant config file. The project chart allowlists the GitOps repository (used for charts and values) and namespaces prefixed with the team name; no per-team AppProject manifest needs to be maintained.

The platform team owns `platform/tenant-baseline` and `apps/tenant-baseline-appset.yaml`. For every team/environment, it creates a namespace ResourceQuota, a read-only Kubernetes Role/RoleBinding for the `team-<team>` identity-provider group, and NetworkPolicies. Network access is default-deny, with same-namespace traffic, DNS and Istio control-plane egress, and ingress from the Istio ingress gateway allowed. Platform engineers should review and add any additional egress or ingress exceptions centrally. Tenant service charts only deploy workloads and Services; they do not create or modify these platform controls. Workload charts set default CPU/memory requests and limits so they comply with the quota.

The workload ApplicationSet uses a matrix generator to create one Application per team/environment and Argo CD multi-source Applications: the first source is the Helm chart, while the GitOps repository source (with `ref: values`) supplies `$values/...` files. Multi-source Applications require Argo CD 2.6 or newer; `templatePatch` requires 2.7 or newer. `autoSync` is a shared setting per team config.

# Kubernetes cluster setup using kind
### Prerequisites (Apple Silicon or Intel; give Docker around 6 CPU and 12 GB RAM):
```
kind create cluster --name platform --config kind-config.yaml

# CNI with NetworkPolicy enforcement (needed for tenant isolation)
brew install cilium-cli
cilium install
cilium status --wait
kubectl get nodes

```
### If port 80 or 443 is taken on your Mac, change hostPort to 8080 and 8443.
### Install Istio (the quick way first; later you'll move it under ArgoCD with the Helm charts):

```
istioctl install --set profile=default -y
kubectl -n istio-system patch svc istio-ingressgateway \
  -p '{"spec":{"type":"NodePort","ports":[{"port":80,"nodePort":30080,"name":"http2"},{"port":443,"nodePort":30443,"name":"https"}]}}'
kubectl get pods -n istio-system

```

# Install ArgoCD:

```
kubectl create namespace argocd
kubectl apply -n argocd --server-side -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml

# UI at https://localhost:8080 (user: admin)
kubectl -n argocd port-forward svc/argocd-server 8080:443 &
kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath="{.data.password}" | base64 -d; echo
```

Change the initial admin password before exposing Argo CD beyond your local cluster. Rotate the bootstrap credential after first login. This completes the local setup.


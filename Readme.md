## Kubernetes cluster setup using kind 
# Prerequisites (Apple Silicon or Intel; give Docker around 6 CPU and 12 GB RAM):
```
kind create cluster --name platform --config kind-config.yaml

# CNI with NetworkPolicy enforcement (needed for tenant isolation)
brew install cilium-cli
cilium install
cilium status --wait
kubectl get nodes

```
# If port 80 or 443 is taken on your Mac, change hostPort to 8080 and 8443.
# Install Istio (the quick way first; later you'll move it under ArgoCD with the Helm charts):

```
istioctl install --set profile=default -y
kubectl -n istio-system patch svc istio-ingressgateway \
  -p '{"spec":{"type":"NodePort","ports":[{"port":80,"nodePort":30080,"name":"http2"},{"port":443,"nodePort":30443,"name":"https"}]}}'
kubectl get pods -n istio-system

```

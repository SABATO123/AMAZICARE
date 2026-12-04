# AmaziCare

AmaziCare is a synthetic-data clinic appointment availability service built as a
DevOps examination project. It is not a clinical system and does not store or
process patient information.

## Run locally

```sh
python3 -m app.server
```

Open `http://127.0.0.1:8080`. The health endpoint is
`http://127.0.0.1:8080/api/health`.

## Test

```sh
python3 -m unittest discover -s tests -v
```

## Build and run with Docker

```sh
docker build -t amazicare:1.0.1 .
docker run --rm -d --name amazicare --read-only --cap-drop=ALL \
  --security-opt no-new-privileges:true -p 18080:8080 amazicare:1.0.1
curl -fsS http://127.0.0.1:18080/api/health
docker rm -f amazicare
```

## Deploy to Kubernetes

```sh
kubectl apply -f k8s/
kubectl rollout status deployment/amazicare
kubectl get deployments,pods,services -l app=amazicare -o wide
kubectl port-forward service/amazicare 18081:80
```

In another terminal, run `curl -fsS http://127.0.0.1:18081/api/health`.
Set `replicas` in `k8s/deployment.yaml` to scale the application.

## Operational management

The Kubernetes Deployment is the production-like process manager: use
`kubectl rollout status`, `kubectl scale`, and `kubectl rollout undo` to manage
availability and releases. `systemd/amazicare.service` is an alternative
single-host unit for a Linux host after the package is installed under
`/opt/amazicare`; it is not installed by the demo.

See `scripts/` for the privileged, opt-in Linux account provisioning example
and the network verification helper. Do not run the provisioning script without
reviewing it and explicitly choosing `--apply`.

## Design and operational limits

- Python standard library only; the app is intentionally small and auditable.
- Synthetic appointment slots only; no real patient or clinical records.
- Kubernetes ConfigMap supplies non-secret runtime configuration.
- Container runs as UID/GID 10001, read-only filesystem, no Linux capabilities,
  and resource requests/limits.
- Kubernetes manifests target a local or managed cluster with a default
  StorageClass not required and no external ingress requirement.
- The provided Docker Compose file is for a local single-container run; Docker
  Compose is not a replacement for the Kubernetes deployment.

## Local kind image workflow



kind uses a containerd image store separate from the Docker CLI image store.

Load locally built tags into the node before applying a Deployment:



```sh

kind load docker-image amazicare:1.0.1 --name <cluster-name>

kubectl apply -f k8s/

```

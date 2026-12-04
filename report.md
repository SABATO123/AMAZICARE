# Student information

**Project:** AmaziCare - Community Clinic Appointment Availability  
**Name:** NOT PROVIDED - enter my full name before submission  
**Registration number:** NOT PROVIDED - enter my registration number before submission  
**Examination title:** DevOps Continuous Assessment Test 1  
**Submission date:** 4 December 2026  
**Git repository URL:** https://github.com/SABATO123/AMAZICARE  
**GitHub profile supplied:** https://github.com/SABATO123  
**Docker account supplied:** https://app.docker.com/accounts/sabatojr

**Submission-readiness warning:** The public project repository is now
available at the URL above. My full name and registration number were not
supplied; I must fill those in and rename the PDF to match my actual
registration number before submitting.

# Executive summary

I designed, implemented and tested AmaziCare, a small community-clinic
appointment-availability demonstration. I chose a health-service scenario
because clinics often need a simple, resilient way to publish available
appointment slots across more than one location. The project is deliberately a
non-clinical prototype: it serves three fictional appointment slots, stores no
records, and asks visitors not to enter personal or medical details.

I implemented a standard-library Python HTTP service, a responsive web page,
automated functional tests, a least-privilege Docker image, a Docker Compose
configuration, and Kubernetes ConfigMap, Deployment and Service manifests.
Linux and network operations are supported by an opt-in account-provisioning
script, a network-check script and a hardened systemd unit for a conventional
Linux host. I validated the service with five automated tests, a real browser,
Docker health checks, HTTP requests, Kubernetes probes and rollout/scaling
operations.

I also encountered and resolved actual integration issues. The browser exposed
an asset-routing error and a strict Content Security Policy (CSP) conflict
missed by the initial API tests. Kubernetes initially could not pull the
locally built image because the kind node has a separate containerd image
store; I imported the image into that store and then observed a successful
two-replica rollout and 2-to-3-to-2 scaling. The kind control-plane container
subsequently disappeared during a later check, so the final report distinguishes
the successful deployment evidence from the cluster's later unavailability.

# Scenario description

I named the service **AmaziCare**. In the scenario, a community health
organisation operates two clinics and wants residents to see open appointment
times without calling each site. Staff publish a small set of slots; a public
availability page serves only clinic, service, date, time and availability
status.

The business problem is fragmented availability information and avoidable
manual enquiries. The prototype objective is to demonstrate a repeatable,
secure delivery path rather than implement a clinical record system. It
therefore has no booking workflow, patient identifiers, database, authentication
or connection to a real clinic. All displayed locations, services and slots
are synthetic test data.

# Project planning and design

## Requirements and objectives

I translated the brief into these measurable objectives:

1. Provide a browser-accessible appointment page and JSON health/availability
   endpoints.
2. Keep the application stateless and use synthetic data only.
3. Demonstrate Linux account, permissions, service and network administration
   without silently changing the shared host's user database.
4. Build and verify a Docker image that runs as a non-root identity.
5. Deploy two replicas to Kubernetes, expose them through a Service, and
   demonstrate scaling.
6. Preserve commands, test results, configuration and a genuine browser
   screenshot as evidence.

## Infrastructure requirements

- Linux/WSL2 shell with Python 3, Git, Docker Engine and `kubectl`.
- A Docker-compatible runtime and a Kubernetes cluster. I used Docker Desktop
  and a one-node local kind cluster while it was available.
- Host loopback ports 18080 (Docker) and 18081 (Kubernetes port-forward).
  Container port 8080 and Service port 80 remain unchanged.
- No persistent volume, database, secrets or external ingress are needed for
  this synthetic, stateless demonstration.

## Architecture diagram

```text
                  +----------------------------------+
                  | Resident browser                 |
                  | synthetic slots; no sign-in      |
                  +----------------+-----------------+
                                   |
                          HTTP / HTML / JSON
                                   |
                 +-----------------+-----------------+
                 |                                   |
        Docker demo: host 18080              Kubernetes demo:
        container port 8080                  localhost 18081 port-forward
                                                     |
                                              Service :80
                                         ClusterIP 10.96.20.2
                                                     |
                                    +----------------+----------------+
                                    |                                 |
                              Pod :8080                         Pod :8080
                              10.244.0.11                       10.244.0.12
```

## Network diagram and addressing

```text
WSL2 host: DESKTOP-20DRHBO
  eth0:          172.25.173.186/20
  loopback:      127.0.0.1
  existing host listener on 8080 (not AmaziCare)
  Docker publish: 127.0.0.1:18080 -> container:8080

kind cluster (at time of successful validation):
  node:          kawafresh-control-plane  172.18.0.2
  ClusterIP:     amazicare  10.96.20.2:80
  endpoints:     10.244.0.11:8080, 10.244.0.12:8080
  local access:  127.0.0.1:18081 -> Service port 80
```

The host and pod addresses are runtime-assigned addresses observed during this
run, not hard-coded address configuration. Kubernetes Service discovery and
labels decouple clients from individual pod addresses.

## Technology selection and justification

| Technology | Reason for selection |
|---|---|
| Debian-based Python slim image | Small, familiar Linux user/group tooling; Python standard library avoids runtime package downloads. |
| Python `http.server` | Adequate for a short-lived, low-traffic demonstration with a tiny auditable interface; not proposed as a production-grade web framework. |
| Git | Enables traceable source changes, a feature branch, reviewable merge and reproducible history. |
| Docker | Packages app and runtime consistently and supports non-root, read-only and capability-drop restrictions. |
| Kubernetes | Demonstrates declarative configuration, probes, service discovery, replica health and scaling. |
| ConfigMap | Keeps harmless service name/port settings outside the image; no secret is placed in it. |
| `unittest`, `curl`, browser and Docker health check | Provide fast functional checks at code, HTTP, container and user-interface layers. |

# Linux administration implementation

#### Objective

I needed to demonstrate account/group administration, file ownership and
permissions, service management, security configuration and shell automation
while avoiding unreviewed host-wide changes in this shared WSL2 environment.

#### Activities performed

I inspected my actual Linux username, groups, hostname and account record. I
set the project shell scripts to mode 0750, kept application and unit files
readable but not executable, and verified the resulting owner and modes.
The Dockerfile creates an `amazicare` system group and a non-login `amazicare`
user with UID/GID 10001; I confirmed the running container uses that identity.

I wrote `scripts/provision-linux.sh`. Its default dry run describes the system
group, non-login user and 0750 application/log directories it would create. A
host-level `--apply` requires root and explicit operator intent. I executed the
dry run but did not change the WSL host's account database. I also wrote and
syntax-checked `systemd/amazicare.service`; I validated its syntax but did not
install or start it. The running Docker and Kubernetes workloads provided the
actual service lifecycle management for this demonstration.

#### Evidence

```text
$ id
uid=1000(sabato) gid=1000(sabato) groups=1000(sabato),4(adm),24(cdrom),27(sudo),30(dip),46(plugdev),100(users),1001(docker)
$ hostname
DESKTOP-20DRHBO
$ getent passwd sabato
sabato:x:1000:1000::/home/sabato:/bin/bash

$ stat -c "%a %U:%G %n" app/server.py scripts/*.sh systemd/amazicare.service
644 sabato:sabato app/server.py
750 sabato:sabato scripts/network-check.sh
750 sabato:sabato scripts/provision-linux.sh
644 sabato:sabato systemd/amazicare.service

$ scripts/provision-linux.sh --dry-run
DRY RUN on DESKTOP-20DRHBO as sabato
Would ensure system group amazicare and non-login system user amazicare
Would create /opt/amazicare and /var/log/amazicare owned by amazicare:amazicare (0750)
Review this script, then explicitly run with sudo and --apply to make changes.

$ docker exec amazicare id
uid=10001(amazicare) gid=10001(amazicare) groups=10001(amazicare)

$ docker inspect --format runtime security state
user=10001:10001 readonly=true capDrop=["ALL"] noNewPrivileges=["no-new-privileges:true"] state=running health=healthy restartCount=0

$ systemd-analyze verify systemd/amazicare.service
(exit status 0; no output)
$ systemctl is-active docker
inactive
$ docker info --format 'Server={{.ServerVersion}} OS={{.OperatingSystem}}'
Server=29.9.3 OS=Docker Desktop
```

The privileged account automation defaults to dry run and refuses `--apply`
without root:

Relevant provisioning logic (the complete executable script is in the source
archive):

```bash
mode="${1:---dry-run}"
group="amazicare"
user="amazicare"
app_dir="/opt/amazicare"
log_dir="/var/log/amazicare"

if [[ "$mode" == "--dry-run" ]]; then
  printf 'DRY RUN on %s as %s\n' "$(hostname)" "$(id -un)"
  printf 'Would ensure system group %s and non-login system user %s\n' "$group" "$user"
  exit 0
fi
if [[ "$EUID" -ne 0 ]]; then
  printf 'ERROR: --apply requires root; no system changes made.\n' >&2
  exit 1
fi
getent group "$group" >/dev/null || groupadd --system "$group"
id "$user" >/dev/null 2>&1 || useradd --system --gid "$group" \
  --home-dir "$app_dir" --no-create-home --shell /usr/sbin/nologin "$user"
install -d -o "$user" -g "$group" -m 0750 "$app_dir" "$log_dir"
```

The host systemd unit is an alternative single-host service definition. I
validated it but did not install it in WSL:

```ini
[Service]
Type=simple
User=amazicare
Group=amazicare
WorkingDirectory=/opt/amazicare
ExecStart=/usr/bin/python3 -m app.server
Restart=on-failure
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
```

#### Results obtained

I verified the current host identity and explicit shell-script permissions.
The container build created and used a dedicated non-root service identity.
The container is read-only, drops all Linux capabilities and enables
`no-new-privileges`. The provisioning automation and systemd service unit are
present and validated, but host user/group creation and systemd activation were
intentionally not performed.

#### Verification performed

I ran `bash -n scripts/provision-linux.sh scripts/network-check.sh`,
`scripts/provision-linux.sh --dry-run`, `systemd-analyze verify
systemd/amazicare.service`, `docker exec amazicare id`, and `docker inspect`.
Docker reported `health=healthy` and `restartCount=0`. WSL's `systemctl`
reported Docker inactive because Docker Desktop, rather than a WSL systemd
service, supplied the working engine.

# Networking implementation

#### Objective

I planned and verified addressing, hostname, application ports, local
connectivity and Kubernetes Service routing, while troubleshooting a host-port
collision.

#### Activities performed

I recorded the current hostname and dynamically assigned host interface
address. Port 8080 was already occupied by another local listener, so I
preserved the application/container port 8080 and published Docker on host
port 18080. Kubernetes exposes port 80 on an internal ClusterIP Service and I
used `kubectl port-forward` from host port 18081 for local validation.

I implemented `scripts/network-check.sh` to print the invoking username and
hostname, enumerate interfaces and listening TCP ports, then fail explicitly
if its HTTP endpoint cannot be reached. I did not hard-code an IP address into
the app or manifests: pod addresses are assigned by the cluster network.

#### Evidence

```text
$ hostname
DESKTOP-20DRHBO
$ ip -brief address
lo               UNKNOWN        127.0.0.1/8 10.255.255.254/32 ::1/128
eth0             UP             172.25.173.186/20 fe80::215:5dff:fe06:ecb0/64

$ docker ps --filter name=amazicare
NAMES       IMAGE             STATUS                   PORTS
amazicare   amazicare:1.0.1   Up ... (healthy)          0.0.0.0:18080->8080/tcp

$ scripts/network-check.sh http://127.0.0.1:18080/api/health
AmaziCare network verification | user=sabato host=DESKTOP-20DRHBO
...
HTTP check: http://127.0.0.1:18080/api/health
HTTP response: {"status": "ok", "service": "AmaziCare", "demo_data": true}

$ curl --include http://127.0.0.1:18080/api/health
HTTP/1.0 200 OK
Content-Type: application/json; charset=utf-8
X-Content-Type-Options: nosniff
...
{"status": "ok", "service": "AmaziCare", "demo_data": true}
```

The network-check helper makes the diagnostic identity and endpoint explicit,
then exits non-zero on a failed HTTP check. This excerpt summarizes its core
logic; the complete executable script is in the source archive:

```bash
url="${1:-http://127.0.0.1:8080/api/health}"
host="$(hostname)"
user="$(id -un)"
printf 'AmaziCare network verification | user=%s host=%s\n' "$user" "$host"
ip -brief address
ss -lnt
response="$(curl --silent --show-error --fail --max-time 5 "$url")" || {
  printf 'ERROR: endpoint is unreachable or returned a non-success status.\n' >&2
  exit 1
}
printf 'HTTP response: %s\n' "$response"
```

At the successful Kubernetes check, `kubectl get endpoints amazicare -o wide`
reported `10.244.0.11:8080,10.244.0.12:8080`; the Service address was
`10.96.20.2:80`.

#### Results obtained

Docker accepted and served HTTP requests on `localhost:18080`. Kubernetes
selected both ready application pods behind one ClusterIP. The chosen local
ports avoided disrupting the pre-existing listener on host port 8080.

#### Verification performed

I checked host interfaces with `ip -brief address`, listeners with `ss -lnt`,
and service reachability with `curl` and the network-check script. I also
verified Docker's published port, the Kubernetes Service and pod endpoints,
and the `/api/health` response through the Kubernetes port-forward.

# Version control implementation

#### Objective

I needed a local Git repository with a clear project layout, meaningful
commits, a feature branch and a documented merge.

#### Activities performed

I initialized branch `main`, committed the working application and
configuration, then created `feature/kind-image-workflow`. On that branch I
documented why a local kind node needs the image loaded into its containerd
store. I committed the branch change, switched back to `main` and merged it
with a no-fast-forward merge commit. I created a public `AMAZICARE`
repository under the supplied GitHub account and published the project files
there using the authenticated GitHub web session.

#### Evidence

```text
$ git log --oneline --graph --all
*   c43e9d2 merge: kind image workflow
|\
| * dab915a docs: explain loading local images into kind
|/
* d74a7d2 build: scaffold AmaziCare DevOps solution

$ git branch --all
  feature/kind-image-workflow
* main

$ curl --silent --show-error --output /dev/null --write-out \
  'GitHub repository endpoint HTTP %{http_code}\n' \
  https://api.github.com/repos/SABATO123/AMAZICARE
GitHub repository endpoint HTTP 200
```

The displayed commit graph is the local implementation history with branch and
merge. GitHub's web upload created a separate remote upload commit; the full
local branch/merge history is preserved in the supporting source archive.

#### Results obtained

The local history proves branch creation, a feature commit and a merge into
`main`. The public repository is available at the URL on the first page. The
supporting source archive preserves the complete local history, and the
published repository contains the project source and report.

#### Verification performed

I inspected `git status`, the current branch and `git log --oneline --graph
--all`. I verified the public repository URL and used its authenticated
browser upload workflow to publish the files.

# Containerization implementation

#### Objective

I wanted a reproducible Docker image that serves the application on port 8080
and runs with reduced privilege and a health check.

#### Activities performed

I wrote a multi-layer-free `Dockerfile` based on `python:3.13-slim`. During
the image build it creates UID/GID 10001, copies only the app, sets that
identity as the runtime user, and defines a Python-based health check. I added
`.dockerignore` and `docker-compose.yml`; Compose configures a read-only
filesystem, drops all capabilities, disables privilege escalation, and
restarts the service unless stopped. For the actual run I explicitly passed
the equivalent read-only, capability-drop and no-new-privileges options.

#### Evidence

```text
$ docker build -t amazicare:1.0.1 .
...
 naming to docker.io/library/amazicare:1.0.1 done
 DONE

$ docker run --rm -d --name amazicare --read-only --cap-drop=ALL \
  --security-opt no-new-privileges:true -p 18080:8080 amazicare:1.0.1
7fc4e161a80db52f03b33ceed7229e6c83d7706860351882c7fef2aa1324e878

$ docker inspect --format \
  'user={{.Config.User}} readonly={{.HostConfig.ReadonlyRootfs}} capDrop={{json .HostConfig.CapDrop}} security={{json .HostConfig.SecurityOpt}}' \
  amazicare
user=10001:10001 readonly=true capDrop=["ALL"] security=["no-new-privileges:true"]

$ curl --include http://127.0.0.1:18080/api/health
HTTP/1.0 200 OK
...
{"status": "ok", "service": "AmaziCare", "demo_data": true}

$ docker compose config --quiet
Compose configuration is valid
```

Selected Dockerfile and Compose directives (the complete files are in the
source archive):

```dockerfile
FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8080 APP_NAME=AmaziCare
RUN groupadd --system --gid 10001 amazicare \
    && useradd --system --uid 10001 --gid amazicare \
       --no-create-home --shell /usr/sbin/nologin amazicare
WORKDIR /app
COPY --chown=10001:10001 app/ /app/
USER 10001:10001
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD python -c "from urllib.request import urlopen; urlopen('http://127.0.0.1:8080/api/health', timeout=2).read()"
CMD ["python", "-m", "server"]
```

```yaml
services:
  amazicare:
    image: amazicare:1.0.0
    ports:
      - "18080:8080"
    read_only: true
    cap_drop: [ALL]
    security_opt:
      - no-new-privileges:true
    restart: unless-stopped
```

#### Results obtained

The versioned image built successfully and the container returned HTTP 200.
The Docker health check converged to `healthy`; inspection showed the expected
UID/GID, read-only root filesystem, dropped capabilities, no-new-privileges
setting and zero restarts.

#### Verification performed

I inspected the image and running container, checked health with `curl`,
checked runtime restrictions with `docker inspect`, read container logs, and
validated the Compose model with `docker compose config --quiet`.

# Kubernetes orchestration implementation

#### Objective

I planned a declarative, internally exposed application with safe runtime
configuration, two replicas, health probes, resource bounds and a demonstrated
scale operation.

#### Activities performed

I created `k8s/configmap.yaml`, `k8s/deployment.yaml` and `k8s/service.yaml`.
The Deployment references the ConfigMap, asks for two replicas, uses startup,
readiness and liveness HTTP probes, and sets CPU/memory requests and limits.
The pod disables service-account token automount, runs as UID/GID 10001 with
the default seccomp profile, uses a read-only root filesystem, drops all
capabilities and prevents privilege escalation. The Service selects pods by
the `app=amazicare` label and exposes port 80 internally.

The first rollout failed because the kind node could not see Docker's local
image. I used `docker save amazicare:1.0.1 | docker exec -i
kawafresh-control-plane ctr -n k8s.io images import -` to load it into the
node's containerd store. I then applied the manifests and observed the rollout
succeed. I scaled the deployment from two replicas to three and back to two.

#### Evidence

This condensed excerpt reflects the applied ConfigMap, Deployment and
Service; the complete YAML manifests are in the source archive. All three
probes use `/api/health`.

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: amazicare-config
data:
  APP_NAME: AmaziCare
  PORT: "8080"
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: amazicare
spec:
  replicas: 2
  selector:
    matchLabels:
      app: amazicare
  template:
    metadata:
      labels:
        app: amazicare
    spec:
      automountServiceAccountToken: false
      securityContext:
        runAsNonRoot: true
        runAsUser: 10001
        runAsGroup: 10001
        seccompProfile:
          type: RuntimeDefault
      containers:
        - name: amazicare
          image: amazicare:1.0.1
          imagePullPolicy: IfNotPresent
          ports:
            - name: http
              containerPort: 8080
          envFrom:
            - configMapRef:
                name: amazicare-config
          resources:
            requests: {cpu: 50m, memory: 32Mi}
            limits: {cpu: 250m, memory: 128Mi}
          startupProbe:
            httpGet: {path: /api/health, port: http}
          readinessProbe:
            httpGet: {path: /api/health, port: http}
          livenessProbe:
            httpGet: {path: /api/health, port: http}
          securityContext:
            allowPrivilegeEscalation: false
            readOnlyRootFilesystem: true
            capabilities:
              drop: [ALL]
---
apiVersion: v1
kind: Service
metadata:
  name: amazicare
spec:
  type: ClusterIP
  selector:
    app: amazicare
  ports:
    - name: http
      port: 80
      targetPort: http
```

```text
$ kubectl apply -f k8s/
configmap/amazicare-config unchanged
deployment.apps/amazicare configured
service/amazicare unchanged

$ kubectl rollout status deployment/amazicare --timeout=120s
deployment "amazicare" successfully rolled out

$ kubectl get deployments,pods,services -l app=amazicare -o wide
deployment.apps/amazicare   2/2   2   2   ...   amazicare:1.0.1
pod/amazicare-...           1/1   Running   0   ...   10.244.0.11
pod/amazicare-...           1/1   Running   0   ...   10.244.0.12
service/amazicare           ClusterIP   10.96.20.2   <none>   80/TCP

$ curl --include http://127.0.0.1:18081/api/health
HTTP/1.0 200 OK
Content-Security-Policy: default-src 'self'; style-src 'self'; script-src 'self'; object-src 'none'; base-uri 'none'
...
{"status": "ok", "service": "AmaziCare", "demo_data": true}

$ kubectl scale deployment/amazicare --replicas=3
deployment.apps/amazicare scaled
deployment "amazicare" successfully rolled out
NAME        READY   UP-TO-DATE   AVAILABLE
amazicare   3/3     3            3

$ kubectl scale deployment/amazicare --replicas=2
deployment.apps/amazicare scaled
deployment "amazicare" successfully rolled out
NAME        READY   UP-TO-DATE   AVAILABLE
amazicare   2/2     2            2
```

At a later packaging-time check the local Kubernetes API endpoint refused
connections, and the previously used `kawafresh-control-plane` Docker
container no longer existed. The successful apply, rollout, health and scaling
outputs above were captured before this loss. I preserve that distinction:
the cluster was successfully exercised, but I cannot claim it remained
available at the end of packaging.

#### Results obtained

The version 1.0.1 Deployment reached two available replicas, and the internal
Service routed requests to both pod endpoints. Scaling to three and restoring
two replicas completed successfully. Configuration and operational evidence
remain in the project archive. The cluster's later disappearance means that
live Kubernetes availability could not be rechecked at final packaging time.

#### Verification performed

I parsed the manifests with client-side dry run, checked the Deployment
rollout, inspected pods and Service/endpoints, tested the health and
availability endpoints via port-forward, and observed successful 2-to-3-to-2
scaling. The final health response returned HTTP 200 and identified the
service as demo data.

# Testing and validation

#### Objective

I wanted to validate app behavior, asset delivery, HTTP error behavior,
container/service readiness and deployment behavior rather than relying only
on a successful image build.

#### Activities performed

I wrote five `unittest` cases covering the health response and security
headers, the three synthetic appointment records and schema, the homepage,
the CSS/JavaScript content types, and the 404 response for an unknown route.
I exercised the browser page, Docker health endpoint and Kubernetes
Service/health endpoint. I measured 25 sequential Docker health requests as a
small local smoke sample; this is not a concurrency or capacity test.

#### Evidence

```text
$ python3 -m unittest discover -s tests -v
test_appointments_are_synthetic_and_have_expected_fields ... ok
test_health_is_healthy_and_identifies_demo_data ... ok
test_homepage_is_served ... ok
test_static_assets_have_correct_content_types ... ok
test_unknown_path_returns_404 ... ok

Ran 5 tests in 0.078s
OK

$ scripts/network-check.sh http://127.0.0.1:18080/api/health
AmaziCare network verification | user=sabato host=DESKTOP-20DRHBO
HTTP response: {"status": "ok", "service": "AmaziCare", "demo_data": true}

$ curl --include http://127.0.0.1:18081/api/appointments
HTTP/1.0 200 OK
...
{"appointments": [{"clinic": "Riverside Community Clinic", ...},
                  {"clinic": "Riverside Community Clinic", ...},
                  {"clinic": "Hillview Health Centre", ...}]}

$ python3 - <<'PY'
import math
import statistics
import time
from urllib.request import urlopen

url = 'http://127.0.0.1:18080/api/health'
samples = []
statuses = set()
for _ in range(25):
    start = time.perf_counter()
    with urlopen(url, timeout=5) as response:
        statuses.add(response.status)
        response.read()
    samples.append((time.perf_counter() - start) * 1000)
ordered = sorted(samples)
p95 = ordered[math.ceil(0.95 * len(ordered)) - 1]
print(f'URL={url} requests={len(samples)} status={sorted(statuses)} median={statistics.median(samples):.2f}ms p95={p95:.2f}ms max={max(samples):.2f}ms')
print('Method: one client, 25 sequential localhost requests; smoke observation only, not a load test.')
PY
URL=http://127.0.0.1:18080/api/health requests=25 status=[200]
median=3.22ms p95=12.41ms max=60.86ms
Method: one client, 25 sequential localhost requests; smoke observation only,
not a load test.
```

**Figure 1.** Browser screenshot of the successfully rendered AmaziCare page
with all three fictional appointment slots. I captured the browser after
correcting static asset routing and CSP.

![Figure 1 - AmaziCare browser screenshot](evidence/figure-1-ui.png)

#### Results obtained

All five automated functional tests passed. The browser displayed all three
synthetic slots and the demo-only warning. Docker and the Kubernetes Service
returned healthy HTTP 200 responses during their respective verification
windows. The sequential Docker smoke sample had a 3.22 ms median, 12.41 ms
p95 and 60.86 ms maximum in this local environment; these numbers do not
represent production throughput or a load test.

#### Verification performed

I ran the unit suite, shell syntax checks, Kubernetes client-side dry run,
Compose validation, systemd unit verification, Docker health inspection,
browser rendering, `curl` status/response checks and Kubernetes rollout/scale
checks. I recorded terminal output and retained a browser screenshot in the
source archive.

# Challenges encountered and solutions applied

1. **Host port collision:** I found a listener on port 8080 before starting
   AmaziCare. I left the app's internal port unchanged and mapped host 18080
   for Docker; I used 18081 for Kubernetes port-forward.
2. **Kind image pull failure:** Docker's image store and kind's node
   containerd store were separate. Kubernetes reported `ErrImagePull` and
   `ImagePullBackOff`. I imported the local image into the node containerd
   store, then reapplied the release and confirmed rollout.
3. **Browser-only issues missed by API tests:** the first browser check found
   that `/styles.css` returned 404 and the inline script conflicted with the
   strict CSP. I added explicit static-asset routes and moved JavaScript into
   a same-origin `app.js`; I added tests for assets/CSP and retested the page.
4. **HTTP method check:** an initial `curl -I` used `HEAD`, which the minimal
   Python handler does not implement and therefore returned 501. I corrected
   the verification to use a real browser `GET` and `curl` `GET`, both of
   which returned the expected content. I did not misclassify that `HEAD`
   result as a failed `GET`.
5. **Cluster disappeared after validation:** the kind control-plane
   container was later absent and the Kubernetes API refused connections. I
   retained the successful rollout/health/scaling outputs and marked the
   final cluster state as unavailable rather than fabricating a final check.
6. **Missing publish destination and student details:** the provided GitHub
   link was a profile, not a repository; the proposed repository path returned
   404. I kept the source in a local Git repository and marked the name,
   registration number and remote publication as outstanding.

# Reflection and lessons learned

I learned to validate the complete user path, not just HTTP handlers: the
browser found missing static-file routing and a CSP/script mismatch that unit
tests did not initially cover. I also learned that a locally built image is
not automatically visible inside a kind node, and that replica readiness,
Service endpoints and image stores should all be checked during a deployment.

My operational choices were intentionally cautious. The system-user script
defaults to dry run because changing host accounts and `/opt` on a shared
machine is a privileged, persistent action. I used synthetic clinic slots,
no secrets, a non-root image identity, dropped capabilities and a
non-internet-facing ClusterIP Service. I would not deploy this demo with
patient data.

Before any real clinical use I would replace the demo server with a supported
production web stack, add authentication and authorization, validate and
encrypt any sensitive data, apply privacy and retention controls, deploy
through TLS ingress, and complete threat modelling, security review, image
scanning and load testing. Operational improvements would include a pinned
base-image digest, automated CI/CD, an SBOM, managed secrets, alerting and
cluster-level availability controls.

# Conclusion

I built AmaziCare from scenario design through application, Linux/network
automation, version control, Docker packaging, Kubernetes deployment and
validation. I corrected issues revealed by actual browser and cluster tests,
and I recorded what was and was not executed. The source and evidence are
ready for review in the local archive. Before submission I still need to enter
my name and registration number, publish the local Git history to an
assessor-accessible repository, update the URL, and rename the PDF using my
actual registration number.

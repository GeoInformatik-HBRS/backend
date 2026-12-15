# backend

GeoInformatik backend. The FastAPI application lives in `processor/`; see
[processor/README.md](processor/README.md) for setup, start, configuration and
test instructions. Quick start from this directory:

```bash
make local-setup
make local-run
```

## Container image and deployment

The frontend has its own image, Makefile and manifests in
`GeoInformatik-HBRS/frontend`; each service is built and deployed from its own
repository.

| | |
|---|---|
| Image | `registry.monstrino.com/geoinformatik/backend:<tag>` |
| Tag | first 10 characters of this repository's commit (`git rev-parse --short=10 HEAD`) |
| Platform | `linux/amd64` |
| Test namespace | `h-brs-geoinf-test` (`k8s/test/`) |
| Production namespace | `h-brs-geoinf-prod` (`k8s/prod/`) |

Commit first: the tag names the commit, not uncommitted changes.

```bash
make build                # docker build processor/ -> image:<tag>
make push-service         # build, log in (see below), docker push image:<tag>
make deploy-backend-test  # push, then apply namespace, Deployment, Service in h-brs-geoinf-test
make deploy-backend-prod  # the same for h-brs-geoinf-prod
```

The deploy targets use your **current kubectl context**; they never switch
context. Check it first with `kubectl config current-context`. They replace the
`GIT_SHA1` placeholder in `02-deployment.yaml` with the current tag before
`kubectl apply`, then wait for the rollout. Applying the manifest without the
Makefile leaves an image that does not exist, so nothing unrelated is deployed.

**Registry credentials** (`REG_USER`, `REG_PASS`) come from the environment
or from the ignored root `.env` (see `.env.example`); exported variables win.
The password is passed with `docker login --password-stdin` and never printed.
Without them, `push-service` uses an existing `docker login` for
`registry.monstrino.com`. These are Makefile credentials only; application
settings belong in `processor/.env` or the manifest's `env`.

### Mailpit and namespaces

Each namespace has its own Mailpit (SMTP `mailpit:1025`, web UI `8025`, both
ClusterIP only) with its own `mailpit-pvc`; the backend in a namespace sends
only to the Mailpit in the same namespace (`SMTP_MODE=smtp`, `SMTP_HOST=mailpit`,
`SMTP_PORT=1025`, `SMTP_FROM=noreply@example.test`). Recipients are mock
addresses at `example.test`.

Apply the namespace and Mailpit once, before the first application deploy:

```bash
kubectl apply -f k8s/test/00-namespace.yaml -f k8s/test/mailpit/   # test (already running)
kubectl apply -f k8s/prod/00-namespace.yaml -f k8s/prod/mailpit/   # production
```

Open a Mailpit web UI without exposing it publicly:

```bash
kubectl port-forward -n h-brs-geoinf-test svc/mailpit 8025:8025   # then http://127.0.0.1:8025
```

External prerequisites (not in this repository): access to the registry, a
kubectl context for the cluster, nodes that can pull from
`registry.monstrino.com`, and the tunnel through which browsers reach the
frontend. The backend itself is never exposed outside the cluster.

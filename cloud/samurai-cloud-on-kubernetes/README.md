# Samurai Cloud on Kubernetes

How this site itself runs: a static page generated from the repository, served by an unprivileged nginx container and deployed with Kustomize into a namespace that enforces the Kubernetes restricted Pod Security Standard.

## What gets deployed

`kubectl apply -k .` from the repository root applies the manifests in [`k8s/`](../../k8s):

| Resource | Purpose |
| --- | --- |
| `Namespace` `samurai-cloud` | Enforces the `restricted` Pod Security Standard |
| `Deployment` `samurai-cloud` | Two nginx replicas running as UID 101 with a read-only root filesystem and no Linux capabilities |
| `Service` `samurai-cloud` | Cluster-internal port 80, forwarded to the containers on 8080 |
| `NetworkPolicy` `samurai-cloud` | Allows inbound traffic on 8080 only and blocks all outbound traffic, since serving static files needs none |

The image is built by the multi-stage [`Dockerfile`](../../Dockerfile): a Python stage runs `tools/build_site.py`, and the final stage copies the generated files into `nginx/nginx-unprivileged`. GitHub Actions publishes it to `ghcr.io/simardeepsingh-zsh/samurai-cloud` on every push to `main`.

## Try it on a local cluster

With [kind](https://kind.sigs.k8s.io/) and Docker:

```sh
kind create cluster --name samurai
docker build -t samurai-cloud:dev .
kind load docker-image samurai-cloud:dev --name samurai

# point the deployment at the local image instead of GHCR
kustomize edit set image ghcr.io/simardeepsingh-zsh/samurai-cloud=samurai-cloud:dev
kubectl apply -k .
kubectl -n samurai-cloud rollout status deployment/samurai-cloud
kubectl -n samurai-cloud port-forward svc/samurai-cloud 8080:80
```

Open http://localhost:8080. Run `git checkout kustomization.yaml` afterwards to undo the image change.

## Remove it

```sh
kubectl delete -k .
kind delete cluster --name samurai
```

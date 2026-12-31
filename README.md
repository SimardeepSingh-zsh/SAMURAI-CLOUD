# Samurai Cloud

A community site for Hacktoberfest contributors. People add a profile, a hello-world script or a cloud project, and the site rebuilds itself from what's in this repository.

[![CI](https://github.com/SimardeepSingh-zsh/SAMURAI-CLOUD/actions/workflows/ci.yml/badge.svg)](https://github.com/SimardeepSingh-zsh/SAMURAI-CLOUD/actions/workflows/ci.yml)

## Run it

Preview on your computer (Python 3.9 or newer, nothing to install):

```sh
python3 tools/build_site.py
python3 -m http.server --directory dist 8000
```

Then open http://localhost:8000.

Run the container (nginx as a non-root user on port 8080):

```sh
docker build -t samurai-cloud .
docker run --rm -p 8080:8080 samurai-cloud
```

Deploy to Kubernetes:

```sh
kubectl apply -k .
kubectl -n samurai-cloud port-forward svc/samurai-cloud 8080:80
```

The manifests run two replicas in a namespace that enforces the restricted Pod Security Standard, with a read-only root filesystem and a network policy that blocks outbound traffic. [cloud/samurai-cloud-on-kubernetes](cloud/samurai-cloud-on-kubernetes) explains the setup and how to try it on a local kind cluster.

## How it works

| Path | What it does |
| --- | --- |
| `tools/build_site.py` | Reads `CONTRIBUTING.md`, `profiles/`, `scripts/` and `cloud/`, and writes the site to `dist/`. Everything contributors write is HTML-escaped and only `http(s)` links are kept. |
| `site/` | Page template, styles, script and fonts |
| `tests/` | `python3 -m pytest` |
| `Dockerfile`, `deploy/nginx.conf` | Builds the site, then serves it with `nginx-unprivileged` and security headers |
| `kustomization.yaml`, `k8s/` | Namespace, Deployment, Service and NetworkPolicy |
| `.github/workflows/ci.yml` | Runs the tests, builds the image, runs it and scans it with Trivy, validates the manifests, then publishes the image to `ghcr.io/simardeepsingh-zsh/samurai-cloud` on `main`. It can also deploy to GitHub Pages. |

---

### Share Your Cloud Projects

Do you have cloud-related projects, tips, or resources to share? We welcome contributions in the cloud directory! Whether it's a cloud deployment guide, a useful script, or best practices for cloud platforms, your contributions can help others learn and excel in cloud technologies.

Here's how you can contribute your cloud-related projects:

1. **Fork this repository.**
   
   If you haven't already, fork this repository to create your own copy that you can work on.

2. **Create a Cloud Project**

   If you're new to creating cloud projects, here are some steps to get started:

   - **Select a Cloud Platform:** Choose a cloud platform of your choice, such as AWS, Azure, Google Cloud, or any other.
   - **Define Your Project:** Clearly define what your cloud project aims to achieve. Is it a web app, a database deployment, or a serverless function?
   - **Set Up Your Cloud Environment:** Set up the necessary cloud resources and configurations for your project.
   - **Write Documentation:** Provide detailed instructions on how to deploy and use your cloud project. Include any code, configuration files, or infrastructure as code (IaC) scripts.
   - **Add Your Project:** Create a new directory in the `cloud` directory with a descriptive name for your project. Add all relevant files and documentation to this directory.

3. **Create a New Issue**

   - After adding your cloud project to the repository, create a new issue describing your contribution.
   - Mention that it's a cloud project and request the 'hacktoberfest' label to be added.

4. **Make a Pull Request with Your Changes**

   - Create a pull request with your changes to the repository. Ensure that your cloud project files are organized and well-documented.
   - Include a brief description of your project in the pull request.

Let's make the cloud directory a valuable resource for cloud enthusiasts during Hacktoberfest 2023!

Please make sure to add the 'hacktoberfest' label to relevant issues and pull requests related to cloud projects.

Happy Hacking!

🎃 HacktoberFest 2023 🎃
Welcome to Hacktoberfest 2023!

Use this project to make your contributions to open source projects on GitHub and be a part of the Hacktoberfest celebration.

<img align="center" alt="Devilman_Crybaby" src="https://github.com/SimardeepSingh-zsh/Devilman-Crybaby/blob/main/360_F_563160606_NTA8Avd2pSpAu5BtorTsCU613rMWTnxY.jpg"/>

What is Hacktoberfest?
Hacktoberfest is an annual celebration of open source software sponsored by Digital Ocean and GitHub. During the month of October, you can make your contributions to open source projects and earn cool swag.

Learn more at [Hacktoberfest Website](https://hacktoberfest.digitalocean.com/)

How to Contribute?
There are several ways to contribute to this project:

- Add your name and bio to CONTRIBUTING.md.
- Create a profile page in the profiles directory.
- Add a "Hello, World" script in your preferred programming language.
- Share your cloud projects in the cloud directory.
- Add the 'hacktoberfest' label to relevant issues and pull requests.

Choose one or all of these tasks, make a pull request, and be a part of Hacktoberfest 2023!

Getting Started
Here's how you can get started:

1. Fork this repository.
2. Clone your forked repository to your local machine.
3. Create a branch for your changes.
4. Make your changes and commit them.
5. Push your changes to your fork on GitHub.
6. Create a pull request.

Don't forget to star this repository if you had fun contributing!

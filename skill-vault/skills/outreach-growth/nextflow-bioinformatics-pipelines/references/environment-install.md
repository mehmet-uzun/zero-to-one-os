# Installing the runtime (the user does this)

This skill prints links; it never runs remote install scripts.

- Docker: `https://docs.docker.com/engine/install/` (Linux Engine) or `https://docs.docker.com/get-docker/` (Desktop for macOS and Windows).
- Singularity or Apptainer (HPC, no root): `https://apptainer.org/docs/admin/main/installation.html`, or the cluster's module system.
- Nextflow: `https://www.nextflow.io/docs/latest/install.html`. Verify with `nextflow -version` (23.04 or newer).
- Java 11 or newer: the distribution's package manager, or `https://adoptium.net/`. Set `NXF_JAVA_HOME` if several versions exist.
- sra-tools (optional): `https://github.com/ncbi/sra-tools/wiki` or `mamba install -c bioconda -c conda-forge sra-tools`.

If the host has no root and no container runtime, a real pipeline run is not possible there; say so.

# Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `permission denied ... Docker daemon socket` | User is not in the docker group. Add the user per the Docker post-install docs, log out and in fully, verify with `docker info`. |
| `Cannot connect to the Docker daemon` | Daemon not running (start the service or Docker Desktop). No privileged access: use `-profile singularity` if Singularity or Apptainer exists; otherwise report that no container runtime works here and stop. |
| Process killed, exit 137 | Out of memory. Add `--max_memory '16.GB' --max_cpus 4` (values that fit the host) or use a larger host; STAR indexing and GATK need tens of GB for human. |
| Test profile fails | Environmental: egress to registries or reference data, resource limits, broken install. It is not a data problem (toy data ships with the pipeline). Fix before touching real samples. |
| Run interrupted or failed late | Rerun the same command with `-resume`; completed processes are reused by input hash. Do not change inputs or the pinned `-r` between resumes. |
| HPC | Use `-profile singularity` (or the institution's profile, for example `singularity,slurm`). Executor settings need a site config; check the institution docs, do not assume a generic profile works. |
| Samplesheet error | Run `generate_samplesheet.py --validate`; check absolute paths, header names for the pinned version, empty `fastq_2` only for single-end. |

Declaring success: both must hold, never live console output alone.

```
grep "Pipeline completed successfully" .nextflow.log
ls results/multiqc/multiqc_report.html     # test_output/ for the test profile
```

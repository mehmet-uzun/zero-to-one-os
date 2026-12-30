# Accession to FASTQ

Never hand-roll a scraper or guess FTP paths. Use official endpoints or, if an NCBI/GEO MCP or tool server is connected, its search and run-info tools.

1. Find a dataset (topic only): GEO DataSets or SRA search web pages, filtered by organism and library strategy. Resolve a GSE to its GSMs and sample conditions on the GEO accession page.
2. Confirm: title, organism, platform, library strategy (RNA-Seq, WGS, WXS, ATAC-seq), library source and layout (paired or single) per run. Check these against the intended pipeline before downloading.
3. Resolve to run accessions (SRR/ERR/DRR): the SRA Run Selector page, or the ENA filereport endpoint:
   `https://www.ebi.ac.uk/ena/portal/api/filereport?accession=<PRJNA/SRP/SRR>&result=read_run&fields=run_accession,fastq_ftp,fastq_md5,library_strategy,library_layout&format=tsv`
   It returns direct FASTQ URLs and md5 checksums, so `sra-tools` is not needed.
4. Decision point: show the list of runs and total size; ask which subset to download. State filename pattern, source host and total size before downloading anything.
5. Download.
   - Direct URL: `curl -L -o <name>.fastq.gz "<url>"`, then verify the md5 from step 3.
   - Accession only (needs `sra-tools`): `prefetch <SRR> -O ./sra_cache` then `fasterq-dump ./sra_cache/<SRR> --split-files -O ./fastq_out` then `gzip ./fastq_out/*.fastq`. `--split-files` is required for paired-end (writes `_1` and `_2`, which the samplesheet script recognizes).
   - Files deposited directly on GEO: list the series supplementary files on the GEO page first; it is simpler than going through SRA.
6. Feed the FASTQ directory to `scripts/generate_samplesheet.py`.

Controlled-access data (dbGaP and similar) needs the user's own approved credentials and handling; do not attempt it from this skill.

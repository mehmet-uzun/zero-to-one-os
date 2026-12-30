# Optional: batch model inference inside a pipeline

Use only when a pipeline stage must score records with a model. Load the model once per worker, not once per batch, with a class-based batch mapper in a distributed dataset engine (Ray Data is one open-source option; Spark pandas UDFs and similar mechanisms follow the same shape).

```python
import ray

class BatchInference:
    def __init__(self):
        self.model = load_model()          # once per worker

    def __call__(self, batch):
        return {"prediction": self.model(batch["input"])}

ds = ray.data.read_parquet("input/")
out = ds.map_batches(BatchInference, batch_size=32, num_gpus=1)   # drop num_gpus for CPU-only
out.write_parquet("output/")
```
Notes
- Requirements: `pip install -U "ray[data]"`; optional, local, no paid service.
- Streaming execution handles data larger than memory; set `batch_size` to fit the model.
- Prefer plain pandas for under about 1 GB on one machine; a distributed engine pays off from roughly 100 GB or when GPUs are needed.
- Apply the same gates: reconcile input and output row counts, and make the write idempotent (overwrite the partition).

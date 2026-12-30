# Distributed strategy and Lightning structure

## Strategy by model size
| Model size | Strategy | Note |
|---|---|---|
| under about 500M parameters | `ddp` (data parallel) | default for most vision models and small transformers |
| about 500M and above | `fsdp` (sharded) | shards parameters, gradients, optimizer state |
| very large, need fine control | `deepspeed` (zero-redundancy) | separate install |
Configure: `L.Trainer(strategy="ddp", accelerator="gpu", devices=4)`. Start single device with `fast_dev_run=True` (one batch through train, val, test) before scaling.

## Structure
- LightningModule: `__init__` (call `self.save_hyperparameters()`), `training_step`, `validation_step`, `test_step`, `predict_step`, `configure_optimizers`. Use `self.device`, not `.cuda()`. Log with `self.log(...)`; pass `batch_size=y.size(0)` (Lightning cannot infer it reliably from custom batches, which skews epoch means) and `sync_dist=True` for validation and test metrics under multi-device.
- LightningDataModule: `prepare_data` (by default local rank 0 on each node, not once globally; download only, idempotent, no state), `setup(stage)` (per process, create datasets), dataloader methods.
- Trainer: callbacks `ModelCheckpoint`, `EarlyStopping`, `LearningRateMonitor`; `seed_everything(seed)` and `deterministic=True` for reproducibility.
- Defaults in templates: `devices=1`, `logger=False`. Turn on a local CSV logger or a cloud tracker as a conscious choice (cloud tracking sends run data to a third party).
- Resume and load: `trainer.fit(model, datamodule=dm, ckpt_path="path.ckpt")` and `trainer.test(model, datamodule=dm, ckpt_path="path.ckpt")`; load only checkpoints you produced (they are pickle-based; `weights_only=True` for plain `torch.load`). Lightning releases before the checkpoint-loading security fixes (the reviewed source pins 2.6.6) should not load untrusted checkpoints; verify the version you install against the release notes before pinning.
- Final evaluation under DDP can duplicate padded samples to equalize ranks, so metrics can differ slightly; for exact full-coverage test numbers run the final evaluation on a single device.
- Real data: split by independent subject, group or time (never random rows of dependent samples), and keep the test set out of model selection.
- Loggers: TensorBoard, CSV, MLflow, W&B. The Neptune logger was removed in recent releases.
- LR scheduler `verbose` argument no longer exists in PyTorch; log the learning rate instead.
- `random_split` shares one transform across splits; wrap the subset to give validation non-augmenting transforms.

## Templates
`scripts/template_lightning_module.py`, `scripts/template_datamodule.py`, `scripts/quick_trainer_setup.py` (basic, debug, single GPU, DDP, FSDP, DeepSpeed, overfit test, time-limited, reproducible).
Check: `python3 -m py_compile scripts/*.py`. Running needs `pip install torch lightning`.

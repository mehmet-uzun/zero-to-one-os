# Deep learning training idioms (PyTorch)

Use for DL jobs only. Each item: do this, not that.

1. Device-agnostic: `device = torch.device("cuda" if torch.cuda.is_available() else "cpu")`, then `model.to(device)`. Not `.cuda()` hardcoded.
2. Seeds:
```python
def set_seed(seed: int = 42) -> None:
    torch.manual_seed(seed); torch.cuda.manual_seed_all(seed)
    np.random.seed(seed); random.seed(seed)
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False
```
Document remaining GPU nondeterminism.
3. Shape notes in `forward` comments, for example `# x: (B, C, H, W) -> (B, 32, H, W)`.
4. Layers defined in `__init__`, never created inside `forward`. Explicit init (`kaiming_normal_` for ReLU layers, zeros for biases, ones/zeros for norm layers) via `model.apply(init_fn)`.
5. Loop:
```python
model.train()
for x, y in loader:
    x, y = x.to(device), y.to(device)
    optimizer.zero_grad(set_to_none=True)
    with torch.amp.autocast("cuda", enabled=scaler is not None):
        loss = criterion(model(x), y)
    if scaler is not None:
        scaler.scale(loss).backward()
        scaler.unscale_(optimizer)          # unscale before clipping
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        scaler.step(optimizer); scaler.update()
    else:
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
```
`.item()` only for logging, after backward.
6. Validation: `model.eval()` plus `@torch.no_grad()`. Forgetting eval leaves dropout on and BatchNorm on batch statistics.
7. DataLoader: `num_workers>0`, `pin_memory=True`, `persistent_workers=True`, `drop_last=True` for BatchNorm training; custom `collate_fn` with `pad_sequence` for variable length.
8. Checkpoints hold full state (epoch, model, optimizer, loss) so training can resume; load with `torch.load(path, map_location="cpu", weights_only=True)` (Lightning: `ckpt_path=` on `fit`/`test`; only your own checkpoints, never untrusted files). Save `state_dict`, not the pickled model.
9. Memory: `torch.utils.checkpoint.checkpoint(block, x, use_reentrant=False)` trades compute for memory; `torch.compile(model)` (PyTorch 2+) for speed, start with default mode.
10. Avoid in-place ops that break autograd (`relu(inplace=True)` on needed tensors, `x += residual`).
Profile with `torch.profiler` and inspect memory with `torch.cuda.memory_summary()` before optimizing.

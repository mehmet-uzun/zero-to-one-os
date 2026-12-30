# Architecture selection

Indicative figures from public vendor benchmarks on a datacenter GPU at 640 px; they vary with hardware, resolution, batch size and software version. Re-measure on your target before deciding.

## Requirement to architecture
| Requirement | Architecture family | Why |
|---|---|---|
| Real-time (over 30 FPS) | single-stage lightweight detector, RT-DETR | optimized for speed |
| High accuracy | two-stage detector, DINO-style transformer | better localization |
| Small objects | tiled inference (SAHI) with a single-stage detector, or two-stage with feature pyramid | multi-scale detection |
| Edge deployment | nano/small single-stage, MobileNet-SSD class | lightweight |
| No NMS wanted | DETR, DINO, RT-DETR | end-to-end transformer detectors |

## Detection (indicative)
| Model | Latency | COCO mAP | Best for |
|---|---|---|---|
| YOLOv8n | 1.2 ms | 37.3 | edge, mobile, real-time |
| YOLOv8s | 2.1 ms | 44.9 | balanced |
| YOLOv8m | 4.2 ms | 50.2 | general purpose |
| YOLOv8l | 6.8 ms | 52.9 | high accuracy |
| YOLOv8x | 10.1 ms | 53.9 | maximum accuracy |
| RT-DETR-L | 5.3 ms | 53.0 | transformer, no NMS |
| Faster R-CNN R50 | 46 ms | 40.2 | two-stage, quality |
| DINO 4-scale | 85 ms | 49.0 | transformer, accuracy |

The YOLOv8 family is AGPL-licensed; see the licence note in SKILL.md.

## Segmentation (indicative)
| Model | Type | Latency | Best for |
|---|---|---|---|
| YOLOv8-seg | instance | 4.5 ms | real-time instances |
| Mask R-CNN | instance | 67 ms | high-quality masks |
| SAM | promptable | 50 ms | zero-shot segmentation |
| DeepLabV3+ | semantic | 25 ms | scene parsing |
| SegFormer | semantic | 15 ms | efficient semantic |

## CNN versus vision transformer
| Aspect | CNN (single-stage, two-stage) | Transformer (DETR, DINO) |
|---|---|---|
| Training data needed | 1K-10K images | 10K-100K+ images |
| Training time | fast | slow, more epochs |
| Inference speed | faster | slower |
| Small objects | good with feature pyramid | needs multi-scale |
| Global context | limited | excellent |

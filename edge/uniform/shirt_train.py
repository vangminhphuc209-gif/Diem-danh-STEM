"""
shirt_train.py — Huan luyen bo phan loai AO: ao_co_do / ao_doan / khac  (PyTorch, CPU).

Mo hinh: MobileNetV3-Small (trong so ImageNet san co cua torchvision) -> tinh chinh tren
edge/data/shirt_dataset (tao bang uniform/shirt_dataset_build.py).
Xuat:    edge/data/shirt_model.onnx  +  edge/data/shirt_labels.json   (tram doc bang OpenCV DNN)

Chay:  python uniform/shirt_train.py [--epochs 6]
"""
import argparse
import json
import os
import time

import torch
import torch.nn as nn
from torch.utils.data import DataLoader
from torchvision import datasets, models, transforms

EDGE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(EDGE, "data")
DS = os.path.join(DATA, "shirt_dataset")
ONNX_PATH = os.path.join(DATA, "shirt_model.onnx")
PT_PATH = os.path.join(DATA, "shirt_model.pt")
LABELS_PATH = os.path.join(DATA, "shirt_labels.json")
IMG = 128
MEAN, STD = [0.485, 0.456, 0.406], [0.229, 0.224, 0.225]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--epochs", type=int, default=6)
    ap.add_argument("--threads", type=int, default=6)
    ap.add_argument("--export-only", action="store_true")
    args = ap.parse_args()
    if args.export_only:
        return export_onnx()
    torch.set_num_threads(args.threads)
    torch.manual_seed(0)

    train_tf = transforms.Compose([
        transforms.RandomResizedCrop(IMG, scale=(0.6, 1.0), ratio=(0.75, 1.33)),
        transforms.RandomHorizontalFlip(),          # sao giua / huy hieu 2 ben deu gap
        transforms.ColorJitter(0.35, 0.30, 0.15, 0.02),   # hue jitter NHO: mau ao la dac trung chinh
        transforms.RandomApply([transforms.GaussianBlur(5, (0.1, 1.6))], p=0.35),  # camera xa / mo
        transforms.ToTensor(),
        transforms.Normalize(MEAN, STD),
    ])
    val_tf = transforms.Compose([transforms.Resize((IMG, IMG)), transforms.ToTensor(), transforms.Normalize(MEAN, STD)])
    tr = datasets.ImageFolder(os.path.join(DS, "train"), train_tf)
    va = datasets.ImageFolder(os.path.join(DS, "val"), val_tf)
    print(f"[TRAIN] nhan={tr.classes} | train={len(tr)} val={len(va)}")
    tl = DataLoader(tr, batch_size=48, shuffle=True, num_workers=0)
    vl = DataLoader(va, batch_size=96, shuffle=False, num_workers=0)

    m = models.mobilenet_v3_small(weights=models.MobileNet_V3_Small_Weights.IMAGENET1K_V1)
    m.classifier[3] = nn.Linear(m.classifier[3].in_features, len(tr.classes))
    opt = torch.optim.AdamW(m.parameters(), lr=1e-3, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=2e-3, total_steps=args.epochs * len(tl))
    loss_fn = nn.CrossEntropyLoss(label_smoothing=0.05)

    best, best_state = -1.0, None
    for ep in range(args.epochs):
        m.train(); t0 = time.time(); tot = 0.0
        for x, y in tl:
            opt.zero_grad(); loss = loss_fn(m(x), y); loss.backward(); opt.step(); sched.step()
            tot += float(loss) * len(y)
        m.eval(); correct = 0; conf = torch.zeros(len(tr.classes), len(tr.classes), dtype=torch.long)
        with torch.no_grad():
            for x, y in vl:
                p = m(x).argmax(1)
                correct += int((p == y).sum())
                for a, b in zip(y, p):
                    conf[a, b] += 1
        acc = correct / max(1, len(va))
        print(f"  epoch {ep + 1}/{args.epochs}: loss {tot / len(tr):.3f} | val acc {acc * 100:.1f}% | {time.time() - t0:.0f}s")
        if acc > best:
            best, best_state, best_conf = acc, {k: v.clone() for k, v in m.state_dict().items()}, conf.clone()

    m.load_state_dict(best_state); m.eval()
    print(f"[TRAIN] tot nhat val acc {best * 100:.1f}% | ma tran nham (hang=that, cot=du doan) {tr.classes}:")
    for i, row in enumerate(best_conf.tolist()):
        print(f"     {tr.classes[i]:>9}: {row}")
    torch.save({"state": m.state_dict(), "classes": tr.classes}, PT_PATH)
    with open(LABELS_PATH, "w", encoding="utf-8") as f:
        json.dump({"labels": tr.classes, "img": IMG, "mean": MEAN, "std": STD, "val_acc": best}, f, ensure_ascii=False, indent=2)
    export_onnx(m)


def export_onnx(m=None):
    if m is None:   # chi xuat lai tu file .pt (python uniform/shirt_train.py --export-only)
        ck = torch.load(PT_PATH, weights_only=True)
        m = models.mobilenet_v3_small()
        m.classifier[3] = nn.Linear(m.classifier[3].in_features, len(ck["classes"]))
        m.load_state_dict(ck["state"])
    m.eval()
    torch.onnx.export(m, torch.zeros(1, 3, IMG, IMG), ONNX_PATH, input_names=["input"], output_names=["logits"],
                      opset_version=17, dynamo=False)
    print(f"[TRAIN] Da luu {ONNX_PATH}")


if __name__ == "__main__":
    main()

"""Optional: two CPU processes with PyTorch Gloo. See README before running."""
from __future__ import annotations
import torch
from torch import distributed as dist
from torch.nn.parallel import DistributedDataParallel as DDP


def main():
    dist.init_process_group('gloo')
    try:
        world = dist.get_world_size()
        if world != 2:
            raise ValueError('launch exactly two processes')
        rank = dist.get_rank()
        layer = torch.nn.Linear(1, 1, bias=False)
        torch.nn.init.zeros_(layer.weight)
        model = DDP(layer)
        x = torch.ones(1 if rank == 0 else 3, 1)
        y = x * (1.0 if rank == 0 else 3.0)
        total = torch.tensor([x.shape[0]], dtype=torch.float32)
        dist.all_reduce(total, op=dist.ReduceOp.SUM)
        for mode, expected in [('local_mean', -2.0), ('global_mean', -2.5)]:
            model.zero_grad(set_to_none=True)
            per_item = 0.5 * (model(x) - y).square()
            if mode == 'local_mean':
                loss = per_item.mean()
            else:
                loss = per_item.sum() * world / total.item()
            loss.backward()
            grad = layer.weight.grad.item()
            if rank == 0:
                print(mode, grad, flush=True)
            assert abs(grad - expected) < 1e-6
    finally:
        dist.destroy_process_group()


if __name__ == '__main__':
    main()

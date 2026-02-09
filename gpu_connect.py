import torch

print("CUDA available:", torch.cuda.is_available())
if torch.cuda.is_available():
    print("GPU:", torch.cuda.get_device_name(0))
    x = torch.rand(4096, 4096, device="cuda")
    y = x @ x
    torch.cuda.synchronize()
    print("Did a GPU matmul. Done.")

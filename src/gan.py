import torch
import torch.nn as nn
from torch.nn.utils import spectral_norm


def conv(cin, cout, k=3, s=1, d=1):
    return nn.Sequential(nn.Conv2d(cin, cout, k, s, d * (k // 2), dilation=d), nn.LeakyReLU(0.2, True))


class Up(nn.Module):
    def __init__(self, cin, cout):
        super().__init__()
        self.up = nn.Upsample(scale_factor=2, mode="nearest")
        self.conv = nn.Sequential(conv(cin, cout), conv(cout, cout))

    def forward(self, x, skip):
        return self.conv(torch.cat([self.up(x), skip], 1))


class Generator(nn.Module):
    """U-Net: (masked image, mask, noise) -> completed image.
    Dilated convolutions in the bottleneck widen the receptive field."""

    def __init__(self, base=48):
        b = base
        super().__init__()
        self.e1 = nn.Sequential(conv(5, b, 5), conv(b, b))
        self.e2 = nn.Sequential(conv(b, 2 * b, 3, 2), conv(2 * b, 2 * b))
        self.e3 = nn.Sequential(conv(2 * b, 4 * b, 3, 2), conv(4 * b, 4 * b))
        self.e4 = nn.Sequential(conv(4 * b, 8 * b, 3, 2), conv(8 * b, 8 * b))
        self.mid = nn.Sequential(*[conv(8 * b, 8 * b, 3, 1, d) for d in (2, 4, 8, 1)])
        self.u3 = Up(8 * b + 4 * b, 4 * b)
        self.u2 = Up(4 * b + 2 * b, 2 * b)
        self.u1 = Up(2 * b + b, b)
        self.out = nn.Conv2d(b, 3, 3, padding=1)

    def forward(self, masked, mask, z=None):
        if z is None:
            z = torch.randn_like(mask)
        x1 = self.e1(torch.cat([masked, mask, z * mask], 1))
        x2 = self.e2(x1)
        x3 = self.e3(x2)
        x4 = self.mid(self.e4(x3))
        y = self.u1(self.u2(self.u3(x4, x3), x2), x1)
        return torch.tanh(self.out(y))


class PatchDiscriminator(nn.Module):
    """Judges 16x16 patches: real image or completed image? (spectral norm, hinge loss)"""

    def __init__(self, base=64):
        super().__init__()
        b = base
        sn = spectral_norm
        self.net = nn.Sequential(
            sn(nn.Conv2d(4, b, 4, 2, 1)), nn.LeakyReLU(0.2, True),
            sn(nn.Conv2d(b, 2 * b, 4, 2, 1)), nn.LeakyReLU(0.2, True),
            sn(nn.Conv2d(2 * b, 4 * b, 4, 2, 1)), nn.LeakyReLU(0.2, True),
            sn(nn.Conv2d(4 * b, 4 * b, 3, 1, 1)), nn.LeakyReLU(0.2, True),
            sn(nn.Conv2d(4 * b, 1, 3, 1, 1)))

    def forward(self, img, mask):
        return self.net(torch.cat([img, mask], 1))

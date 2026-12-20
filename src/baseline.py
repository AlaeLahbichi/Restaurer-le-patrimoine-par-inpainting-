import cv2
import numpy as np


def opencv_inpaint(img, mask, method="telea", radius=5):
    """Classical diffusion-based inpainting (no learning). img uint8 HWC, mask {0,1} HW."""
    flag = cv2.INPAINT_TELEA if method == "telea" else cv2.INPAINT_NS
    m = (mask > 0.5).astype(np.uint8) * 255
    bgr = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
    out = cv2.inpaint(bgr, m, radius, flag)
    return cv2.cvtColor(out, cv2.COLOR_BGR2RGB)

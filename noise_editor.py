"""
Noise manipulation engine for interactive editing of diffusion model initial noise.
"""
import torch
import numpy as np
from PIL import Image
from typing import Tuple, Optional


class NoiseEditor:
    """Manages noise tensor state and editing operations."""

    def __init__(self, width: int, height: int, device: str = "cuda", latent_channels: int = 4, vae_scale_factor: int = 8):
        """
        Initialize noise editor.

        Args:
            width: Image width
            height: Image height
            device: torch device (cuda/cpu)
            latent_channels: Number of latent channels (4 for SDXL, 16 for FLUX)
            vae_scale_factor: VAE compression factor (8 for SDXL, 16 for FLUX)
        """
        self.width = width
        self.height = height
        self.device = device
        self.latent_channels = latent_channels
        self.vae_scale_factor = vae_scale_factor

        # Latent dimensions (VAE compresses by vae_scale_factor)
        self.latent_height = height // vae_scale_factor
        self.latent_width = width // vae_scale_factor

        # Initialize noise tensor
        self.noise = None
        self.selection_box = None  # (x1, y1, x2, y2) in latent space
        self.saved_noise = None  # Backup of noise for move operations

    def initialize_noise(self, seed: Optional[int] = None) -> torch.Tensor:
        """
        Create initial Gaussian noise.

        Args:
            seed: Random seed for reproducibility

        Returns:
            Noise tensor of shape [1, latent_channels, H//8, W//8]
        """
        if seed is not None:
            generator = torch.Generator(device=self.device).manual_seed(seed)
        else:
            generator = None

        # Latent shape: [batch, latent_channels, H//8, W//8]
        self.noise = torch.randn(
            (1, self.latent_channels, self.latent_height, self.latent_width),
            generator=generator,
            device=self.device,
            dtype=torch.float16
        )

        # Clear saved noise when initializing new noise
        self.saved_noise = None

        return self.noise

    def set_selection(self, x1: int, y1: int, x2: int, y2: int):
        """
        Set selection box in pixel coordinates.

        Args:
            x1, y1: Top-left corner
            x2, y2: Bottom-right corner
        """
        # Convert to latent space coordinates
        lx1 = max(0, min(x1 // self.vae_scale_factor, self.latent_width))
        ly1 = max(0, min(y1 // self.vae_scale_factor, self.latent_height))
        lx2 = max(0, min(x2 // self.vae_scale_factor, self.latent_width))
        ly2 = max(0, min(y2 // self.vae_scale_factor, self.latent_height))

        # Ensure valid box
        if lx2 > lx1 and ly2 > ly1:
            # If selection changed, save current noise as backup
            if self.selection_box != (lx1, ly1, lx2, ly2):
                self.save_noise()
            self.selection_box = (lx1, ly1, lx2, ly2)
        else:
            self.selection_box = None

    def clear_selection(self):
        """Clear current selection and restore saved noise if exists."""
        self.selection_box = None
        # Restore saved noise if it exists
        if self.saved_noise is not None:
            self.noise = self.saved_noise.clone()
            self.saved_noise = None

    def reinit_region(self, seed: Optional[int] = None) -> torch.Tensor:
        """
        Replace selected region with new Gaussian noise.
        Always works from the saved (original) noise to avoid accumulating changes.

        Args:
            seed: Random seed for new noise

        Returns:
            Updated noise tensor
        """
        if self.noise is None or self.selection_box is None:
            return self.noise

        x1, y1, x2, y2 = self.selection_box

        # Use saved noise as base if available (like move_region does)
        if self.saved_noise is not None:
            base_noise = self.saved_noise
        else:
            base_noise = self.noise.clone()
            self.saved_noise = base_noise.clone()

        if seed is not None:
            generator = torch.Generator(device=self.device).manual_seed(seed)
        else:
            generator = None

        # Generate new noise for selected region
        new_noise = torch.randn(
            (1, self.latent_channels, y2 - y1, x2 - x1),
            generator=generator,
            device=self.device,
            dtype=torch.float16
        )

        # Start with base noise and replace region
        self.noise = base_noise.clone()
        self.noise[:, :, y1:y2, x1:x2] = new_noise

        return self.noise

    def save_noise(self):
        """Save current noise state for later restoration."""
        if self.noise is not None:
            self.saved_noise = self.noise.clone()

    def move_region(self, dst_x1: int, dst_y1: int, old_box: Optional[Tuple] = None, seed: Optional[int] = None) -> torch.Tensor:
        """
        Move selected region to new location, only filling gaps where original noise is exposed.

        Args:
            dst_x1, dst_y1: Destination top-left corner (in pixel coords)
            old_box: Previous box position (if None, uses current selection_box as source)
            seed: Random seed for filling empty space

        Returns:
            Updated noise tensor
        """
        if self.noise is None or self.selection_box is None:
            return self.noise

        # Use saved noise as base if available
        if self.saved_noise is not None:
            base_noise = self.saved_noise
        else:
            base_noise = self.noise.clone()
            self.saved_noise = base_noise.clone()

        # Determine source box (where to copy FROM)
        if old_box is not None:
            src_x1, src_y1, src_x2, src_y2 = old_box
        else:
            src_x1, src_y1, src_x2, src_y2 = self.selection_box

        # Convert destination to latent coords
        dst_lx1 = dst_x1 // self.vae_scale_factor
        dst_ly1 = dst_y1 // self.vae_scale_factor

        # Calculate region size
        width = src_x2 - src_x1
        height = src_y2 - src_y1

        # Ensure destination is within bounds
        dst_lx1 = max(0, min(dst_lx1, self.latent_width - width))
        dst_ly1 = max(0, min(dst_ly1, self.latent_height - height))
        dst_lx2 = dst_lx1 + width
        dst_ly2 = dst_ly1 + height

        # Start with saved base noise
        self.noise = base_noise.clone()

        # Copy region from source to destination
        region_copy = base_noise[:, :, src_y1:src_y2, src_x1:src_x2].clone()
        self.noise[:, :, dst_ly1:dst_ly2, dst_lx1:dst_lx2] = region_copy

        # Update selection to new location
        self.selection_box = (dst_lx1, dst_ly1, dst_lx2, dst_ly2)

        return self.noise

    def to_image(self, show_selection: bool = True, rgb_mode: bool = True) -> Image.Image:
        """
        Convert noise tensor to displayable image.

        Args:
            show_selection: Whether to draw selection box overlay
            rgb_mode: If True, visualize first 3 channels as RGB; if False, use grayscale

        Returns:
            PIL Image
        """
        if self.noise is None:
            # Return blank image
            return Image.new('RGB', (self.width, self.height), color='black')

        # Convert to numpy
        noise_np = self.noise[0].cpu().float().numpy()  # Shape: [4, H//8, W//8]

        if rgb_mode:
            # Use first 3 channels as RGB
            rgb_np = noise_np[:3]  # Shape: [3, H//8, W//8]

            # Normalize each channel independently to 0-255 (clip to ±3 std devs)
            rgb_normalized = []
            for i in range(3):
                channel = rgb_np[i]
                channel = np.clip(channel, -3, 3)
                channel = ((channel + 3) / 6 * 255).astype(np.uint8)
                rgb_normalized.append(channel)

            # Stack channels: [3, H, W] -> [H, W, 3]
            rgb_stacked = np.stack(rgb_normalized, axis=-1)

            # Create image and resize
            img = Image.fromarray(rgb_stacked, mode='RGB')
            img = img.resize((self.width, self.height), Image.NEAREST)
        else:
            # Grayscale mode: take mean across channels
            noise_gray = noise_np.mean(axis=0)

            # Normalize to 0-255 range (clip to ±3 std devs)
            noise_gray = np.clip(noise_gray, -3, 3)
            noise_gray = ((noise_gray + 3) / 6 * 255).astype(np.uint8)

            # Resize to full resolution
            img = Image.fromarray(noise_gray, mode='L')
            img = img.resize((self.width, self.height), Image.NEAREST)

            # Convert to RGB for overlay
            img = img.convert('RGB')

        # Draw selection box if exists
        if show_selection and self.selection_box is not None:
            from PIL import ImageDraw
            draw = ImageDraw.Draw(img)

            # Convert latent coords back to pixel coords
            x1, y1, x2, y2 = self.selection_box
            px1, py1 = x1 * self.vae_scale_factor, y1 * self.vae_scale_factor
            px2, py2 = x2 * self.vae_scale_factor, y2 * self.vae_scale_factor

            # Draw lime dashed rectangle
            draw.rectangle([px1, py1, px2, py2], outline='lime', width=2)

        return img

    def get_noise_tensor(self) -> torch.Tensor:
        """Get current noise tensor."""
        return self.noise

    def set_noise_tensor(self, noise: torch.Tensor):
        """Set noise tensor directly."""
        self.noise = noise.to(self.device)

    def get_selection_info(self) -> Optional[dict]:
        """Get selection box information."""
        if self.selection_box is None:
            return None

        x1, y1, x2, y2 = self.selection_box
        return {
            'x1': x1 * self.vae_scale_factor,
            'y1': y1 * self.vae_scale_factor,
            'x2': x2 * self.vae_scale_factor,
            'y2': y2 * self.vae_scale_factor,
            'width': (x2 - x1) * self.vae_scale_factor,
            'height': (y2 - y1) * self.vae_scale_factor
        }

    def draw_selection_on_image(self, img: Image.Image, color: str = 'lime') -> Image.Image:
        """
        Draw selection box on any image (e.g., generated output).

        Args:
            img: PIL Image to draw selection on
            color: Box color (default: 'lime')

        Returns:
            Image with selection box overlay
        """
        if self.selection_box is None:
            return img

        from PIL import ImageDraw

        # Make a copy to avoid modifying original
        img_copy = img.copy()
        draw = ImageDraw.Draw(img_copy)

        # Convert latent coords to pixel coords
        x1, y1, x2, y2 = self.selection_box
        px1, py1 = x1 * self.vae_scale_factor, y1 * self.vae_scale_factor
        px2, py2 = x2 * self.vae_scale_factor, y2 * self.vae_scale_factor

        # Draw rectangle with specified color
        draw.rectangle([px1, py1, px2, py2], outline=color, width=3)

        return img_copy

    def draw_two_boxes_on_image(self, img: Image.Image, old_box: tuple, new_box: tuple) -> Image.Image:
        """
        Draw two selection boxes on image (for before/after visualization).

        Args:
            img: PIL Image to draw on
            old_box: Old selection box in latent coords (x1, y1, x2, y2)
            new_box: New selection box in latent coords (x1, y1, x2, y2)

        Returns:
            Image with both boxes drawn
        """
        from PIL import ImageDraw

        img_copy = img.copy()
        draw = ImageDraw.Draw(img_copy)

        # Draw old box (red)
        if old_box:
            x1, y1, x2, y2 = old_box
            px1, py1 = x1 * self.vae_scale_factor, y1 * self.vae_scale_factor
            px2, py2 = x2 * self.vae_scale_factor, y2 * self.vae_scale_factor
            draw.rectangle([px1, py1, px2, py2], outline='red', width=3)

        # Draw new box (lime)
        if new_box:
            x1, y1, x2, y2 = new_box
            px1, py1 = x1 * self.vae_scale_factor, y1 * self.vae_scale_factor
            px2, py2 = x2 * self.vae_scale_factor, y2 * self.vae_scale_factor
            draw.rectangle([px1, py1, px2, py2], outline='lime', width=3)

        return img_copy

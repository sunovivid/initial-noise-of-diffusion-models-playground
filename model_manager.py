"""
Model manager for loading and running SDXL-Turbo and FLUX-schnell diffusion models.
"""
import torch
from diffusers import AutoPipelineForText2Image, FluxPipeline
from typing import Optional, Literal
import gc


class ModelManager:
    """Manages model loading and inference for multiple diffusion models."""

    def __init__(self, device: str = "cuda"):
        """
        Initialize model manager.

        Args:
            device: Device to load models on (cuda/cpu)
        """
        self.device = device
        self.current_model = None
        self.current_model_name = None
        self.pipeline = None

        # Model configurations
        self.model_configs = {
            "SDXL": {
                "model_id": "stabilityai/stable-diffusion-xl-base-1.0",
                "width": 1024,
                "height": 1024,
                "steps": 30,
                "guidance_scale": 7.5,
                "latent_channels": 4,
                "vae_scale_factor": 8,
                "pipeline_class": AutoPipelineForText2Image
            },
            "SDXL-Turbo": {
                "model_id": "stabilityai/sdxl-turbo",
                "width": 512,
                "height": 512,
                "steps": 1,
                "guidance_scale": 0.0,
                "latent_channels": 4,
                "vae_scale_factor": 8,
                "pipeline_class": AutoPipelineForText2Image
            },
            "FLUX-schnell": {
                "model_id": "black-forest-labs/FLUX.1-schnell",
                "width": 1024,
                "height": 1024,
                "steps": 4,
                "guidance_scale": 0.0,
                "latent_channels": 16,
                "vae_scale_factor": 8,
                "pipeline_class": FluxPipeline
            }
        }

    def load_model(self, model_name: str):
        """
        Load specified model.

        Args:
            model_name: Name of model to load (SDXL-Turbo or FLUX-schnell)
        """
        if model_name not in self.model_configs:
            raise ValueError(f"Unknown model: {model_name}")

        # If same model already loaded, skip
        if self.current_model_name == model_name and self.pipeline is not None:
            print(f"Model {model_name} already loaded.")
            return

        # Unload previous model
        if self.pipeline is not None:
            print(f"Unloading {self.current_model_name}...")
            del self.pipeline
            gc.collect()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()

        # Load new model
        config = self.model_configs[model_name]
        print(f"Loading {model_name} from {config['model_id']}...")

        pipeline_class = config['pipeline_class']

        try:
            # Special handling for FLUX models
            if model_name == "FLUX-schnell":
                self.pipeline = pipeline_class.from_pretrained(
                    config['model_id'],
                    torch_dtype=torch.float16,
                )
            else:
                self.pipeline = pipeline_class.from_pretrained(
                    config['model_id'],
                    torch_dtype=torch.float16,
                    variant="fp16" if model_name in ["SDXL", "SDXL-Turbo"] else None,
                )

            # Move to device
            self.pipeline = self.pipeline.to(self.device)

            # Enable optimizations
            if hasattr(self.pipeline, 'enable_model_cpu_offload'):
                # For low VRAM systems, uncomment:
                # self.pipeline.enable_model_cpu_offload()
                pass

            self.current_model_name = model_name
            print(f"Successfully loaded {model_name}")

        except Exception as e:
            print(f"Error loading model {model_name}: {e}")
            raise

    def generate(
        self,
        prompt: str,
        noise: torch.Tensor,
        model_name: str,
        num_inference_steps: Optional[int] = None,
        guidance_scale: Optional[float] = None
    ) -> torch.Tensor:
        """
        Generate image from prompt and initial noise.

        Args:
            prompt: Text prompt
            noise: Initial noise tensor [1, 4, H//8, W//8]
            model_name: Model to use
            num_inference_steps: Number of inference steps (uses default if None)
            guidance_scale: Guidance scale (uses default if None)

        Returns:
            Generated image as PIL Image
        """
        # Load model if needed
        self.load_model(model_name)

        config = self.model_configs[model_name]

        # Use config defaults if not specified
        if num_inference_steps is None:
            num_inference_steps = config['steps']
        if guidance_scale is None:
            guidance_scale = config['guidance_scale']

        # Ensure noise is on correct device
        noise = noise.to(self.device)

        try:
            with torch.inference_mode():
                # Generate image
                result = self.pipeline(
                    prompt=prompt,
                    latents=noise,
                    num_inference_steps=num_inference_steps,
                    guidance_scale=guidance_scale,
                )

                return result.images[0]

        except Exception as e:
            print(f"Error during generation: {e}")
            raise

    def get_model_resolution(self, model_name: str) -> tuple[int, int]:
        """
        Get default resolution for model.

        Args:
            model_name: Model name

        Returns:
            (width, height) tuple
        """
        if model_name not in self.model_configs:
            raise ValueError(f"Unknown model: {model_name}")

        config = self.model_configs[model_name]
        return config['width'], config['height']

    def get_model_latent_channels(self, model_name: str) -> int:
        """
        Get latent channels for model.

        Args:
            model_name: Model name

        Returns:
            Number of latent channels
        """
        if model_name not in self.model_configs:
            raise ValueError(f"Unknown model: {model_name}")

        config = self.model_configs[model_name]
        return config['latent_channels']

    def get_model_vae_scale_factor(self, model_name: str) -> int:
        """
        Get VAE scale factor for model.

        Args:
            model_name: Model name

        Returns:
            VAE scale factor (8 for SDXL, 16 for FLUX)
        """
        if model_name not in self.model_configs:
            raise ValueError(f"Unknown model: {model_name}")

        config = self.model_configs[model_name]
        return config['vae_scale_factor']

    def get_available_models(self) -> list[str]:
        """Get list of available models."""
        return list(self.model_configs.keys())

    def unload_model(self):
        """Unload current model to free memory."""
        if self.pipeline is not None:
            print(f"Unloading {self.current_model_name}...")
            del self.pipeline
            self.pipeline = None
            self.current_model_name = None
            gc.collect()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()

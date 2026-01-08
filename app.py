import gradio as gr
import torch
import numpy as np
from PIL import Image, ImageDraw
from diffusers import StableDiffusionXLPipeline, DPMSolverMultistepScheduler
import cv2
from scipy import ndimage
from functools import lru_cache

noise_state = {
    'noise_image': None,
    'selected_region': None,
    'history': [],
    'model': None,
    'device': 'cuda' if torch.cuda.is_available() else 'cpu',
    'vae_config': None,
    'current_model': None
}

MODEL_OPTIONS = {
    "SDXL-Turbo": {
        "model_id": "stabilityai/sdxl-turbo",
        "default_resolution": (1024, 1024)
    },
    "FLUX-schnell": {
        "model_id": "black-forest-labs/FLUX.1-schnell",
        "default_resolution": (1024, 1024)
    }
}

@lru_cache(maxsize=1)
def load_model(model_name):
    """Load diffusion model and cache it"""
    model_config = MODEL_OPTIONS.get(model_name, MODEL_OPTIONS["SDXL-Turbo"])
    model_id = model_config["model_id"]
    print(f"Loading model: {model_id}")

    try:
        if "SDXL" in model_name:
            pipe = StableDiffusionXLPipeline.from_pretrained(
                model_id,
                dtype=torch.float16 if noise_state['device'] == 'cuda' else torch.float32,
                variant="fp16" if noise_state['device'] == 'cuda' else None,
                use_safetensors=True
            )
            pipe.scheduler = DPMSolverMultistepScheduler.from_config(pipe.scheduler.config)
        else:
            pipe = StableDiffusionXLPipeline.from_pretrained(
                model_id,
                dtype=torch.float16 if noise_state['device'] == 'cuda' else torch.float32,
                use_safetensors=True
            )

        pipe = pipe.to(noise_state['device'])
        if noise_state['device'] == 'cuda':
            pipe.enable_model_cpu_offload()

        vae = pipe.vae
        noise_state['vae_config'] = {
            'latent_channels': vae.config.latent_channels,
            'scale_factor': vae.config.scaling_factor,
            'default_resolution': model_config['default_resolution']
        }
        noise_state['current_model'] = model_name
        print(f"VAE config: {noise_state['vae_config']}")

        return pipe
    except Exception as e:
        import traceback
        print(f"Error loading model: {e}")
        print(traceback.format_exc())
        return None


def generate_initial_noise(width=None, height=None, seed=None):
    """Generate initial random noise for diffusion in VAE latent space"""
    if noise_state['vae_config'] is None:
        try:
            model = load_model("SDXL-Turbo")
            if model is None:
                raise RuntimeError("Could not load model to get VAE config. Check console for detailed error message.")
        except Exception as e:
            raise RuntimeError(f"Failed to initialize model: {str(e)}")

    vae_config = noise_state['vae_config']

    if width is None or height is None:
        width, height = vae_config['default_resolution']

    if seed is not None:
        torch.manual_seed(seed)
        np.random.seed(seed)

    dtype = torch.float16 if noise_state['device'] == 'cuda' else torch.float32
    latent_channels = vae_config['latent_channels']
    scale_factor = vae_config['scale_factor']

    latent_width = width // scale_factor
    latent_height = height // scale_factor

    noise = torch.randn(1, latent_channels, latent_height, latent_width, dtype=dtype)
    return noise


def tensor_to_image(noise_tensor):
    """Convert noise tensor to displayable image"""
    noise = noise_tensor.squeeze(0).cpu().numpy()
    noise_norm = (noise - noise.min()) / (noise.max() - noise.min() + 1e-8)
    noise_image = np.transpose(noise_norm, (1, 2, 0))

    rgb_image = noise_image[:, :, :3] * 255
    rgb_image = noise_image[:, :, :3] * 255
    rgb_image = rgb_image.astype(np.uint8)
    return Image.fromarray(rgb_image)


def image_to_tensor(image):
    """Convert PIL image back to noise tensor"""
    image_array = np.array(image)
    normalized = image_array.astype(np.float32) / 255.0

    if normalized.shape[2] == 3:
        alpha = np.ones((normalized.shape[0], normalized.shape[1], 1))
        normalized = np.concatenate([normalized, alpha], axis=2)

    noise_tensor = np.transpose(normalized, (2, 0, 1))
    noise_tensor = torch.from_numpy(noise_tensor).unsqueeze(0).float()

    noise_tensor = (noise_tensor - 0.5) * 2.0

    return noise_tensor


def generate_image(prompt, noise_tensor, model_name, num_inference_steps=4):
    """Generate image from noise tensor using selected model"""
    pipe = load_model(model_name)
    if pipe is None:
        return Image.new('RGB', (512, 512), color='red')

    try:
        dtype = torch.float16 if noise_state['device'] == 'cuda' else torch.float32
        noise_for_model = noise_tensor.to(dtype)

        if "SDXL" in model_name and "Turbo" in model_name:
            result = pipe(
                prompt=prompt,
                image=None,
                num_inference_steps=num_inference_steps,
                guidance_scale=0.0,
                latents=noise_for_model.to(noise_state['device'])
            )
        else:
            result = pipe(
                prompt=prompt,
                num_inference_steps=num_inference_steps,
                guidance_scale=7.5,
                latents=noise_for_model.to(noise_state['device'])
            )

        return result.images[0]
    except Exception as e:
        print(f"Generation error: {e}")
        return Image.new('RGB', (512, 512), color='red')


def apply_low_frequency_amplification(noise_tensor, region=None, factor=2.0):
    """Amplify low frequency components in noise"""
    noise = noise_tensor.clone()

    if region is None:
        region_mask = torch.ones_like(noise)
    else:
        x1, y1, x2, y2 = region
        region_mask = torch.zeros_like(noise)
        region_mask[:, :, y1:y2, x1:x2] = 1.0

    noise_np = noise.cpu().numpy()

    for c in range(noise_np.shape[1]):
        for i in range(noise_np.shape[0]):
            fft = np.fft.fft2(noise_np[i, c])
            fft_shifted = np.fft.fftshift(fft)

            h, w = fft_shifted.shape
            cy, cx = h // 2, w // 2
            y, x = np.ogrid[-cy:h-cy, -cx:w-cx]
            mask = x*x + y*y <= (min(h, w) // 8)**2

            fft_shifted[mask] *= factor

            fft_ishifted = np.fft.ifftshift(fft_shifted)
            noise_np[i, c] = np.real(np.fft.ifft2(fft_ishifted))

    result = torch.from_numpy(noise_np).float()

    result = region_mask * result + (1 - region_mask) * noise

    return result


def adjust_channel_values(noise_tensor, region=None, channel_adjustments=[0.0, 0.0, 0.0, 0.0]):
    """Adjust values of specific channels"""
    noise = noise_tensor.clone()

    if region is None:
        region_mask = torch.ones_like(noise)
    else:
        x1, y1, x2, y2 = region
        region_mask = torch.zeros_like(noise)
        region_mask[:, :, y1:y2, x1:x2] = 1.0

    for c, adjustment in enumerate(channel_adjustments):
        noise[:, c] += adjustment * region_mask[:, c]

    return noise


def adjust_mean_std(noise_tensor, region=None, mean_shift=0.0, std_scale=1.0):
    """Adjust mean (mu) and standard deviation (sigma) of noise"""
    noise = noise_tensor.clone()

    if region is None:
        region_mask = torch.ones_like(noise)
        region_data = noise
    else:
        x1, y1, x2, y2 = region
        region_mask = torch.zeros_like(noise)
        region_mask[:, :, y1:y2, x1:x2] = 1.0
        region_data = noise * region_mask

    current_mean = region_data.mean()
    current_std = region_data.std()

    noise = noise + mean_shift * region_mask

    if current_std > 0:
        noise = noise * (std_scale * current_std / (current_std + 1e-8))
        noise = noise / (std_scale + 1e-8)
        noise = noise * std_scale

    return noise


def reinitialize_region(noise_tensor, region=None):
    """Reinitialize selected region with new Gaussian noise"""
    noise = noise_tensor.clone()

    if region is None:
        return torch.randn_like(noise)

    x1, y1, x2, y2 = region

    new_noise = torch.randn(
        noise.shape[0],
        noise.shape[1],
        y2 - y1,
        x2 - x1,
        dtype=noise.dtype,
        device=noise.device
    )

    noise[:, :, y1:y2, x1:x2] = new_noise

    return noise


def move_region(noise_tensor, region=None, offset_x=0, offset_y=0):
    """Move selected region and fill empty space with random noise"""
    noise = noise_tensor.clone()

    if region is None or (offset_x == 0 and offset_y == 0):
        return noise

    x1, y1, x2, y2 = region

    h, w = noise.shape[2], noise.shape[3]
    new_x1, new_y1 = max(0, x1 + offset_x), max(0, y1 + offset_y)
    new_x2, new_y2 = min(w, x2 + offset_x), min(h, y2 + offset_y)

    region_to_move = noise[:, :, y1:y2, x1:x2].clone()

    moved_mask = torch.zeros_like(noise)
    moved_mask[:, :, new_y1:new_y2, new_x1:new_x2] = 1.0

    noise[:, :, new_y1:new_y2, new_x1:new_x2] = region_to_move[:, :, :new_y2-new_y1, :new_x2-new_x1]

    empty_mask = (moved_mask == 0)
    random_noise = torch.randn_like(noise, dtype=noise.dtype)
    noise = torch.where(empty_mask, random_noise, noise)

    return noise


def apply_gaussian_blur(noise_tensor, region=None, sigma=1.0):
    """Apply Gaussian blur to smooth noise"""
    noise = noise_tensor.clone()

    if region is None:
        region_mask = torch.ones_like(noise)
    else:
        x1, y1, x2, y2 = region
        region_mask = torch.zeros_like(noise)
        region_mask[:, :, y1:y2, x1:x2] = 1.0

    noise_np = noise.cpu().numpy()

    for c in range(noise_np.shape[1]):
        for i in range(noise_np.shape[0]):
            if region is None:
                noise_np[i, c] = ndimage.gaussian_filter(noise_np[i, c], sigma=sigma)
            else:
                blurred = ndimage.gaussian_filter(noise_np[i, c], sigma=sigma)
                mask_np = region_mask[i, c].cpu().numpy()
                noise_np[i, c] = mask_np * blurred + (1 - mask_np) * noise_np[i, c]

    result = torch.from_numpy(noise_np).float()
    return noise


def create_noise_editor():
    """Create the main noise editor interface"""

    def init_noise(width=None, height=None, seed=None):
        noise = generate_initial_noise(width, height, seed)
        noise_state['noise_image'] = noise
        noise_state['selected_region'] = None
        noise_state['history'] = []

        noise_state['history'].append(noise.clone())

        return tensor_to_image(noise), "Initial noise generated"

    def update_resolution_for_model(model_name):
        """Update resolution sliders based on model's default"""
        model_config = MODEL_OPTIONS.get(model_name, MODEL_OPTIONS["SDXL-Turbo"])
        default_width, default_height = model_config['default_resolution']

        return default_width, default_height

    def preload_model(model_name):
        """Preload model when selected in dropdown"""
        try:
            load_model(model_name)
            return f"Model {model_name} loaded successfully"
        except Exception as e:
            return f"Error loading model: {e}"

    def update_generated_image(prompt, noise_image, model_name, num_inference_steps=4):
        if noise_image is None:
            return None

        noise = image_to_tensor(noise_image)
        noise_state['noise_image'] = noise

        result = generate_image(prompt, noise, model_name, num_inference_steps)
        return result

    def select_region(image, evt: gr.SelectData):
        """Handle region selection by clicking and dragging"""
        if image is None:
            return None, "No image loaded"

        x, y = evt.index
        region_size = 100
        img_array = np.array(image)
        h, w = img_array.shape[:2]

        x1 = max(0, x - region_size // 2)
        y1 = max(0, y - region_size // 2)
        x2 = min(w, x + region_size // 2)
        y2 = min(h, y + region_size // 2)

        noise_state['selected_region'] = (x1, y1, x2, y2)

        img_with_rect = image.copy()
        draw = ImageDraw.Draw(img_with_rect)
        draw.rectangle([x1, y1, x2, y2], outline='red', width=3)

        return img_with_rect, f"Selected region: ({x1}, {y1}) to ({x2}, {y2})"

    def reinit_region():
        """Reinitialize selected region"""
        if noise_state['noise_image'] is None or noise_state['selected_region'] is None:
            return None, "No region selected"

        noise = reinitialize_region(noise_state['noise_image'], noise_state['selected_region'])
        noise_state['noise_image'] = noise

        return tensor_to_image(noise), "Region reinitialized"

    def move_region_noise(offset_x, offset_y):
        """Move selected region"""
        if noise_state['noise_image'] is None or noise_state['selected_region'] is None:
            return None, "No region selected"

        offset_x = int(offset_x)
        offset_y = int(offset_y)

        noise = move_region(noise_state['noise_image'], noise_state['selected_region'], offset_x, offset_y)
        noise_state['noise_image'] = noise

        x1, y1, x2, y2 = noise_state['selected_region']
        h, w = noise_state['noise_image'].shape[2], noise_state['noise_image'].shape[3]
        new_x1, new_y1 = max(0, min(w, x1 + offset_x)), max(0, min(h, y1 + offset_y))
        new_x2, new_y2 = max(0, min(w, x2 + offset_x)), max(0, min(h, y2 + offset_y))
        noise_state['selected_region'] = (new_x1, new_y1, new_x2, new_y2)

        result_image = tensor_to_image(noise)
        draw = ImageDraw.Draw(result_image)
        draw.rectangle([new_x1, new_y1, new_x2, new_y2], outline='red', width=3)

        return result_image, f"Region moved by ({offset_x}, {offset_y})"

    def apply_low_freq(factor):
        """Apply low frequency amplification"""
        if noise_state['noise_image'] is None:
            return None, "No noise loaded"

        region = noise_state['selected_region']
        noise = apply_low_frequency_amplification(noise_state['noise_image'], region, factor)
        noise_state['noise_image'] = noise

        result_image = tensor_to_image(noise)
        if region is not None:
            draw = ImageDraw.Draw(result_image)
            x1, y1, x2, y2 = region
            draw.rectangle([x1, y1, x2, y2], outline='red', width=3)

        return result_image, f"Low freq amplified by {factor}x"

    def adjust_channels(r_adj, g_adj, b_adj, a_adj):
        """Adjust channel values"""
        if noise_state['noise_image'] is None:
            return None, "No noise loaded"

        region = noise_state['selected_region']
        noise = adjust_channel_values(
            noise_state['noise_image'],
            region,
            [r_adj, g_adj, b_adj, a_adj]
        )
        noise_state['noise_image'] = noise

        result_image = tensor_to_image(noise)
        if region is not None:
            draw = ImageDraw.Draw(result_image)
            x1, y1, x2, y2 = region
            draw.rectangle([x1, y1, x2, y2], outline='red', width=3)

        return result_image, "Channels adjusted"

    def adjust_mu_sigma(mu_shift, sigma_scale):
        """Adjust mean and std"""
        if noise_state['noise_image'] is None:
            return None, "No noise loaded"

        region = noise_state['selected_region']
        noise = adjust_mean_std(noise_state['noise_image'], region, mu_shift, sigma_scale)
        noise_state['noise_image'] = noise

        result_image = tensor_to_image(noise)
        if region is not None:
            draw = ImageDraw.Draw(result_image)
            x1, y1, x2, y2 = region
            draw.rectangle([x1, y1, x2, y2], outline='red', width=3)

        return result_image, f"Mu: {mu_shift}, Sigma: {sigma_scale}"

    def apply_blur(sigma):
        """Apply Gaussian blur"""
        if noise_state['noise_image'] is None:
            return None, "No noise loaded"

        region = noise_state['selected_region']
        noise = apply_gaussian_blur(noise_state['noise_image'], region, sigma)
        noise_state['noise_image'] = noise

        result_image = tensor_to_image(noise)
        if region is not None:
            draw = ImageDraw.Draw(result_image)
            x1, y1, x2, y2 = region
            draw.rectangle([x1, y1, x2, y2], outline='red', width=3)

        return result_image, f"Blur applied (sigma={sigma})"

    with gr.Blocks(title="Interactive Noise Editor", theme=gr.themes.Soft()) as demo:
        gr.Markdown("# 🔬 Interactive Initial Noise Editor for Few-Step Diffusion Models")
        gr.Markdown("Edit initial noise in real-time and see how it affects generation in SDXL-Turbo and FLUX-schnell")

        with gr.Row():
            with gr.Column(scale=1):
                model_dropdown = gr.Dropdown(
                    choices=list(MODEL_OPTIONS.keys()),
                    value="SDXL-Turbo",
                    label="Model Selection"
                )

                prompt_input = gr.Textbox(
                    label="Prompt",
                    placeholder="Enter your prompt here...",
                    lines=3
                )

                gr.Markdown("### 🎲 Initial Noise Controls")
                with gr.Row():
                    width_slider = gr.Slider(512, 1024, 1024, step=64, label="Width")
                    height_slider = gr.Slider(512, 1024, 1024, step=64, label="Height")
                    seed_input = gr.Number(label="Seed (optional)", value=None)

                init_btn = gr.Button("Generate Initial Noise", variant="primary")
                status_text = gr.Textbox(label="Status", interactive=False)

                gr.Markdown("### 🖼️ Noise Editor (click to select region)")
                noise_editor = gr.Image(
                    label="Initial Noise",
                    interactive=True,
                    type="pil",
                    height=512
                )
                noise_editor.select(select_region, inputs=[noise_editor], outputs=[noise_editor, status_text])

                gr.Markdown("### 📦 Region Operations")
                with gr.Row():
                    reinit_btn = gr.Button("Reinit Region (Gaussian)")
                    with gr.Row():
                        move_x = gr.Slider(-200, 200, 0, step=10, label="Move X")
                        move_y = gr.Slider(-200, 200, 0, step=10, label="Move Y")
                    move_btn = gr.Button("Move Region")

                gr.Markdown("### 📊 Statistics Controls")
                with gr.Accordion("Low Frequency Amplification", open=False):
                    low_freq_slider = gr.Slider(0.1, 5.0, 1.0, step=0.1, label="Amplification Factor")
                    low_freq_btn = gr.Button("Apply Low Freq Amp")

                with gr.Accordion("Channel Adjustments", open=False):
                    with gr.Row():
                        r_adj = gr.Slider(-1.0, 1.0, 0.0, step=0.1, label="R Channel")
                        g_adj = gr.Slider(-1.0, 1.0, 0.0, step=0.1, label="G Channel")
                        b_adj = gr.Slider(-1.0, 1.0, 0.0, step=0.1, label="B Channel")
                        a_adj = gr.Slider(-1.0, 1.0, 0.0, step=0.1, label="A Channel")
                    channel_btn = gr.Button("Apply Channel Adjustments")

                with gr.Accordion("Mean/Std Adjustments", open=False):
                    mu_slider = gr.Slider(-1.0, 1.0, 0.0, step=0.1, label="Mean (μ) Shift")
                    sigma_slider = gr.Slider(0.1, 3.0, 1.0, step=0.1, label="Std (σ) Scale")
                    mu_sigma_btn = gr.Button("Apply Mean/Std Adjustments")

                with gr.Accordion("Blur", open=False):
                    blur_slider = gr.Slider(0.1, 10.0, 1.0, step=0.1, label="Gaussian Sigma")
                    blur_btn = gr.Button("Apply Blur")

            with gr.Column(scale=1):
                gr.Markdown("### 🎨 Generated Image")
                generated_image = gr.Image(
                    label="Output",
                    type="pil",
                    height=512
                )

                with gr.Row():
                    steps_slider = gr.Slider(1, 10, 4, step=1, label="Inference Steps")
                    generate_btn = gr.Button("Generate Image", variant="primary", size="lg")

        model_dropdown.change(
            preload_model,
            inputs=[model_dropdown],
            outputs=[status_text]
        )
        model_dropdown.change(
            update_resolution_for_model,
            inputs=[model_dropdown],
            outputs=[width_slider, height_slider]
        )

        init_btn.click(
            init_noise,
            inputs=[width_slider, height_slider, seed_input],
            outputs=[noise_editor, status_text]
        )

        generate_btn.click(
            update_generated_image,
            inputs=[prompt_input, noise_editor, model_dropdown, steps_slider],
            outputs=[generated_image]
        )

        reinit_btn.click(
            reinit_region,
            outputs=[noise_editor, status_text]
        )

        move_btn.click(
            move_region_noise,
            inputs=[move_x, move_y],
            outputs=[noise_editor, status_text]
        )

        low_freq_btn.click(
            apply_low_freq,
            inputs=[low_freq_slider],
            outputs=[noise_editor, status_text]
        )

        channel_btn.click(
            adjust_channels,
            inputs=[r_adj, g_adj, b_adj, a_adj],
            outputs=[noise_editor, status_text]
        )

        mu_sigma_btn.click(
            adjust_mu_sigma,
            inputs=[mu_slider, sigma_slider],
            outputs=[noise_editor, status_text]
        )

        blur_btn.click(
            apply_blur,
            inputs=[blur_slider],
            outputs=[noise_editor, status_text]
        )

        demo.load(
            init_noise,
            inputs=[width_slider, height_slider, seed_input],
            outputs=[noise_editor, status_text]
        )

    return demo


if __name__ == "__main__":
    print(f"Using device: {noise_state['device']}")

    print("Loading default model (SDXL-Turbo)...")
    default_model = load_model("SDXL-Turbo")
    if default_model is not None:
        print(f"Model loaded successfully. VAE config: {noise_state['vae_config']}")
    else:
        print("Warning: Failed to load default model. Will try to load on first use.")

    demo = create_noise_editor()
    demo.queue(max_size=10)

    print("Starting Gradio server...")
    demo.launch(
        server_name="0.0.0.0",
        server_port=7860,
        share=False,
        show_error=True
    )

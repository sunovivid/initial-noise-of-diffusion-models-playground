"""
Interactive Noise Manipulation GUI for Few-Step Diffusion Models
Supports SDXL-Turbo and FLUX-schnell with real-time editing
"""
import gradio as gr
import torch
import numpy as np
from PIL import Image
import time
import random
from noise_editor import NoiseEditor
from model_manager import ModelManager


# Initialize global state
device = "cuda" if torch.cuda.is_available() else "cpu"
model_manager = ModelManager(device=device)
noise_editors = {}  # Cache editors for different resolutions


def get_noise_editor(model_name: str) -> NoiseEditor:
    """Get or create noise editor for given model."""
    if model_name not in noise_editors:
        width, height = model_manager.get_model_resolution(model_name)
        latent_channels = model_manager.get_model_latent_channels(model_name)
        vae_scale_factor = model_manager.get_model_vae_scale_factor(model_name)
        noise_editors[model_name] = NoiseEditor(width, height, device, latent_channels, vae_scale_factor)
    return noise_editors[model_name]


def initialize_app(model_name: str):
    """Initialize application with selected model."""
    editor = get_noise_editor(model_name)
    editor.initialize_noise(seed=random.randint(0, 1000000))

    noise_img = editor.to_image(show_selection=False, rgb_mode=True)
    info = f"Model: {model_name} | Resolution: {editor.width}x{editor.height} | RGB visualization"
    default_cfg = get_default_cfg(model_name)

    return noise_img, None, info, "", default_cfg


def generate_image(model_name: str, prompt: str, cfg_scale: float):
    """Generate image from current noise and prompt."""
    if not prompt.strip():
        return None, "Please enter a prompt"

    try:
        editor = get_noise_editor(model_name)
        noise = editor.get_noise_tensor()

        if noise is None:
            editor.initialize_noise()
            noise = editor.get_noise_tensor()

        # Generate
        start_time = time.time()
        generated_img = model_manager.generate(
            prompt=prompt,
            noise=noise,
            model_name=model_name,
            guidance_scale=cfg_scale
        )
        elapsed = time.time() - start_time

        status = f"Generated in {elapsed:.2f}s | CFG: {cfg_scale}"
        return generated_img, status

    except Exception as e:
        return None, f"Error: {str(e)}"


def new_random_noise(model_name: str, prompt: str, cfg_scale: float):
    """Generate new random noise."""
    editor = get_noise_editor(model_name)
    editor.clear_selection()
    editor.initialize_noise(seed=random.randint(0, 1000000))

    noise_img = editor.to_image(show_selection=False, rgb_mode=True)

    # Auto-generate if prompt exists
    if prompt.strip():
        gen_img, status = generate_image(model_name, prompt, cfg_scale)
        return noise_img, gen_img, status, ""
    else:
        return noise_img, None, "New noise generated", ""


def reinit_selected_region(model_name: str, prompt: str, cfg_scale: float):
    """Reinitialize selected region or refresh entire noise if no selection."""
    editor = get_noise_editor(model_name)

    if editor.selection_box is None:
        # No selection - refresh entire noise
        editor.initialize_noise(seed=random.randint(0, 1000000))
        noise_img = editor.to_image(show_selection=False, rgb_mode=True)

        # Auto-generate if prompt exists
        if prompt.strip():
            gen_img, status = generate_image(model_name, prompt, cfg_scale)
            return noise_img, gen_img, status, "Entire noise refreshed"
        else:
            return noise_img, None, "Entire noise refreshed", ""
    else:
        # Has selection - reinitialize selected region only
        editor.reinit_region(seed=random.randint(0, 1000000))
        noise_img = editor.to_image(show_selection=True, rgb_mode=True)

        # Auto-generate if prompt exists
        if prompt.strip():
            gen_img, status = generate_image(model_name, prompt, cfg_scale)
            sel_info = editor.get_selection_info()
            info_text = f"Region reinitialized | {sel_info['width']}x{sel_info['height']} px"
            return noise_img, gen_img, status, info_text
        else:
            return noise_img, None, "Region reinitialized", ""


def handle_canvas_click(model_name: str, evt: gr.SelectData):
    """Handle click events on noise canvas."""
    editor = get_noise_editor(model_name)

    # For now, just show coordinates
    x, y = evt.index if isinstance(evt.index, tuple) else (0, 0)
    return f"Clicked at ({x}, {y})"


def handle_selection(model_name: str, x1: int, y1: int, x2: int, y2: int, prompt: str):
    """Handle box selection on canvas."""
    editor = get_noise_editor(model_name)
    editor.set_selection(x1, y1, x2, y2)

    noise_img = editor.to_image(show_selection=True, rgb_mode=True)
    sel_info = editor.get_selection_info()

    if sel_info:
        info_text = f"Selected: ({sel_info['x1']}, {sel_info['y1']}) to ({sel_info['x2']}, {sel_info['y2']}) | Size: {sel_info['width']}x{sel_info['height']} px"
    else:
        info_text = "Invalid selection"

    return noise_img, info_text


def clear_selection(model_name: str):
    """Clear current selection."""
    editor = get_noise_editor(model_name)
    editor.clear_selection()
    noise_img = editor.to_image(show_selection=False, rgb_mode=True)
    return noise_img, ""


def move_region(model_name: str, dst_x: int, dst_y: int, prompt: str, cfg_scale: float):
    """Move selected region to new location."""
    editor = get_noise_editor(model_name)

    if editor.selection_box is None:
        return editor.to_image(show_selection=False, rgb_mode=True), None, "No region selected", ""

    editor.move_region(dst_x, dst_y, seed=random.randint(0, 1000000))
    noise_img = editor.to_image(show_selection=True, rgb_mode=True)

    # Auto-generate if prompt exists
    if prompt.strip():
        gen_img, status = generate_image(model_name, prompt, cfg_scale)
        sel_info = editor.get_selection_info()
        info_text = f"Region moved | New position: ({sel_info['x1']}, {sel_info['y1']})"
        return noise_img, gen_img, status, info_text
    else:
        return noise_img, None, "Region moved", ""


# Helper function to get default CFG for model
def get_default_cfg(model_name: str):
    """Get default CFG scale for selected model."""
    return model_manager.model_configs[model_name]["guidance_scale"]


# Create Gradio interface
with gr.Blocks(title="Interactive Noise Editor", theme=gr.themes.Soft()) as demo:
    gr.Markdown("# Interactive Noise Manipulation for Few-Step Diffusion Models")
    gr.Markdown("Explore and edit initial noise in real-time with SDXL, SDXL-Turbo and FLUX-schnell")

    with gr.Row():
        model_dropdown = gr.Dropdown(
            choices=model_manager.get_available_models(),
            value="SDXL-Turbo",
            label="Model",
            interactive=True
        )
        cfg_slider = gr.Slider(
            minimum=0.0,
            maximum=20.0,
            value=0.0,
            step=0.5,
            label="CFG Scale (Guidance Scale)",
            interactive=True
        )

    with gr.Row():
        prompt_input = gr.Textbox(
            label="Prompt",
            placeholder="Enter your prompt here...",
            lines=2
        )

    with gr.Row():
        generate_btn = gr.Button("Generate Image", variant="primary", size="lg")

    with gr.Row():
        with gr.Column(scale=1):
            gr.Markdown("### Noise Editor")
            noise_canvas = gr.Image(
                label="Initial Noise (Click and drag to select region)",
                type="pil",
                interactive=False
            )

            with gr.Row():
                new_noise_btn = gr.Button("🎲 New Random Noise")
                reinit_btn = gr.Button("🔄 Refresh Noise/Region")
                clear_sel_btn = gr.Button("✖️ Clear Selection")

            with gr.Accordion("Advanced: Move Region", open=False):
                gr.Markdown("First select a region, then enter destination coordinates")
                with gr.Row():
                    move_x = gr.Number(label="Destination X", value=0, precision=0)
                    move_y = gr.Number(label="Destination Y", value=0, precision=0)
                move_btn = gr.Button("Move Region")

            with gr.Accordion("Manual Selection (Alternative)", open=False):
                gr.Markdown("Manually enter selection coordinates")
                with gr.Row():
                    sel_x1 = gr.Number(label="X1", value=0, precision=0)
                    sel_y1 = gr.Number(label="Y1", value=0, precision=0)
                with gr.Row():
                    sel_x2 = gr.Number(label="X2", value=100, precision=0)
                    sel_y2 = gr.Number(label="Y2", value=100, precision=0)
                select_btn = gr.Button("Apply Selection")

        with gr.Column(scale=1):
            gr.Markdown("### Generated Output")
            output_image = gr.Image(
                label="Generated Image",
                type="pil"
            )
            status_text = gr.Textbox(label="Status", interactive=False)

    selection_info = gr.Textbox(label="Selection Info", interactive=False)

    # Event handlers
    model_dropdown.change(
        fn=initialize_app,
        inputs=[model_dropdown],
        outputs=[noise_canvas, output_image, status_text, selection_info, cfg_slider]
    )

    generate_btn.click(
        fn=generate_image,
        inputs=[model_dropdown, prompt_input, cfg_slider],
        outputs=[output_image, status_text]
    )

    new_noise_btn.click(
        fn=new_random_noise,
        inputs=[model_dropdown, prompt_input, cfg_slider],
        outputs=[noise_canvas, output_image, status_text, selection_info]
    )

    reinit_btn.click(
        fn=reinit_selected_region,
        inputs=[model_dropdown, prompt_input, cfg_slider],
        outputs=[noise_canvas, output_image, status_text, selection_info]
    )

    clear_sel_btn.click(
        fn=clear_selection,
        inputs=[model_dropdown],
        outputs=[noise_canvas, selection_info]
    )

    select_btn.click(
        fn=handle_selection,
        inputs=[model_dropdown, sel_x1, sel_y1, sel_x2, sel_y2, prompt_input],
        outputs=[noise_canvas, selection_info]
    )

    move_btn.click(
        fn=move_region,
        inputs=[model_dropdown, move_x, move_y, prompt_input, cfg_slider],
        outputs=[noise_canvas, output_image, status_text, selection_info]
    )

    # Auto-generate on prompt change (with debouncing via Gradio's built-in mechanism)
    prompt_input.submit(
        fn=generate_image,
        inputs=[model_dropdown, prompt_input, cfg_slider],
        outputs=[output_image, status_text]
    )

    # Initialize on load
    demo.load(
        fn=initialize_app,
        inputs=[model_dropdown],
        outputs=[noise_canvas, output_image, status_text, selection_info, cfg_slider]
    )


if __name__ == "__main__":
    print(f"Running on device: {device}")
    print(f"Available models: {model_manager.get_available_models()}")
    demo.launch(share=False, server_name="0.0.0.0", server_port=7860)

"""
Interactive Noise Manipulation GUI for Few-Step Diffusion Models
with drag-to-select canvas (simplified version)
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
noise_editors = {}


def get_noise_editor(model_name: str) -> NoiseEditor:
    """Get or create noise editor for given model."""
    if model_name not in noise_editors:
        width, height = model_manager.get_model_resolution(model_name)
        noise_editors[model_name] = NoiseEditor(width, height, device)
    return noise_editors[model_name]


def initialize_app(model_name: str):
    """Initialize application with selected model."""
    editor = get_noise_editor(model_name)
    editor.initialize_noise(seed=random.randint(0, 1000000))

    noise_img = editor.to_image(show_selection=False, rgb_mode=True)
    info = f"✓ Model: {model_name} | Resolution: {editor.width}×{editor.height} | RGB mode"

    return noise_img, None, info, ""


def generate_image(model_name: str, prompt: str):
    """Generate image from current noise and prompt."""
    if not prompt.strip():
        return None, "⚠ Please enter a prompt"

    try:
        editor = get_noise_editor(model_name)
        noise = editor.get_noise_tensor()

        if noise is None:
            editor.initialize_noise()
            noise = editor.get_noise_tensor()

        start_time = time.time()
        generated_img = model_manager.generate(
            prompt=prompt,
            noise=noise,
            model_name=model_name
        )
        elapsed = time.time() - start_time

        status = f"✓ Generated in {elapsed:.2f}s"
        return generated_img, status

    except Exception as e:
        return None, f"✗ Error: {str(e)}"


def new_random_noise(model_name: str, prompt: str):
    """Generate new random noise."""
    editor = get_noise_editor(model_name)
    editor.clear_selection()
    editor.initialize_noise(seed=random.randint(0, 1000000))

    noise_img = editor.to_image(show_selection=False, rgb_mode=True)

    # Auto-generate if prompt exists
    if prompt.strip():
        gen_img, status = generate_image(model_name, prompt)
        return noise_img, gen_img, status, ""
    else:
        return noise_img, None, "✓ New noise generated", ""


def handle_selection(model_name: str, x1: float, y1: float, x2: float, y2: float, prompt: str):
    """Handle box selection."""
    editor = get_noise_editor(model_name)

    # Convert to int
    x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)

    # Ensure valid box
    if x2 <= x1 or y2 <= y1:
        return editor.to_image(show_selection=False, rgb_mode=True), None, "⚠ Invalid selection (x2 must > x1, y2 must > y1)", ""

    editor.set_selection(x1, y1, x2, y2)
    noise_img = editor.to_image(show_selection=True, rgb_mode=True)

    sel_info = editor.get_selection_info()
    if sel_info:
        info_text = f"✓ Selected: ({sel_info['x1']}, {sel_info['y1']}) → ({sel_info['x2']}, {sel_info['y2']}) | {sel_info['width']}×{sel_info['height']} px"
        return noise_img, None, "Selection applied", info_text
    else:
        return noise_img, None, "⚠ Selection failed", ""


def reinit_selected_region(model_name: str, prompt: str):
    """Reinitialize selected region with new noise."""
    editor = get_noise_editor(model_name)

    if editor.selection_box is None:
        return editor.to_image(show_selection=False, rgb_mode=True), None, "⚠ No region selected", ""

    editor.reinit_region(seed=random.randint(0, 1000000))
    noise_img = editor.to_image(show_selection=True, rgb_mode=True)

    if prompt.strip():
        gen_img, status = generate_image(model_name, prompt)
        sel_info = editor.get_selection_info()
        info = f"✓ Region reinitialized | {sel_info['width']}×{sel_info['height']} px"
        return noise_img, gen_img, status, info
    else:
        return noise_img, None, "✓ Region reinitialized", ""


def clear_selection(model_name: str):
    """Clear current selection."""
    editor = get_noise_editor(model_name)
    editor.clear_selection()
    noise_img = editor.to_image(show_selection=False, rgb_mode=True)
    return noise_img, ""


def move_region(model_name: str, dst_x: float, dst_y: float, prompt: str):
    """Move selected region to new location."""
    editor = get_noise_editor(model_name)

    if editor.selection_box is None:
        return editor.to_image(show_selection=False, rgb_mode=True), None, "⚠ No region selected", ""

    try:
        editor.move_region(int(dst_x), int(dst_y), seed=random.randint(0, 1000000))
        noise_img = editor.to_image(show_selection=True, rgb_mode=True)

        if prompt.strip():
            gen_img, status = generate_image(model_name, prompt)
            sel_info = editor.get_selection_info()
            info = f"✓ Region moved to ({sel_info['x1']}, {sel_info['y1']})"
            return noise_img, gen_img, status, info
        else:
            sel_info = editor.get_selection_info()
            return noise_img, None, f"✓ Region moved to ({sel_info['x1']}, {sel_info['y1']})", ""
    except Exception as e:
        return editor.to_image(show_selection=True, rgb_mode=True), None, f"✗ Error: {str(e)}", ""


# Create Gradio interface with ImageEditor for drag selection
with gr.Blocks(title="Interactive Noise Editor") as demo:

    gr.Markdown("# 🎨 Interactive Noise Manipulation for Few-Step Diffusion Models")
    gr.Markdown("**Real-time exploration with SDXL-Turbo and FLUX-schnell** | Visualizing first 3 latent channels as RGB")

    with gr.Row():
        model_dropdown = gr.Dropdown(
            choices=model_manager.get_available_models(),
            value="SDXL-Turbo",
            label="🤖 Model",
            interactive=True,
            scale=1
        )
        prompt_input = gr.Textbox(
            label="✏️ Prompt",
            placeholder="e.g., a majestic mountain landscape",
            lines=1,
            scale=3
        )
        generate_btn = gr.Button("🚀 Generate Image", variant="primary", size="lg", scale=1)

    with gr.Row():
        with gr.Column(scale=1):
            gr.Markdown("### 🎯 Noise Editor")

            # Use ImageEditor for drag-to-select functionality
            noise_editor_ui = gr.ImageEditor(
                label="Noise Canvas (Use crop tool to select region)",
                type="pil",
                brush=False,  # Disable brush
                eraser=False,  # Disable eraser
                sources=[],  # Disable upload
                transforms=['crop'],  # Only enable crop tool
                interactive=True,
                height=512,
                width=512
            )

            gr.Markdown("**Tip:** Use the crop tool (✂️) in the toolbar to select a region by dragging")

            with gr.Row():
                new_noise_btn = gr.Button("🎲 New Random Noise", scale=1)
                reinit_btn = gr.Button("🔄 Reinit Selected Region", scale=1, variant="secondary")
                clear_sel_btn = gr.Button("✖️ Clear Selection", scale=1)

            with gr.Accordion("📦 Advanced: Move Region", open=False):
                gr.Markdown("First select a region using crop tool, then enter destination")
                with gr.Row():
                    move_x = gr.Number(label="Destination X", value=0, precision=0)
                    move_y = gr.Number(label="Destination Y", value=0, precision=0)
                move_btn = gr.Button("↔️ Move Region to Destination")

            with gr.Accordion("📐 Manual Selection", open=False):
                gr.Markdown("Alternative: Enter coordinates manually (if crop tool doesn't work)")
                with gr.Row():
                    sel_x1 = gr.Number(label="X1", value=0, precision=0)
                    sel_y1 = gr.Number(label="Y1", value=0, precision=0)
                with gr.Row():
                    sel_x2 = gr.Number(label="X2", value=100, precision=0)
                    sel_y2 = gr.Number(label="Y2", value=100, precision=0)
                select_btn = gr.Button("Apply Manual Selection")

            selection_info = gr.Textbox(label="📍 Selection Info", interactive=False, lines=2)

        with gr.Column(scale=1):
            gr.Markdown("### 🖼️ Generated Output")
            output_image = gr.Image(
                label="Generated Image",
                type="pil",
                height=512
            )
            status_text = gr.Textbox(label="⚡ Status", interactive=False, lines=1)

            with gr.Accordion("ℹ️ How to Use", open=False):
                gr.Markdown("""
**Quick Start:**
1. Enter a prompt (e.g., "a red apple")
2. Click "Generate Image"
3. Use crop tool on noise canvas to select region
4. Click "Reinit Selected Region" to replace with new noise
5. Watch the image regenerate!

**Features:**
- 🎲 **New Random Noise**: Generate completely new noise
- 🔄 **Reinit Region**: Replace selected area with new noise
- ↔️ **Move Region**: Drag & drop noise patterns
- 🎨 **RGB Visualization**: See all 3 latent channels in color
                """)

    # Event handlers
    model_dropdown.change(
        fn=initialize_app,
        inputs=[model_dropdown],
        outputs=[noise_editor_ui, output_image, status_text, selection_info]
    )

    generate_btn.click(
        fn=generate_image,
        inputs=[model_dropdown, prompt_input],
        outputs=[output_image, status_text]
    )

    new_noise_btn.click(
        fn=new_random_noise,
        inputs=[model_dropdown, prompt_input],
        outputs=[noise_editor_ui, output_image, status_text, selection_info]
    )

    reinit_btn.click(
        fn=reinit_selected_region,
        inputs=[model_dropdown, prompt_input],
        outputs=[noise_editor_ui, output_image, status_text, selection_info]
    )

    clear_sel_btn.click(
        fn=clear_selection,
        inputs=[model_dropdown],
        outputs=[noise_editor_ui, selection_info]
    )

    select_btn.click(
        fn=handle_selection,
        inputs=[model_dropdown, sel_x1, sel_y1, sel_x2, sel_y2, prompt_input],
        outputs=[noise_editor_ui, output_image, status_text, selection_info]
    )

    move_btn.click(
        fn=move_region,
        inputs=[model_dropdown, move_x, move_y, prompt_input],
        outputs=[noise_editor_ui, output_image, status_text, selection_info]
    )

    prompt_input.submit(
        fn=generate_image,
        inputs=[model_dropdown, prompt_input],
        outputs=[output_image, status_text]
    )

    # Initialize
    demo.load(
        fn=initialize_app,
        inputs=[model_dropdown],
        outputs=[noise_editor_ui, output_image, status_text, selection_info]
    )


if __name__ == "__main__":
    print(f"🚀 Running on device: {device}")
    print(f"📦 Available models: {model_manager.get_available_models()}")
    print(f"🎨 RGB mode enabled: First 3 latent channels visualized as RGB")
    demo.launch(
        share=False,
        server_name="0.0.0.0",
        server_port=7860,
        theme=gr.themes.Soft()
    )

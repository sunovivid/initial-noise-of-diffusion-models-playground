"""
Interactive Noise Manipulation GUI for Few-Step Diffusion Models
Supports SDXL-Turbo and FLUX-schnell with real-time editing and drag selection
"""
import gradio as gr
import torch
import numpy as np
from PIL import Image, ImageDraw
import time
import random
import json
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
        noise_editors[model_name] = NoiseEditor(width, height, device)
    return noise_editors[model_name]


def create_canvas_html(width, height):
    """Create interactive HTML canvas with drag selection."""
    return f"""
<div style="position: relative; width: {width}px; height: {height}px; margin: 0 auto;">
    <canvas id="noiseCanvas" width="{width}" height="{height}"
            style="border: 2px solid #ccc; cursor: crosshair; display: block;
                   user-select: none; -webkit-user-select: none;
                   -webkit-user-drag: none; -khtml-user-drag: none; -moz-user-drag: none; -o-user-drag: none;">
    </canvas>
    <div id="selectionInfo" style="margin-top: 8px; font-size: 13px; color: #555; min-height: 20px;"></div>
</div>

<script>
(function() {{
    const canvas = document.getElementById('noiseCanvas');
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    const infoDiv = document.getElementById('selectionInfo');

    // Prevent all default drag behaviors
    canvas.ondragstart = () => false;
    canvas.onselectstart = () => false;
    canvas.oncontextmenu = () => false;

    let isDrawing = false;
    let startX, startY, currentX, currentY;
    let selectionBox = null;
    let bgImage = null;

    // Global functions
    window.updateNoiseCanvas = function(imageDataUrl) {{
        const img = new Image();
        img.onload = () => {{
            bgImage = img;
            redraw();
        }};
        img.src = imageDataUrl;
    }};

    window.getCanvasSelection = function() {{
        return selectionBox;
    }};

    window.clearCanvasSelection = function() {{
        selectionBox = null;
        if (infoDiv) infoDiv.textContent = '';
        redraw();
    }};

    function redraw() {{
        ctx.clearRect(0, 0, canvas.width, canvas.height);

        if (bgImage) {{
            ctx.drawImage(bgImage, 0, 0, canvas.width, canvas.height);
        }}

        // Draw finalized selection
        if (selectionBox) {{
            ctx.strokeStyle = '#ffff00';
            ctx.lineWidth = 3;
            ctx.setLineDash([8, 4]);
            ctx.strokeRect(
                selectionBox.x1, selectionBox.y1,
                selectionBox.x2 - selectionBox.x1,
                selectionBox.y2 - selectionBox.y1
            );
            ctx.setLineDash([]);
        }}

        // Draw current dragging selection
        if (isDrawing && startX !== undefined) {{
            const x = Math.min(startX, currentX);
            const y = Math.min(startY, currentY);
            const w = Math.abs(currentX - startX);
            const h = Math.abs(currentY - startY);

            ctx.strokeStyle = '#00ff00';
            ctx.lineWidth = 2;
            ctx.setLineDash([4, 2]);
            ctx.strokeRect(x, y, w, h);
            ctx.setLineDash([]);
        }}
    }}

    function getPos(e) {{
        const rect = canvas.getBoundingClientRect();
        return {{
            x: Math.round((e.clientX - rect.left) * (canvas.width / rect.width)),
            y: Math.round((e.clientY - rect.top) * (canvas.height / rect.height))
        }};
    }}

    canvas.addEventListener('mousedown', (e) => {{
        e.preventDefault();
        const pos = getPos(e);
        startX = pos.x;
        startY = pos.y;
        currentX = pos.x;
        currentY = pos.y;
        isDrawing = true;
    }});

    canvas.addEventListener('mousemove', (e) => {{
        if (!isDrawing) return;
        e.preventDefault();

        const pos = getPos(e);
        currentX = pos.x;
        currentY = pos.y;

        const w = Math.abs(currentX - startX);
        const h = Math.abs(currentY - startY);
        if (infoDiv) {{
            infoDiv.textContent = `Dragging: ${{w}} × ${{h}} px`;
        }}

        redraw();
    }});

    canvas.addEventListener('mouseup', (e) => {{
        if (!isDrawing) return;
        e.preventDefault();
        isDrawing = false;

        const pos = getPos(e);
        currentX = pos.x;
        currentY = pos.y;

        const x1 = Math.min(startX, currentX);
        const y1 = Math.min(startY, currentY);
        const x2 = Math.max(startX, currentX);
        const y2 = Math.max(startY, currentY);

        if ((x2 - x1) > 10 && (y2 - y1) > 10) {{
            selectionBox = {{ x1, y1, x2, y2 }};
            if (infoDiv) {{
                infoDiv.textContent = `Selected: (${{x1}}, ${{y1}}) → (${{x2}}, ${{y2}}) | ${{x2-x1}} × ${{y2-y1}} px`;
            }}

            // Send to Gradio
            const selInput = document.querySelector('input[data-testid="selection-data"]');
            if (selInput) {{
                selInput.value = JSON.stringify(selectionBox);
                selInput.dispatchEvent(new Event('input', {{ bubbles: true }}));
            }}
        }} else {{
            if (infoDiv) {{
                infoDiv.textContent = 'Selection too small (min 10×10 px)';
            }}
        }}

        redraw();
    }});

    canvas.addEventListener('mouseleave', () => {{
        if (isDrawing) {{
            isDrawing = false;
            redraw();
        }}
    }});
}})();
</script>
"""


def initialize_app(model_name: str):
    """Initialize application with selected model."""
    editor = get_noise_editor(model_name)
    editor.initialize_noise(seed=random.randint(0, 1000000))

    noise_img = editor.to_image(show_selection=False, rgb_mode=True)
    width, height = editor.width, editor.height
    canvas_html = create_canvas_html(width, height)

    info = f"✓ Model: {model_name} | Resolution: {width}×{height}"
    return canvas_html, noise_img, None, info, "", ""


def update_canvas_image(model_name: str, noise_img: Image.Image):
    """Update canvas with new noise image."""
    import base64
    from io import BytesIO

    # Convert to data URL
    buffered = BytesIO()
    noise_img.save(buffered, format="PNG")
    img_b64 = base64.b64encode(buffered.getvalue()).decode()
    data_url = f"data:image/png;base64,{img_b64}"

    # Return JS to update canvas
    js = f"window.updateNoiseCanvas && window.updateNoiseCanvas('{data_url}');"
    return js


def generate_image(model_name: str, prompt: str, status_msg: str):
    """Generate image from current noise and prompt."""
    if not prompt.strip():
        return None, "⚠ Please enter a prompt", status_msg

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
        return generated_img, status, status_msg

    except Exception as e:
        return None, f"✗ Error: {str(e)}", status_msg


def new_random_noise(model_name: str, prompt: str):
    """Generate new random noise."""
    editor = get_noise_editor(model_name)
    editor.clear_selection()
    editor.initialize_noise(seed=random.randint(0, 1000000))

    noise_img = editor.to_image(show_selection=False, rgb_mode=True)

    # Auto-generate if prompt exists
    if prompt.strip():
        gen_img, status, _ = generate_image(model_name, prompt, "")
        return noise_img, gen_img, status, "", "window.clearCanvasSelection && window.clearCanvasSelection();"
    else:
        return noise_img, None, "✓ New noise generated", "", "window.clearCanvasSelection && window.clearCanvasSelection();"


def apply_selection_from_canvas(model_name: str, selection_json: str):
    """Apply selection from canvas drag."""
    if not selection_json or selection_json == "":
        return "No selection"

    try:
        sel = json.loads(selection_json)
        editor = get_noise_editor(model_name)
        editor.set_selection(sel['x1'], sel['y1'], sel['x2'], sel['y2'])

        sel_info = editor.get_selection_info()
        if sel_info:
            return f"✓ Selection: ({sel_info['x1']}, {sel_info['y1']}) → ({sel_info['x2']}, {sel_info['y2']}) | {sel_info['width']}×{sel_info['height']} px"
        return "Invalid selection"
    except:
        return "Error parsing selection"


def reinit_selected_region(model_name: str, prompt: str):
    """Reinitialize selected region with new noise."""
    editor = get_noise_editor(model_name)

    if editor.selection_box is None:
        return None, None, "⚠ No region selected", ""

    editor.reinit_region(seed=random.randint(0, 1000000))
    noise_img = editor.to_image(show_selection=True, rgb_mode=True)

    if prompt.strip():
        gen_img, status, _ = generate_image(model_name, prompt, "")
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
    return noise_img, "", "window.clearCanvasSelection && window.clearCanvasSelection();"


def move_region(model_name: str, dst_x: int, dst_y: int, prompt: str):
    """Move selected region to new location."""
    editor = get_noise_editor(model_name)

    if editor.selection_box is None:
        return None, None, "⚠ No region selected", ""

    try:
        editor.move_region(int(dst_x), int(dst_y), seed=random.randint(0, 1000000))
        noise_img = editor.to_image(show_selection=True, rgb_mode=True)

        if prompt.strip():
            gen_img, status, _ = generate_image(model_name, prompt, "")
            sel_info = editor.get_selection_info()
            info = f"✓ Region moved to ({sel_info['x1']}, {sel_info['y1']})"
            return noise_img, gen_img, status, info
        else:
            return noise_img, None, "✓ Region moved", ""
    except Exception as e:
        return None, None, f"✗ Error: {str(e)}", ""


# Create Gradio interface
with gr.Blocks(title="Interactive Noise Editor", theme=gr.themes.Soft(), css="""
    .noise-container { border-radius: 8px; }
    .control-btn { min-width: 140px; }
""") as demo:

    gr.Markdown("# 🎨 Interactive Noise Manipulation for Few-Step Diffusion Models")
    gr.Markdown("**Real-time exploration of initial noise with SDXL-Turbo and FLUX-schnell** | Drag to select regions on noise canvas")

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
            placeholder="e.g., a beautiful sunset over mountains",
            lines=1,
            scale=3
        )
        generate_btn = gr.Button("🚀 Generate", variant="primary", scale=1)

    with gr.Row():
        with gr.Column(scale=1):
            gr.Markdown("### 🎯 Noise Editor (Drag to Select)")
            canvas_html = gr.HTML(value=create_canvas_html(512, 512), elem_classes=["noise-container"])

            # Hidden components for state
            selection_data = gr.Textbox(label="", visible=False, elem_id="selection-data")
            noise_state = gr.Image(visible=False, type="pil")
            js_trigger = gr.Textbox(visible=False)

            with gr.Row():
                new_noise_btn = gr.Button("🎲 New Noise", elem_classes=["control-btn"])
                reinit_btn = gr.Button("🔄 Reinit Region", elem_classes=["control-btn"])
                clear_sel_btn = gr.Button("✖️ Clear Selection", elem_classes=["control-btn"])

            with gr.Accordion("📦 Move Region", open=False):
                gr.Markdown("Enter destination coordinates for selected region")
                with gr.Row():
                    move_x = gr.Number(label="X", value=0, precision=0)
                    move_y = gr.Number(label="Y", value=0, precision=0)
                move_btn = gr.Button("↔️ Move", variant="secondary")

            selection_info = gr.Textbox(label="📍 Selection Info", interactive=False, lines=1)

        with gr.Column(scale=1):
            gr.Markdown("### 🖼️ Generated Output")
            output_image = gr.Image(label="", type="pil", height=512)
            status_text = gr.Textbox(label="⚡ Status", interactive=False, lines=1)

    # Event handlers
    model_dropdown.change(
        fn=initialize_app,
        inputs=[model_dropdown],
        outputs=[canvas_html, noise_state, output_image, status_text, selection_info, js_trigger]
    )

    generate_btn.click(
        fn=generate_image,
        inputs=[model_dropdown, prompt_input, selection_info],
        outputs=[output_image, status_text, selection_info]
    )

    new_noise_btn.click(
        fn=new_random_noise,
        inputs=[model_dropdown, prompt_input],
        outputs=[noise_state, output_image, status_text, selection_info, js_trigger]
    )

    reinit_btn.click(
        fn=reinit_selected_region,
        inputs=[model_dropdown, prompt_input],
        outputs=[noise_state, output_image, status_text, selection_info]
    )

    clear_sel_btn.click(
        fn=clear_selection,
        inputs=[model_dropdown],
        outputs=[noise_state, selection_info, js_trigger]
    )

    move_btn.click(
        fn=move_region,
        inputs=[model_dropdown, move_x, move_y, prompt_input],
        outputs=[noise_state, output_image, status_text, selection_info]
    )

    # Selection from canvas
    selection_data.change(
        fn=apply_selection_from_canvas,
        inputs=[model_dropdown, selection_data],
        outputs=[selection_info]
    )

    # Update canvas when noise changes
    noise_state.change(
        fn=update_canvas_image,
        inputs=[model_dropdown, noise_state],
        outputs=[js_trigger],
        js="""
        (model, noise, trigger) => {
            if (trigger && typeof eval !== 'undefined') {
                try { eval(trigger); } catch(e) {}
            }
            return trigger;
        }
        """
    )

    # Submit on Enter
    prompt_input.submit(
        fn=generate_image,
        inputs=[model_dropdown, prompt_input, selection_info],
        outputs=[output_image, status_text, selection_info]
    )

    # Initialize
    demo.load(
        fn=initialize_app,
        inputs=[model_dropdown],
        outputs=[canvas_html, noise_state, output_image, status_text, selection_info, js_trigger]
    )


if __name__ == "__main__":
    print(f"🚀 Running on device: {device}")
    print(f"📦 Available models: {model_manager.get_available_models()}")
    demo.launch(share=False, server_name="0.0.0.0", server_port=7860)

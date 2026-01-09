"""
Interactive Noise Manipulation GUI - Simplified Click Version
Click to set corners, sliders to move regions
"""
import gradio as gr
import torch
import numpy as np
from PIL import Image, ImageDraw
import time
import random
from noise_editor import NoiseEditor
from model_manager import ModelManager


# Initialize global state
device = "cuda" if torch.cuda.is_available() else "cpu"
model_manager = ModelManager(device=device)
noise_editors = {}

# Default prompt
DEFAULT_PROMPT = "a photo of a desk"

# Selection state
selection_state = {
    'corner1': None,  # (x, y) - first corner during selection
    'corner2': None,  # (x, y) - second corner during selection
    'next_corner': 1,  # 1 or 2 - which corner to select next
    'reference_image': None,  # Before image (fixed reference)
    'reference_box': None,  # Original selection box in latent coords
    'original_x1': None,  # Original x1 position for reset
    'original_y1': None,  # Original y1 position for reset
}


def get_noise_editor(model_name: str) -> NoiseEditor:
    """Get or create noise editor for given model."""
    if model_name not in noise_editors:
        width, height = model_manager.get_model_resolution(model_name)
        noise_editors[model_name] = NoiseEditor(width, height, device)
    return noise_editors[model_name]


def draw_corner_marker(img: Image.Image, x: int, y: int, color: str, label: str) -> Image.Image:
    """Draw a corner marker on the image."""
    img_copy = img.copy()
    draw = ImageDraw.Draw(img_copy)

    # Draw a crosshair
    size = 10
    draw.line([(x - size, y), (x + size, y)], fill=color, width=3)
    draw.line([(x, y - size), (x, y + size)], fill=color, width=3)
    draw.ellipse([(x - 5, y - 5), (x + 5, y + 5)], outline=color, width=3)

    # Draw label
    draw.text((x + 15, y - 10), label, fill=color)

    return img_copy


def initialize_app(model_name: str):
    """Initialize application with default prompt and random noise."""
    editor = get_noise_editor(model_name)
    editor.initialize_noise(seed=random.randint(0, 1000000))
    editor.saved_noise = None

    # Reset selection state
    selection_state['corner1'] = None
    selection_state['corner2'] = None
    selection_state['next_corner'] = 1
    selection_state['reference_box'] = None
    selection_state['original_x1'] = None
    selection_state['original_y1'] = None

    # Generate initial image with default prompt
    noise = editor.get_noise_tensor()
    start_time = time.time()
    generated_img = model_manager.generate(
        prompt=DEFAULT_PROMPT,
        noise=noise,
        model_name=model_name
    )
    elapsed = time.time() - start_time

    # Store as reference image
    selection_state['reference_image'] = generated_img.copy()

    noise_img = editor.to_image(show_selection=False, rgb_mode=True)
    info = f"✓ Model: {model_name} | Resolution: {editor.width}×{editor.height}"
    status = f"✓ Generated in {elapsed:.2f}s with default prompt"

    return (
        noise_img,  # noise_canvas
        generated_img,  # before_image (reference)
        None,  # after_image
        info,  # model_info
        "Click on Before image to set corner 1",  # selection_info
        status,  # status_text
        gr.Slider(interactive=False),  # move_x_slider (disabled)
        gr.Slider(interactive=False),  # move_y_slider (disabled)
        DEFAULT_PROMPT  # prompt_input
    )


def handle_click_before(model_name: str, evt: gr.SelectData):
    """Handle click on before image to set selection corners."""
    x, y = evt.index
    editor = get_noise_editor(model_name)

    if selection_state['next_corner'] == 1:
        # Set first corner
        selection_state['corner1'] = (x, y)
        selection_state['next_corner'] = 2

        # Draw corner marker on before image
        before_img = selection_state.get('reference_image')
        if before_img:
            before_img_marked = draw_corner_marker(before_img, x, y, 'yellow', 'Corner 1')
        else:
            before_img_marked = None

        info = f"Corner 1 set at ({x}, {y}). Click to set corner 2 (bottom-right)"
        return before_img_marked, info, gr.Slider(interactive=False), gr.Slider(interactive=False)

    else:
        # Set second corner
        selection_state['corner2'] = (x, y)
        selection_state['next_corner'] = 1

        # Apply selection
        x1, y1 = selection_state['corner1']
        x2, y2 = selection_state['corner2']

        # Ensure x1 < x2, y1 < y2
        if x1 > x2:
            x1, x2 = x2, x1
        if y1 > y2:
            y1, y2 = y2, y1

        editor.set_selection(x1, y1, x2, y2)

        # Get selection info first
        sel_info = editor.get_selection_info()
        
        # Store reference box and original position
        selection_state['reference_box'] = editor.selection_box
        selection_state['original_x1'] = sel_info['x1']
        selection_state['original_y1'] = sel_info['y1']

        # Save noise for move operations
        editor.save_noise()

        # Draw selection box on before image (RED)
        before_img = selection_state.get('reference_image')
        if before_img:
            before_img_with_box = editor.draw_selection_on_image(before_img, color='red')
        else:
            before_img_with_box = None
        if sel_info:
            info = f"✓ Selected: ({sel_info['x1']}, {sel_info['y1']}) → ({sel_info['x2']}, {sel_info['y2']}) | {sel_info['width']}×{sel_info['height']} px"

            # Calculate slider center position
            center_x = sel_info['x1'] + sel_info['width'] // 2
            center_y = sel_info['y1'] + sel_info['height'] // 2

            # Return slider with enabled state and centered values
            max_x = editor.width - sel_info['width']
            max_y = editor.height - sel_info['height']

            slider_x = gr.Slider(
                minimum=0,
                maximum=max_x,
                step=8,
                value=sel_info['x1'],
                label=f"X Position (horizontal) - Center: {center_x}",
                interactive=True
            )
            slider_y = gr.Slider(
                minimum=0,
                maximum=max_y,
                step=8,
                value=sel_info['y1'],
                label=f"Y Position (vertical) - Center: {center_y}",
                interactive=True
            )

            return before_img_with_box, info, slider_x, slider_y
        else:
            return before_img_with_box, "Invalid selection", gr.Slider(interactive=False), gr.Slider(interactive=False)


def reinit_selected_region(model_name: str, prompt: str):
    """Reinitialize selected region with new noise."""
    editor = get_noise_editor(model_name)

    if editor.selection_box is None:
        return None, None, None, "⚠ No region selected"

    # Reinitialize the selected region
    editor.reinit_region(seed=random.randint(0, 1000000))

    # Save the modified noise
    editor.save_noise()

    noise_img = editor.to_image(show_selection=False, rgb_mode=True)

    # Draw reference box on noise (RED)
    ref_box = selection_state.get('reference_box')
    if ref_box:
        noise_img_with_box = editor.draw_selection_on_image(noise_img, color='red')
    else:
        noise_img_with_box = noise_img

    # Generate new image
    if prompt.strip():
        noise = editor.get_noise_tensor()
        start_time = time.time()
        generated_img = model_manager.generate(
            prompt=prompt,
            noise=noise,
            model_name=model_name
        )
        elapsed = time.time() - start_time

        # Draw selection box on after image (LIME)
        after_img_with_box = editor.draw_selection_on_image(generated_img, color='lime')

        # Draw reference box on before image (RED)
        before_img = selection_state.get('reference_image')
        if before_img and ref_box:
            before_img_with_box = editor.draw_selection_on_image(before_img, color='red')
        else:
            before_img_with_box = before_img

        sel_info = editor.get_selection_info()
        status = f"✓ Region reinitialized | Generated in {elapsed:.2f}s"

        return noise_img_with_box, before_img_with_box, after_img_with_box, status
    else:
        return noise_img_with_box, None, None, "✓ Region reinitialized"


def fix_this_noise(model_name: str, prompt: str):
    """Fix the current noise as the new reference."""
    editor = get_noise_editor(model_name)

    if editor.noise is None:
        return None, None, "⚠ No noise available"

    # Generate image from current noise
    noise = editor.get_noise_tensor()
    start_time = time.time()
    generated_img = model_manager.generate(
        prompt=prompt if prompt.strip() else DEFAULT_PROMPT,
        noise=noise,
        model_name=model_name
    )
    elapsed = time.time() - start_time

    # Update reference image
    selection_state['reference_image'] = generated_img.copy()

    # Clear selection
    editor.clear_selection()
    editor.saved_noise = None
    selection_state['corner1'] = None
    selection_state['corner2'] = None
    selection_state['next_corner'] = 1
    selection_state['reference_box'] = None
    selection_state['original_x1'] = None
    selection_state['original_y1'] = None

    noise_img = editor.to_image(show_selection=False, rgb_mode=True)
    status = f"✓ Noise fixed as new reference | Generated in {elapsed:.2f}s"

    return (
        noise_img,
        generated_img,
        None,  # Clear after image
        "Click on Before image to set corner 1",
        status,
        gr.Slider(interactive=False),
        gr.Slider(interactive=False)
    )


def clear_selection(model_name: str):
    """Clear current selection."""
    editor = get_noise_editor(model_name)
    editor.clear_selection()
    editor.saved_noise = None

    # Reset selection state
    selection_state['corner1'] = None
    selection_state['corner2'] = None
    selection_state['next_corner'] = 1
    selection_state['reference_box'] = None
    selection_state['original_x1'] = None
    selection_state['original_y1'] = None

    noise_img = editor.to_image(show_selection=False, rgb_mode=True)

    # Clear boxes from before image
    before_img = selection_state.get('reference_image')

    return (
        noise_img,
        before_img,  # Before image without boxes
        None,  # Clear after image
        "Selection cleared. Click on Before image to set corner 1",
        gr.Slider(interactive=False),
        gr.Slider(interactive=False)
    )


def move_region_with_sliders(model_name: str, offset_x: int, offset_y: int, prompt: str):
    """Move selected region using slider offsets."""
    editor = get_noise_editor(model_name)

    if editor.selection_box is None:
        return None, None, None, "⚠ No region selected"

    try:
        # Get reference box
        ref_box = selection_state.get('reference_box')
        if ref_box is None:
            return None, None, None, "⚠ No reference box"

        # Move the region
        editor.move_region(int(offset_x), int(offset_y), old_box=ref_box)

        # Get noise image with both boxes (red = reference, lime = current)
        noise_img = editor.to_image(show_selection=False, rgb_mode=True)
        noise_img_with_boxes = editor.draw_two_boxes_on_image(noise_img, ref_box, editor.selection_box)

        # Generate new image if prompt exists
        if prompt.strip():
            noise = editor.get_noise_tensor()
            start_time = time.time()
            generated_img = model_manager.generate(
                prompt=prompt,
                noise=noise,
                model_name=model_name
            )
            elapsed = time.time() - start_time

            # Draw both boxes on before and after images
            before_img = selection_state.get('reference_image')
            if before_img:
                before_img_with_boxes = editor.draw_two_boxes_on_image(before_img.copy(), ref_box, editor.selection_box)
            else:
                before_img_with_boxes = None

            after_img_with_boxes = editor.draw_two_boxes_on_image(generated_img.copy(), ref_box, editor.selection_box)

            new_sel = editor.get_selection_info()
            status = f"✓ Moved to ({new_sel['x1']}, {new_sel['y1']}) | Red=reference, Lime=current | {elapsed:.2f}s"

            return noise_img_with_boxes, before_img_with_boxes, after_img_with_boxes, status
        else:
            new_sel = editor.get_selection_info()
            return noise_img_with_boxes, None, None, f"✓ Region moved to ({new_sel['x1']}, {new_sel['y1']})"

    except Exception as e:
        return None, None, None, f"✗ Error: {str(e)}"


def generate_image_manual(model_name: str, prompt: str):
    """Generate image manually with current noise and update both Before and After."""
    if not prompt.strip():
        return None, None, "⚠ Please enter a prompt"

    try:
        editor = get_noise_editor(model_name)
        noise = editor.get_noise_tensor()

        if noise is None:
            return None, None, "⚠ No noise available"

        start_time = time.time()
        generated_img = model_manager.generate(
            prompt=prompt,
            noise=noise,
            model_name=model_name
        )
        elapsed = time.time() - start_time

        # Update reference image with new prompt
        selection_state['reference_image'] = generated_img.copy()

        # Draw boxes if selection exists
        if editor.selection_box is not None:
            ref_box = selection_state.get('reference_box')
            if ref_box:
                before_img_with_boxes = editor.draw_two_boxes_on_image(
                    generated_img.copy(), ref_box, editor.selection_box
                )
                after_img_with_boxes = editor.draw_two_boxes_on_image(
                    generated_img.copy(), ref_box, editor.selection_box
                )
            else:
                before_img_with_boxes = editor.draw_selection_on_image(generated_img.copy(), color='red')
                after_img_with_boxes = editor.draw_selection_on_image(generated_img.copy(), color='lime')
        else:
            before_img_with_boxes = generated_img.copy()
            after_img_with_boxes = generated_img.copy()

        status = f"✓ Generated in {elapsed:.2f}s (Both Before & After updated)"
        return before_img_with_boxes, after_img_with_boxes, status

    except Exception as e:
        return None, None, f"✗ Error: {str(e)}"


def reset_slider_to_center(model_name: str):
    """Reset sliders to original box position."""
    editor = get_noise_editor(model_name)
    
    if editor.selection_box is None:
        return gr.Slider(), gr.Slider(), "⚠ No region selected"
    
    original_x1 = selection_state.get('original_x1')
    original_y1 = selection_state.get('original_y1')
    
    if original_x1 is None or original_y1 is None:
        return gr.Slider(), gr.Slider(), "⚠ No original position stored"
    
    sel_info = editor.get_selection_info()
    max_x = editor.width - sel_info['width']
    max_y = editor.height - sel_info['height']
    
    center_x = original_x1 + sel_info['width'] // 2
    center_y = original_y1 + sel_info['height'] // 2
    
    slider_x = gr.Slider(
        minimum=0,
        maximum=max_x,
        step=8,
        value=original_x1,
        label=f"X Position (horizontal) - Center: {center_x}",
        interactive=True
    )
    slider_y = gr.Slider(
        minimum=0,
        maximum=max_y,
        step=8,
        value=original_y1,
        label=f"Y Position (vertical) - Center: {center_y}",
        interactive=True
    )
    
    return slider_x, slider_y, "✓ Sliders reset to original position"


# Create Gradio interface
with gr.Blocks(title="Interactive Noise Editor") as demo:

    gr.Markdown("# 🎨 Interactive Noise Manipulation for Few-Step Diffusion Models")
    gr.Markdown("**Before = Reference image** | **After = Modified result** | Click Before to select region")

    with gr.Row():
        model_dropdown = gr.Dropdown(
            choices=model_manager.get_available_models(),
            value="SDXL-Turbo",
            label="🤖 Model",
            scale=1
        )
        prompt_input = gr.Textbox(
            label="✏️ Prompt",
            placeholder="e.g., a majestic mountain landscape",
            value=DEFAULT_PROMPT,
            lines=1,
            scale=3
        )
        generate_btn = gr.Button("🚀 Generate", variant="primary", scale=1)

    with gr.Row():
        model_info = gr.Textbox(label="ℹ️ Model Info", interactive=False, scale=1)

    with gr.Row():
        with gr.Column(scale=1):
            gr.Markdown("### 🎯 Noise Editor")

            noise_canvas = gr.Image(
                label="Noise Canvas (shows Red=reference, Lime=current)",
                type="pil",
                interactive=False,
                height=400
            )

            selection_info = gr.Textbox(
                label="📍 Selection Status",
                value="Click on Before image to set corner 1",
                interactive=False,
                lines=2
            )

            with gr.Row():
                reinit_btn = gr.Button("🔄 Reinit Region", variant="secondary", scale=1)
                fix_noise_btn = gr.Button("📌 Fix This Noise", variant="primary", scale=1)
                clear_btn = gr.Button("✖️ Clear Selection", scale=1)

            with gr.Accordion("↔️ Move Selected Region", open=True):
                gr.Markdown("**Drag sliders to move the selected region** (auto-updates on release)")

                move_x_slider = gr.Slider(
                    minimum=0,
                    maximum=512,
                    step=8,
                    value=0,
                    label="X Position (horizontal)",
                    interactive=False
                )
                move_y_slider = gr.Slider(
                    minimum=0,
                    maximum=512,
                    step=8,
                    value=0,
                    label="Y Position (vertical)",
                    interactive=False
                )
                
                reset_slider_btn = gr.Button("🔄 Reset to Original Position", size="sm")

                gr.Markdown("💡 *Tip: Sliders are enabled after selecting a region*")

        with gr.Column(scale=1):
            gr.Markdown("### 🖼️ Generated Output")

            with gr.Row():
                before_image = gr.Image(
                    label="Before (Reference - Click to select region)",
                    type="pil",
                    height=400,
                    interactive=False
                )
                after_image = gr.Image(
                    label="After (Modified)",
                    type="pil",
                    height=400,
                    interactive=False
                )

            status_text = gr.Textbox(label="⚡ Status", interactive=False)

            with gr.Accordion("ℹ️ Quick Guide", open=False):
                gr.Markdown("""
**How to use:**

1. **Start**
   - App generates a default image ("a photo of a desk") on startup
   - This becomes your reference image (Before)

2. **Select a region**
   - Click on Before image to set top-left corner (yellow marker)
   - Click again to set bottom-right corner
   - Red box shows reference position, Lime box shows current position

3. **Manipulate noise**
   - **Reinit Region**: Replace selection with new random noise
   - **Move Region**: Use sliders to reposition the selected pattern
   - **Fix This Noise**: Make current noise the new reference

4. **Generate**
   - Modify the prompt and click Generate
   - Or just click Reinit/Move to see auto-generation

**Color coding:**
- 🔴 Red box = Original reference position
- 🟢 Lime box = Current position (after move/reinit)
- Yellow marker = Corner selection in progress
                """)

    # Event handlers
    model_dropdown.change(
        fn=initialize_app,
        inputs=[model_dropdown],
        outputs=[noise_canvas, before_image, after_image, model_info, selection_info, status_text, move_x_slider, move_y_slider, prompt_input]
    )

    # Click to select corners (on before image only)
    before_image.select(
        fn=handle_click_before,
        inputs=[model_dropdown],
        outputs=[before_image, selection_info, move_x_slider, move_y_slider]
    )

    generate_btn.click(
        fn=generate_image_manual,
        inputs=[model_dropdown, prompt_input],
        outputs=[before_image, after_image, status_text]
    )

    reinit_btn.click(
        fn=reinit_selected_region,
        inputs=[model_dropdown, prompt_input],
        outputs=[noise_canvas, before_image, after_image, status_text]
    )

    fix_noise_btn.click(
        fn=fix_this_noise,
        inputs=[model_dropdown, prompt_input],
        outputs=[noise_canvas, before_image, after_image, selection_info, status_text, move_x_slider, move_y_slider]
    )

    clear_btn.click(
        fn=clear_selection,
        inputs=[model_dropdown],
        outputs=[noise_canvas, before_image, after_image, selection_info, move_x_slider, move_y_slider]
    )

    # Auto-move on slider change (debounced on release)
    move_x_slider.release(
        fn=move_region_with_sliders,
        inputs=[model_dropdown, move_x_slider, move_y_slider, prompt_input],
        outputs=[noise_canvas, before_image, after_image, status_text]
    )

    move_y_slider.release(
        fn=move_region_with_sliders,
        inputs=[model_dropdown, move_x_slider, move_y_slider, prompt_input],
        outputs=[noise_canvas, before_image, after_image, status_text]
    )
    
    reset_slider_btn.click(
        fn=reset_slider_to_center,
        inputs=[model_dropdown],
        outputs=[move_x_slider, move_y_slider, status_text]
    )

    prompt_input.submit(
        fn=generate_image_manual,
        inputs=[model_dropdown, prompt_input],
        outputs=[before_image, after_image, status_text]
    )

    # Initialize on load
    demo.load(
        fn=initialize_app,
        inputs=[model_dropdown],
        outputs=[noise_canvas, before_image, after_image, model_info, selection_info, status_text, move_x_slider, move_y_slider, prompt_input]
    )


if __name__ == "__main__":
    print(f"🚀 Running on device: {device}")
    print(f"📦 Available models: {model_manager.get_available_models()}")
    print(f"🎨 RGB mode: First 3 latent channels as RGB")
    print(f"📍 Click-based selection on Before image + Slider movement")
    demo.launch(
        share=False,
        server_name="0.0.0.0",
        server_port=7860
    )

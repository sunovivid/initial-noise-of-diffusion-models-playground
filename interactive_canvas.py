"""
Interactive canvas component with drag selection support
"""
import gradio as gr
from PIL import Image
import numpy as np
import base64
from io import BytesIO


def create_interactive_canvas_html(width: int, height: int, canvas_id: str = "noise_canvas"):
    """
    Create HTML/JS for interactive canvas with drag selection.

    Args:
        width: Canvas width
        height: Canvas height
        canvas_id: Unique canvas ID

    Returns:
        HTML string with embedded JavaScript
    """
    html = f"""
    <div id="{canvas_id}_container" style="position: relative; display: inline-block; user-select: none;">
        <canvas id="{canvas_id}"
                width="{width}"
                height="{height}"
                style="border: 2px solid #ccc; cursor: crosshair; display: block; user-select: none; -webkit-user-drag: none;">
        </canvas>
        <div id="{canvas_id}_info" style="margin-top: 5px; font-size: 12px; color: #666;"></div>
    </div>

    <script>
    (function() {{
        const canvas = document.getElementById('{canvas_id}');
        const ctx = canvas.getContext('2d');
        const infoDiv = document.getElementById('{canvas_id}_info');

        // Prevent default drag behavior
        canvas.addEventListener('dragstart', (e) => e.preventDefault());
        canvas.addEventListener('drop', (e) => e.preventDefault());
        canvas.style.userDrag = 'none';
        canvas.style.webkitUserDrag = 'none';

        // State
        let isDrawing = false;
        let startX = 0;
        let startY = 0;
        let currentX = 0;
        let currentY = 0;
        let selectionBox = null;
        let backgroundImage = null;

        // Store background image
        window.{canvas_id}_setImage = function(imgData) {{
            const img = new Image();
            img.onload = function() {{
                backgroundImage = img;
                redraw();
            }};
            img.src = imgData;
        }};

        // Get selection
        window.{canvas_id}_getSelection = function() {{
            return selectionBox;
        }};

        // Clear selection
        window.{canvas_id}_clearSelection = function() {{
            selectionBox = null;
            redraw();
            infoDiv.textContent = '';
        }};

        function redraw() {{
            // Clear canvas
            ctx.clearRect(0, 0, canvas.width, canvas.height);

            // Draw background image if exists
            if (backgroundImage) {{
                ctx.drawImage(backgroundImage, 0, 0, canvas.width, canvas.height);
            }}

            // Draw selection box
            if (selectionBox) {{
                ctx.strokeStyle = '#ffff00';
                ctx.lineWidth = 2;
                ctx.setLineDash([5, 5]);
                ctx.strokeRect(
                    selectionBox.x1,
                    selectionBox.y1,
                    selectionBox.x2 - selectionBox.x1,
                    selectionBox.y2 - selectionBox.y1
                );
                ctx.setLineDash([]);
            }}

            // Draw current drawing selection
            if (isDrawing) {{
                ctx.strokeStyle = '#00ff00';
                ctx.lineWidth = 2;
                ctx.setLineDash([3, 3]);
                const x = Math.min(startX, currentX);
                const y = Math.min(startY, currentY);
                const w = Math.abs(currentX - startX);
                const h = Math.abs(currentY - startY);
                ctx.strokeRect(x, y, w, h);
                ctx.setLineDash([]);
            }}
        }}

        function getMousePos(e) {{
            const rect = canvas.getBoundingClientRect();
            const scaleX = canvas.width / rect.width;
            const scaleY = canvas.height / rect.height;
            return {{
                x: (e.clientX - rect.left) * scaleX,
                y: (e.clientY - rect.top) * scaleY
            }};
        }}

        canvas.addEventListener('mousedown', (e) => {{
            e.preventDefault();
            const pos = getMousePos(e);
            startX = pos.x;
            startY = pos.y;
            isDrawing = true;
        }});

        canvas.addEventListener('mousemove', (e) => {{
            if (!isDrawing) return;
            e.preventDefault();
            const pos = getMousePos(e);
            currentX = pos.x;
            currentY = pos.y;

            // Update info
            const w = Math.abs(currentX - startX);
            const h = Math.abs(currentY - startY);
            infoDiv.textContent = `Selecting: ${{w.toFixed(0)}} × ${{h.toFixed(0)}} px`;

            redraw();
        }});

        canvas.addEventListener('mouseup', (e) => {{
            if (!isDrawing) return;
            e.preventDefault();
            isDrawing = false;

            const pos = getMousePos(e);
            currentX = pos.x;
            currentY = pos.y;

            // Create selection box (ensure x1 < x2, y1 < y2)
            const x1 = Math.min(startX, currentX);
            const y1 = Math.min(startY, currentY);
            const x2 = Math.max(startX, currentX);
            const y2 = Math.max(startY, currentY);

            // Only create selection if box is large enough
            if (Math.abs(x2 - x1) > 5 && Math.abs(y2 - y1) > 5) {{
                selectionBox = {{
                    x1: Math.round(x1),
                    y1: Math.round(y1),
                    x2: Math.round(x2),
                    y2: Math.round(y2)
                }};

                infoDiv.textContent = `Selected: (${{selectionBox.x1}}, ${{selectionBox.y1}}) to (${{selectionBox.x2}}, ${{selectionBox.y2}}) | Size: ${{selectionBox.x2 - selectionBox.x1}} × ${{selectionBox.y2 - selectionBox.y1}} px`;

                // Trigger Gradio event (if callback is set)
                if (window.{canvas_id}_onSelect) {{
                    window.{canvas_id}_onSelect(selectionBox);
                }}
            }} else {{
                selectionBox = null;
                infoDiv.textContent = 'Selection too small';
            }}

            redraw();
        }});

        canvas.addEventListener('mouseleave', (e) => {{
            if (isDrawing) {{
                isDrawing = false;
                redraw();
            }}
        }});
    }})();
    </script>
    """

    return html


def image_to_data_url(img: Image.Image) -> str:
    """Convert PIL Image to data URL for canvas."""
    buffered = BytesIO()
    img.save(buffered, format="PNG")
    img_str = base64.b64encode(buffered.getvalue()).decode()
    return f"data:image/png;base64,{img_str}"

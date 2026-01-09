# Interactive Noise Manipulation for Few-Step Diffusion Models

An interactive Gradio-based GUI for exploring and manipulating initial noise in few-step diffusion models. Supports **SDXL-Turbo** and **FLUX-schnell** with real-time editing capabilities.

## Features

- **Dual Model Support**: Switch between SDXL-Turbo (512x512) and FLUX-schnell (1024x1024)
- **Real-time Generation**: Auto-update with debouncing for smooth editing experience
- **Interactive Noise Editing**:
  - Select rectangular regions with manual coordinate input
  - Reinitialize selected regions with new Gaussian noise
  - Move regions to different locations (drag-and-drop style with coordinates)
  - Automatic backfill with random noise when moving regions
- **Visual Feedback**: See noise patterns and selection overlays in real-time
- **Flexible Workflow**: Edit noise, adjust prompts, and see results instantly

## Installation

### Requirements

- Python 3.8+
- CUDA-capable GPU (recommended, 8GB+ VRAM for SDXL-Turbo, 16GB+ for FLUX-schnell)
- PyTorch with CUDA support

### Setup

1. Clone the repository:
```bash
cd interactive-noise
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Ensure PyTorch is installed with CUDA support:
```bash
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118
```

## Usage

### Running the Application

```bash
python app.py
```

The application will launch on `http://localhost:7860` or `http://0.0.0.0:7860`

### Interface Guide

#### 1. Model Selection
- Use the dropdown to switch between **SDXL-Turbo** (faster, 512x512) and **FLUX-schnell** (higher quality, 1024x1024)
- The noise canvas will automatically resize to match the model's resolution

#### 2. Generating Images
1. Enter a text prompt (e.g., "a red apple on a wooden table")
2. Click **Generate Image** or press Enter
3. The generated image appears on the right side

#### 3. Manipulating Noise

**New Random Noise**
- Click **🎲 New Random Noise** to generate completely new initial noise
- If a prompt is entered, it will auto-regenerate the image

**Selecting a Region**
- Use the "Manual Selection" accordion
- Enter coordinates (X1, Y1) for top-left and (X2, Y2) for bottom-right
- Click **Apply Selection**
- The selected region will be highlighted with a yellow box

**Reinitializing a Region**
1. Select a region (see above)
2. Click **🔄 Reinit Selected Region**
3. The selected area will be filled with new random noise
4. Image regenerates automatically if prompt exists

**Moving a Region**
1. Select a region first
2. Open the "Advanced: Move Region" accordion
3. Enter destination coordinates (top-left corner of where to move)
4. Click **Move Region**
5. The selected region moves to the new location
6. Original location gets filled with new random noise
7. Image regenerates automatically

**Clearing Selection**
- Click **✖️ Clear Selection** to remove the selection box

### Example Workflow

1. Select **SDXL-Turbo** model
2. Enter prompt: "a majestic mountain landscape"
3. Click **Generate Image**
4. Select region coordinates (100, 100) to (200, 200)
5. Click **Reinit Selected Region** to change just that part of the noise
6. Observe how the generated image changes
7. Try moving the region to (300, 150) to see the effect
8. Experiment with different prompts and noise patterns!

## Architecture

### Core Components

- **app.py**: Main Gradio interface and event handlers
- **model_manager.py**: Model loading and inference pipeline
- **noise_editor.py**: Noise tensor manipulation and visualization
- **requirements.txt**: Python dependencies

### How It Works

1. **Noise Representation**: Noise is stored as a tensor in latent space `[1, 4, H//8, W//8]`
2. **Visualization**: Noise is converted to grayscale images by averaging across channels
3. **Editing**: Operations work directly on latent tensors before being visualized
4. **Generation**: Modified noise is passed as `latents` parameter to the diffusion pipeline
5. **Debouncing**: 500ms delay prevents excessive regeneration during rapid edits

## Performance Tips

- **SDXL-Turbo** is recommended for interactive exploration (faster generation)
- **FLUX-schnell** produces higher quality but requires more VRAM and time
- If running out of memory, only one model is loaded at a time
- Consider reducing resolution or using CPU offloading for low-VRAM systems

## Technical Details

### Model Specifications

| Model | Resolution | Steps | Latent Dims | VRAM |
|-------|-----------|-------|-------------|------|
| SDXL-Turbo | 512x512 | 1 | [1,4,64,64] | ~8GB |
| FLUX-schnell | 1024x1024 | 4 | [1,4,128,128] | ~16GB |

### Noise Operations

- **Initialize**: Standard Gaussian noise (μ=0, σ=1)
- **Reinit Region**: Replace sub-tensor with new Gaussian noise
- **Move Region**: Copy tensor slice, fill source with new noise, paste at destination
- **Visualization**: Normalize to [0, 255] using ±3σ clipping for display

## Troubleshooting

**CUDA Out of Memory**
- Try SDXL-Turbo instead of FLUX-schnell
- Reduce the number of concurrent operations
- Restart the application to clear GPU memory

**Slow Generation**
- Use SDXL-Turbo for faster iteration (1-step inference)
- Ensure GPU is being used (check console output)
- Close other GPU-intensive applications

**Model Download Issues**
- Models are downloaded automatically from Hugging Face on first use
- Ensure stable internet connection
- Check Hugging Face Hub status if downloads fail

## Future Enhancements

Planned features for future versions:
- Click-and-drag selection on canvas (native HTML5 Canvas interaction)
- Statistics controls (frequency manipulation, channel adjustment, μ/σ sliders)
- Undo/redo functionality
- Save/load noise patterns
- Batch generation with variations
- Additional diffusion model support

## License

MIT License

## Acknowledgments

- [Stability AI](https://stability.ai/) for SDXL-Turbo
- [Black Forest Labs](https://blackforestlabs.ai/) for FLUX-schnell
- [Hugging Face Diffusers](https://github.com/huggingface/diffusers) for the inference pipeline
- [Gradio](https://gradio.app/) for the web interface framework

# 🔬 Interactive Initial Noise Editor

A GUI demo for exploring and manipulating initial noise in few-step diffusion models (SDXL-Turbo, FLUX-schnell) in real-time.

## Features

- **Model Selection**: Choose between SDXL-Turbo and FLUX-schnell
- **Interactive Noise Editor**: Visualize and edit initial noise
- **Region-Based Operations**:
  - Click on the noise image to select a region
  - Reinitialize selected region with new Gaussian noise
  - Move regions with drag functionality (empty spaces filled with random noise)
- **Statistics Controls**:
  - Low frequency amplification
  - Channel value adjustments (R, G, B, A)
  - Mean (μ) and Standard Deviation (σ) adjustments
  - Gaussian blur
- **Real-time Generation**: See immediate effects of noise modifications on generated images

## Installation

```bash
pip install -r requirements.txt
```

## Usage

1. Run the application:
   ```bash
   python app.py
   ```

2. Open your browser and navigate to `http://localhost:7860`

3. **Generate Initial Noise**:
   - Adjust width/height if needed
   - Optionally set a seed for reproducibility
   - Click "Generate Initial Noise"

4. **Edit Noise**:
   - Click anywhere on the noise image to select a region (red box)
   - Use the controls to manipulate the selected region or entire noise

5. **Generate Images**:
   - Enter a prompt
   - Click "Generate Image" to see the result
   - Adjust inference steps (1-10) for speed/quality tradeoff

## Controls

### Initial Noise Controls
- **Width/Height**: Output image dimensions
- **Seed**: Optional seed for reproducible noise generation
- **Generate Initial Noise**: Creates new random noise

### Region Operations
- **Reinit Region (Gaussian)**: Replaces selected region with new Gaussian noise
- **Move X/Y**: Sliders to offset the selected region
- **Move Region**: Applies the move operation

### Statistics Controls
- **Low Frequency Amplification**: Boosts low-frequency components in the noise
- **Channel Adjustments**: Modify individual RGB and Alpha channels
- **Mean/Std Adjustments**: Change the mean (μ) and standard deviation (σ)
- **Blur**: Apply Gaussian blur with adjustable sigma

## Requirements

- Python 3.8+
- CUDA-capable GPU (recommended) for real-time inference
- ~10GB free disk space for model weights

## Model Support

- **SDXL-Turbo**: Optimized for fast generation (1-4 steps)
- **FLUX-schnell**: Alternative few-step model

## Notes

- First model download will take time (~7GB)
- CPU inference is supported but significantly slower
- Region size is fixed at 100x100 pixels for simplicity
- All noise manipulations are applied to the latent space (4 channels)

## Troubleshooting

- **Out of Memory**: Reduce image dimensions or use CPU offloading
- **Slow Inference**: Reduce inference steps or check GPU availability
- **Import Errors**: Ensure all dependencies are installed via `pip install -r requirements.txt`

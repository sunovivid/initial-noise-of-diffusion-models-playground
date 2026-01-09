# Quick Start Guide

## Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Or use the launcher script
chmod +x run.sh
./run.sh
```

## Running the App

```bash
python app.py
```

Access at: **http://localhost:7860**

## Basic Usage

### 1. Generate Your First Image

1. Select model: **SDXL-Turbo** (recommended for speed)
2. Enter prompt: `"a beautiful sunset over mountains"`
3. Click **Generate Image**

### 2. Manipulate Noise

**Try New Random Noise:**
- Click 🎲 **New Random Noise**
- See how different noise patterns affect the output

**Select and Reinitialize a Region:**
1. Expand "Manual Selection (Alternative)"
2. Enter coordinates:
   - X1: 100, Y1: 100
   - X2: 300, Y2: 300
3. Click **Apply Selection** (you'll see a yellow box)
4. Click 🔄 **Reinit Selected Region**
5. Watch the image regenerate with the modified noise!

**Move a Region:**
1. First select a region (see above)
2. Expand "Advanced: Move Region"
3. Enter destination: X: 50, Y: 50
4. Click **Move Region**
5. The noise pattern moves and the image updates!

### 3. Compare Models

Switch between:
- **SDXL-Turbo**: Fast (1 step), 512x512, ~1 second generation
- **FLUX-schnell**: Higher quality (4 steps), 1024x1024, ~3-5 seconds

## Example Workflow

```
1. Start with SDXL-Turbo
2. Prompt: "a red sports car"
3. Generate
4. Select region (0, 0) to (256, 256) - top-left quarter
5. Reinit that region
6. See how only that part of the image changes!
7. Move the region to (256, 0) - shift it right
8. Observe the effect on the car's appearance
```

## Tips

- **Fast iteration**: Use SDXL-Turbo while experimenting
- **High quality**: Switch to FLUX-schnell for final results
- **Region size**: Smaller regions = more localized changes
- **Multiple edits**: Chain operations to create complex patterns
- **Prompt variations**: Keep noise fixed, change prompt to see consistency

## Keyboard Shortcuts

- **Enter** in prompt box = Generate Image
- All other actions use buttons

## Troubleshooting

**"CUDA out of memory"**
- Use SDXL-Turbo instead of FLUX-schnell
- Restart the app to clear GPU memory

**Slow generation**
- First generation downloads the model (~6GB for SDXL, ~24GB for FLUX)
- Subsequent generations should be fast
- Check GPU is being used (see console output)

**Selection not visible**
- Make sure X2 > X1 and Y2 > Y1
- Selection coordinates are in pixels, not latent space
- Check the "Selection Info" box for confirmation

## Next Steps

- Experiment with different region sizes
- Try moving overlapping regions
- Compare how different prompts react to the same noise
- Explore the statistical properties of effective noise patterns

Enjoy exploring the latent space! 🎨

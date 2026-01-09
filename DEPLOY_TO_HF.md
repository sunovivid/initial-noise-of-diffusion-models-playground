# 🚀 Deploying to Hugging Face Spaces

This guide will walk you through deploying the Interactive Noise Manipulation app to Hugging Face Spaces.

## Prerequisites

1. **Hugging Face Account**: Create one at [huggingface.co](https://huggingface.co/join)
2. **Git installed**: Make sure you have git installed locally
3. **Git LFS installed**: Required for large files
   ```bash
   git lfs install
   ```

## Step-by-Step Deployment

### Option 1: Using Git (Recommended)

1. **Create a new Space on Hugging Face**
   - Go to [huggingface.co/new-space](https://huggingface.co/new-space)
   - Choose a name (e.g., `initial-noise-of-diffusion-models-playground`)
   - Select **Gradio** as the SDK
   - Choose **Public** or **Private**
   - Click **Create Space**

2. **Clone your new Space repository**
   ```bash
   git clone https://huggingface.co/spaces/YOUR_USERNAME/YOUR_SPACE_NAME
   cd YOUR_SPACE_NAME
   ```

3. **Copy the necessary files from this project**
   ```bash
   # Copy Python files
   cp /path/to/interactive-noise/app_hf.py ./app.py
   cp /path/to/interactive-noise/noise_editor.py ./
   cp /path/to/interactive-noise/model_manager.py ./

   # Copy requirements
   cp /path/to/interactive-noise/requirements_hf.txt ./requirements.txt

   # Copy README with metadata
   cp /path/to/interactive-noise/README_HF.md ./README.md

   # Copy gitignore
   cp /path/to/interactive-noise/.gitignore_hf ./.gitignore
   ```

4. **Commit and push**
   ```bash
   git add .
   git commit -m "Initial commit: Interactive noise manipulation app"
   git push
   ```

5. **Wait for build**
   - Your Space will automatically build and deploy
   - Check the build logs on the Space page
   - First run will download models (~6GB for SDXL-Turbo)

### Option 2: Using the Web Interface

1. **Create a new Space** (same as above)

2. **Upload files manually**
   - Click **Files** → **Add file** → **Upload file**
   - Upload these files:
     - `app.py` (use `app_hf.py` content)
     - `noise_editor.py`
     - `model_manager.py`
     - `requirements.txt` (use `requirements_hf.txt` content)
     - `README.md` (use `README_HF.md` content)

3. **Wait for deployment**
   - Space will auto-build after files are uploaded

## Required Files Checklist

- ✅ `app.py` - Main Gradio application
- ✅ `noise_editor.py` - Noise manipulation logic
- ✅ `model_manager.py` - Model management
- ✅ `requirements.txt` - Python dependencies
- ✅ `README.md` - Space description with metadata

## Configuration

### README.md Metadata

The `README_HF.md` file includes important metadata at the top:

```yaml
---
title: Interactive Noise Manipulation for Diffusion Models
emoji: 🎨
colorFrom: purple
colorTo: pink
sdk: gradio
sdk_version: 4.0.0
app_file: app.py
pinned: false
license: mit
---
```

You can customize:
- `title`: Your Space's display name
- `emoji`: Icon shown in Space card
- `colorFrom` / `colorTo`: Gradient colors for Space card
- `sdk_version`: Gradio version (default: 4.0.0)

### Hardware Requirements

**Important**: This app requires GPU access!

- **Free Tier**: May work with SDXL-Turbo only (8GB VRAM)
- **Upgraded Spaces**: Recommended for FLUX-schnell (16GB+ VRAM)

To request GPU:
1. Go to your Space settings
2. Under "Hardware", select a GPU tier
3. Free GPU availability is limited

### Model Loading

Models download automatically on first use:
- **SDXL-Turbo**: ~6GB
- **FLUX-schnell**: ~24GB

The Space may timeout on first load. If this happens:
1. Check the logs
2. Restart the Space
3. Consider starting with SDXL-Turbo only

## Troubleshooting

### Build Fails

**Check logs**: Look at the build logs in your Space for specific errors

**Common issues**:
- Missing dependencies → Update `requirements.txt`
- Python version → Spaces use Python 3.10 by default
- File paths → Use relative paths only

### Out of Memory

**Solutions**:
1. Use SDXL-Turbo instead of FLUX-schnell
2. Upgrade to larger GPU hardware
3. Enable model CPU offloading in `model_manager.py`:
   ```python
   # In ModelManager.load_model()
   self.pipeline.enable_model_cpu_offload()
   ```

### Slow First Load

**Normal behavior**: First generation downloads models

**To improve**:
- Models are cached after first download
- Consider pre-loading models in `initialize_app()`
- Use smaller models initially

### Space Sleeps

**Free tier limitation**: Spaces sleep after inactivity

**Solutions**:
- Upgrade to persistent hardware
- Accept sleep mode (wakes on access)

## Testing Locally Before Deployment

```bash
# Use the HF version locally
python app_hf.py
```

This launches the exact version that will run on Spaces.

## Post-Deployment

### Share Your Space

Your Space URL will be:
```
https://huggingface.co/spaces/YOUR_USERNAME/YOUR_SPACE_NAME
```

### Monitor Usage

- Check Space analytics in Settings
- Monitor build logs for errors
- Update dependencies as needed

### Update Your Space

```bash
# Make changes
git add .
git commit -m "Update: description of changes"
git push
```

Space rebuilds automatically on push.

## Advanced: Custom Domain

You can add a custom domain in Space settings (requires Pro subscription).

## Support

- **Hugging Face Docs**: [huggingface.co/docs/hub/spaces](https://huggingface.co/docs/hub/spaces)
- **Gradio Docs**: [gradio.app/docs](https://gradio.app/docs)
- **Issues**: Report problems in your Space's Community tab

---

## Quick Reference: File Mapping

| Local File | Space File | Purpose |
|------------|-----------|---------|
| `app_hf.py` | `app.py` | Main application (HF optimized) |
| `noise_editor.py` | `noise_editor.py` | Noise manipulation |
| `model_manager.py` | `model_manager.py` | Model loading |
| `requirements_hf.txt` | `requirements.txt` | Dependencies |
| `README_HF.md` | `README.md` | Space description + metadata |
| `.gitignore_hf` | `.gitignore` | Git ignore rules |

## Example: Complete Deployment Script

```bash
#!/bin/bash

# Configuration
SPACE_URL="https://huggingface.co/spaces/YOUR_USERNAME/YOUR_SPACE_NAME"
LOCAL_DIR="/path/to/interactive-noise"

# Clone space
git clone $SPACE_URL
cd YOUR_SPACE_NAME

# Copy files
cp $LOCAL_DIR/app_hf.py ./app.py
cp $LOCAL_DIR/noise_editor.py ./
cp $LOCAL_DIR/model_manager.py ./
cp $LOCAL_DIR/requirements_hf.txt ./requirements.txt
cp $LOCAL_DIR/README_HF.md ./README.md
cp $LOCAL_DIR/.gitignore_hf ./.gitignore

# Deploy
git add .
git commit -m "Deploy interactive noise manipulation app"
git push

echo "✅ Deployed! Check your Space at: $SPACE_URL"
```

Save this as `deploy.sh`, update the variables, and run:
```bash
chmod +x deploy.sh
./deploy.sh
```

---

**Good luck with your deployment!** 🎉

If you encounter any issues, check the Hugging Face Spaces documentation or ask in the Space's Community tab.

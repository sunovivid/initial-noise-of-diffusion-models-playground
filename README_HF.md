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

# 🎨 Interactive Noise Manipulation for Diffusion Models

**Play with the initial noise that powers AI image generation. See how moving and reinitializing noise patterns creates fascinating variations in SDXL-Turbo and FLUX-schnell.**

## ✨ What Can You Do?

This interactive tool lets you **manipulate the initial noise** that diffusion models use to generate images:

- 🖱️ **Click to select** regions on the reference image (Before)
- 🔄 **Reinitialize** selected regions with fresh random noise
- ↔️ **Move** noise patterns around using sliders
- 📌 **Fix** any result as the new reference and keep editing
- 🎨 See **before/after comparisons** in real-time

### How It Works

1. **Start**: App generates a default image on launch (your reference)
2. **Select**: Click on the Before image twice to mark a rectangular region
   - First click = top-left corner (yellow marker)
   - Second click = bottom-right corner
3. **Manipulate**:
   - **Reinit Region** replaces the selection with new random noise
   - **Move sliders** to reposition the selected pattern anywhere
4. **Generate**: Change the prompt and hit Generate to see variations

**Color coding:**
- 🔴 **Red box** = Original reference position
- 🟢 **Lime box** = Current position after move/reinit
- Yellow marker = Corner selection in progress

## 🎯 Why This Matters

Most people think AI image generation is all about the prompt. But the **initial noise** is just as important! This tool lets you:

- Understand how noise patterns influence final images
- Create controlled variations by editing specific regions
- Experiment with moving semantic content around
- Explore the latent space interactively

It's like having a "seed editor" but with spatial control.

## 🤖 Supported Models

| Model | Resolution | Speed | Quality |
|-------|-----------|-------|---------|
| **SDXL-Turbo** | 512×512 | ⚡ Fast (1 step) | Good |
| **FLUX-schnell** | 1024×1024 | 🐢 Slower (4 steps) | Excellent |

**Recommended:** Start with SDXL-Turbo for faster experimentation.

## 🛠️ Tech Stack

- **[Gradio](https://gradio.app/)**: Interactive web interface
- **[Diffusers](https://github.com/huggingface/diffusers)**: Hugging Face diffusion pipelines
- **PyTorch**: Deep learning framework

**Code structure:**
- `app.py` - Main interface and event handlers
- `noise_editor.py` - Noise manipulation logic
- `model_manager.py` - Model loading and inference

## 📄 License

MIT License - feel free to experiment and build upon this!

---

Made with ❤️ for researchers and AI artists exploring the latent space.

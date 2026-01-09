# 🎨 Interactive Noise Manipulation for Diffusion Models

**Play with the initial noise that powers AI image generation. See how moving and reinitializing noise patterns creates fascinating variations in SDXL-Turbo and FLUX-schnell.**

## ✨ See It In Action

### 🔄 Reinitialize: Replace a region with new noise

https://github.com/user-attachments/assets/9babf572-0b99-41ef-a95e-6551779ed62d

### ↔️ Move: Drag noise patterns around the canvas

https://github.com/user-attachments/assets/ccc3f7a2-f264-4bf7-88d5-00ddd3cbafa3

---

## 🚀 Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run the app
python app.py
```

Open `http://localhost:7860` in your browser and start exploring!

---

## 💡 What Can You Do?

This interactive tool lets you **manipulate the initial noise** that diffusion models use to generate images:

- 🖱️ **Click to select** regions on the reference image (Before)
- 🔄 **Reinitialize** selected regions with fresh random noise
- ↔️ **Move** noise patterns around using sliders
- 📌 **Fix** any result as the new reference and keep editing
- 🎨 See **before/after comparisons** in real-time

<details>
<summary><b>How It Works</b></summary>

1. **🚀 Start**: App generates a default image on launch (your reference)
2. **🖱️ Select**: Click on the Before image twice to mark a rectangular region
   - First click = top-left corner (yellow marker)
   - Second click = bottom-right corner
3. **✨ Manipulate**:
   - **🔄 Reinit Region** replaces the selection with new random noise
   - **↔️ Move sliders** to reposition the selected pattern anywhere
4. **🎨 Generate**: Change the prompt and hit Generate to see variations

</details>

<details>
<summary><b>🎯 Color coding</b></summary>

- 🔴 **Red box** = Original reference position
- 🟢 **Lime box** = Current position after move/reinit
- 💛 **Yellow marker** = Corner selection in progress

</details>

---

## 🎯 Why This Matters

Most people think AI image generation is all about the prompt. But the **initial noise** is just as important! This tool lets you:

- Understand how noise patterns influence final images
- Create controlled variations by editing specific regions
- Experiment with moving semantic content around
- Explore the latent space interactively

It's like having a "seed editor" but with spatial control.

**Interested in noise initialization research?** Check out these fascinating papers (continuously updated):
- [A Noise is Worth Diffusion Guidance](https://cvlab-kaist.github.io/NoiseRefine/)
- [Golden Noise for Diffusion Models](https://github.com/xie-lab-ml/Golden-Noise-for-Diffusion-Models)
- [Noise Hypernetworks](https://noisehypernetworks.github.io/)

---

## 🤖 Supported Models

| Model | Resolution | Speed | Quality |
|-------|-----------|-------|---------|
| **SDXL-Turbo** | 512×512 | ⚡ Fast (1 step) | Good |
| **SDXL** | 1024×1024 | 🐢 Slow (20 steps) | Excellent |
| **FLUX-schnell** (need fix) | 1024×1024 | ⚡ Fast (4 steps) | Excellent |

**Recommended:** Start with SDXL-Turbo for faster experimentation.

---

## 📦 Requirements

- Python 3.11
- CUDA GPU (8GB+ VRAM for SDXL-Turbo, 16GB+ for FLUX-schnell)
- PyTorch with CUDA support

Models download automatically from Hugging Face on first run.

---

## 🤝 Want to Contribute?

Pull requests are welcome! Feel free to:
- Add support for new models
- Improve the UI/UX
- Fix bugs or optimize performance
- Add new noise manipulation features

## 📄 License

MIT License - feel free to experiment and build upon this!

---

Made with ❤️ for researchers and AI artists exploring the latent space.

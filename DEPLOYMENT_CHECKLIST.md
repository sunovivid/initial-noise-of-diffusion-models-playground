# 🚀 Hugging Face Space Deployment Checklist

Use this checklist to ensure a smooth deployment.

## Pre-Deployment

- [ ] **Hugging Face account created**
  - Sign up at https://huggingface.co/join

- [ ] **Git installed and configured**
  ```bash
  git --version
  git config --global user.name "Your Name"
  git config --global user.email "your.email@example.com"
  ```

- [ ] **Git LFS installed** (for large files)
  ```bash
  git lfs install
  ```

- [ ] **Test locally first**
  ```bash
  python app_hf.py
  # Visit http://localhost:7860 and test the app
  ```

## Deployment Steps

### Method 1: Automated (Recommended)

- [ ] **Run deployment script**
  ```bash
  ./deploy_to_hf.sh
  ```

- [ ] **Follow interactive prompts**
  - Enter Space URL
  - Confirm file deployment

### Method 2: Manual

- [ ] **Create new Space on Hugging Face**
  - Go to https://huggingface.co/new-space
  - Choose name (e.g., `interactive-noise-playground`)
  - Select SDK: **Gradio**
  - Choose visibility (Public/Private)
  - Click "Create Space"

- [ ] **Clone your Space**
  ```bash
  git clone https://huggingface.co/spaces/YOUR_USERNAME/YOUR_SPACE_NAME
  cd YOUR_SPACE_NAME
  ```

- [ ] **Copy required files**
  ```bash
  cp app_hf.py app.py
  cp noise_editor.py .
  cp model_manager.py .
  cp requirements_hf.txt requirements.txt
  cp README_HF.md README.md
  cp .gitignore_hf .gitignore
  ```

- [ ] **Commit and push**
  ```bash
  git add .
  git commit -m "Initial deployment"
  git push
  ```

## Post-Deployment

- [ ] **Wait for build to complete**
  - Check Space page for build status
  - View logs for any errors
  - First build takes 5-10 minutes

- [ ] **Enable GPU** (Critical!)
  - Go to Space Settings
  - Under "Hardware", select GPU tier
  - Click "Save"
  - Space will restart with GPU

- [ ] **Test the deployed app**
  - [ ] App loads without errors
  - [ ] Can generate with SDXL-Turbo
  - [ ] Can select regions by clicking
  - [ ] Can reinitialize regions
  - [ ] Can move regions with sliders
  - [ ] Can switch prompts

- [ ] **Verify model downloads**
  - First generation downloads SDXL-Turbo (~6GB)
  - Check Space logs for download progress
  - May timeout on first try - restart if needed

## Optional Enhancements

- [ ] **Add demo images**
  - Upload example outputs
  - Add to README.md

- [ ] **Configure Space metadata**
  - Edit README.md frontmatter
  - Change emoji, colors, description

- [ ] **Pin your Space**
  - Set `pinned: true` in README.md

- [ ] **Add custom domain** (Pro feature)
  - Configure in Space settings

## Troubleshooting

### Build Failed
- [ ] Check build logs in Space
- [ ] Verify all required files present
- [ ] Check requirements.txt for errors

### Out of Memory
- [ ] Enable GPU in settings
- [ ] Use only SDXL-Turbo (disable FLUX)
- [ ] Enable CPU offloading in `model_manager.py`

### App Won't Load
- [ ] Check Space logs for Python errors
- [ ] Verify app.py syntax
- [ ] Test locally first with `app_hf.py`

### Models Won't Download
- [ ] Check internet connectivity
- [ ] Verify Hugging Face token if using gated models
- [ ] Check Space storage limits
- [ ] Wait - downloads can take 10+ minutes

## Quick Reference

**Space URL Format:**
```
https://huggingface.co/spaces/YOUR_USERNAME/YOUR_SPACE_NAME
```

**Required Files:**
1. `app.py` (from `app_hf.py`)
2. `noise_editor.py`
3. `model_manager.py`
4. `requirements.txt` (from `requirements_hf.txt`)
5. `README.md` (from `README_HF.md`)

**GPU Requirements:**
- SDXL-Turbo: 8GB+ VRAM
- FLUX-schnell: 16GB+ VRAM

## Success Criteria

Your deployment is successful when:

✅ Space builds without errors
✅ App loads and shows UI
✅ GPU is enabled and detected
✅ Models download successfully
✅ Can generate images with SDXL-Turbo
✅ All interactive features work (select, reinit, move)
✅ Before/After images display correctly

## Next Steps After Deployment

- [ ] **Share your Space**
  - Post on social media
  - Share with community
  - Add to your profile

- [ ] **Monitor usage**
  - Check Space analytics
  - Review user feedback
  - Monitor error logs

- [ ] **Keep updated**
  - Update dependencies periodically
  - Add new features
  - Fix reported issues

---

## Need Help?

📚 **Documentation:**
- [Full Deployment Guide](DEPLOY_TO_HF.md)
- [File Summary](HF_SPACE_SUMMARY.md)
- [Hugging Face Docs](https://huggingface.co/docs/hub/spaces)

🐛 **Issues:**
- Check Space logs first
- Test locally with `app_hf.py`
- Review troubleshooting section above

---

**Ready to deploy? Start with the Pre-Deployment checklist!** ✨

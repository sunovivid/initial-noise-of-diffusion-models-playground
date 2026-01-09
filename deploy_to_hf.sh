#!/bin/bash

# Interactive Noise Manipulation - Hugging Face Space Deployment Script
# Usage: ./deploy_to_hf.sh

set -e

echo "🚀 Hugging Face Space Deployment Helper"
echo "========================================"
echo ""

# Check if git is installed
if ! command -v git &> /dev/null; then
    echo "❌ Error: git is not installed. Please install git first."
    exit 1
fi

# Get Space URL from user
read -p "Enter your Hugging Face Space URL (e.g., https://huggingface.co/spaces/username/space-name): " SPACE_URL

if [ -z "$SPACE_URL" ]; then
    echo "❌ Error: Space URL cannot be empty"
    exit 1
fi

# Extract space name from URL
SPACE_NAME=$(basename "$SPACE_URL")
echo ""
echo "📦 Space name: $SPACE_NAME"
echo ""

# Check if directory already exists
if [ -d "$SPACE_NAME" ]; then
    read -p "⚠️  Directory '$SPACE_NAME' already exists. Remove it? (y/n): " REMOVE
    if [ "$REMOVE" = "y" ]; then
        rm -rf "$SPACE_NAME"
        echo "✅ Removed existing directory"
    else
        echo "❌ Aborted. Please remove the directory manually."
        exit 1
    fi
fi

# Clone the space
echo "📥 Cloning Space repository..."
git clone "$SPACE_URL"

# Navigate to space directory
cd "$SPACE_NAME"

# Get the current script directory (where the files are located)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Copy files
echo ""
echo "📋 Copying files..."

echo "  → app.py (from app_hf.py)"
cp "$SCRIPT_DIR/app_hf.py" ./app.py

echo "  → noise_editor.py"
cp "$SCRIPT_DIR/noise_editor.py" ./

echo "  → model_manager.py"
cp "$SCRIPT_DIR/model_manager.py" ./

echo "  → requirements.txt (from requirements_hf.txt)"
cp "$SCRIPT_DIR/requirements_hf.txt" ./requirements.txt

echo "  → README.md (from README_HF.md)"
cp "$SCRIPT_DIR/README_HF.md" ./README.md

echo "  → .gitignore (from .gitignore_hf)"
cp "$SCRIPT_DIR/.gitignore_hf" ./.gitignore

# Show what will be committed
echo ""
echo "📝 Files to be deployed:"
ls -lh app.py noise_editor.py model_manager.py requirements.txt README.md .gitignore

# Confirm deployment
echo ""
read -p "Deploy these files to Hugging Face Space? (y/n): " DEPLOY

if [ "$DEPLOY" != "y" ]; then
    echo "❌ Deployment cancelled."
    cd ..
    exit 0
fi

# Git add, commit, and push
echo ""
echo "📤 Deploying to Hugging Face..."

git add .
git commit -m "Deploy Interactive Noise Manipulation app

- Add Gradio-based noise manipulation interface
- Support for SDXL-Turbo and FLUX-schnell models
- Interactive region selection and manipulation
- Real-time before/after comparison
"

git push

echo ""
echo "✅ Deployment complete!"
echo ""
echo "🌐 Your Space is available at:"
echo "   $SPACE_URL"
echo ""
echo "⏳ First build may take a few minutes..."
echo "📊 Check build status on your Space page"
echo ""
echo "💡 Note: Models will download on first use (~6GB for SDXL-Turbo)"
echo ""
echo "🎉 Happy exploring!"

# Clean up - go back to original directory
cd ..

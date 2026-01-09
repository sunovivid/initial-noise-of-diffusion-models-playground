# Changelog

## Version 2.1 - Enhanced Selection Visualization & Auto-Update (Latest)

### New Features

#### 1. Selection Box on Generated Images ✨
- **Both images now show selection**: Yellow box appears on noise canvas AND generated output
- **Visual consistency**: Easy to see which region you're manipulating
- **Side-by-side comparison**: Compare noise patterns with their effect on generation

#### 2. Real-time Auto-Update 🔄
- **Slider auto-update**: Move sliders and image regenerates on release
- **No button needed**: Just drag slider to desired position
- **Debounced updates**: Only regenerates when you finish adjusting
- **Smooth workflow**: Continuous exploration without clicking "Move" button

### Technical Changes

**noise_editor.py:**
- Added `draw_selection_on_image()` method
- Can draw selection box on any PIL Image
- Used for both noise visualization and generated output

**app_simple.py:**
- Modified `generate_image()` to draw selection on output
- Connected sliders to `.release()` event for auto-update
- Removed "Move to Position" button (no longer needed)
- Updated UI hints to reflect new behavior

### Usage Changes

**Before:**
```
1. Adjust X slider
2. Adjust Y slider
3. Click "Move to Position" button
4. Wait for regeneration
```

**Now:**
```
1. Adjust X slider → releases → auto-regenerates!
2. Adjust Y slider → releases → auto-regenerates!
```

### Benefits

✓ **Faster workflow**: No button click needed
✓ **Visual clarity**: See selection on both images
✓ **Better UX**: More intuitive and responsive
✓ **Cleaner UI**: One less button to manage

---

## Version 2.0 - RGB Visualization & Click Selection

### Features
- RGB color visualization (3 latent channels)
- 2-click corner selection
- Slider-based region movement
- Browser drag interference eliminated

---

## Version 1.0 - Initial Release

### Features
- SDXL-Turbo and FLUX-schnell support
- Manual coordinate input
- Region reinit and move operations
- Grayscale noise visualization

Asset generation tools

Requirements: Python 3, numpy, Pillow, scipy.

From the project directory run:
  python Tools/generate_assets.py
  python Tools/upgrade_textures.py
  python Tools/render_texture_preview.py

- generate_assets.py creates the eight OBJ models and basic material files.
- upgrade_textures.py creates the 1024x1024 seamless PBR texture library: albedo, tangent normal, roughness, height, metallic/smoothness.
- render_texture_preview.py creates Preview/PBR_materials_v0.2.png.

Important: generate_assets.py recreates basic textures and materials. Always run upgrade_textures.py after it to restore the full PBR maps and updated MTL definitions.

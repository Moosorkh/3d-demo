# Dime Blender asset pipeline

`build_dime_web_upgrade.py` is the reproducible source for the flagship's
Blender-authored merchandise and display fixtures. It creates a separate
`DIME_WEB_UPGRADE` collection, so it does not edit or delete the objects in the
open source file.

## Generated assets

- `public/models/dime-shield-sunglasses.glb`
- `public/models/dime-battery-product.glb`
- `public/models/dime-garment-kit.glb`
- `public/models/dime-store-fixtures.glb`
- `blender/dime-web-upgrade.blend`

The GLBs use real-world meter units and glTF's Y-up convention. The fixture and
merchandise root node names are stable because the React scene selects those
nodes by name.

## Rebuilding

1. Open the Dime packaging `.blend` containing the `DIME_V2_*` carton objects.
2. In Blender's Scripting workspace, open `build_dime_web_upgrade.py`.
3. Run the script.
4. Run `npm run build` from the project root.

The battery carton reuses the package face materials and images from the open
Blender project. All other geometry and materials in this upgrade are generated
by the script.
